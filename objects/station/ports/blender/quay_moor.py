"""岸壁の「係船具」（pak256_quay_moor。#1289）の Blender モデル。MIT License。

舗装だけの岸壁（quay_plain.py）に、巻いた係船の綱 2 つ・低い車止め 2 本・柱の灯を足した物。舗装の升が続く所の繰り返しを崩し、夜の灯も足せる。
部品は高さ 0.45m まで（灯の柱を除く）で、どれも黄色の線より陸の側に置く。灯の位置と形は quay.py と同じ。
道具の絵（icon）だけは、48px で舗装の岸壁と見分けられるように、巻いた綱・係船柱・柱の灯を置く絵と同じ並びで約 3 倍にする（#1391・#1469）。
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import quay  # noqa: E402
import quay_plain  # noqa: E402
from common import G, box, cyl, ico, mat  # noqa: E402
from parts_port import SN, TILE, Snow, materials, wbox, xy  # noqa: E402

CELL, ORIGIN_Y, VARIANTS = quay.CELL, quay.ORIGIN_Y, quay.VARIANTS
Z = quay.Z


def rope(P, x, y, r, m, m2, gap):
    """道具の絵の巻いた綱: 48px でも輪と真ん中の穴が残るように、太い 2 巻きと暗い穴にする。r は外の半径（m）。"""
    tube = r / 5.0
    cyl("ropegap", x, y, Z + 0.05, r - tube, 0.10, "z", gap, verts=40, parent=P)
    for i, layer in enumerate((2, 1)):
        for j in range(layer):
            ring(P, x, y, Z + tube * (1 + 1.6 * i), r - tube - tube * 1.8 * j - tube * .5 * i, tube,
                 m if (i + j) % 2 == 0 else m2, seg=56, sides=12)


def icon():
    """道具の絵: 升の全体に、綱 2 つ・係船柱 3 本・柱の灯を実物の約 3 倍で置く（#1469。並び方は置く絵と同じ）。"""
    P = quay_plain.build("icon")
    for o in [o for o in bpy.data.objects if o.name.startswith("boll_")]:   # 舗装の岸壁の係船柱は、大きい物に替える
        bpy.data.objects.remove(o)
    M, water = materials(), quay.WATER[0]
    m = mat("ic_rope", (0.78, 0.58, 0.29), rough=0.95, spec=0.1)
    m2 = mat("ic_rope2", (0.50, 0.34, 0.15), rough=0.95, spec=0.1)
    gap = mat("ic_ropegap", (0.035, 0.026, 0.018), rough=1.0, spec=0.05)
    for s, t, r in ((0.58, 0.25, 1.05), (0.58, 0.55, 0.80)):
        rope(P, *xy(water, s, t), r * 3.0, m, m2, gap)
    for t in (0.22, 0.51, 0.80):                       # parts_port.bollard と同じ形の 2.8 倍
        x, y = xy(water, 0.915, t)
        for name, z, br, long in (("base", 0.09, 0.40, 0.18), ("neck", 0.32, 0.24, 0.40), ("head", 0.60, 0.40, 0.20)):
            cyl("iconboll_" + name, x, y, Z + z * 2.8, br * 2.8, long * 2.8, "z", M["iron"], verts=18, parent=P)
    x, y = xy(water, 0.60, 0.84)
    r, h = 0.6, 2.5
    head = r * 1.55
    for q, z0, z1, mm in ((r, 0.0, 3.2, M["steel"]), (head, 3.2, 3.9, M["yellow"]), (head, 3.9, 4.6, M["lamp"])):
        box("iconlamp", x - q, x + q, y - q, y + q, Z + z0 * h, Z + z1 * h, mm, parent=P)
    return P


def build(variant):
    if variant == "icon":
        return icon()
    P = quay_plain.build(variant, narrow=0.39)   # 雪の波を舗装の岸壁より浅くする（同じ波が升ごとに続かない）
    name, on = SN.split(variant)
    water = quay.WATER[0 if name == "icon" else int(name)]
    snow = Snow(water, on, P)
    quay.lamp_post(water, materials(), P)
    coil(water, 0.815, 0.365, P, snow)
    coil(water, 0.795, 0.468, P, snow, r=0.72)
    for t in (0.375, 0.625):
        wheel_stop(water, 0.10, t, P, snow)
    return P


def ring(P, x, y, z, r, tube, m, seg=40, sides=10):
    """綱の 1 巻き（水平の輪）。"""
    verts, faces = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for j in range(sides):
            b = 2 * math.pi * j / sides
            q = r + tube * math.cos(b)
            verts.append(G(x + q * math.cos(a), y + q * math.sin(a), z + tube * math.sin(b)))
            n, n2 = (i + 1) % seg, (j + 1) % sides
            faces.append((i * sides + j, i * sides + n2, n * sides + n2, n * sides + j))
    me = bpy.data.meshes.new("rope")
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new("rope", me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m)
    o.data.shade_smooth()
    o.parent = P
    return o


def coil(water, s, t, P, snow, r=1.05, layers=2):
    """巻いて置いた係船の綱。輪を外から内へ並べ、間に暗いすき間を見せる。外の半径 r m、高さは 0.2 × layers + 0.05m。"""
    m, m2, gap = (mat("pq_rope", (0.47, 0.40, 0.285), rough=0.95, spec=0.1), mat("pq_rope2", (0.35, 0.29, 0.20), rough=0.95, spec=0.1),
                  mat("pq_ropegap", (0.13, 0.105, 0.075), rough=1.0, spec=0.05))
    x, y = xy(water, s, t)
    n = max(2, round((r - 0.25) / 0.30))
    for i in range(layers):
        z = Z + 0.12 + 0.20 * i
        for j in range(n - i):                             # 上の段ほど内の輪を減らし、真ん中のくぼみを見せる
            q = r - 0.13 - 0.30 * j - 0.02 * i
            ring(P, x, y, z, q, 0.125, m if (i + j) % 2 == 0 else m2)
    cyl("ropegap", x, y, Z + 0.05, r - 0.16, 0.10, "z", gap, verts=32, parent=P)
    if snow:
        # 輪の内側を埋めた、低い丸い雪（輪の形に載せると浮き輪に見えた）。外の 1 巻きは綱を見せる
        o = ico("ropesnow", 1.0, 4)
        o.location, o.scale, o.parent = G(x, y, Z + 0.20 * layers), (r - 0.20, r - 0.20, 0.17), P
        o.data.materials.append(SN.material(P))
        o.data.shade_smooth()


def wheel_stop(water, s, t, P, snow, half=1.15):
    """低い車止め（長さ 2.3m・幅 0.40m・高さ 0.24m）。岸に平行。"""
    m = mat("pq_stop", (0.54, 0.52, 0.46), rough=0.85, spec=0.2)
    k = 1 / TILE
    wbox(water, s - 0.20 * k, s + 0.20 * k, t - half * k, t + half * k, Z - 0.02, Z + 0.24, m, P, "wheelstop", bevel=0.05)
    snow.cap(s - 0.20 * k, s + 0.20 * k, t - half * k, t + half * k, Z + 0.24, 0.7, inset=0.02)
