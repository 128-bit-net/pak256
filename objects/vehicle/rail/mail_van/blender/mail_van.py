"""郵便車（pak256_mail_van。#762。1930 年代の鋼製の 2 軸ボギーの郵便車）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
今の Pillow の絵（draw_trains.py の draw_body の mailvan）の形と色を保つ:
- 色: 赤の車体（今の絵 (200,62,52)）、裾に黄色の帯（今の絵 (236,220,120)。床の下面 0.9m 〜 1.3m）、屋根も赤（今の絵の上面は車体の色）。
  会社の色の面は無い。
- 形: 前後同形の箱に丸い屋根（vehicle_parts.extrude_roof。超楕円 n=4）。側面の真ん中に暗い引き戸（今の絵の 0.40〜0.60・1.3〜2.7m）、
  両端寄りに小さな窓（今の絵の 0.10〜0.18・0.82〜0.90、2.0〜2.7m）。妻に貫通戸と窓・暗い幌・端ばり・連結器。2 軸台車 2 つ。
外接枠は今の絵の箱（全長 13.2m × 全幅 2.4m × 床 0.9m 〜 屋根 3.4m、台車の箱）と ±2px（tools/test_vehicle_rail.py の check_sheet）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
from common import box, mat
from road_vehicle_parts import lin
from vehicle_parts import extrude_roof, mirror, roof_profile, side_y
from wagon_parts import bogies, ends, fish_belly, gear_materials, length_m, place

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（draw_trains.py の pak256_mail_van の辞書と同じ値）
REAL_LENGTH_M = 13.2
WIDTH_M = 2.4
HEIGHT_M = 3.4
FLOOR_M = 0.9
BOGIE_WIDTH_M = 1.8

RED = (200, 62, 52)
YELLOW = (236, 220, 120)
XE = 0.12             # 妻の、車両の端から内側への距離。幌・端ばり・連結器はこの外（端まで）
BAND_TOP = 1.3        # 黄色の帯の上（今の絵の band_top）
ROOF_D = 0.32         # 屋根の肩から頂まで
ROOF_N = 4.0
WHEEL_R = 0.43
HALF_WB = 1.1
WHEEL_Y = 0.72
DOOR = (0.40, 0.60)   # 引き戸（前からの割合。今の絵）
WINDOWS = ((0.10, 0.18),)   # 小さな窓（前の半分。後ろは前後対称）
WIN_Z = (2.0, 2.7)


def materials():
    m = gear_materials("mail")
    # 塗り（線形の値。描いた側面・屋根の色が今の絵の (173,53,45)・(223,69,58) に近くなるよう、測って合わせた）
    # 側面は今の絵の落ち着いた赤。屋根は淡く明るい赤にして側面と差をつける（ユーザーの決定、2026-12-21）。
    # 日の当たる側面（e・w の向き）でも屋根と見分けられるよう、側面を暗めにした（陰の側 約 (160, 50, 45)、日なた 約 (190, 62, 57)）
    m["body"] = mat("mail_body", (0.65, 0.0225, 0.010), rough=0.45, spec=0.45, noise=(2.5, 0.04), grime=0.12, height=3.4, coat=0.2)
    m["door"] = mat("mail_door", (0.42, 0.022, 0.016), rough=0.5, spec=0.4, noise=(2.5, 0.04))
    m["roof"] = mat("mail_roof", (0.76, 0.104, 0.063), rough=0.6, spec=0.35, noise=(3.0, 0.05), bump=(60, 0.04))
    m["band"] = mat("mail_band", lin(YELLOW, 1.0), rough=0.45, spec=0.45, noise=(2.5, 0.03))
    m["bellows"] = mat("mail_bellows", (0.035, 0.035, 0.04), rough=0.8, bump=(40, 0.2))
    m["rail"] = mat("mail_rail", (0.55, 0.56, 0.58), rough=0.4, metal=0.8)
    return m


def build(variant):
    P = place("mail_van", variant)
    L = length_m(REAL_LENGTH_M)
    hw = WIDTH_M / 2
    eave = HEIGHT_M - ROOF_D
    m = materials()

    # 床より下: 2 軸台車 2 つ・台車の間の魚腹形の側ばり・端ばりと連結器
    c0, c1 = bogies(P, m, L, HALF_WB, WHEEL_Y, WHEEL_R, BOGIE_WIDTH_M / 2, FLOOR_M)
    fish_belly(P, m, c0 - HALF_WB - WHEEL_R - 0.1, c1 + HALF_WB + WHEEL_R + 0.1, BOGIE_WIDTH_M / 2 - 0.04, 0.4, FLOOR_M)
    ends(P, m, L, hw - 0.1, FLOOR_M - 0.12, FLOOR_M + 0.25)

    # 車体: 裾の黄色の帯（0.01m 外の箱）と赤い箱、丸い屋根（肩は側面と同じ幅。両端は妻と同じ面）
    box("band", -L + XE - 0.01, -XE + 0.01, -hw, hw, FLOOR_M, BAND_TOP, m["band"], parent=P)
    box("body", -L + XE, -XE, -hw + 0.01, hw - 0.01, BAND_TOP - 0.02, eave + 0.01, m["body"], parent=P)
    extrude_roof("roof", roof_profile(hw - 0.005, eave, ROOF_D, ROOF_N), -L + XE - 0.03, -XE + 0.03, m["roof"], P)
    # 屋根の通風器（低い円柱の代わりの小さな箱 3 つ。屋根より明るくしない）
    for k, x in enumerate((-L * 0.25, -L * 0.5, -L * 0.75)):
        box(f"vent{k}", x - 0.25, x + 0.25, -0.2, 0.2, HEIGHT_M - 0.06, HEIGHT_M, m["roof"], bevel=0.04, parent=P)

    for s in (-1, 1):
        e = hw - 0.01
        # 引き戸: 暗い赤の面（帯の上から）と、上の戸袋のレール・取っ手
        x0, x1 = -DOOR[1] * L, -DOOR[0] * L
        ya, yb = side_y(s, e, 0.0, 0.02)
        box(f"door{s}", x0, x1, ya, yb, BAND_TOP, 2.7, m["door"], parent=P)
        ya, yb = side_y(s, e, 0.0, 0.035)
        box(f"drail{s}", x0 - 0.3, x1 + 0.3, ya, yb, 2.72, 2.8, m["beam"], parent=P)
        box(f"dhandle{s}", x1 - 0.25, x1 - 0.17, ya, yb, 1.7, 2.2, m["rail"], parent=P)
        # 小さな窓（暗い枠とガラス）
        for k, (a, b) in enumerate(sorted(sp) for sp in mirror(tuple((-t1 * L, -t0 * L) for t0, t1 in WINDOWS), L)):
            ya, yb = side_y(s, e, -0.02, 0.02)
            box(f"wf{s}{k}", a, b, ya, yb, WIN_Z[0], WIN_Z[1], m["dark"], bevel=0.02, parent=P)
            ya, yb = side_y(s, e, -0.02, 0.03)
            box(f"wg{s}{k}", a + 0.08, b - 0.08, ya, yb, WIN_Z[0] + 0.07, WIN_Z[1] - 0.06, m["glass"], parent=P)

    # 妻（前後同形）: 暗い幌（端まで）・貫通戸（車体より暗い面に窓。今の絵の 0.35〜0.65・1.7〜3.0m）
    for sgn, tag in ((1, "f"), (-1, "r")):
        end = -XE if sgn > 0 else -L + XE

        def xr(a, b, end=end, sgn=sgn):
            return (end + a, end + b) if sgn > 0 else (end - b, end - a)

        xa, xb = xr(0.0, XE - 0.01)
        box(f"bellows{tag}", xa, xb, -0.55, 0.55, BAND_TOP - 0.1, eave - 0.05, m["bellows"], parent=P)
        xa, xb = xr(-0.02, XE - 0.005)
        box(f"gdoor{tag}", xa, xb, -0.4, 0.4, BAND_TOP, eave - 0.15, m["door"], parent=P)
        xa, xb = xr(0.0, XE)
        box(f"gwin{tag}", xa, xb, -0.25, 0.25, 2.2, 2.85, m["glass"], parent=P)
    return P
