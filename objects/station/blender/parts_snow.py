"""停留所と港の雪の部品（#1026）。MIT License。bpy の中だけで読み込む。

雪の変種は、夏の変種の名前に `_snow` を足した名前。モデルの build は `split` で外す。量は AMOUNT。
人・荷・車の通る帯は除雪して床を出し、縁と裏に雪を寄せる。小さな斑は散らさない（汚れに見え、並べると同じ模様がくり返す）。雪は 2 つの作りで描く。
- `sheet`: 屋根・ホームの裏・荷の上に積もった雪。厚みのある 1 枚の面で、縁はうねって下の面へ潜る（下の面と同じ高さで重ならない）。
- `dust`: 寄せた雪のすそに残る薄い雪。床の材質に、上を向く面だけ雪の色を混ぜる（面を足さない）。
どちらの模様も升の 1 辺（26.4m）で一周するので、隣の升との境で切れない。雪の色は街の建物の冬の屋根と同じ（town_buildings の SNOW_COLOR）。
"""
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "..", "..", "city", "town_buildings", "blender"))   # 後ろに足す（同じ名前の部品を取り違えない）
from common import G, TILE_M  # noqa: E402
from parts import SNOW_COLOR, _range, mesh_obj, snow_mat  # noqa: E402

SUFFIX = "_snow"
# 雪の厚み（m）。roof = 平たい屋根、rib = 屋根の筋の上で足す分、bank = 床の寄せた雪、cap = 荷や小さい物の上
AMOUNT = dict(roof=0.26, rib=0.05, bank=0.26, cap=0.17)
LAP = 0.12   # 雪の変種だけ、床の上面を南・東の隣の升へかぶせる長さ（m）。升の境に、床の横の面の暗い色が点線で残らない


def split(variant):
    """変種の名前 → (夏の変種の名前, 雪か)。"""
    return (variant[:-len(SUFFIX)], True) if variant.endswith(SUFFIX) else (variant, False)


def with_snow(variants):
    """夏の変種の並びに、雪の変種を足す（道具の絵は雪にしない）。"""
    return tuple(variants) + tuple(v + SUFFIX for v in variants if not v.startswith("icon"))


# ---------- 升の 1 辺で一周する模様 ----------
_WAVES = ((5, 3, 0.7, 1.0), (-7, 8, 2.1, 0.8), (11, -4, 4.0, 0.7), (3, -12, 1.2, 0.7), (14, 9, 5.2, 0.45), (-10, 17, 3.3, 0.4))


def wave(x, y, shift=0.0):
    """なめらかな決まった波（ほぼ -1〜1）。x・y とも升の 1 辺で一周する。乱数は使わない。"""
    k = 2 * math.pi / TILE_M
    return sum(w * math.sin(k * (i * x + j * y) + p + shift * (n + 1)) for n, (i, j, p, w) in enumerate(_WAVES)) / 2.2


def _node(N, L, op, a, b=None):
    n = N.new("ShaderNodeMath")
    n.operation = op
    for s, v in zip(n.inputs, (a, b)):
        if isinstance(v, (int, float)):
            s.default_value = v
        elif v is not None:
            L.new(v, s)
    return n.outputs[0]


def _ring(N, L, P):
    """(x, y) を 2 つの輪に巻いた 4 次元の点（輪の 1 周 = 升の 1 辺）。"""
    tc = N.new("ShaderNodeTexCoord")
    tc.object = P
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    out = []
    for axis in "XY":
        turn = _node(N, L, "MULTIPLY", sep.outputs[axis], 2 * math.pi / TILE_M)
        out += [_node(N, L, "MULTIPLY", _node(N, L, op, turn), TILE_M / (2 * math.pi)) for op in ("COSINE", "SINE")]
    vec = N.new("ShaderNodeCombineXYZ")
    for i in range(3):
        L.new(out[i], vec.inputs[i])
    return sep, vec.outputs[0], out[3]


def _wrap(n, L, vec, w):
    n.noise_dimensions = "4D"
    L.new(vec, n.inputs["Vector"])
    L.new(w, n.inputs["W"])


def material(P):
    """積もった雪の材質（街の建物の屋根の雪と同じ。模様だけ升で一周させる）。"""
    if "st_snow" in bpy.data.materials:
        return bpy.data.materials["st_snow"]
    m = snow_mat(P, "st_snow", drift=True)
    N, L = m.node_tree.nodes, m.node_tree.links
    _, vec, w = _ring(N, L, P)
    for n in [n for n in N if n.type == "TEX_NOISE"]:
        _wrap(n, L, vec, w)
    return m


def dust(m, P, stops, axis=(1, 0), scale=0.55, amt=0.88):
    """床の材質 m に、寄せた雪のすその薄い雪を混ぜる（上を向く面だけ）。

    位置 = axis・(x, y)（ゲームの座標、升の中心から。m）。stops は (位置, 残る量) の並びで、間は直線でつなぐ。
    量 0 の所は床が出たまま、1 の所は全部雪。間の境目だけがノイズで少しうねる（離れた斑はできない）。"""
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    lk = next(q for q in L if q.to_socket == b.inputs["Base Color"])
    src = lk.from_socket
    L.remove(lk)
    sep, vec, w = _ring(N, L, P)
    q = _node(N, L, "ADD", _node(N, L, "MULTIPLY", sep.outputs["X"], axis[0]), _node(N, L, "MULTIPLY", sep.outputs["Y"], -axis[1]))   # Blender の y は逆
    lo, hi = stops[0][0], stops[-1][0]
    ramp = N.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    while len(els) < len(stops):
        els.new(0.5)
    for e, (p, _) in zip(els, stops):
        e.position = (p - lo) / (hi - lo)
    for e, (_, v) in zip(els, stops):
        e.color = (v, v, v, 1)
    L.new(_range(N, L, q, lo, hi, 0.0, 1.0), ramp.inputs["Fac"])
    sc = N.new("ShaderNodeSeparateColor")
    L.new(ramp.outputs["Color"], sc.inputs[0])
    a = sc.outputs[0]
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 3
    _wrap(nz, L, vec, w)
    # 量 a に、間の所（a(1-a) が大きい所）だけノイズを足す
    mid = _node(N, L, "MULTIPLY", a, _node(N, L, "SUBTRACT", 1.0, a))
    over = _node(N, L, "ADD", a, _node(N, L, "MULTIPLY", mid, _range(N, L, nz.outputs["Fac"], 0.3, 0.7, -2.2, 2.2)))
    f = _range(N, L, over, 0.25, 0.75, 0.0, amt)
    geo = N.new("ShaderNodeNewGeometry")
    up = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Normal"], up.inputs[0])
    f = _node(N, L, "MULTIPLY", f, _range(N, L, up.outputs["Z"], 0.62, 0.86, 0.0, 1.0))
    mx = N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    L.new(f, mx.inputs["Factor"])
    L.new(src, mx.inputs["A"])
    mx.inputs["B"].default_value = (*SNOW_COLOR, 1)
    L.new(mx.outputs["Result"], b.inputs["Base Color"])
    return m


# ---------- 積もった雪 ----------
GRAZE = 0.015  # 下の面から上下にこれより近い点は、ここまで離す（m）。同じ高さで重なる面の点々を防ぐ
FOOT = 0.006   # 切った側の横の面の下の端を、下の面から浮かせる高さ（m）。下の床の横の面と同じ平面で重ねない


def sheet(P, ur, vr, place, th, ends=(True, True, True, True), edge=0.45, sway=0.25, dip=0.05, ribs=None, step=0.2, name="snow", field=None):
    """面の上に積もった雪。u・v の範囲（m）の点を place(u, v) → (x, y, 下の面の高さ) で置く。

    ends は (u の小さい側, 大きい側, v の小さい側, 大きい側)。True の側は縁を sway m うねらせて下の面の下（-dip）へ潜らせ、
    False の側は同じ厚みのまま切って横の面を付ける（隣の升へ続く側と、床の端）。
    ribs = (間隔, 位置, 半幅, 足す厚み) は、u の向きに並ぶ屋根の筋の上の厚み。
    field(u, v) を渡すと、厚みは縁からの距離ではなくその値（m。負は面の下）になる（heaps の山）。"""
    (u0, u1), (v0, v1) = ur, vr
    nu, nv = max(3, round((u1 - u0) / step)), max(3, round((v1 - v0) / step))

    def height(u, v, x, y):
        if field:
            h = max(-dip, field(u, v))
            return h if abs(h) >= GRAZE else math.copysign(GRAZE, h)
        far = [d for on, d in zip(ends, (u - u0, u1 - u, v - v0, v1 - v)) if on]
        t = min(1.0, max(0.0, (min(far) - sway * (0.5 + 0.5 * wave(x, y))) / edge)) if far else 1.0
        t = t * t * (3 - 2 * t)
        h = th * (1 + 0.12 * wave(x, y, 0.9))
        if ribs:
            gap, at, half, up = ribs
            r = abs((u - at + gap / 2) % gap - gap / 2)
            h += up * (0.5 + 0.5 * math.cos(math.pi * min(1.0, r / (2 * half))))
        h = -dip + (h + dip) * t
        return h if abs(h) >= GRAZE else math.copysign(GRAZE, h)      # 下の面とほぼ同じ高さの升目を作らない

    verts, faces, grid = [], [], []
    for i in range(nu + 1):
        for j in range(nv + 1):
            u, v = u0 + (u1 - u0) * i / nu, v0 + (v1 - v0) * j / nv
            x, y, z = place(u, v)
            grid.append((x, y, z, height(u, v, x, y)))
    verts = [G(x, y, z + h) for x, y, z, h in grid]
    w = nv + 1
    for i in range(nu):
        for j in range(nv):
            q = (i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j)
            if max(grid[n][3] for n in q) > -dip + 1e-6:      # 全部潜った升目は作らない
                faces += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]       # ねじれた四角にしない（coplanar.py は面を平らと見なす）
    top = len(faces)
    for on, line in zip(ends, ([j for j in range(w)], [nu * w + j for j in range(w)], [i * w for i in range(nu + 1)], [i * w + nv for i in range(nu + 1)])):
        if on:
            continue
        for a, b in zip(line, line[1:]):
            if max(grid[a][3], grid[b][3]) <= FOOT:
                continue
            n = len(verts)
            verts += [verts[a], verts[b]] + [G(*grid[k][:2], grid[k][2] + min(FOOT, grid[k][3])) for k in (b, a)]
            faces.append((n, n + 1, n + 2, n + 3))
    o = mesh_obj(name, verts, faces, material(P), P)
    if top and o.data.polygons[top // 2].normal.z < 0:
        o.data.flip_normals()
    for p in o.data.polygons[:top]:
        p.use_smooth = True
    return o


def heaps(piles):
    """除雪で寄せた雪の山の並び → 高さの関数 (u, v) → m（床より低い所は負）。

    piles は (v の中心, u の中心, v の半分の長さ, u の半分の幅, 高さ)（m）の並び。重なる山はなめらかにつながる。
    裾の形と頂のでこぼこは位置だけで決まる（乱数は使わない）。何升にもわたる 1 つの並びとして使うと、升の境で切れず、升ごとに形が違う。"""
    def rough(u, v, k, p):
        return (math.sin(k * (0.9 * v + 0.5 * u) + p) + 0.8 * math.sin(k * (-0.7 * v + 1.3 * u) + 2.3 * p) + 0.6 * math.sin(k * (1.9 * v - 1.1 * u) + 4.1 * p)) / 2.4

    def height(u, v):
        total, skirt = 0.0, -1.0
        for n, (cv, cu, lv, lu, h) in enumerate(piles):
            r = math.hypot((v - cv) / lv, (u - cu) / lu) * (1 + 0.22 * rough(u, v, 0.8, n + 1.0))
            total += math.exp(max(-60.0, h * (1.06 - math.sqrt(r * r + 0.0036)) / 0.05))      # 崩れた斜面の、円すいに近い山
            r = math.hypot((v - cv) / (lv + 1.1), (u - cu) / (lu + 0.8)) * (1 + 0.13 * rough(u, v, 1.1, n + 2.0))
            skirt = max(skirt, 0.55 * (1.0 - r))                                            # 裾に薄く残った雪
        z = max(0.05 * math.log(total + 1e-30), min(0.10, skirt))
        return z + 0.10 * rough(u, v, 1.7, 0.6) * rough(v, u, 2.9, 1.7) * min(1.0, max(0.0, z / 0.6))

    return height
