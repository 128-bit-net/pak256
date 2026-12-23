"""電気機関車の世代 1（pak256_electric_loco。#760。1930 年代の箱形の本線用電気機関車）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
描き直す前の PIL の絵の形と色を保ち、写実の絵にする（下の「PIL」はその絵。外接の箱は draw_trains.py の ELEC_BODY に残る。面の貼り物 ELEC_SIDE・ELEC_END は #760 で消した）:
- 色: 濃い赤茶の車体（PIL (98,40,46)）に明るい帯（PIL (236,214,150)）、灰の平らな屋根（PIL (124,124,130)）、裾の暗い帯。#817 で車体（乗務員の戸は 2 段下）を会社の色1 にし（common.player_paint。旧の濃い赤茶は会社の色に置き換わった）、明るい帯は淡い灰、車体を前後で GAP_TRIM_M ずつ短くした（gap.trim_ends。連結のすき間）。
- 形: 前後対称の角ばった箱（角の丸めは 0.04m だけ）。両端に運転台（平らな前面に窓 2 枚、窓の上の真ん中に前照灯 1 つ）。
  屋根は平らな板で、真ん中に機器の箱。パンタグラフは菱形 2 基（今と同じ割合 0.19・0.81。形と高さは電気機関車 2 形・電車と同じ
  tools/blender/vehicle_parts.py の pantograph）。側面は運転台の窓・乗務員の戸・機械室の小窓 4 つ（PIL の通風口の位置）。
  台車は 2 軸 2 つ（B-B）。電気機関車 2 形（丸い屋根・傾いた前面・よろい戸・C-C）と 1 目で別の世代に見えるようにする。
夜の灯り（#963。docs/player-color.md「夜と灯りの色」）: 機械室の小窓（上の端の WIN_EDGE は元のガラス）と、前の端の前照灯・後ろの端の尾灯だけを光らせる。
  前面・運転台の側窓・乗務員の戸の窓は光らせない。
外接枠: 今の電気機関車の箱（draw_trains.py の ELEC_ROWS。全長 13.2m・全幅 2.4m・集電舟の上 5.08m）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import gap
import litwin
from common import PLAYER_UNDER, box, cyl, light_mat, mat, pivot, player_paint
from vehicle_parts import mirror, pantograph, side_y

import vehicles as V

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（draw_trains.py の pak256_electric_loco の辞書と同じ）。HEIGHT_M は集電舟の上（ELEC_TOP）
REAL_LENGTH_M = 13.2
WIDTH_M = 2.4
HEIGHT_M = 5.08
FLOOR_M = 0.9
BOGIE_WIDTH_M = 1.8

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 13.2m
HW = WIDTH_M / 2
XE = 0.15             # 車体（運転台の前面）の、車両の端から内側への距離（PIL の ELEC_SHELL 0.01 × 13.2m）
BHW = HW - 0.07       # 車体の横の半分（PIL の ELEC_SHELL 0.03 × 2.4m だけ内）
BODY_Z = 1.15         # 車体の下端（台枠の上面。PIL の _EZ）
SKIRT_Z = 1.45        # 裾の暗い帯の上（PIL の ELEC_SIDE）
BODY_TOP = 3.6        # 車体の上（屋根の板の下）
ROOF_Z = 3.75         # 屋根の板の上面（PIL の ELEC_ROOF_Z）
STRIPE = (1.95, 2.25) # 明るい帯（PIL は 2.0〜2.18 の 0.18m ≒ 1.3px。0.3m ≒ 2px に誇張）
WIN_Z = (2.45, 3.15)  # 窓の下端・上端（PIL と同じ）
WIN_EDGE = 0.07       # 光る窓の上の端に残す、元のガラスの高さ（絵で約 1px。#963）
CAB_WIN = (-0.5, -1.4)          # 運転台の側窓（前から。後ろは前後対称。PIL の 0.04〜0.11）
CREW_DOOR = (-1.6, -2.3)        # 乗務員の戸
ROOM_WIN = tuple((-t * 13.2, -(t + 0.08) * 13.2) for t in (0.24, 0.36))   # 機械室の小窓（PIL の通風口の位置。前の半分の 2 つ）
WHEEL_R = 0.5
HALF_WB = 1.25        # 2 軸台車の軸距の半分
BOGIE_FRONT = -1.5 * V.M_PER_UNIT   # 台車の箱の前の端（外接の決まり。前から 1.5 単位）
BOGIE_X = (BOGIE_FRONT - 0.1 - HALF_WB, -L - (BOGIE_FRONT - 0.1 - HALF_WB))   # 台車の中心（前後対称）
WHEEL_Y = 0.75
WHEEL_T = 0.14
FRAME_Y = (0.82, 0.93)   # 台車の側枠（片側）
PANTO_XS = (-0.19 * L, -0.81 * L)   # 今と同じ割合


def materials():
    m = {}
    # 濃い赤茶（PIL (98,40,46)。日向の側面で測って合わせた値）。塗りのむら・汚れの勾配はディーゼル機関車と同じ
    m["body"] = mat("el1_body", PLAYER_UNDER, rough=0.5, spec=0.3)   # 車体は会社の色1 の面（末尾の player_paint で面の向きごとの段に替える。ここの色は下に描く灰。#817）
    m["body_d"] = mat("el1_body_d", PLAYER_UNDER, rough=0.5, spec=0.3)   # 乗務員の戸（会社の色1 の、車体より 2 段下の面。#817）
    m["stripe"] = mat("el1_stripe", (0.60, 0.60, 0.58), rough=0.45, spec=0.5, noise=(3.0, 0.03))   # 明るい帯（淡い灰。会社の色にしない。#817）
    m["roof"] = mat("el1_roof", (0.17, 0.17, 0.18), rough=0.6, noise=(3.0, 0.05), bump=(60, 0.05))  # 灰の屋根（PIL (124,124,130)）
    m["equip"] = mat("el1_equip", (0.10, 0.105, 0.115), rough=0.55, noise=(4.0, 0.05))   # 屋根の機器（屋根より暗い灰。PIL (96,98,106)）
    m["skirt"] = mat("el1_skirt", (0.02, 0.02, 0.024), rough=0.6, spec=0.3, noise=(4.0, 0.05))    # 裾の暗い帯（PIL の台枠の色 (44,44,50)）
    m["glass"] = mat("el1_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["dark"] = mat("el1_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["beam"] = mat("el1_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))
    m["steel"] = mat("el1_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["rail"] = mat("el1_rail", (0.55, 0.56, 0.58), rough=0.4, metal=0.8)
    m["lamp"] = mat("el1_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)        # 前照灯（淡い面。光る方は lit）
    m["tail"] = mat("el1_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)        # 尾灯（暗い赤。光る方は lit）
    m["plate"] = mat("el1_plate", (0.26, 0.26, 0.25), rough=0.45, metal=0.5)     # 数字板（暗い銀）
    m["frame"] = mat("el1_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("el1_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["tank"] = mat("el1_tank", (0.05, 0.05, 0.055), rough=0.6)
    m["panto"] = mat("el1_panto", (0.04, 0.042, 0.05), rough=0.5, metal=0.4)
    m["insul"] = mat("el1_insul", (0.42, 0.40, 0.36), rough=0.4, spec=0.5)
    return m


def lit(m):
    """夜に灯る窓と灯（tools/lights.py。#963）。元の材質も残し、光らせる部品だけに *_lit・window を使う。"""
    return dict(m, window=light_mat(m["glass"], "window"), lamp_lit=light_mat(m["lamp"], "lamp"), tail_lit=light_mat(m["tail"], "tail"))


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("eloco1", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = lit(materials())

    # 台枠（全幅）と床下の機器箱（台車の間）
    box("frame", -L + 0.1, -0.1, -HW + 0.03, HW - 0.03, 0.9, BODY_Z + 0.01, m["frame"], parent=P)
    box("tank", -5.4, -7.8, -0.75, 0.75, 0.42, 0.9, m["tank"], bevel=0.06, parent=P)

    # 車体: 角ばった箱。裾の暗い帯（台枠の上 〜 1.45m）は 0.01m 外の箱、明るい帯は 0.015m 外の箱で 1 周（前後にも回す）
    box("skirt", -L + XE - 0.01, -XE + 0.01, -BHW - 0.01, BHW + 0.01, BODY_Z, SKIRT_Z, m["skirt"], bevel=0.02, parent=P)
    box("body", -L + XE, -XE, -BHW, BHW, SKIRT_Z - 0.02, BODY_TOP, m["body"], bevel=0.04, parent=P)
    box("stripe", -L + XE - 0.015, -XE + 0.015, -BHW - 0.015, BHW + 0.015, STRIPE[0], STRIPE[1], m["stripe"], parent=P)
    # 屋根: 平らな灰の板（車体より 0.02m 張り出す。上面が ROOF_Z）と、真ん中の機器の箱（PIL の 0.36〜0.64）
    box("roof", -L + XE - 0.02, -XE + 0.02, -BHW - 0.02, BHW + 0.02, BODY_TOP - 0.01, ROOF_Z, m["roof"], bevel=0.03, parent=P)
    box("roofeq", -0.64 * L, -0.36 * L, -0.62, 0.62, ROOF_Z - 0.02, 4.0, m["equip"], bevel=0.05, parent=P)
    for i, c in enumerate(PANTO_XS):
        pantograph(P, m, c, HEIGHT_M, i)

    for s in (-1, 1):
        e = BHW
        # 運転台の側窓（前後）・乗務員の戸（車体より暗い面 + 窓。帯の上に出して帯を切る）・機械室の小窓 4 つ
        for k, (x0, x1) in enumerate(sorted(sp) for sp in mirror((CAB_WIN,), L)):
            ya, yb = side_y(s, e, -0.02, 0.025)
            box(f"cw{s}{k}", x0, x1, ya, yb, WIN_Z[0], WIN_Z[1], m["dark"], bevel=0.02, parent=P)
            ya, yb = side_y(s, e, -0.02, 0.03)
            box(f"cwg{s}{k}", x0 + 0.07, x1 - 0.07, ya, yb, WIN_Z[0] + 0.07, WIN_Z[1] - 0.06, m["glass"], parent=P)
        for k, (x0, x1) in enumerate(sorted(sp) for sp in mirror((CREW_DOOR,), L)):
            ya, yb = side_y(s, e, 0.0, 0.03)
            box(f"crew{s}{k}", x0, x1, ya, yb, SKIRT_Z + 0.04, WIN_Z[1], m["body_d"], parent=P)
            ya, yb = side_y(s, e, -0.02, 0.04)
            box(f"crewin{s}{k}", x0 + 0.13, x1 - 0.13, ya, yb, WIN_Z[0] + 0.05, WIN_Z[1] - 0.07, m["glass"], parent=P)
        for k, (x0, x1) in enumerate(sorted(sp) for sp in mirror(ROOM_WIN, L)):
            ya, yb = side_y(s, e, -0.02, 0.025)
            box(f"rw{s}{k}", x0, x1, ya, yb, WIN_Z[0], WIN_Z[1] - 0.1, m["dark"], bevel=0.02, parent=P)
            ya, yb = side_y(s, e, -0.02, 0.03)
            z0, z1 = WIN_Z[0] + 0.03, WIN_Z[1] - 0.16
            box(f"rwg{s}{k}", x0 + 0.08, x1 - 0.08, ya, yb, z0, z1 - WIN_EDGE, m["window"], parent=P)
            box(f"rwe{s}{k}", x0 + 0.08, x1 - 0.08, ya, yb, z1 - WIN_EDGE, z1, m["glass"], parent=P)
        # 2 軸台車 2 つ: 灰の側枠・軸箱 2 つ・ばね箱・車輪 2 軸（鋼の輪 + 暗いハブ）
        for bx in BOGIE_X:
            yb0, yb1 = side_y(s, FRAME_Y[0], 0.0, FRAME_Y[1] - FRAME_Y[0])
            box(f"sf{s}{bx}", bx - HALF_WB - 0.5, bx + HALF_WB + 0.5, yb0, yb1, 0.5, 0.95, m["bogie"], bevel=0.05, parent=P)
            for k in (-HALF_WB, HALF_WB):
                ya, yb = side_y(s, FRAME_Y[1], -0.03, 0.02)
                box(f"ab{s}{bx}{k}", bx + k - 0.22, bx + k + 0.22, ya, yb, 0.15, 0.62, m["bogie"], bevel=0.03, parent=P)
                cyl(f"wh{s}{bx}{k}", bx + k, s * WHEEL_Y, WHEEL_R, WHEEL_R, WHEEL_T, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{s}{bx}{k}", bx + k, s * (WHEEL_Y + WHEEL_T / 2 + 0.01), WHEEL_R, 0.28, 0.03, "y", m["dark"], verts=16, parent=P)
            ya, yb = side_y(s, FRAME_Y[1], -0.02, 0.03)
            box(f"sp{s}{bx}", bx - 0.35, bx + 0.35, ya, yb, 0.42, 0.88, m["bogie"], bevel=0.04, parent=P)
        # 運転台の下のステップ（台枠の下。踏み板だけ明るく。ディーゼル機関車と同じ作り）
        for sx in (-0.45, -L + 0.45):
            ya0, ya1 = side_y(s, HW, -0.3, -0.04)
            box(f"stepf{s}{sx}", sx - 0.25, sx + 0.25, ya0, ya1, 0.72, 0.86, m["frame"], parent=P)
            box(f"stept{s}{sx}", sx - 0.25, sx + 0.25, ya0, ya1 + 0.02, 0.72, 0.77, m["rail"], parent=P)

    # 両端（前後同形）: 平らな前面に窓 2 枚（PIL の 0.10〜0.46・0.54〜0.90）、窓の上の真ん中に前照灯 1 つ、帯の下に数字板と尾灯 2 つ、
    # 緩衝梁・連結器。前面の飾りは面から 0.03m までしか出さない（真横の向きで端に縦の筋を出さない）
    for sgn, tag in ((1, "f"), (-1, "r")):
        end = -XE if sgn > 0 else -L + XE
        # 前の端は前照灯だけ、後ろの端は尾灯だけを光らせる（#963）
        lamp, tail = (m["lamp_lit"], m["tail"]) if sgn > 0 else (m["lamp"], m["tail_lit"])

        def xr(a, b, end=end, sgn=sgn):
            return (end + a, end + b) if sgn > 0 else (end - b, end - a)

        for sy in (-1, 1):
            ya, yb = sorted((sy * 0.1, sy * 0.96))
            xa, xb = xr(-0.02, 0.025)
            box(f"fw{tag}{sy}", xa, xb, ya, yb, WIN_Z[0], WIN_Z[1] + 0.05, m["dark"], bevel=0.02, parent=P)
            xa, xb = xr(-0.01, 0.03)
            box(f"fwg{tag}{sy}", xa, xb, ya + 0.07, yb - 0.07, WIN_Z[0] + 0.07, WIN_Z[1] - 0.02, m["glass"], parent=P)
            xa, xb = xr(-0.02, 0.025)
            box(f"tlh{tag}{sy}", xa, xb, sy * 0.8 - 0.17, sy * 0.8 + 0.17, 1.55, 1.85, m["dark"], bevel=0.02, parent=P)
            xa, xb = xr(0.0, 0.03)
            box(f"tl{tag}{sy}", xa, xb, sy * 0.8 - 0.12, sy * 0.8 + 0.12, 1.56, 1.84, tail, parent=P)
        xa, xb = xr(-0.02, 0.025)
        box(f"hlh{tag}", xa, xb, -0.25, 0.25, 3.24, 3.56, m["dark"], bevel=0.03, parent=P)
        xa, xb = xr(0.0, 0.03)
        box(f"hl{tag}", xa, xb, -0.15, 0.15, 3.3, 3.5, lamp, bevel=0.03, parent=P)
        xa, xb = xr(-0.02, 0.03)
        box(f"np{tag}", xa, xb, -0.3, 0.3, 1.55, 1.85, m["plate"], parent=P)
        # 緩衝梁は車両の端から 0.03m 内側まで。連結器の頭は梁の前面から 0.02m だけ出す
        xa, xb = xr(-0.3, XE - 0.03)
        box(f"beam{tag}", xa, xb, -HW + 0.02, HW - 0.02, 0.8, 1.12, m["beam"], bevel=0.04, parent=P)
        xa, xb = xr(XE - 0.09, XE - 0.01)
        box(f"cph{tag}", xa, xb, -0.28, 0.28, 0.84, 1.0, m["dark"], bevel=0.01, parent=P)
    gap.trim_ends(P, L)   # 連結のすき間（#817）。車体を前後で GAP_TRIM_M ずつ短くする
    litwin.align(P, edge=False)   # 光る面を向きごとに画素の境にそろえる（斜めの向きで窓の列ごとの高さがそろわず、角が欠けていた。#1012）
    player_paint(P, {m["body"]: 0, m["body_d"]: -2}, end_cap=(BODY_TOP - 0.15, m["roof"]))
    return P
