"""Blender の中で、モデルの「同じ平面で重なる面」を探す入口。MIT License。

    blender -b -P tools/blender/coplanar.py -- <モデルの .py> [変種 ...] [--eps 0.005] [--min-area 1e-4] [--opposite] [--detail] [--all]

- 別々のオブジェクトの面で、同じ平面（法線が同じ向き、平面の距離が eps m 以内）にあり、面積が重なる組を挙げる（#799）。
  同じ向きに重なる面は、どちらが手前に出るかが CPU と GPU の交差の丸めで入れ替わり、縁の線が出る・消える。
  `--opposite` を付けると、逆向き（内側の面が背中合わせ）の組も挙げる（見えない面が多いので、既定では挙げない）。
- 組んだ後の座標（親の拡大・回転、ベベルの modifier を含む）で調べる。面は凸と見なして重なりの面積を求める（箱・円柱・山の格子は凸）。
- `--all` は変種を全部調べる（変種を渡さないときの既定は、最初の 1 つ）。変種の間で、組ごとに何変種にあったかを最後にまとめて出す。
- 終了コード 0 = 重なりなし、1 = あり（組を出力）。`tools/test_blender_art.py` では使えない（bpy が要る）ので、Blender を流せる手元の確かめ。
- 純粋な部分（`overlap_area`・`find`）は bpy を使わず、`tools/test_coplanar.py` が検査する。
"""
import importlib.util
import math
import os
import sys


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _norm(a):
    n = math.sqrt(_dot(a, a))
    return (a[0] / n, a[1] / n, a[2] / n) if n else (0.0, 0.0, 0.0)


def plane(verts):
    """(単位法線, 平面の距離 d = n·p)。縮退した面は None。頂点の並びの向きで法線が決まる。"""
    n = (0.0, 0.0, 0.0)
    for i in range(len(verts)):   # Newell の方法（凸でも歪んでいても安定）
        a, b = verts[i], verts[(i + 1) % len(verts)]
        n = (n[0] + (a[1] - b[1]) * (a[2] + b[2]), n[1] + (a[2] - b[2]) * (a[0] + b[0]), n[2] + (a[0] - b[0]) * (a[1] + b[1]))
    n = _norm(n)
    if n == (0.0, 0.0, 0.0):
        return None
    return n, _dot(n, verts[0])


def _axes(n):
    u = _norm(_cross(n, (1.0, 0.0, 0.0) if abs(n[0]) < 0.9 else (0.0, 1.0, 0.0)))
    return u, _cross(n, u)


def _project(verts, n):
    """面の法線 n に垂直な 2 軸へ射影した 2D の点。"""
    u, v = _axes(n)
    return [(_dot(p, u), _dot(p, v)) for p in verts]


def _area(poly):
    return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) / 2


def _clip(subject, clip):
    """Sutherland–Hodgman。clip は凸。"""
    def inside(p, a, b, sign):
        return sign * ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) >= 0

    def cut(p, q, a, b):
        x1, y1, x2, y2, x3, y3, x4, y4 = p[0], p[1], q[0], q[1], a[0], a[1], b[0], b[1]
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if den == 0:
            return q
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
        return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))

    sign = 1 if sum(clip[i][0] * clip[(i + 1) % len(clip)][1] - clip[(i + 1) % len(clip)][0] * clip[i][1] for i in range(len(clip))) > 0 else -1
    out = subject
    for i in range(len(clip)):
        a, b = clip[i], clip[(i + 1) % len(clip)]
        src, out = out, []
        for j in range(len(src)):
            p, q = src[j], src[(j + 1) % len(src)]
            if inside(q, a, b, sign):
                if not inside(p, a, b, sign):
                    out.append(cut(p, q, a, b))
                out.append(q)
            elif inside(p, a, b, sign):
                out.append(cut(p, q, a, b))
        if not out:
            return []
    return out


def overlap(va, vb, n):
    """同じ平面（法線 n）にある凸の 2 面（3D の頂点の並び）の、(重なりの面積（m²）, 重なりの中心の 3D の点)。重なりが無ければ (0.0, None)。"""
    pa, pb = _project(va, n), _project(vb, n)
    clipped = _clip(pa, pb)
    if len(clipped) < 3:
        return 0.0, None
    area = _area(clipped)
    if area <= 0:
        return 0.0, None
    cx = sum(p[0] for p in clipped) / len(clipped)
    cy = sum(p[1] for p in clipped) / len(clipped)
    u, v = _axes(n)
    off = _dot(n, va[0])   # 面の上の点: 射影の座標 + 法線方向の距離
    point = tuple(cx * u[i] + cy * v[i] + off * n[i] for i in range(3))
    return area, point


def overlap_area(va, vb, n):
    return overlap(va, vb, n)[0]


def find(faces, eps=0.005, min_area=1e-4, opposite=False, toward=None):
    """faces: [(オブジェクトの名前, [頂点 (x, y, z) ...]), ...]（世界座標）。
    別々のオブジェクトの同じ平面で重なる面の組を [(重なりの面積, 名前 a, 名前 b, 法線, 平面の距離, 向き, 重なりの中心の点)] で返す（面積の大きい順）。
    向き = "same"（同じ向き。手前に出る方が入れ替わる）か "opposite"（背中合わせ）。
    toward: カメラの向きの単位ベクトル（物からカメラへ）。あれば、カメラの側を向いていない面（法線 · toward が 0.05 以下）は見えないので調べない。"""
    info = []
    for name, verts in faces:
        pl = plane(verts)
        if pl is None:
            continue
        if toward is not None and _dot(pl[0], toward) <= 0.05 and not opposite:
            continue
        info.append((name, verts, pl[0], pl[1]))
    # 法線を丸めた格子に分けてから、平面の距離で並べて近い物だけを比べる
    buckets = {}
    for rec in info:
        n = rec[2]
        key = tuple(round(c * 50) for c in n)
        buckets.setdefault(key, []).append(rec)
    found = []
    keys = list(buckets)
    for ka in keys:
        for kb in keys:
            same = ka == kb
            neg = tuple(-c for c in kb) == ka
            if not (same or (opposite and neg)):
                continue
            if same is False and kb < ka:
                continue
            for a in buckets[ka]:
                for b in buckets[kb]:
                    if a[0] == b[0] or (same and id(a) >= id(b)):
                        continue
                    dot = _dot(a[2], b[2])
                    if same and dot < 0.9999:
                        continue
                    if not same and dot > -0.9999:
                        continue
                    d_b = b[3] if same else -b[3]
                    if abs(a[3] - d_b) > eps:
                        continue
                    area, point = overlap(a[1], b[1], a[2])
                    if area >= min_area:
                        found.append((area, a[0], b[0], tuple(round(c, 3) for c in a[2]), round(a[3], 4), "same" if same else "opposite", point))
    found.sort(key=lambda r: -r[0])
    return found


def summarize(found):
    """同じ名前の組をまとめた [(面積の合計, 名前 a, 名前 b, 向き, 面の数)]（面積の大きい順）。名前の数字は取る（rib1k → rib）。"""
    import re
    out = {}
    for area, a, b, n, d, kind, _ in found:
        ka, kb = re.sub(r"[-\d.]+$", "", a.split(".")[0]), re.sub(r"[-\d.]+$", "", b.split(".")[0])
        key = tuple(sorted((ka, kb))) + (kind,)
        tot = out.setdefault(key, [0.0, 0])
        tot[0] += area
        tot[1] += 1
    return sorted(((v[0], k[0], k[1], k[2], v[1]) for k, v in out.items()), reverse=True)


def world_faces():
    """今のシーンの全メッシュの面を、世界座標の頂点の並びで [(名前, [頂点])] にする（ベベルなどの modifier を含む）。"""
    import bpy
    deps = bpy.context.evaluated_depsgraph_get()
    faces = []
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        mw = ev.matrix_world
        co = [tuple(mw @ v.co) for v in me.vertices]
        for p in me.polygons:
            faces.append((o.name, [co[i] for i in p.vertices]))
        ev.to_mesh_clear()
    return faces


def visible(point, toward, tol=0.03):
    """物からカメラの向き toward へ 2m 離れた点から point へ光線を飛ばし、最初に当たる位置が point から tol m 以内か（正射影のカメラ）。"""
    import bpy
    from mathutils import Vector
    deps = bpy.context.evaluated_depsgraph_get()
    t = Vector(toward)
    origin = Vector(point) + t * 2.0
    hit, loc, _n, _i, _o, _m = bpy.context.scene.ray_cast(deps, origin, -t, distance=4.0)
    return bool(hit) and (loc - Vector(point)).length <= tol


def main():
    import bpy
    from mathutils import Vector
    argv = sys.argv[sys.argv.index("--") + 1:]
    eps, min_area, opposite, detail, everything = 0.005, 1e-4, False, False, False
    pos = []
    i = 0
    while i < len(argv):
        if argv[i] == "--eps":
            eps = float(argv[i + 1]); i += 2
        elif argv[i] == "--min-area":
            min_area = float(argv[i + 1]); i += 2
        elif argv[i] == "--opposite":
            opposite = True; i += 1
        elif argv[i] == "--detail":
            detail = True; i += 1
        elif argv[i] == "--all":
            everything = True; i += 1
        else:
            pos.append(argv[i]); i += 1
    model_path, *variants = pos
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    sys.path.insert(0, os.path.join(here, ".."))
    import common
    spec = importlib.util.spec_from_file_location("blender_model", model_path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(model_path)))
    spec.loader.exec_module(mod)
    variants = variants or (list(mod.VARIANTS) if everything else list(mod.VARIANTS)[:1])
    seen = {}
    common.setup(getattr(mod, "CELL", 256), getattr(mod, "ORIGIN_Y", 192))
    bad = 0
    for v in variants:
        for o in list(bpy.data.objects):
            if o.type not in ("CAMERA", "LIGHT"):
                bpy.data.objects.remove(o, do_unlink=True)
        for m in list(bpy.data.materials):
            bpy.data.materials.remove(m)
        mod.build(v)
        cam = bpy.context.scene.camera
        toward = _norm(tuple(cam.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))))   # カメラは -Z を向く。+Z が物からカメラへ
        found = find(world_faces(), eps, min_area, opposite, toward)
        total = len(found)
        found = [f for f in found if visible(f[6], toward)]
        print(f"[coplanar] 面の向きで {total} 組、カメラから見える物（光線が重なりの位置に最初に当たる）は {len(found)} 組")
        print(f"[coplanar] {os.path.basename(model_path)} {v}: 同じ平面で重なる面の組 {len(found)}")
        if detail:
            for area, a, b, n, d, kind, _ in found[:60]:
                print(f"[coplanar]   {area * 1e4:8.1f} cm2 {a} × {b} 法線 {n} 距離 {d} ({kind})")
        for tot, a, b, kind, count in summarize(found)[:40]:
            print(f"[coplanar]   {tot * 1e4:9.1f} cm2 ×{count:<3} {a} × {b} ({kind})")
        bad += len(found)
        for tot, a, b, kind, count in summarize(found):
            seen.setdefault((a, b, kind), []).append(v)
    if len(variants) > 1:
        print(f"[coplanar] まとめ: 見える重なりのある変種 {len({x for vs in seen.values() for x in vs})} / {len(variants)}")
        for (a, b, kind), vs in sorted(seen.items(), key=lambda kv: -len(kv[1])):
            print(f"[coplanar]   {len(vs):2d} 変種 {a} × {b} ({kind})")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
