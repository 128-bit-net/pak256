"""狭軌の小型ディーゼル機関車（pak256_narrow_diesel_loco。#760）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
6.6m の小さな機関車。標準軌のディーゼル機関車（objects/vehicle/rail/diesel_loco/blender/diesel_loco.py）と同じ作りの前後同形の箱
（両端の運転室、側面の通風口、屋根の冷却ファン、排気筒、暗い灰の緩衝梁と黄の帯）を、狭軌の寸法（objects/vehicle/narrow/draw_narrow.py の
pak256_narrow_diesel_loco と同じ値）で描く。標準軌のモデルは読まない（共通の部品は tools/blender/vehicle_parts.py）。
車体は会社の色1（#818。下に描く色は灰。末尾の player_paint）で、旧の茶は会社の色に置き換わった。屋根は灰、連結のすき間は gap.trim_ends。

小さいので、部品は画面で 3px 以上のものに絞る（docs/art-style.md 1.2 の ③）:
- 通風口（太い横線 2 本のよろい戸）は真ん中に 1 つ、屋根のファン（明るい箱に暗い円）は 1 つ、継ぎ目は運転室の境の 2 本（#1243）、前照灯は前面の真ん中に 1 つ（暗い囲い 約 3×3px）。数字板は省く。
- 走り装置は台車を持たない 2 軸（側枠 1 枚に軸箱と車輪 2 つ）。車輪は台車の箱（前から 1.5 単位・長さ 1 単位）の近くに置く。
- 運転室の窓・戸は両端に 1 組ずつ。黄の帯と裾の黒い帯は約 2px（線の帯で、点にならない）。ステップは省く（端の下に 1px の暗い点になった）。
夜の灯り（#963。docs/player-color.md「夜と灯りの色」）: 前の端の前照灯と、後ろの端の緩衝梁の尾灯だけを光らせる。運転室の窓・戸の窓は光らせない（機械室の窓は無い）。
外接枠は標準軌と同じ決まり（tools/test_vehicle_narrow.py の check_sheet。全長 × 全幅 × 床〜屋根の箱の四隅）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import gap
from common import FACE_STEPS, PLAYER_UNDER, box, cyl, light_mat, mat, pivot, player_paint
from roof_parts import SLOT, disc, hold, roof_marks
from vehicle_parts import side_y

import vehicles as V

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（objects/vehicle/narrow/draw_narrow.py の pak256_narrow_diesel_loco と同じ）
REAL_LENGTH_M = 6.6
WIDTH_M = 1.8
HEIGHT_M = 2.8
FLOOR_M = 0.6
BOGIE_WIDTH_M = 1.2

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 6.6m（length 4）
HW = WIDTH_M / 2
H = HEIGHT_M
BF = HW - 0.04        # 車体の側面の外面
XE = 0.15             # 車体（運転室の前面）の、車両の端から内側への距離
BODY_Z = 0.72         # 車体の下端（台枠の上面）
SKIRT = (BODY_Z, 0.95)   # 裾の黒い帯（約 1.6px）
WIN_Z = (1.75, 2.5)      # 窓の下端・上端（約 5px）
CAB_WIN = (-0.35, -1.15)          # 運転室の側窓（前から。後ろは前後対称。約 5px）
DOOR = (-1.3, -1.85)              # 運転室の戸（約 4px）
LOUVRE = (-2.45, -4.15)           # 真ん中のよろい戸（約 12×10px）
LOUVRE_Z = (1.1, 2.5)             # よろい戸の下端・上端（横線 2 本が入る高さ）
SLAT = 6 / (V.PX_PER_M_Z * V.RAIL_HEIGHT_SCALE)   # 横線の間隔（6px。標準軌と同じ）
SLIT = 3.2 / 6 * SLAT             # 横線の太さ（約 3.2px）
FAN_X = -L / 2 - 0.35             # 屋根の冷却ファン（排気筒から離して、真ん中より後ろ）
FAN_R = 0.46                      # ファンの半径（直径 約 6px）
FAN_BOX = (0.66, 0.5)             # ファンの箱の、前後の半分・左右の半分（左右は屋根の端まで届かせない）
SEAMS = (-1.5, -L + 1.5)          # 屋根の継ぎ目（運転室と機関室の境）
ROOF = (0.17, 0.17, 0.16)      # 屋根の灰（決まった色。#818）
FANBOX = (0.30, 0.299, 0.289)  # ファンの箱の灰（標準軌と同じ）
SEAM_K = 0.82         # 継ぎ目の濃さ（屋根の色の倍率）
WHEEL_R = 0.36
AXLES = (-2.2, -L + 2.2)          # 2 軸（軸距 2.2m。台車の箱 −2.475〜−4.125m の両端から 0.28m 外）
WHEEL_Y = 0.5
WHEEL_T = 0.12
FRAME_Y = (0.56, 0.66)            # 側枠（片側。台車の箱の幅 片側 0.6m の近く）


def materials():
    m = {}
    # 車体の旧の色は茶（今の狭軌の絵 (140,96,52)）。#818 で会社の色になり、ここの色は下に描く灰
    m["body"] = mat("nloco_body", PLAYER_UNDER, rough=0.42, spec=0.6)   # 車体は会社の色1 の面（末尾の player_paint で面の向きごとの段に替える。ここの色は下に描く灰。#818）
    # 戸は車体の 2 段下（#818）。よろい戸の面は 1 段下・横線は 2 段下（#1243）
    m["body_d"] = mat("nloco_body_d", PLAYER_UNDER, rough=0.5)   # 戸（会社の色1 の、車体より 2 段下の面。#818）
    m["grille"] = mat("nloco_grille", PLAYER_UNDER, rough=0.5)   # よろい戸の面（会社の色1 の、車体の側面より 1 段下）
    m["slat"] = mat("nloco_slat", PLAYER_UNDER, rough=0.5)  # よろい戸の横線（もう 1 段下）。どちらも面の向きによらず同じ段（向きで段が違うと縦の点々に見えた。#818）
    m["roof"] = mat("nloco_roof", ROOF, rough=0.6, noise=(3.0, 0.06), bump=(60, 0.05))   # 前後の面の上の縁
    m["rooftop"] = mat("nloco_rooftop", ROOF, rough=0.6, noise=(3.0, 0.06), bump=(60, 0.05),
                       base_node=roof_marks(ROOF, seams=SEAMS, origin=-L / 2, seam_k=SEAM_K))   # 屋根の板（継ぎ目つき）
    m["fanbox"] = mat("nloco_fanbox", FANBOX, rough=0.6, spec=0.3)   # ファンの箱（屋根より明るい灰）
    m["slot"] = mat("nloco_slot", SLOT, rough=0.7)              # ファン（暗い円）
    m["band"] = mat("nloco_band", (0.03, 0.03, 0.035), rough=0.5, noise=(4.0, 0.05))
    m["yellow"] = mat("nloco_yellow", (0.75, 0.55, 0.02), rough=0.45)
    m["beam"] = mat("nloco_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))
    m["glass"] = mat("nloco_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["dark"] = mat("nloco_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["steel"] = mat("nloco_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["rail"] = mat("nloco_rail", (0.55, 0.56, 0.58), rough=0.4, metal=0.8)
    m["lamp"] = mat("nloco_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)
    m["frame"] = mat("nloco_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("nloco_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["tank"] = mat("nloco_tank", (0.05, 0.05, 0.055), rough=0.6)
    return m


def lit(m):
    """夜に灯る灯（tools/lights.py。#963）。元の材質も残し、光らせる部品だけに *_lit を使う。
    尾灯は元の形に無かったので、光る面だけを後ろの端に足す。"""
    tail = mat("nloco_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)
    return dict(m, lamp_lit=light_mat(m["lamp"], "lamp"), tail_lit=light_mat(tail, "tail"))


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("nloco", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = lit(materials())

    # 台枠・床下のタンク（2 軸の間）・裾の黒い帯・車体・屋根の板
    box("frame", -L + 0.1, -0.1, -HW + 0.1, HW - 0.1, 0.55, BODY_Z, m["frame"], parent=P)
    box("tank", -2.8, -3.8, -0.5, 0.5, 0.25, 0.55, m["tank"], bevel=0.05, parent=P)
    box("skirt", -L + 0.12, -0.12, -HW, HW, BODY_Z, SKIRT[1], m["band"], bevel=0.03, parent=P)
    box("body", -L + XE, -XE, -BF, BF, SKIRT[1] - 0.02, H - 0.08, m["body"], bevel=0.1, seg=3, parent=P)
    box("roofcap", -L + XE, -XE, -BF, BF, H - 0.15, H, m["rooftop"], bevel=0.04, parent=P)
    # 屋根の冷却ファン 1 つ（明るい灰の低い箱 + 暗い円。#1243）と排気筒（約 3×3px）
    xa, xb = hold(L, FAN_X - FAN_BOX[0], FAN_X + FAN_BOX[0])
    box("fanbox", xa, xb, -FAN_BOX[1], FAN_BOX[1], H - 0.03, H + 0.09, m["fanbox"], bevel=0.04, parent=P)
    disc(P, L, "fan", FAN_X, FAN_R, H + 0.03, H + 0.11, m["slot"])
    box("exh", -2.15, -1.75, -0.2, 0.2, H - 0.02, H + 0.32, m["dark"], parent=P)

    for s in (-1, 1):
        # 真ん中のよろい戸: 車体の 1 段下の面に、もう 1 段暗い太い横線 2 本
        ya, yb = side_y(s, BF, 0.0, 0.02)
        box(f"gr{s}", LOUVRE[1], LOUVRE[0], ya, yb, *LOUVRE_Z, m["grille"], parent=P)
        ya, yb = side_y(s, BF, 0.01, 0.035)
        for k in (-1, 1):
            z = sum(LOUVRE_Z) / 2 + k * SLAT / 2
            box(f"sl{s}{k}", LOUVRE[1] + 0.12, LOUVRE[0] - 0.12, ya, yb, z - SLIT / 2, z + SLIT / 2, m["slat"], parent=P)
        # 両端の運転室: 側窓（暗い枠 + ガラス）と戸（少し暗い面 + 小窓）
        for sgn in (1, -1):
            def xs(a, b):   # 前からの範囲 (a, b)（a > b）を、前（sgn = 1）か後ろ（−1）の端へ
                return (b, a) if sgn > 0 else (-L - a, -L - b)

            x0, x1 = xs(*CAB_WIN)
            ya, yb = side_y(s, BF, -0.02, 0.025)
            box(f"cw{s}{sgn}", x0, x1, ya, yb, WIN_Z[0], WIN_Z[1], m["dark"], bevel=0.02, parent=P)
            ya, yb = side_y(s, BF, -0.02, 0.03)
            box(f"cwg{s}{sgn}", x0 + 0.07, x1 - 0.07, ya, yb, WIN_Z[0] + 0.07, WIN_Z[1] - 0.06, m["glass"], parent=P)
            x0, x1 = xs(*DOOR)
            ya, yb = side_y(s, BF, 0.0, 0.02)
            box(f"cdo{s}{sgn}", x0, x1, ya, yb, SKIRT[1] + 0.03, WIN_Z[1], m["body_d"], parent=P)
            ya, yb = side_y(s, BF, 0.0, 0.035)
            box(f"cdw{s}{sgn}", x0 + 0.12, x1 - 0.12, ya, yb, WIN_Z[0] + 0.05, WIN_Z[1] - 0.08, m["glass"], parent=P)
            # ステップは省く（0.44 × 0.15m で約 3 × 1px。端の下に暗い 1px の点として出た）
        # 走り装置: 灰の側枠 1 枚と軸箱 2 つ、車輪 2 軸（鋼の輪 + 暗いハブ）
        ya, yb = side_y(s, FRAME_Y[0], 0.0, FRAME_Y[1] - FRAME_Y[0])
        box(f"sf{s}", AXLES[1] - 0.6, AXLES[0] + 0.6, ya, yb, 0.3, 0.6, m["bogie"], bevel=0.04, parent=P)
        for ax in AXLES:
            ya, yb = side_y(s, FRAME_Y[1], -0.03, 0.02)
            box(f"ab{s}{ax}", ax - 0.2, ax + 0.2, ya, yb, 0.12, 0.5, m["bogie"], bevel=0.03, parent=P)
            cyl(f"wh{s}{ax}", ax, s * WHEEL_Y, WHEEL_R, WHEEL_R, WHEEL_T, "y", m["steel"], verts=24, parent=P)
            cyl(f"whh{s}{ax}", ax, s * (WHEEL_Y + WHEEL_T / 2 + 0.01), WHEEL_R, 0.2, 0.03, "y", m["dark"], verts=16, parent=P)

    # 両端: 前面窓 2 枚（真ん中の柱 0.2m ≒ 2px）・前照灯 1 つ（窓の下の真ん中）・黄の帯・緩衝梁（暗い灰）・連結器
    for end, sgn in ((-XE, 1), (-L + XE, -1)):
        def xr(a, b):   # 運転室の前面から外へ a..b
            return (end + a, end + b) if sgn > 0 else (end - b, end - a)

        for sy in (-1, 1):
            ya, yb = sorted((sy * 0.1, sy * 0.76))
            xa, xb = xr(-0.02, 0.025)
            box(f"ws{end}{sy}", xa, xb, ya, yb, WIN_Z[0], WIN_Z[1] + 0.05, m["dark"], bevel=0.02, parent=P)
            xa, xb = xr(-0.01, 0.03)
            box(f"wsg{end}{sy}", xa, xb, ya + 0.06, yb - 0.06, WIN_Z[0] + 0.07, WIN_Z[1] - 0.02, m["glass"], parent=P)
        # 光る前の端の灯りは、出を 0.027m までにする（0.03m では真横の向き（sw・ne）で横の面が 1 点だけ掛かり、端に 2px の白い点が光った。#963）
        xa, xb = xr(-0.02, 0.02 if sgn > 0 else 0.025)
        box(f"hlh{end}", xa, xb, -0.24, 0.24, 1.22, 1.62, m["dark"], bevel=0.03, parent=P)
        xa, xb = xr(0.0, 0.027 if sgn > 0 else 0.03)
        box(f"hl{end}", xa, xb, -0.15, 0.15, 1.3, 1.54, m["lamp_lit"] if sgn > 0 else m["lamp"], bevel=0.03, parent=P)
        xa, xb = xr(-0.03, 0.03)
        box(f"warn{end}", xa, xb, -BF + 0.05, BF - 0.05, SKIRT[1] + 0.02, SKIRT[1] + 0.28, m["yellow"], parent=P)
        xa, xb = xr(-0.3, XE - 0.03)
        box(f"beam{end}", xa, xb, -HW + 0.02, HW - 0.02, 0.45, 0.8, m["beam"], bevel=0.04, parent=P)
        if sgn < 0:   # 尾灯 2 つ（緩衝梁の左右。後ろの端だけ。約 2px 角。#963）
            xa, xb = xr(XE - 0.05, XE - 0.01)
            for sy in (-1, 1):
                box(f"tl{end}{sy}", xa, xb, sy * 0.6 - 0.12, sy * 0.6 + 0.12, 0.52, 0.77, m["tail_lit"], parent=P)
        xa, xb = xr(XE - 0.09, XE - 0.01)
        box(f"cph{end}", xa, xb, -0.22, 0.22, 0.5, 0.66, m["dark"], bevel=0.01, parent=P)
    gap.trim_ends(P, L)   # 連結のすき間（#818）。車体を前後で GAP_TRIM_M ずつ短くする
    player_paint(P, {m["body"]: 0, m["body_d"]: -2}, end_cap=(H - 0.3, m["roof"]))
    player_paint(P, {m["grille"]: -1, m["slat"]: -2}, steps={c: 4 for c in FACE_STEPS})   # よろい戸は面の向きによらず、側面の段（4）から 1 段下・横線は 2 段下
    return P
