"""電気機関車の世代 2（pak256_electric_loco_2。#734。1950 年代の欧州の箱形の本線用電気機関車。手本 pak128 の Renfe_276）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
世代 1（今の電気機関車 pak256_electric_loco。濃い赤茶の角ばった箱・屋根に菱形 2 基・PIL の絵）と 1 目で別の世代に見えるよう、形と色を替える:
- 色: 会社の色1 の車体（#817。旧はからし色）に、淡い灰の帯（窓の下、0.4m ≒ 3px）と濃い灰の屋根。車体（乗務員の戸は 2 段下、通風口は 1 段下の 1 色）は #817 で会社の色1 になった（common.player_paint。旧のからし色は会社の色に置き換わった）。連結のすき間は gap.trim_ends（車体を前後で GAP_TRIM_M ずつ短くする）。
- 形: 前後対称・両端に運転台。平面で角を丸めた箱（隅の半径 CORNER）で、前面は帯の上から屋根へ後ろへ傾け（SLOPE）、
  前面窓の上に庇（屋根の色）。屋根は丸い断面（超楕円）で、両端も丸めて下げる。側面の上部に通風口（よろい戸）の列。
  台車は 3 軸 2 つ（C-C）。パンタグラフは 2 基（今の電気機関車と同じ割合 0.19・0.81。形と高さは電車と同じ tools/blender/vehicle_parts.py の pantograph。先 5.08m）。
夜の灯り（#963。docs/player-color.md「夜と灯りの色」）: 前の端の前照灯と後ろの端の尾灯だけを光らせる。前面・運転台の側窓・乗務員の戸の窓は光らせない（機械室は通風口だけで窓は無い）。
外接枠: 今の電気機関車の箱（全長 13.2m = length 8・全幅 2.4m・パンタグラフの先 5.08m = ELEC_TOP。draw_trains.py の ELEC_ROWS）。
  傾斜・丸めは腰（帯の上）より上だけで、台枠・緩衝梁は全長・全幅のまま（sw・ne の左右端と下端はそこで決まる）。
パンタグラフ・傾いた板・凸包などの部品は tools/blender/vehicle_parts.py（屋根の断面と運転台の前面はこのファイルの中）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import functools
import math

import gap
from common import FACE_STEPS, PLAYER_UNDER, box, cyl, light_mat, mat, pivot, player_paint
from vehicle_parts import hull, mirror, pantograph, side_y

import vehicle_parts
import vehicles as V

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（今の電気機関車と同じ。draw_trains.py の pak256_electric_loco の辞書）。HEIGHT_M は集電舟の上（ELEC_TOP）
REAL_LENGTH_M = 13.2
WIDTH_M = 2.4
HEIGHT_M = 5.08
FLOOR_M = 0.9
BOGIE_WIDTH_M = 1.8

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 13.2m
HW = WIDTH_M / 2
XE = 0.2              # 前面（腰）の、車両の端から内側への距離（ディーゼル機関車と同じ）
BODY_Z = 1.15         # 車体の下端（台枠の上面。今の電気機関車の _EZ）
H = 3.6               # 屋根の頂（電車と同じ。パンタグラフの碍子・台はこの高さが前提）
ROOF_D = 0.4          # 屋根の高さ（肩から頂まで）
ROOF_N = 4.0          # 屋根の断面の超楕円の指数（客車 2 形・電車と同じ）
EAVE = H - ROOF_D     # 肩（側面の上端）3.2m
BAND = (1.75, 2.15)   # 窓の下の淡い灰の帯（0.4m ≒ 3px）。前面にも回す
SLOPE_Z = BAND[1]     # 前面の傾斜の始まり（帯の上の端）
SLOPE = 0.38          # 肩の高さでの前面の後退（傾き約 20°）
ROOF_END = 0.3        # 屋根の頂での、端のさらなる後退（屋根の端を丸めて下げる）
CORNER = 0.45         # 平面での車体の隅の丸めの半径
VISOR = 0.2           # 前面窓の上の庇の出（肩の高さの前面から）
WIN_Z = (2.28, 3.02)  # 側窓・通風口の下端・上端
CAB_WIN = (-1.05, -1.7)        # 運転台の側窓（前から。後ろは前後対称）
CREW_DOOR = (-1.85, -2.45)     # 乗務員の戸
LOUVERS = tuple((-2.75 - i * 1.6, -2.75 - i * 1.6 - 1.3) for i in range(5))   # 側面の通風口（よろい戸）5 つ。-2.75 〜 -10.45（前後対称）
WHEEL_R = 0.5
AXLE = 1.4            # 3 軸台車の軸の間隔
BOGIE_FRONT = -1.5 * V.M_PER_UNIT   # 台車の箱の前の端（外接の決まり。前から 1.5 単位）
BOGIE_X = (BOGIE_FRONT - 0.1 - WHEEL_R - AXLE, -L - (BOGIE_FRONT - 0.1 - WHEEL_R - AXLE))   # 台車の中心（前後対称）
WHEEL_Y = 0.78        # 車輪の横の位置（台車の箱の幅 片側 0.9m の内）
WHEEL_T = 0.14
FRAME_Y = (0.86, 0.97)   # 台車の側枠（片側）

# パンタグラフの位置（形と値は vehicle_parts.py の pantograph）
PANTO_XS = (-0.19 * L, -0.81 * L)   # 今の電気機関車と同じ割合（前から 0.19・0.81）


def materials():
    m = {}
    # 車体は会社の色1（#817。旧のからし色は置き換わった）。帯は淡い灰・屋根は濃い灰
    m["body"] = mat("el2_body", PLAYER_UNDER, rough=0.45, spec=0.55)   # 車体は会社の色1 の面（末尾の player_paint で面の向きごとの段に替える。ここの色は下に描く灰。#817）
    m["body_d"] = mat("el2_body_d", PLAYER_UNDER, rough=0.5)    # 乗務員の戸（会社の色1 の、車体より 2 段下の面。#817）
    m["louver"] = mat("el2_louver", PLAYER_UNDER, rough=0.5)     # 通風口の面（会社の色1 の、車体より 1 段下の 1 色。#817）
    m["slat"] = mat("el2_slat", PLAYER_UNDER, rough=0.5)         # 通風口の羽根。どの向きの面も通風口と同じ段にする（面の向きで段が違うと縦の点々に見えた。#818 と同じ）
    m["grey"] = mat("el2_grey", (0.60, 0.61, 0.62), rough=0.55, spec=0.5, noise=(3.0, 0.04))   # 淡い灰（窓の下の帯。会社の色にしない。#817）
    m["roof"] = mat("el2_roof", (0.11, 0.113, 0.118), rough=0.6, noise=(3.0, 0.05), bump=(60, 0.05))
    m["equip"] = mat("el2_equip", (0.19, 0.195, 0.2), rough=0.55, noise=(4.0, 0.05))   # 屋根の機器（屋根より明るい灰）
    m["glass"] = mat("el2_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["dark"] = mat("el2_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["beam"] = mat("el2_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))
    m["steel"] = mat("el2_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["lamp"] = mat("el2_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)        # 前照灯（淡い面。光る方は lit）
    m["tail"] = mat("el2_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)        # 尾灯（暗い赤。光る方は lit）
    m["plate"] = mat("el2_plate", (0.26, 0.26, 0.25), rough=0.45, metal=0.5)     # 数字板（暗い銀）
    m["frame"] = mat("el2_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("el2_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["tank"] = mat("el2_tank", (0.05, 0.05, 0.055), rough=0.6)
    m["panto"] = mat("el2_panto", (0.04, 0.042, 0.05), rough=0.5, metal=0.4)
    m["insul"] = mat("el2_insul", (0.42, 0.40, 0.36), rough=0.4, spec=0.5)
    return m


def lit(m):
    """夜に灯る灯（tools/lights.py。#963）。元の材質も残し、光らせる部品だけに *_lit を使う。"""
    return dict(m, lamp_lit=light_mat(m["lamp"], "lamp"), tail_lit=light_mat(m["tail"], "tail"))


def plan(xf, xr, hw, r, z, segs=6):
    """平面で隅を丸めた長方形（前 xf・後 xr・横の半分 hw・隅の半径 r）の周の点を高さ z で"""
    r = max(0.0, min(r, hw - 1e-4))
    pts = []
    for cx, cy, a0 in ((xf - r, hw - r, 0.0), (xr + r, hw - r, 90.0), (xr + r, -hw + r, 180.0), (xf - r, -hw + r, 270.0)):
        for k in range(segs + 1):
            a = math.radians(a0 + 90.0 * k / segs)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    return pts


def setback(z):
    """高さ z での前面（と後面）の、腰の面からの後退"""
    if z <= SLOPE_Z:
        return 0.0
    if z <= EAVE:
        return SLOPE * (z - SLOPE_Z) / (EAVE - SLOPE_Z)
    return SLOPE + ROOF_END * ((z - EAVE) / ROOF_D) ** 2


def roof_profile(segs=12):
    """屋根の断面の右半分（y, z）。肩 (HW, EAVE) から頂 (0, H) まで。超楕円 |y/HW|^n + |(z−EAVE)/D|^n = 1"""
    pts = []
    for i in range(segs + 1):
        th = math.pi / 2 * i / segs
        c, s = math.cos(th), math.sin(th)
        pts.append((HW * c ** (2 / ROOF_N), EAVE + ROOF_D * s ** (2 / ROOF_N)))
    return pts


def x_face(z, sgn, off=0.0):
    """高さ z での前面（sgn = +1）か後面（−1）の x に、外への off を足した値"""
    sb = setback(z)
    return (-XE - sb + off) if sgn > 0 else (-L + XE + sb - off)


slant_panel = functools.partial(vehicle_parts.slant_panel, x_face)


def cab_face(P, m, sgn, tag):
    """運転台の前面: 傾いた面に大きな窓 2 枚、腰（帯の下）に前照灯と尾灯（暗い囲いの中）と数字板。
    腰の飾りは面から 0.03m までしか出さない（真横の向きで端に縦の筋を出さない）。
    前の端（sgn > 0）は前照灯だけ、後ろの端は尾灯だけを光らせる（#963）"""
    lamp, tail = (m["lamp_lit"], m["tail"]) if sgn > 0 else (m["lamp"], m["tail_lit"])

    for sy in (-1, 1):
        ya, yb = sorted((sy * 0.07, sy * 0.70))
        slant_panel(f"fw{tag}{sy}", sgn, ya, yb, WIN_Z[0] - 0.04, WIN_Z[1] + 0.04, -0.02, 0.02, m["dark"], P)
        slant_panel(f"fwg{tag}{sy}", sgn, ya + 0.06, yb - 0.06, WIN_Z[0] + 0.02, WIN_Z[1] - 0.02, -0.01, 0.03, m["glass"], P)

    def xr(a, b):
        xf = x_face(BODY_Z, sgn)
        return (xf + a, xf + b) if sgn > 0 else (xf - b, xf - a)

    for sy in (-1, 1):
        xa, xb = xr(-0.02, 0.025)
        box(f"hlh{tag}{sy}", xa, xb, sy * 0.52 - 0.25, sy * 0.52 + 0.25, 1.24, 1.6, m["dark"], bevel=0.03, parent=P)
        xa, xb = xr(0.0, 0.03)
        box(f"hl{tag}{sy}", xa, xb, sy * 0.6 - 0.12, sy * 0.6 + 0.12, 1.3, 1.54, lamp, bevel=0.03, parent=P)
        g = 0.0 if sgn > 0 else 0.03   # 光る後ろの尾灯だけ、縮めても画素の過半を占めるように 0.14 × 0.20m から少し広げる（#963）
        box(f"tl{tag}{sy}", xa, xb, sy * 0.38 - 0.07 - g, sy * 0.38 + 0.07 + g, 1.32 - g, 1.52 + g, tail, parent=P)
    xa, xb = xr(-0.02, 0.035)
    box(f"np{tag}", xa, xb, -0.2, 0.2, 1.3, 1.58, m["plate"], parent=P)


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("eloco2", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = lit(materials())

    # 台枠（全長・全幅。暗い）と床下の機器箱（台車の間）
    box("frame", -L + 0.1, -0.1, -HW + 0.05, HW - 0.05, 0.85, BODY_Z + 0.02, m["frame"], parent=P)
    box("tank", -5.95, -7.25, -0.75, 0.75, 0.4, 0.85, m["tank"], bevel=0.06, parent=P)

    # 車体: 平面で隅を丸めた箱。帯の上から肩へ前後の面を傾ける（凸包）
    zs = (BODY_Z, SLOPE_Z, (SLOPE_Z + EAVE) / 2, EAVE + 0.01)
    pts = []
    for z in zs:
        pts += plan(x_face(z, 1), x_face(z, -1), HW, CORNER, z)
    hull("body", pts, m["body"], P)
    # 屋根: 丸い断面。端も肩から頂へ後ろへ丸めて下げる（凸包。なめらかに陰を付ける）
    pts = []
    for y, z in roof_profile():
        pts += plan(x_face(z, 1, 0.005), x_face(z, -1, 0.005), y + 0.005, min(CORNER, y + 0.005), z)
    pts.append((-XE - setback(H), 0.0, H))
    pts.append((-L + XE + setback(H), 0.0, H))
    hull("roof", pts, m["roof"], P, smooth=True)
    # 前面窓の上の庇（屋根の色）。前後に出る板を 1 枚の凸包で（横は車体の内に隠れる）
    pts = []
    for z in (EAVE - 0.07, EAVE + 0.02):
        pts += plan(x_face(EAVE, 1, VISOR), x_face(EAVE, -1, VISOR), HW - 0.12, CORNER - 0.1, z)
    hull("visor", pts, m["roof"], P)
    # 窓の下の淡い灰の帯（前後にも回す。面から 0.015m 出す）
    pts = []
    for z in BAND:
        pts += plan(x_face(BODY_Z, 1, 0.015), x_face(BODY_Z, -1, 0.015), HW + 0.015, CORNER + 0.015, z)
    hull("band", pts, m["grey"], P)
    # 屋根の機器（2 基のパンタグラフの間。屋根より明るい灰の低い箱）
    box("roofeq", -8.9, -4.3, -0.38, 0.38, H - 0.06, H + 0.14, m["equip"], bevel=0.05, parent=P)
    for i, c in enumerate(PANTO_XS):
        pantograph(P, m, c, HEIGHT_M, i)

    for s in (-1, 1):
        e = HW
        # 運転台の側窓（前後）
        for k, (x1, x0) in enumerate(mirror((CAB_WIN,), L)):
            y0, y1 = side_y(s, e, -0.03, 0.02)
            box(f"cw{s}{k}", x0, x1, y0, y1, WIN_Z[0], WIN_Z[1], m["dark"], bevel=0.03, parent=P)
            ya, yb = side_y(s, e, -0.03, 0.025)
            box(f"cwg{s}{k}", x0 + 0.06, x1 - 0.06, ya, yb, WIN_Z[0] + 0.06, WIN_Z[1] - 0.05, m["glass"], parent=P)
        # 乗務員の戸（車体より暗い面 + 窓。帯は戸で切る）
        for k, (x1, x0) in enumerate(mirror((CREW_DOOR,), L)):
            ya, yb = side_y(s, e, 0.0, 0.03)
            box(f"crew{s}{k}", x0, x1, ya, yb, BODY_Z + 0.03, WIN_Z[1], m["body_d"], parent=P)
            ya, yb = side_y(s, e, -0.02, 0.04)
            box(f"crewin{s}{k}", x0 + 0.12, x1 - 0.12, ya, yb, WIN_Z[0] + 0.05, WIN_Z[1] - 0.05, m["glass"], parent=P)
        # 側面の上部の通風口（よろい戸）: 車体より暗い面に、車体の色の羽根 2 枚を 0.3m おき（ディーゼル機関車の通風口と同じ作り）
        for k, (x1, x0) in enumerate(LOUVERS):
            ya, yb = side_y(s, e, 0.0, 0.01)
            box(f"lv{s}{k}", x0, x1, ya, yb, WIN_Z[0], WIN_Z[1], m["louver"], parent=P)
            for j in range(2):
                z = WIN_Z[0] + 0.14 + j * 0.3
                ya, yb = side_y(s, e, 0.01, 0.03)
                box(f"lvs{s}{k}{j}", x0 + 0.05, x1 - 0.05, ya, yb, z, z + 0.1, m["slat"], parent=P)
        # 3 軸台車 2 つ: 灰の側枠・軸箱 3 つ・車輪 3 軸（鋼の輪 + 暗いハブ）・真ん中のばね箱
        for bx in BOGIE_X:
            yb0, yb1 = side_y(s, FRAME_Y[0], 0.0, FRAME_Y[1] - FRAME_Y[0])
            box(f"sf{s}{bx}", bx - AXLE - 0.55, bx + AXLE + 0.55, yb0, yb1, 0.5, 0.95, m["bogie"], bevel=0.05, parent=P)
            for k in (-AXLE, 0.0, AXLE):
                ya, yb = side_y(s, FRAME_Y[1], -0.03, 0.02)
                box(f"ab{s}{bx}{k}", bx + k - 0.22, bx + k + 0.22, ya, yb, 0.15, 0.62, m["bogie"], bevel=0.03, parent=P)
                cyl(f"wh{s}{bx}{k}", bx + k, s * WHEEL_Y, WHEEL_R, WHEEL_R, WHEEL_T, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{s}{bx}{k}", bx + k, s * (WHEEL_Y + WHEEL_T / 2 + 0.01), WHEEL_R, 0.28, 0.03, "y", m["dark"], verts=16, parent=P)
            for k in (-AXLE / 2, AXLE / 2):
                ya, yb = side_y(s, FRAME_Y[1], -0.02, 0.03)
                box(f"sp{s}{bx}{k}", bx + k - 0.3, bx + k + 0.3, ya, yb, 0.42, 0.88, m["bogie"], bevel=0.04, parent=P)

    # 両端（前後同形）: 運転台の前面、緩衝梁・連結器
    for sgn, tag in ((1, "f"), (-1, "r")):
        cab_face(P, m, sgn, tag)
        end = -XE if sgn > 0 else -L + XE

        def xr(a, b, end=end, sgn=sgn):
            return (end + a, end + b) if sgn > 0 else (end - b, end - a)

        xa, xb = xr(-0.3, XE - 0.03)
        box(f"beam{tag}", xa, xb, -HW + 0.02, HW - 0.02, 0.8, 1.1, m["beam"], bevel=0.04, parent=P)
        xa, xb = xr(XE - 0.09, XE - 0.01)
        box(f"cph{tag}", xa, xb, -0.28, 0.28, 0.84, 1.0, m["dark"], bevel=0.01, parent=P)
    gap.trim_ends(P, L)   # 連結のすき間（#817）。車体を前後で GAP_TRIM_M ずつ短くする
    player_paint(P, {m["body"]: 0, m["body_d"]: -2, m["louver"]: -1}, end_cap=(EAVE - 0.15, m["roof"]))
    player_paint(P, {m["slat"]: -1}, steps={c: 4 for c in FACE_STEPS})   # 羽根は向きによらず通風口の側面と同じ段（4 − 1）
    return P
