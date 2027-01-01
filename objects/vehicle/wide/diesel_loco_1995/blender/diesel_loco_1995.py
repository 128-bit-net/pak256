"""広軌のディーゼル機関車 3 形（pak256_wide_diesel_loco_1995。#1771。1995 年）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
2 形（diesel_loco_2。箱形の運転室 + 幅を絞った機関室・2 軸台車）と形で見分ける:
- 全幅の車体。前の端の運転室は、角を落とし、窓から上が後ろへ傾いた前面（1 枚に見える大きな窓）。
- 後ろ寄りの側面に、暗い大きな通風格子。屋根の後ろに一段高い放熱器の箱と大きなファン 3 つ。
- 3 軸台車 2 つと、間の大きな燃料タンク。裾の淡い灰の帯は、運転室の後ろで斜めに上がる。
会社の色1 は側面と前面・後面（2 形と同じ決まり）。夜の灯りは前の前照灯と後ろの尾灯だけ（2 形と同じ）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import gap
from common import PLAYER_UNDER, box, cyl, keep_color, light_mat, mat, pivot, player_paint
from roof_parts import FANBOX, SLOT, disc, hold, roof_mat
from vehicle_parts import hull, side_y

import vehicles as V

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（draw_wide.py の辞書と同じ値）
REAL_LENGTH_M = 16.5
WIDTH_M = 2.78
HEIGHT_M = 4.6
FLOOR_M = 1.1
BOGIE_WIDTH_M = 2.3

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT
HW = WIDTH_M / 2
BW = HW - 0.05             # 車体の側面
H = HEIGHT_M
XE = 0.2                   # 前面・後面の、車両の端からの引っ込み（辞書の body_inset_m）
ROOF_Z = H - 0.08          # 車体の屋根の面（放熱器の箱の上が H）
BODY_Z = 1.2
BAND = (1.34, 1.8)         # 裾の淡い灰の帯
CAB_BACK = -4.1
NOSE_Z = 2.5               # 前面が傾き始める高さ
RAKE = 0.75                # 屋根の高さでの前面の後ろへの傾き
VISOR = 0.1                # 屋根の前の端の、前面の下からの引っ込み（窓の上に庇になる）
FLAT, CORNER = 0.9, 0.2    # 前面の平らな所の半幅と、角の後ろへの引き
GRILLE = (-9.3, -15.7)     # 大きな通風格子
GRILLE_Z = (2.2, 4.0)
RAD = (-9.2, -16.1)        # 屋根の放熱器の箱
FANS = (-10.5, -12.65, -14.8)
WHEEL_R = 0.55
AXLES = (-3.15, -4.75, -6.35)   # 前の 3 軸台車の軸（後ろは前後対称）
TANK = (-7.35, -L + 7.35)


def front_x(y, z):
    """前面の x: 下は垂直、NOSE_Z から上は後ろへ傾く。角（|y| > FLAT）は後ろへ引く"""
    x = -XE - RAKE * max(0.0, z - NOSE_Z) / (ROOF_Z - NOSE_Z)
    return x - CORNER * max(0.0, abs(y) - FLAT) / (BW - FLAT)


def nose_panel(P, name, y0, y1, z0, z1, off0, off1, m):
    """前面に沿って貼る板（平らな所か角の片方の中だけ）"""
    return hull(name, [(front_x(y, z) + o, y, z) for y in (y0, y1) for z in (z0, z1) for o in (off0, off1)], m, P)


def materials():
    m = {}
    m["body"] = mat("wl95_body", PLAYER_UNDER, rough=0.42, spec=0.6)
    m["body_d"] = mat("wl95_body_d", PLAYER_UNDER, rough=0.5)
    m["grey"] = mat("wl95_grey", (0.50, 0.51, 0.50), rough=0.5, spec=0.5, noise=(3.0, 0.04))
    m["roof"] = roof_mat("wl95_roof")
    m["mainroof"] = roof_mat("wl95_mainroof", soot=((-6.9, 1.9, 1.1, 0.45),), origin=(-L + XE + CAB_BACK + 0.4) / 2)
    m["radbox"] = mat("wl95_radbox", FANBOX, rough=0.6, spec=0.3)
    m["slot"] = mat("wl95_slot", SLOT, rough=0.7)
    m["hub"] = mat("wl95_hub", (0.22, 0.22, 0.225), rough=0.6)
    m["grille"] = mat("wl95_grille", (0.035, 0.037, 0.04), rough=0.7)
    m["slat"] = keep_color(mat("wl95_slat", (0.15, 0.153, 0.158), rough=0.6))
    m["bar"] = keep_color(mat("wl95_bar", (0.50, 0.51, 0.52), rough=0.5))
    m["glass"] = mat("wl95_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["dark"] = mat("wl95_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["beam"] = mat("wl95_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))
    m["steel"] = mat("wl95_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["rail"] = mat("wl95_rail", (0.55, 0.56, 0.58), rough=0.4, metal=0.8)
    lamp = mat("wl95_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)
    tail = mat("wl95_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)
    m["lamp"] = lamp
    m["lamp_lit"], m["tail_lit"] = light_mat(lamp, "lamp"), light_mat(tail, "tail")
    m["plate"] = mat("wl95_plate", (0.26, 0.26, 0.25), rough=0.45, metal=0.5)
    m["frame"] = mat("wl95_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("wl95_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["tank"] = mat("wl95_tank", (0.10, 0.10, 0.105), rough=0.55)
    return m


def cab(P, m):
    """運転室: 角を落として傾けた前面、屋根の庇、大きな前の窓、側窓、前照灯"""
    ys = (-BW, -FLAT, FLAT, BW)
    pts = [(front_x(y, z), y, z) for y in ys for z in (BODY_Z, NOSE_Z, ROOF_Z - 0.1)]
    hull("cab", pts + [(CAB_BACK, y, z) for y in (-BW, BW) for z in (BODY_Z, ROOF_Z - 0.1)], m["body"], P)
    # 屋根（前の端は庇。角を落とす）。車体の屋根より高い H まで
    e = BW + 0.004   # 車体の上の面（会社の色の明るい段）が屋根の脇からのぞかないように
    low = [(-XE - VISOR - (CORNER if abs(y) > FLAT else 0.0), y) for y in (-e, -FLAT, FLAT, e)] + [(CAB_BACK, -e), (CAB_BACK, e)]
    hull("cabroof", [(x, y, ROOF_Z - 0.16) for x, y in low] + [(x - (0.12 if x > -2 else 0.0), y * 0.95, H) for x, y in low], m["roof"], P)
    xa, xb = hold(L, -3.5, -2.0)
    box("aircon", xa, xb, -0.6, 0.6, H - 0.03, H + 0.12, m["radbox"], bevel=0.05, parent=P)
    # 前の窓: 平らな所の 2 枚と、角に回る 2 枚（暗い枠なしで 1 枚に見せる）。面からの出は 1cm まで（3cm では sw の前の縁に白い点が出た）
    z0, z1 = NOSE_Z + 0.12, ROOF_Z - 0.3
    for s in (-1, 1):
        a, b = sorted((s * 0.05, s * FLAT))
        nose_panel(P, f"ws{s}", a, b, z0, z1, -0.02, 0.01, m["glass"])
        a, b = sorted((s * FLAT, s * (BW - 0.1)))
        nose_panel(P, f"wsc{s}", a, b, z0, z1, -0.02, 0.03, m["glass"])
        # 前照灯（暗い囲い + 淡い面。平らな所の両脇）
        a, b = sorted((s * 0.3, s * 0.79))
        nose_panel(P, f"hlh{s}", a, b, 1.9, 2.36, -0.02, 0.006, m["dark"])
        a, b = sorted((s * 0.38, s * 0.74))
        nose_panel(P, f"hl{s}", a, b, 1.98, 2.28, -0.01, 0.014, m["lamp_lit"])
        # 裾の帯（角に沿う）
        a, b = sorted((s * FLAT, s * BW))
        nose_panel(P, f"nbandc{s}", a, b, *BAND, -0.05, 0.02, m["grey"])
    nose_panel(P, "nband", -FLAT, FLAT, *BAND, -0.05, 0.02, m["grey"])
    nose_panel(P, "np", -0.2, 0.2, 1.98, 2.28, -0.02, 0.01, m["plate"])
    for s in (-1, 1):
        # 側窓: 前の縁が前面と同じ傾き
        za, zb = NOSE_Z + 0.16, ROOF_Z - 0.36
        q = [(front_x(BW, za) - 0.28, za), (front_x(BW, zb) - 0.28, zb), (-2.55, zb), (-2.55, za)]
        hull(f"cw{s}", [(x, y, z) for x, z in q for y in side_y(s, BW, -0.02, 0.03)], m["glass"], P)
        # 乗務員の戸と窓、両脇の手すり
        box(f"cdo{s}", -3.75, -2.95, *side_y(s, BW, 0.0, 0.02), BAND[1] + 0.03, zb + 0.06, m["body_d"], parent=P)
        box(f"cdw{s}", -3.6, -3.1, *side_y(s, BW, 0.0, 0.03), za + 0.1, zb - 0.06, m["glass"], parent=P)
        for gx in (-2.8, -3.9):
            box(f"grab{s}{gx}", gx - 0.08, gx + 0.08, *side_y(s, BW, 0.0, 0.04), BAND[1] + 0.05, 3.1, m["bar"], parent=P)
        box(f"cband{s}", CAB_BACK, -XE - CORNER - 0.02, *side_y(s, BW, -0.05, 0.02), *BAND, m["grey"], parent=P)


def body(P, m):
    """機関室（全幅）: 裾の帯と斜めに上がる帯、点検の戸、大きな通風格子"""
    r = -L + XE
    box("hull", r, CAB_BACK + 0.4, -BW + 0.006, BW - 0.006, BODY_Z, ROOF_Z - 0.03, m["body"], bevel=0.05, parent=P)
    box("hullroof", r, CAB_BACK + 0.4, -BW - 0.002, BW + 0.002, ROOF_Z - 0.2, ROOF_Z, m["mainroof"], bevel=0.06, parent=P)
    box("hullband", r - 0.02, CAB_BACK + 0.3, -BW - 0.014, BW + 0.014, *BAND, m["grey"], parent=P)
    for s in (-1, 1):
        # 運転室の後ろで斜めに上がる帯（画面で 45 度。縁が 1px ずつの階段になり、点々にならない）
        q = [(-6.63, BAND[1] - 0.02), (-7.63, BAND[1] - 0.02), (-5.05, ROOF_Z - 0.18), (-4.05, ROOF_Z - 0.18)]
        hull(f"sweep{s}", [(x, y, z) for x, z in q for y in side_y(s, BW, -0.03, 0.01)], m["grey"], P)
        for i, x in enumerate((-8.3,)):   # 点検の戸
            box(f"hd{s}{i}", x - 0.45, x + 0.45, *side_y(s, BW, -0.02, 0.014), BAND[1] + 0.16, 3.7, m["body_d"], parent=P)
        # 大きな通風格子: 暗い面に、灰の横の羽根 2 本（間 6px 以上）と縦の仕切り
        xa, xb = hold(L, *GRILLE)
        box(f"gr{s}", xa, xb, *side_y(s, BW, -0.02, 0.02), *GRILLE_Z, m["grille"], parent=P)
        for k in (0.27, 0.77):
            zc = GRILLE_Z[0] + (GRILLE_Z[1] - GRILLE_Z[0]) * k
            box(f"gs{s}{k}", xa + 0.12, xb - 0.12, *side_y(s, BW, 0.0, 0.03), zc - 0.2, zc + 0.2, m["slat"], parent=P)
        for k in range(1, 3):
            xc = xa + (xb - xa) * k / 3
            box(f"gp{s}{k}", xc - 0.15, xc + 0.15, *side_y(s, BW, 0.0, 0.036), GRILLE_Z[0] - 0.02, GRILLE_Z[1] + 0.02, m["body"], parent=P)
    # 屋根: 排気の消音器、放熱器の箱とファン 3 つ
    xa, xb = hold(L, -7.9, -5.7)
    box("silencer", xa, xb, -0.55, 0.55, ROOF_Z - 0.03, H + 0.02, m["slot"], bevel=0.05, parent=P)
    for x in (-6.35, -7.25):
        disc(P, L, f"stack{x}", x, 0.24, H, H + 0.14, m["hub"])
    xa, xb = hold(L, *RAD)
    box("radbox", xa, xb, -BW + 0.1, BW - 0.1, ROOF_Z - 0.03, H, m["radbox"], bevel=0.06, parent=P)
    for i, x in enumerate(FANS):
        disc(P, L, f"fan{i}", x, 0.95, H - 0.03, H + 0.05, m["slot"])
        disc(P, L, f"hub{i}", x, 0.3, H, H + 0.08, m["hub"])


def rear(P, m):
    """後ろの面: 真ん中の戸、前照灯（淡い面）、帯の中の尾灯"""
    x = -L + XE
    box("rdoor", x - 0.02, x + 0.02, -0.38, 0.38, BAND[1] + 0.03, 3.7, m["body_d"], parent=P)
    box("rdoorw", x - 0.028, x + 0.02, -0.24, 0.24, 2.85, 3.5, m["glass"], parent=P)
    for s in (-1, 1):
        box(f"rlh{s}", x - 0.02, x + 0.02, s * 0.9 - 0.28, s * 0.9 + 0.28, 1.95, 2.38, m["dark"], parent=P)
        box(f"rl{s}", x - 0.03, x, s * 0.9 - 0.18, s * 0.9 + 0.18, 2.03, 2.3, m["lamp"], parent=P)
        box(f"tl{s}", x - 0.036, x, s * 0.9 - 0.17, s * 0.9 + 0.17, 1.43, 1.72, m["tail_lit"], parent=P)


def gear(P, m):
    """下回り: 3 軸台車 2 つ、大きな燃料タンク、段、緩衝梁と連結器（2 形と同じ位置）"""
    hw = BOGIE_WIDTH_M / 2
    box("frame", -L + 0.35, -0.35, -HW + 0.14, HW - 0.14, 0.98, BODY_Z + 0.02, m["frame"], parent=P)
    box("tank", TANK[1], TANK[0], -hw + 0.02, hw - 0.02, 0.38, 1.0, m["tank"], bevel=0.14, seg=3, parent=P)
    for tag, axles in (("f", AXLES), ("r", tuple(-L - x for x in AXLES))):
        a, b = min(axles), max(axles)
        box(f"bcore{tag}", a - 0.3, b + 0.3, -hw + 0.3, hw - 0.3, 0.5, 1.0, m["frame"], parent=P)
        for s in (-1, 1):
            box(f"sf{tag}{s}", a - 0.6, b + 0.6, *side_y(s, hw, -0.14, 0.0), 0.72, 1.04, m["bogie"], bevel=0.05, parent=P)
            for k, x in enumerate(axles):
                box(f"ab{tag}{s}{k}", x - 0.26, x + 0.26, *side_y(s, hw, -0.12, 0.02), 0.4, 0.84, m["bogie"], bevel=0.04, parent=P)
                cyl(f"wh{tag}{s}{k}", x, s * (hw - 0.26), WHEEL_R, WHEEL_R, 0.16, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{tag}{s}{k}", x, s * (hw - 0.17), WHEEL_R, 0.32, 0.03, "y", m["dark"], verts=16, parent=P)
    for s in (-1, 1):
        for tag, sx in (("f", -0.75), ("r", -L + 0.75)):
            box(f"stepf{tag}{s}", sx - 0.3, sx + 0.3, *side_y(s, HW, -0.38, -0.06), 0.86, 1.04, m["frame"], parent=P)
            box(f"stept{tag}{s}", sx - 0.29, sx + 0.29, *side_y(s, HW, -0.37, -0.04), 0.86, 0.93, m["rail"], parent=P)
    for tag, (a, b, ca, cb) in (("f", (-0.5, -0.03, -0.09, -0.01)), ("r", (-L + 0.03, -L + 0.5, -L + 0.01, -L + 0.09))):
        box(f"beam{tag}", a, b, -HW + 0.03, HW - 0.03, 0.98, 1.3, m["beam"], bevel=0.05, parent=P)
        box(f"cph{tag}", ca, cb, -0.355, 0.355, 1.027, 1.219, m["dark"], bevel=0.01, parent=P)


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("wl95", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = materials()
    gear(P, m)
    body(P, m)
    cab(P, m)
    rear(P, m)
    gap.trim_ends(P, L)
    gap.trim_rear(P, L, ("hull",))   # 機関室は後ろの端だけに届く（名前が hull で始まる物）
    player_paint(P, {m["body"]: 0, m["body_d"]: -1}, end_cap=(ROOF_Z - 0.35, m["roof"]))
    return P
