"""郵便車（pak256_mail_van。#762。1930 年代の鋼製の 2 軸ボギーの郵便車）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
前の Pillow の絵（赤の車体・黄の帯・引き戸・端の小窓の箱）の形と色の系統を保つ:
- 色（#819）: 車体の側面と妻は会社の色2（補助色。郵便を表す色。前 4・側 3・後ろ 2。引き戸も同じ段、戸の縁・継ぎ目・貫通戸は 1 段下。#1012）、裾の帯（床の下面 0.9m 〜 1.3m）は会社の色1。
  引き戸の真ん中に、郵便の印の白い封筒（road_vehicle_parts.mail_mark。郵便のトラックと同じ）。
  屋根・通風器は灰（決まった色）。妻の肩から下 0.15m は会社の色にせず屋根の灰（連結の継ぎ目に会社の色の点線を出さない）。
  車体を前後で GAP_TRIM_M ずつ短くした（gap.trim_ends。連結のすき間 2px）。
- 形: 前後同形の箱に丸い屋根（vehicle_parts.extrude_roof。超楕円 n=4）。側面の真ん中に暗い引き戸（今の絵の 0.40〜0.60・1.3〜2.7m）、
  両端寄りに小さな窓（今の絵の 0.10〜0.18・0.82〜0.90、2.0〜2.7m）。妻に貫通戸と窓・暗い幌・端ばり・連結器。2 軸台車 2 つ。
外接枠は今の絵の箱（全長 13.2m × 全幅 2.4m × 床 0.9m 〜 屋根 3.4m、台車の箱）と ±2px（tools/test_vehicle_rail.py の check_sheet）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import gap
from common import FACE_STEPS, PLAYER_UNDER, box, mat, player_paint
from road_vehicle_parts import mail_mark
from roof_parts import hold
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

XE = 0.12             # 妻の、車両の端から内側への距離。幌・端ばり・連結器はこの外（端まで）
BAND_TOP = 1.3        # 裾の帯（会社の色1）の上（今の絵の band_top）
ROOF_D = 0.32         # 屋根の肩から頂まで
ROOF_N = 4.0
WHEEL_R = 0.43
HALF_WB = 1.1
WHEEL_Y = 0.72
DOOR = (0.40, 0.60)   # 引き戸（前からの割合。今の絵）
WINDOWS = ((0.10, 0.18),)   # 小さな窓（前の半分。後ろは前後対称）
WIN_Z = (2.0, 2.7)
LINE = 0.16           # 戸の縁・板の継ぎ目の太さ（約 1px）
JOINTS = (0.29, 0.71)   # 側面の板の継ぎ目（前からの割合。窓と引き戸の間）
MARK = (0.85, 1.42, 2.62)   # 郵便の印（引き戸の真ん中）: 長さの半分・下・上


def materials():
    m = gear_materials("mail")
    # 車体・戸は会社の色2、帯は会社の色1 の面（末尾の player_paint で面の向きごとの段に替える）。ここの色は下に描く灰（#819）
    m["body"] = mat("mail_body", PLAYER_UNDER, rough=0.45, spec=0.45)
    m["door"] = mat("mail_door", PLAYER_UNDER, rough=0.5, spec=0.4)
    m["gdoor"] = mat("mail_gdoor", PLAYER_UNDER, rough=0.5, spec=0.4)   # 妻の貫通戸
    m["line"] = mat("mail_line", PLAYER_UNDER, rough=0.5, spec=0.4)     # 戸の縁・継ぎ目
    m["roof"] = mat("mail_roof", (0.17, 0.17, 0.16), rough=0.6, noise=(3.0, 0.06), bump=(60, 0.05))   # 屋根の灰（決まった色。#819）
    m["vent"] = mat("mail_vent", (0.32, 0.316, 0.307), rough=0.55)   # 屋根の通風器（客車 2 形と同じ明るさの灰。#1029）
    m["band"] = mat("mail_band", PLAYER_UNDER, rough=0.45, spec=0.45)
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

    # 車体: 裾の帯（会社の色1。0.01m 外の箱）と車体の箱（会社の色2）、丸い屋根（肩は側面と同じ幅。両端は妻と同じ面）
    box("band", -L + XE - 0.01, -XE + 0.01, -hw, hw, FLOOR_M, BAND_TOP, m["band"], parent=P)
    box("body", -L + XE, -XE, -hw + 0.01, hw - 0.01, BAND_TOP - 0.02, eave + 0.01, m["body"], parent=P)
    extrude_roof("roof", roof_profile(hw - 0.005, eave, ROOF_D, ROOF_N), -L + XE - 0.03, -XE + 0.03, m["roof"], P)
    # 屋根の通風器（中心線に 5 つ、約 2m おき。形と大きさは客車 2 形 passenger_coach_2.py と同じ。#1029）
    for k in range(5):
        x = -L / 2 + (k - 2) * 2.1
        xa, xb = hold(L, x - 0.28, x + 0.28)
        box(f"vent{k}", xa, xb, -0.2, 0.2, HEIGHT_M - 0.04, HEIGHT_M + 0.16, m["vent"], bevel=0.07, seg=3, parent=P)

    for s in (-1, 1):
        e = hw - 0.01
        # 引き戸: 車体より 2 段暗い会社の色2 の面（帯の上から）と、上の戸袋のレール・取っ手
        x0, x1 = -DOOR[1] * L, -DOOR[0] * L
        ya, yb = side_y(s, e, 0.0, 0.02)
        box(f"door{s}", x0, x1, ya, yb, BAND_TOP, 2.7, m["door"], parent=P)
        ya, yb = side_y(s, e, 0.0, 0.035)
        box(f"drail{s}", x0 - 0.3, x1 + 0.3, ya, yb, 2.72, 2.8, m["beam"], parent=P)
        box(f"dhandle{s}", x1 - 0.25, x1 - 0.17, ya, yb, 1.7, 2.2, m["rail"], parent=P)
        # 描き込み（#1012）: 引き戸の両端の縁・板の継ぎ目（車体より 1 段下の線）と、引き戸の真ん中の郵便の印
        ya, yb = side_y(s, e, -0.01, 0.027)
        for k, x in enumerate((x0 + LINE / 2, x1 - LINE / 2, *(-t * L for t in JOINTS))):
            box(f"line{s}{k}", x - LINE / 2, x + LINE / 2, ya, yb, BAND_TOP + 0.01, 2.71, m["line"], parent=P)
        mail_mark(P, "mailvan", s, s, e + 0.02, -L / 2, MARK[0], MARK[1], MARK[2])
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
        box(f"gdoor{tag}", xa, xb, -0.4, 0.4, BAND_TOP, eave - 0.15, m["gdoor"], parent=P)
        xa, xb = xr(0.0, XE)
        box(f"gwin{tag}", xa, xb, -0.25, 0.25, 2.2, 2.85, m["glass"], parent=P)
    gap.trim_ends(P, L)   # 連結のすき間（#819）。車体を前後で GAP_TRIM_M ずつ短くする
    # 車体は色2（補助色）。明るい黄が浮くので 1 段下、引き戸も同じ段、線と貫通戸はその 1 段下。戸の上の端は側面と同じ段（上の段だと明るい線が出る）（#1012）
    player_paint(P, {m["body"]: -1, m["door"]: -1, m["line"]: -2, m["gdoor"]: -2}, sub=True, steps=dict(FACE_STEPS, top=FACE_STEPS["side"]),
                 end_cap=(eave - 0.15, m["roof"]))
    player_paint(P, {m["band"]: 0})   # 裾の帯は色1
    return P
