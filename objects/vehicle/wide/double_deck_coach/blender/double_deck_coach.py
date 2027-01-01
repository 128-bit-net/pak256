"""広軌の二階建て客車（pak256_wide_double_deck_coach。#1771。2003 年）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
広軌の客車（passenger_coach。世代 2）と同じ長さ・幅・会社の色の決まりで、形を二階建てに変える:
- 台車の間の床を 0.5m まで下げ、側面に窓を 2 段に並べる（下の段は台車の間だけ、上の段は全長）。段の間に淡い灰の帯。
- 戸は台車の上の両端（中 2 階の高さ）。屋根は通風器でなく、低い冷房の箱 2 つ。前後同形。
夜の灯り（#963）: 客室の窓だけ（上下の段とも）。戸の窓と妻の灯りは光らせない（passenger_coach と同じ）。
台車・車輪・緩衝梁・連結器・幌の大きさと位置は passenger_coach と同じ値。
"""
import gap
from common import PLAYER_UNDER, box, cyl, light_mat, mat, pivot, player_paint
from roof_parts import hold
from vehicle_parts import extrude_roof, hull, roof_profile, side_y

import vehicles as V

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（draw_wide.py の辞書と同じ値。FLOOR_M は台車の間の低い床の下面）
REAL_LENGTH_M = 24.75
WIDTH_M = 2.78
HEIGHT_M = 5.0
FLOOR_M = 0.5
BOGIE_WIDTH_M = 2.4

PLAYER_DOOR_SHIFT = -2
PLAYER_END_CAP_M = 0.15
KZ = 4.4 / 3.6             # 下回りの高さの比（passenger_coach と同じ。連結器・台車をそろえる）
KB = BOGIE_WIDTH_M / 2.2

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT
HW = WIDTH_M / 2
BW = HW - 0.03
H = HEIGHT_M
XE = 0.25                  # 妻の、車両の端からの引っ込み（辞書の body_inset_m）
XE_ROOF = 0.12
BODY_Z = 1.0 * KZ          # 台車の上の車体の下端
ROOF_D, ROOF_N = 0.45, 5.0
EAVE = H - ROOF_D
LOW_X = (6.35, 6.95)       # 低い床の端の、車両の端からの位置（上・下。斜めに下りる）
BAND = (2.42, 2.82)        # 段の間の淡い灰の帯
WIN_LO = (1.2, 2.18)       # 下の段の窓
WIN_HI = (3.1, 4.12)     # 上の段の窓。光る所の上下が画素の境に乗る高さ（ずれると窓の角が欠ける）
WIN_EDGE = 0.12
WIN_W, PITCH = 1.29, 1.896  # 窓の幅と間隔（約 8.8px と 13px）
WIN_OFF = 0.036                # 窓の列の前後のずらし（角が欠けない位置）
N_HI, N_LO = 11, 6
DOOR = (-0.85, -2.05)      # 両開きの戸
DOOR_Z = (BODY_Z + 0.03, 3.35)
BOGIE_FRONT = -1.5 * V.M_PER_UNIT
WHEEL_R = 0.43 * KZ
HALF_WB = 1.2 * KZ
BOGIE_X = (BOGIE_FRONT - 0.1 - HALF_WB, -L - (BOGIE_FRONT - 0.1 - HALF_WB))
WHEEL_Y = 0.9 * KB
WHEEL_T = 0.16 * KB
FRAME_Y = (0.99 * KB, 1.12 * KB)
AC = ((-4.2, -8.2), (-L + 8.2, -L + 4.2))   # 屋根の冷房の箱


def materials():
    m = {}
    m["body"] = mat("wdd_body", PLAYER_UNDER, rough=0.45, spec=0.55)
    m["body_d"] = mat("wdd_body_d", PLAYER_UNDER, rough=0.5)
    m["band"] = mat("wdd_band", (0.55, 0.56, 0.55), rough=0.42, spec=0.6, noise=(2.5, 0.04))
    m["roof"] = mat("wdd_roof", (0.20, 0.205, 0.21), rough=0.6, noise=(3.0, 0.05), bump=(60, 0.05))
    m["ac"] = mat("wdd_ac", (0.34, 0.35, 0.355), rough=0.55, noise=(4.0, 0.05))
    m["slot"] = mat("wdd_slot", (0.06, 0.06, 0.065), rough=0.7)
    m["glass"] = mat("wdd_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["dark"] = mat("wdd_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["bellows"] = mat("wdd_bellows", (0.035, 0.035, 0.04), rough=0.8, bump=(40, 0.2))
    m["beam"] = mat("wdd_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))
    m["steel"] = mat("wdd_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["rail"] = mat("wdd_rail", (0.55, 0.56, 0.58), rough=0.4, metal=0.8)
    m["lamp"] = mat("wdd_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)
    m["frame"] = mat("wdd_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("wdd_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["window"] = light_mat(m["glass"], "window")
    return m


def _window(P, m, s, tag, xc, z):
    """側窓 1 枚: 暗い穴 + 光るガラス + 上の端の光らないガラス（passenger_coach と同じ作り）"""
    x0, x1 = hold(L, xc - WIN_W / 2, xc + WIN_W / 2)
    box(f"w{tag}", x0, x1, *side_y(s, BW, -0.03, 0.02), *z, m["dark"], parent=P)
    z0, z1 = z[0] + 0.06, z[1] - 0.05
    box(f"wg{tag}", x0 + 0.06, x1 - 0.06, *side_y(s, BW, -0.03, 0.025), z0, z1 - WIN_EDGE, m["window"], parent=P)
    box(f"we{tag}", x0 + 0.06, x1 - 0.06, *side_y(s, BW, -0.02, 0.025), z1 - WIN_EDGE, z1, m["glass"], parent=P)


def _side(P, m, s):
    for row, n, z in (("hi", N_HI, WIN_HI), ("lo", N_LO, WIN_LO)):
        for k in range(n):
            _window(P, m, s, f"{row}{s}{k}", -L / 2 + (k - (n - 1) / 2) * PITCH + WIN_OFF, z)
    for tag, (d0, d1) in (("f", DOOR), ("r", (-L - DOOR[1], -L - DOOR[0]))):
        xa, xb = min(d0, d1), max(d0, d1)
        xm = (xa + xb) / 2
        box(f"door{s}{tag}", xa, xb, *side_y(s, BW, 0.0, 0.01), *DOOR_Z, m["body_d"], parent=P)
        for q, (a, b) in enumerate(((xa + 0.13, xm - 0.07), (xm + 0.07, xb - 0.13))):   # 両開きの戸の窓
            box(f"dwin{s}{tag}{q}", a, b, *side_y(s, BW, -0.02, 0.018), BAND[1] - 0.95, DOOR_Z[1] - 0.2, m["glass"], parent=P)
        box(f"stepf{s}{tag}", xa + 0.1, xb - 0.1, *side_y(s, BW, -0.3, -0.05), 0.68 * KZ, 0.86 * KZ, m["frame"], parent=P)
        box(f"stept{s}{tag}", xa + 0.1, xb - 0.1, *side_y(s, BW, -0.3, -0.03), 0.68 * KZ, 0.73 * KZ, m["rail"], parent=P)


def _bogies(P, m):
    """2 軸台車 2 つ（passenger_coach と同じ作り）"""
    for s in (-1, 1):
        for bx in BOGIE_X:
            box(f"sf{s}{bx}", bx - HALF_WB - 0.4 * KZ, bx + HALF_WB + 0.4 * KZ, *side_y(s, 0, *FRAME_Y), 0.5 * KZ, 0.88 * KZ, m["bogie"], bevel=0.05, parent=P)
            for k in (-HALF_WB, HALF_WB):
                box(f"ab{s}{bx}{k}", bx + k - 0.22 * KZ, bx + k + 0.22 * KZ, *side_y(s, FRAME_Y[1], -0.02, 0.02), 0.3 * KZ, 0.62 * KZ, m["bogie"], bevel=0.03, parent=P)
                cyl(f"wh{s}{bx}{k}", bx + k, s * WHEEL_Y, WHEEL_R, WHEEL_R, WHEEL_T, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{s}{bx}{k}", bx + k, s * (WHEEL_Y + WHEEL_T / 2 + 0.01), WHEEL_R, 0.24 * KZ, 0.03, "y", m["dark"], verts=16, parent=P)
            box(f"sp{s}{bx}", bx - 0.4 * KZ, bx + 0.4 * KZ, *side_y(s, FRAME_Y[1], -0.02, 0.03), 0.42 * KZ, 0.85 * KZ, m["bogie"], bevel=0.04, parent=P)


def _ends(P, m):
    """両端（前後同形）: 貫通戸・幌・尾灯（淡い面）・緩衝梁・連結器。幌は中 2 階の高さ（戸と同じ）"""
    for end, sgn in ((-XE, 1), (-L + XE, -1)):
        def xr(a, b, end=end, sgn=sgn):
            return (end + a, end + b) if sgn > 0 else (end - b, end - a)

        box(f"gdoor{end}", *xr(-0.02, 0.02), -0.42, 0.42, BODY_Z + 0.05, 3.3, m["dark"], parent=P)
        box(f"bellows{end}", *xr(0.0, XE - 0.04), -0.55, 0.55, BODY_Z + 0.02, 3.4, m["bellows"], bevel=0.06, seg=2, parent=P)
        for sy in (-1, 1):
            box(f"upw{end}{sy}", *xr(-0.02, 0.02), *side_y(sy, 0, 0.12, 1.02), 3.56, 4.12, m["glass"], parent=P)   # 2 階の妻の窓（光らせない）
            box(f"tlh{end}{sy}", *xr(-0.02, 0.025), sy * 1.0 - 0.17, sy * 1.0 + 0.17, 1.85, 2.22, m["dark"], bevel=0.02, parent=P)
            box(f"tl{end}{sy}", *xr(0.0, 0.03), sy * 1.0 - 0.1, sy * 1.0 + 0.1, 1.94, 2.13, m["lamp"], parent=P)
        box(f"beam{end}", *xr(-0.3, XE - 0.03), -HW + 0.02, HW - 0.02, 0.8 * KZ, 1.04 * KZ, m["beam"], bevel=0.04, parent=P)
        box(f"cph{end}", *xr(XE - 0.09, XE - 0.01), -0.28, 0.28, 0.84 * KZ, 1.0 * KZ, m["dark"], bevel=0.01, parent=P)


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("wdd", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = materials()

    box("frame", -L + 0.1, -0.1, -BW + 0.12, BW - 0.12, 0.85 * KZ, BODY_Z + 0.02, m["frame"], parent=P)
    # 車体: 台車の上の高い床の箱と、台車の間に下りる箱（両端は斜め。側面は 4mm 外で、同じ平面に重ねない）
    box("body", -L + XE, -XE, -BW, BW, BODY_Z, EAVE + 0.01, m["body"], bevel=0.05, seg=3, parent=P)
    (xt, xb), w = LOW_X, BW + 0.004
    hull("lowbody", [(x, y, z) for y in (-w, w) for x, z in ((-xt, BODY_Z + 0.2), (-L + xt, BODY_Z + 0.2), (-xb, FLOOR_M + 0.12), (-L + xb, FLOOR_M + 0.12))], m["body"], P)
    box("lowsill", -L + xb - 0.05, -xb + 0.05, -BW + 0.03, BW - 0.03, FLOOR_M, FLOOR_M + 0.14, m["frame"], parent=P)
    extrude_roof("roof", roof_profile(BW, EAVE, ROOF_D, ROOF_N), -L + XE_ROOF, -XE_ROOF, m["roof"], P)
    box("band", -L + XE - 0.015, -XE + 0.015, -BW - 0.015, BW + 0.015, *BAND, m["band"], parent=P)
    for i, (x0, x1) in enumerate(AC):   # 冷房の箱と、上の暗い吹き出し口 2 つ
        xa, xb_ = hold(L, x0, x1)
        box(f"ac{i}", xa, xb_, -0.75, 0.75, H - 0.06, H + 0.13, m["ac"], bevel=0.06, seg=3, parent=P)
        for q in (-1, 1):
            c = (xa + xb_) / 2 + q * 0.95
            box(f"acs{i}{q}", c - 0.6, c + 0.6, -0.42, 0.42, H + 0.1, H + 0.145, m["slot"], parent=P)
    for s in (-1, 1):
        _side(P, m, s)
    _bogies(P, m)
    _ends(P, m)
    gap.trim_ends(P, L)
    player_paint(P, {m["body"]: 0, m["body_d"]: PLAYER_DOOR_SHIFT}, end_cap=(EAVE - PLAYER_END_CAP_M, m["roof"]))
    return P
