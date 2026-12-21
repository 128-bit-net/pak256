"""バス停（pak256_bus_stop）の Blender モデルの見本（#812）。MIT License。

道路の奥の側（c < 0）に、低い歩道（高さ 0.15m、中心から 9.5〜13.2m）と屋根つきの待合（屋根の下 2.6m、c は −12.7〜−9.7m、
沿う向きに ±5.3m）。手前の側（c > 0）には低い歩道だけ。大きさと位置は今の絵（draw_stops.py の bus_back・near_walk）と同じ。
変種は "<案>_<向き>": 案 A = 屋根の広い面を色1、縁の帯を色2、案 B = 屋根は固定の灰、縁の帯を色1、時刻表の板を色2。
停留所の標識の赤は色に意味があるので、会社の色にしない（例外）。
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

T = 13.2
WZ = 0.15                      # 歩道の高さ
FAR0, FAR1 = -T, -9.5          # 奥の歩道の c の範囲
NEAR0, NEAR1 = 9.5, 13.0       # 手前の歩道
RC0, RC1, RA = -12.7, -9.7, 5.3
RZ0, RZ1 = 2.6, 2.9


def build(variant):
    plan, axis = variant.split("_")
    M = materials()
    P = bpy.data.objects.new("bus_stop", None)
    bpy.context.scene.collection.objects.link(P)

    def B(*a, **k):
        return sbox(axis, *a, parent=P, **k)

    # 歩道（奥はタイルの端まで。縁石は明るい石）
    B(-T, T, FAR0, FAR1, 0.0, WZ, M["concrete"], bevel=0.02, name="walk_far")
    B(-T, T, FAR1 - 0.3, FAR1, WZ - 0.03, WZ + 0.02, M["concrete_lt"], name="kerb_far")
    B(-T, T, NEAR0, NEAR1, 0.0, WZ, M["concrete"], bevel=0.02, name="walk_near")
    B(-T, T, NEAR0, NEAR0 + 0.3, WZ - 0.03, WZ + 0.02, M["concrete_lt"], name="kerb_near")
    for k in range(-5, 6):
        a = k * 2.4 + 1.2
        B(a - 0.04, a + 0.04, FAR0, FAR1 - 0.3, WZ, WZ + 0.008, M["seam"], name="joint")

    # 屋根の柱 4 本
    for a in (-4.2, 4.2):
        for c in (RC0 + 0.35, RC1 - 0.35):
            B(a - 0.07, a + 0.07, c - 0.07, c + 0.07, WZ, RZ0, M["steel"], name="post")

    # 屋根
    top = (6, False) if plan == "A" else None
    pbox(axis, -RA, RA, RC0, RC1, RZ0 + 0.06, RZ1, M["roof_grey"], top=top, sw=top and (5, False), se=top and (4, False), name="roof")
    for a0, a1, c0, c1 in ((RA - 0.08, RA, RC0, RC1), (-RA, RA, RC1 - 0.08, RC1)):
        if plan == "B":
            pbox(axis, a0, a1, c0, c1, RZ0 - 0.1, RZ1 + 0.02, M["roof_grey"], sw=(5, False), se=(4, False), name="fascia")
        else:
            pbox(axis, a0, a1, c0, c1, RZ0 - 0.1, RZ0 + 0.08, M["roof_grey"], top=(6, True), sw=(5, True), se=(4, True), name="stripe")
            pbox(axis, a0, a1, c0, c1, RZ0 + 0.08, RZ1 + 0.02, M["roof_grey"], top=(6, False), sw=(5, False), se=(4, False), name="fascia")
    B(-RA + 0.15, RA - 0.15, RC0 + 0.15, RC1 - 0.15, RZ0, RZ0 + 0.06, M["steel"], name="soffit")

    # 奥のガラス（柱の間）・両端のガラス
    B(-4.2, 4.2, RC0 + 0.28, RC0 + 0.36, WZ + 0.35, RZ0 - 0.05, M["glass"], name="glass_back")
    B(-4.2, 4.2, RC0 + 0.26, RC0 + 0.38, WZ, WZ + 0.35, M["steel_lt"], name="kick")
    for a in (-4.2, 4.2):
        B(a - 0.04, a + 0.04, RC0 + 0.35, RC1 - 0.35, WZ + 0.35, RZ0 - 0.05, M["glass"], name="glass_end")
    B(-4.2, 4.2, RC0 + 0.26, RC0 + 0.38, RZ0 - 0.15, RZ0 - 0.05, M["steel"], name="frame_top")
    for a in (-1.4, 1.4):
        B(a - 0.03, a + 0.03, RC0 + 0.26, RC0 + 0.38, WZ + 0.35, RZ0 - 0.05, M["steel"], name="mullion")

    # ベンチ（道路を向く）・ごみ箱
    c = RC0 + 0.9
    B(-1.0, 1.0, c - 0.25, c + 0.25, WZ + 0.45, WZ + 0.5, M["wood"], name="seat")
    B(-1.0, 1.0, c - 0.28, c - 0.22, WZ + 0.5, WZ + 0.95, M["wood"], name="backrest")
    for a in (-0.85, 0.85):
        B(a - 0.03, a + 0.03, c - 0.22, c + 0.22, WZ, WZ + 0.45, M["steel"], name="leg")
    B(3.0, 3.5, RC1 + 0.6, RC1 + 1.0, WZ, WZ + 0.9, M["steel_lt"], bevel=0.03, name="bin")

    # 時刻表の板（奥のガラスの前、柱の脇）。案 B は板の枠が色2
    pa = -2.9
    frame = (6, True) if plan == "B" else None
    pbox(axis, pa - 0.45, pa + 0.45, RC0 + 0.38, RC0 + 0.44, WZ + 1.0, WZ + 1.9, M["white"], top=frame, sw=frame, se=frame, name="timetable_frame")
    B(pa - 0.38, pa + 0.38, RC0 + 0.44, RC0 + 0.45, WZ + 1.08, WZ + 1.82, M["white"], name="timetable")

    # 停留所の標識（赤は色の意味があるので会社の色にしない）: 柱と円板
    sa, sc = -RA - 4.0, RC1 + 0.4
    B(sa - 0.05, sa + 0.05, sc - 0.05, sc + 0.05, WZ, WZ + 3.1, M["steel_lt"], name="signpole")
    if axis == "NS":
        cyl("sign", sc, sa, WZ + 3.0, 0.42, 0.1, "x", M["red"], parent=P)
        cyl("signw", sc + 0.06, sa, WZ + 3.0, 0.28, 0.02, "x", M["white"], parent=P)
        cyl("sign2", sc, sa, WZ + 3.0, 0.42, 0.1, "y", M["red"], parent=P)
        cyl("sign2w", sc, sa + 0.06, WZ + 3.0, 0.28, 0.02, "y", M["white"], parent=P)
    else:
        cyl("sign", sa, sc, WZ + 3.0, 0.42, 0.1, "y", M["red"], parent=P)
        cyl("signw", sa, sc + 0.06, WZ + 3.0, 0.28, 0.02, "y", M["white"], parent=P)
        cyl("sign2", sa, sc, WZ + 3.0, 0.42, 0.1, "x", M["red"], parent=P)
        cyl("sign2w", sa + 0.06, sc, WZ + 3.0, 0.28, 0.02, "x", M["white"], parent=P)
    return P
