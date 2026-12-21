"""駅（pak256_train_station）の Blender モデルの見本（#812）。MIT License。

線路の脇の高さ 0.9m のホーム（中心から 2.1〜13.2m）と、屋根つきの待合（中心から 5.3〜9.5m、沿う向きに ±10m、屋根の下 3.6m）。
大きさと位置は今の絵（draw_stops.py の station_back・station_front）と同じ。
変種は "<案>_<向き>": 案 A = 屋根の広い面を色1、縁の帯を色2、案 B = 屋根は固定の灰、縁の帯を色1、駅名の板を色2。向きは NS・EW。
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
from common import cyl  # noqa: E402
from parts_station import materials, pbox, sbox  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("A_NS", "A_EW", "B_NS", "B_EW")

T = 13.2                        # タイルの半分
PZ = 0.9                        # ホームの高さ
EDGE = 2.1                      # 線路の側のホームの端
RX0, RX1, RA = 5.3, 9.5, 10.0   # 屋根の c の範囲・沿う向きの半長
RZ0, RZ1 = 3.6, 3.9             # 屋根の下面・上面


def build(variant):
    plan, axis = variant.split("_")
    M = materials()
    P = bpy.data.objects.new("station", None)
    bpy.context.scene.collection.objects.link(P)

    def B(*a, **k):
        return sbox(axis, *a, parent=P, **k)

    # ---- ホーム（後ろの絵）: 床・縁の石・点字ブロックの帯・目地 ----
    B(-T, T, EDGE, T, 0.0, PZ, M["concrete"], bevel=0.03, name="platform")
    B(-T, T, EDGE, EDGE + 0.45, PZ - 0.04, PZ + 0.02, M["concrete_lt"], bevel=0.01, name="coping")
    B(-T, T, EDGE + 0.55, EDGE + 1.05, PZ, PZ + 0.025, M["yellow"], name="tactile")
    for k in range(-5, 6):                                  # 横の目地（4.4m ごと）
        a = k * 2.2 + 1.1
        B(a - 0.05, a + 0.05, EDGE + 0.45, T, PZ, PZ + 0.01, M["seam"], name="joint")

    # ---- 屋根の柱（鋼の柱 6 本）と土台の板 ----
    for a in (-7.9, 0.0, 7.9):
        for c in (RX0 + 0.3, RX1 - 0.3):
            B(a - 0.13, a + 0.13, c - 0.13, c + 0.13, PZ + 0.02, RZ0, M["steel"], bevel=0.02, name="post")
            B(a - 0.22, a + 0.22, c - 0.22, c + 0.22, PZ, PZ + 0.06, M["steel_lt"], name="base")

    # ---- 屋根: 案 A は上の面が色1、案 B は灰。縁の帯（高さ 0.45m）は A が色2 の細い帯、B が色1 ----
    top = (6, False) if plan == "A" else None
    base_roof = M["roof_grey"]
    pbox(axis, -RA, RA, RX0, RX1, RZ0 + 0.1, RZ1, base_roof, top=top, sw=top and (5, False), se=top and (4, False), name="roof")
    band1 = (5, False), (4, False)
    # 縁の帯: 見える 2 辺（左下 +y・右下 +x の面）に、屋根の下から上まで
    if axis == "NS":
        edges = [(RA - 0.1, RA, RX0, RX1), (-RA, RA, RX1 - 0.1, RX1)]     # +y 側の短辺、+x 側の長辺
    else:
        edges = [(-RA, RA, RX1 - 0.1, RX1), (RA - 0.1, RA, RX0, RX1)]
    for a0, a1, c0, c1 in edges:
        if plan == "B":
            pbox(axis, a0, a1, c0, c1, RZ0 - 0.12, RZ1 + 0.02, base_roof, top=None, sw=band1[0], se=band1[1], name="fascia")
        else:
            pbox(axis, a0, a1, c0, c1, RZ0 - 0.12, RZ0 + 0.14, base_roof, top=(6, True), sw=(5, True), se=(4, True), name="stripe")
            pbox(axis, a0, a1, c0, c1, RZ0 + 0.14, RZ1 + 0.02, base_roof, top=(6, False), sw=(5, False), se=(4, False), name="fascia")
    B(-RA + 0.2, RA - 0.2, RX0 + 0.2, RX1 - 0.2, RZ0, RZ0 + 0.1, M["steel"], name="soffit")

    # ---- 奥のガラスの壁（柱の間）と、腰の鋼板 ----
    for a0, a1 in ((-7.7, -0.2), (0.2, 7.7)):
        B(a0, a1, RX1 - 0.34, RX1 - 0.26, PZ + 0.55, RZ0 - 0.1, M["glass"], name="glass")
        B(a0, a1, RX1 - 0.36, RX1 - 0.24, PZ + 0.02, PZ + 0.55, M["steel_lt"], name="kick")
        B(a0, a1, RX1 - 0.36, RX1 - 0.24, RZ0 - 0.2, RZ0 - 0.1, M["steel"], name="rail")
        for a in (a0 + (a1 - a0) / 3, a0 + 2 * (a1 - a0) / 3):
            B(a - 0.04, a + 0.04, RX1 - 0.36, RX1 - 0.24, PZ + 0.55, RZ0 - 0.1, M["steel"], name="mullion")

    # ---- ベンチ 2 つ（木の座面と背もたれ、鋼の脚） ----
    for a in (-4.0, 4.0):
        c = RX1 - 0.9
        B(a - 1.1, a + 1.1, c - 0.22, c + 0.22, 0.45 + PZ, 0.52 + PZ, M["wood"], name="seat")
        B(a - 1.1, a + 1.1, c + 0.18, c + 0.24, 0.52 + PZ, 1.0 + PZ, M["wood"], name="back")
        for da in (-0.95, 0.95):
            B(a + da - 0.04, a + da + 0.04, c - 0.2, c + 0.2, PZ, PZ + 0.45, M["steel"], name="leg")

    # ---- 駅名の板（沿う向きに直交。2 本の柱に載せる）。案 B は板の面が色2 ----
    sa, sc = -RA - 1.8, 8.6
    for dc in (-1.0, 1.0):
        B(sa - 0.06, sa + 0.06, sc + dc - 0.06, sc + dc + 0.06, PZ, PZ + 3.3, M["steel"], name="signpost")
    face = (6, True) if plan == "B" else None
    pbox(axis, sa - 0.07, sa + 0.07, sc - 1.25, sc + 1.25, PZ + 2.5, PZ + 3.3, M["navy"], top=face, sw=face, se=face, name="signboard")
    B(sa + 0.07, sa + 0.09, sc - 0.95, sc + 0.95, PZ + 2.72, PZ + 3.08, M["white"], name="signtext")   # 文字の帯（白）
    B(sa - 0.09, sa - 0.07, sc - 0.95, sc + 0.95, PZ + 2.72, PZ + 3.08, M["white"], name="signtext2")

    # ---- 街灯 2 本（ホームの奥の端、腕をホームの側へ） ----
    for a in (-5.0, 5.0):
        B(a - 0.07, a + 0.07, T - 0.8 - 0.07, T - 0.8 + 0.07, PZ, PZ + 4.6, M["steel"], name="lamppost")
        B(a - 0.05, a + 0.05, T - 2.0, T - 0.8, PZ + 4.5, PZ + 4.58, M["steel"], name="lamparm")
        B(a - 0.18, a + 0.18, T - 2.2, T - 1.8, PZ + 4.38, PZ + 4.5, M["lamp"], name="lamphead")
    return P
