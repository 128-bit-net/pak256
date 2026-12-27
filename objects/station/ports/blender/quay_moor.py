"""岸壁の「係船具」（pak256_quay_moor。#1289）の Blender モデル。MIT License。

舗装だけの岸壁（quay_plain.py）に、巻いた係船の綱 2 つ・低い車止め 2 本・柱の灯を足した物。舗装の升が続く所の繰り返しを崩し、夜の灯も足せる。
部品は高さ 0.45m まで（灯の柱を除く）で、どれも黄色の線より陸の側に置く。灯の位置と形は quay.py と同じ。
道具の絵（icon）だけは、48px で舗装の岸壁と見分けられるように、巻いた綱・係船柱・柱の灯を大きく置く（#1391）。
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


def icon():
    """道具の絵: 巻いた綱を 6.4 倍、その水の側に太い係船柱、右に太い柱の灯。"""
    P = quay_plain.build("icon")
    M, water = materials(), quay.WATER[0]
    e = bpy.data.objects.new("grown", None)
    bpy.context.scene.collection.objects.link(e)
    k = 6.4
    x, y = xy(water, 0.48, 0.34)
    # coil は升の中心から測った位置と床の高さ Z を使うので、広げた後の足元が (x, y, Z) に来るように親をずらす
    e.parent, e.scale, e.location = P, (k, k, k), G(x, y, Z - Z * k)
    coil(water, 0.5, 0.5, e, None)
    x, y = xy(water, 0.80, 0.66)
    for r, z0, z1 in ((1.7, 0.0, 0.7), (1.0, 0.7, 2.5), (1.75, 2.5, 3.5)):
        cyl("iconboll", x, y, Z + (z0 + z1) / 2, r, z1 - z0, "z", M["iron"], verts=32, parent=P)
    x, y = xy(water, 0.42, 0.82)
    for r, z0, z1, m in ((0.75, 0.0, 8.0, M["steel"]), (1.45, 8.0, 10.2, M["yellow"]), (1.45, 10.2, 11.8, M["lamp"])):
        box("iconlamp", x - r, x + r, y - r, y + r, Z + z0, Z + z1, m, parent=P)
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
