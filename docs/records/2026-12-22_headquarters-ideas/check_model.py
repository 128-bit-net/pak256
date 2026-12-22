"""案のモデルの、同じ平面の重なり・浮いた部品・敷地と高さの範囲を数値で確かめる（Blender の中で動く）。MIT License。

    blender -b -P docs/records/2026-12-22_headquarters-ideas/check_model.py -- <モデルの .py（絶対パス）> <変種> ...

家具の案（2026-12-22_furniture-ideas/check_model.py）の見方を、敷地の大きさをモデルの TILES から読む形にして、部品の多い本社でも 1 分ほどで終わるように、
触れる部品を 4m の升目で探す。面の重なりの式と、カメラから見えるかの確かめは tools/blender/coplanar.py の物。
"""
import importlib.util
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..", "tools", "blender")))
import common  # noqa: E402
import coplanar as C  # noqa: E402


def parts():
    """[(名前, 面の並び)]。メッシュをつながった部品に分ける（世界座標）"""
    deps = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        co = [tuple(ev.matrix_world @ v.co) for v in me.vertices]
        root = list(range(len(co)))

        def find(i):
            while root[i] != i:
                root[i] = root[root[i]]
                i = root[i]
            return i
        for p in me.polygons:
            a = find(p.vertices[0])
            for v in p.vertices[1:]:
                root[find(v)] = a
        g = {}
        for p in me.polygons:
            g.setdefault(find(p.vertices[0]), []).append([co[i] for i in p.vertices])
        out += [(o.name, fs) for fs in g.values()]
        ev.to_mesh_clear()
    return out


def bbox(pts):
    return tuple(min(p[i] for p in pts) for i in range(3)) + tuple(max(p[i] for p in pts) for i in range(3))


def hit(a, b, e):
    return all(a[i] - e <= b[i + 3] and b[i] - e <= a[i + 3] for i in range(3))


def bins(b, e=0.05, s=4.0):
    return [(i, j) for i in range(int((b[0] - e) // s), int((b[3] + e) // s) + 1) for j in range(int((b[1] - e) // s), int((b[4] + e) // s) + 1)]


def check(mod, variant):
    for o in list(bpy.data.objects):
        if o.type not in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    mod.build(variant)
    bpy.context.view_layer.update()
    cx, cy = mod.TILES[:2]
    toward = tuple((bpy.context.scene.camera.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized())
    ps = parts()
    planes = {}
    for i, (_, fs) in enumerate(ps):
        for f in fs:
            pl = C.plane(f)
            if pl and C._dot(pl[0], toward) > 0.05:
                planes.setdefault(tuple(round(c * 50) for c in pl[0]), []).append((pl[1], i, f, pl[0], bbox(f)))
    seen = {}
    for rec in planes.values():
        rec.sort(key=lambda r: r[0])
        for a in range(len(rec)):
            for b in range(a + 1, len(rec)):
                if rec[b][0] - rec[a][0] > 0.004:
                    break
                if rec[a][1] == rec[b][1] or not hit(rec[a][4], rec[b][4], 0.0):
                    continue
                area, pt = C.overlap(rec[a][2], rec[b][2], rec[a][3])
                if area > 2e-3 and C.visible(pt, toward):
                    key = tuple(sorted((ps[rec[a][1]][0], ps[rec[b][1]][0])))
                    seen.setdefault(key, []).append((area, tuple(round(v, 2) for v in (pt[0] + cx, cy - pt[1], pt[2]))))
    print(f"[check] {os.path.basename(mod.__file__)} {variant}: 部品 {len(ps)}、カメラから見える同じ平面の重なり {sum(len(v) for v in seen.values())} 組")
    for key, v in sorted(seen.items(), key=lambda kv: -len(kv[1])):
        v.sort(reverse=True)
        print(f"[check]   {key[0]} × {key[1]}: {len(v)} 組、最大 {v[0][0]:.3f} m2、位置 {[p for _, p in v[:3]]}")
    # 浮き: 地面（z = 0 から始まる物）に触れる所からたどる（外接の箱を 0.03m 広げて、触れるか）
    bb = [bbox([p for f in fs for p in f]) for _, fs in ps]
    grid = {}
    for i, b in enumerate(bb):
        for c in bins(b):
            grid.setdefault(c, []).append(i)
    todo = [i for i, b in enumerate(bb) if b[2] < 0.05]
    done = set(todo)
    while todo:
        i = todo.pop()
        for c in bins(bb[i]):
            for j in grid.get(c, ()):
                if j not in done and hit(bb[i], bb[j], 0.03):
                    done.add(j)
                    todo.append(j)
    left = [i for i in range(len(ps)) if i not in done]
    print(f"[check]   地面とつながらない部品 {len(left)}")
    for i in left[:12]:
        b = bb[i]
        print(f"[check]     {ps[i][0]} x {b[0] + cx:.2f}〜{b[3] + cx:.2f} y {cy - b[4]:.2f}〜{cy - b[1]:.2f} z {b[2]:.2f}〜{b[5]:.2f}")
    top = max(range(len(bb)), key=lambda i: bb[i][5])
    print(f"[check]   範囲 x {min(b[0] for b in bb) + cx:.2f}〜{max(b[3] for b in bb) + cx:.2f}、y {cy - max(b[4] for b in bb):.2f}〜{cy - min(b[1] for b in bb):.2f}"
          f"（敷地 {2 * cx:.1f}m）、一番高い所 {bb[top][5]:.2f}m（{ps[top][0]}）", flush=True)


def main():
    path, *variants = sys.argv[sys.argv.index("--") + 1:]
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    spec = importlib.util.spec_from_file_location("blender_model", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    common.setup(mod.CELL, mod.ORIGIN_Y)
    for v in variants or mod.VARIANTS:
        check(mod, v)


main()
