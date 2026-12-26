"""広軌のディーゼル機関車（世代 1。pak256_wide_diesel_loco。#760。標準軌のディーゼル機関車 pak256_diesel_loco の広軌版）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形は標準軌のディーゼル機関車（objects/vehicle/rail/diesel_loco/blender/diesel_loco.py）と同じ作り（前後同形の箱、両端の運転室、
側面の通風口 3 つと屋根の冷却ファン 3 つ、排気筒、3 軸台車 2 つ、暗い灰の緩衝梁と黄の帯）で、大きさを広軌の寸法
（objects/vehicle/wide/draw_wide.py の pak256_wide_diesel_loco と同じ値）に拡げる（docs/art-style.md 4.6 の広軌の 2 形と同じ拡げ方）。
標準軌のモデルは読まない（どの車両も読む共通の部品は tools/blender/vehicle_parts.py）。
車体は #818 で会社の色1 になった（旧の紫は置き換わった。common.player_paint）。屋根は灰、連結のすき間は gap.trim_ends。
#1243 で、標準軌と同じく、屋根に継ぎ目を入れ、ファンを明るい箱に暗い円の形に、通風口を太い横線 2 本のよろい戸にした。

拡げ方（広軌の 2 形と同じ）:
- 高さは zf で写す（床より下は 1.1 / 0.9、床から屋根までは (4.2 − 1.1) / (3.5 − 0.9)。床と屋根が辞書の値に来る）。
- 幅は 2.2m → 2.78m（KY）。前面の窓・灯り・台車・車輪の横の位置は KY で拡げる。側面に貼る物は車体の外面（HW − 0.05）から 0.04m までにし、
  描く半幅をホームに触れない 1.95m 以内にする（全幅の裾の帯が HW = 1.39m、描く半幅 1.946m）。
- 長さ方向は、運転室の窓・戸を高さの比（1.19）で、ファン・通風口・床下のタンクを長さの比（1.25）で置き直す。台車は 3 軸のまま、大きさを床より下の比で拡げる。
夜の灯り（#963。docs/player-color.md「夜と灯りの色」）: 標準軌と同じ。前の端の前照灯と、後ろの端の緩衝梁の尾灯だけを光らせる。運転室の窓・戸の窓は光らせない（機械室の窓は無い）。
外接枠は標準軌と同じ決まり（tools/test_vehicle_wide.py の check_sheet。全長 × 全幅 × 床〜屋根の箱の四隅）。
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

# 実物の大きさ（objects/vehicle/wide/draw_wide.py の pak256_wide_diesel_loco と同じ。外接枠の検査はその値で決まりを出す）
REAL_LENGTH_M = 16.5
WIDTH_M = 2.78
HEIGHT_M = 4.2
FLOOR_M = 1.1
BOGIE_WIDTH_M = 2.3

# 標準軌の 1 形の大きさ（拡げる元）
STD_HEIGHT_M = 3.5
STD_FLOOR_M = 0.9
STD_WIDTH_M = 2.2
STD_LENGTH_M = 13.2
KLOW = FLOOR_M / STD_FLOOR_M                                     # 床より下の高さの比（1.22）
KUP = (HEIGHT_M - FLOOR_M) / (STD_HEIGHT_M - STD_FLOOR_M)        # 床から屋根までの比（1.19）
KY = WIDTH_M / STD_WIDTH_M                                       # 幅の比（1.26）
KX = REAL_LENGTH_M / STD_LENGTH_M                                # 長さの比（1.25）


def zf(z):
    """標準軌の 1 形の高さ z（m）を、この車両の高さにする"""
    return z * KLOW if z <= STD_FLOOR_M else FLOOR_M + (z - STD_FLOOR_M) * KUP


L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 16.5m（length 10）
HW = WIDTH_M / 2
H = HEIGHT_M
BF = HW - 0.05        # 車体の側面の外面
XE = 0.2              # 車体（運転室の前面）の、車両の端から内側への距離（標準軌と同じ）
BOGIE_FRONT = -1.5 * V.M_PER_UNIT
WHEEL_R = 0.48 * KLOW
AXLE_PITCH = 1.38 * KLOW
# 前の台車の前の車輪が台車の箱の前の端から 0.1m 内側に来るよう置く（標準軌と同じ）。後ろは前後対称
BOGIE_X = (BOGIE_FRONT - 0.1 - AXLE_PITCH, -L - (BOGIE_FRONT - 0.1 - AXLE_PITCH))
FANS = (-5.15, -L / 2, -L + 5.15)   # 屋根の冷却ファン（よろい戸もこの下）。描いた絵での x
FAN_R = 0.55 * KLOW                 # ファンの半径（直径 約 9px）
FAN_BOX = (0.8 * KLOW, 0.62 * KY)   # ファンの箱の、前後の半分・左右の半分
LOUVRE = 1.1 * KX                   # よろい戸の長さの半分
LOUVRE_Z = (zf(1.75), zf(3.1))      # よろい戸の下端・上端
SLAT = 7 / (V.PX_PER_M_Z * V.RAIL_HEIGHT_SCALE)   # 横線の間隔（7px。広軌の 2 形と同じ）
SLIT = 3.8 / 7 * SLAT               # 横線の太さ（約 3.8px）
SEAMS = (-2.12 * KUP, (FANS[0] + FANS[1]) / 2, (FANS[1] + FANS[2]) / 2, -L + 2.12 * KUP)   # 屋根の継ぎ目（運転室と機関室の境と、ファンの箱の間）
ROOF = (0.17, 0.17, 0.16)      # 屋根の灰（決まった色。#818）
FANBOX = (0.30, 0.299, 0.289)  # ファンの箱の灰（標準軌と同じ）
SEAM_K = 0.82         # 継ぎ目の濃さ（屋根の色の倍率）
TANK = (-L / 2 + 0.9 * KX, -L / 2 - 0.9 * KX)


def materials():
    """標準軌の 1 形と同じ作りの材質。車体は会社の色1（下に描く灰）、屋根は灰（#818。旧は紫 (92,64,112)）"""
    m = {}
    m["body"] = mat("wloco1_body", PLAYER_UNDER, rough=0.42, spec=0.6)   # 車体は会社の色1 の面（末尾の player_paint で面の向きごとの段に替える。ここの色は下に描く灰。#818）
    m["body_d"] = mat("wloco1_body_d", PLAYER_UNDER, rough=0.5)   # 運転室の戸（会社の色1 の、車体より 2 段下の面。#818）
    m["grille"] = mat("wloco1_grille", PLAYER_UNDER, rough=0.5)   # よろい戸の面（会社の色1 の、車体の側面より 1 段下）
    m["slat"] = mat("wloco1_slat", PLAYER_UNDER, rough=0.5)  # よろい戸の横線（もう 1 段下）。どちらも面の向きによらず同じ段（向きで段が違うと縦の点々に見えた。#818）
    m["roof"] = mat("wloco1_roof", ROOF, rough=0.6, noise=(3.0, 0.06), bump=(60, 0.05))   # 前後の面の上の縁
    m["rooftop"] = mat("wloco1_rooftop", ROOF, rough=0.6, noise=(3.0, 0.06), bump=(60, 0.05),
                       base_node=roof_marks(ROOF, seams=SEAMS, origin=-L / 2, seam_k=SEAM_K))   # 屋根の板（継ぎ目つき）
    m["fanbox"] = mat("wloco1_fanbox", FANBOX, rough=0.6, spec=0.3)   # ファンの箱（屋根より明るい灰）
    m["slot"] = mat("wloco1_slot", SLOT, rough=0.7)              # ファン（暗い円）
    m["band"] = mat("wloco1_band", (0.03, 0.03, 0.035), rough=0.5, noise=(4.0, 0.05))
    m["yellow"] = mat("wloco1_yellow", (0.75, 0.55, 0.02), rough=0.45)
    m["beam"] = mat("wloco1_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))     # 緩衝梁（暗い灰）
    m["glass"] = mat("wloco1_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["dark"] = mat("wloco1_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["steel"] = mat("wloco1_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["rail"] = mat("wloco1_rail", (0.55, 0.56, 0.58), rough=0.4, metal=0.8)
    m["lamp"] = mat("wloco1_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)                # 前照灯（淡い面。光る方は lit）
    m["plate"] = mat("wloco1_plate", (0.26, 0.26, 0.25), rough=0.45, metal=0.5)             # 数字板（暗い銀）
    m["frame"] = mat("wloco1_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("wloco1_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["tank"] = mat("wloco1_tank", (0.05, 0.05, 0.055), rough=0.6)
    return m


def lit(m):
    """夜に灯る灯（tools/lights.py。#963）。元の材質も残し、光らせる部品だけに *_lit を使う。
    尾灯は元の形に無かったので、光る面だけを後ろの端に足す。"""
    tail = mat("wloco1_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)
    return dict(m, lamp_lit=light_mat(m["lamp"], "lamp"), tail_lit=light_mat(tail, "tail"))


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("wloco1", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = lit(materials())

    # 台枠・裾の黒い帯・車体・屋根（標準軌と同じ作り）
    box("frame", -L + 0.1, -0.1, -HW + 0.12 * KY, HW - 0.12 * KY, zf(0.85), zf(1.05), m["frame"], parent=P)
    box("tank", TANK[1], TANK[0], -0.8 * KY, 0.8 * KY, zf(0.3), zf(0.8), m["tank"], bevel=0.08, parent=P)
    box("skirt", -L + 0.15, -0.15, -HW, HW, zf(1.05), zf(1.2), m["band"], bevel=0.03, parent=P)
    box("body", -L + XE, -XE, -BF, BF, zf(1.05), H - 0.1 * KUP, m["body"], bevel=0.12, seg=3, parent=P)
    # 屋根の板は車体の幅と長さいっぱい。上面が車体の高さ（H）で、四隅が決まりの箱の角に来る（外接枠を合わせる）
    box("roofcap", -L + XE, -XE, -BF, BF, H - 0.18 * KUP, H, m["rooftop"], bevel=0.04, parent=P)
    # 屋根の冷却ファン（明るい灰の低い箱 + 暗い円。#1243）と排気筒
    for i, fx in enumerate(FANS):
        xa, xb = hold(L, fx - FAN_BOX[0], fx + FAN_BOX[0])
        box(f"fanbox{i}", xa, xb, -FAN_BOX[1], FAN_BOX[1], H - 0.03, H + 0.1, m["fanbox"], bevel=0.05, parent=P)
        disc(P, L, f"fan{i}", fx, FAN_R, H + 0.04, H + 0.12, m["slot"])
    box("exh", -3.0 * KX, -2.6 * KX, -0.2 * KY, 0.2 * KY, H - 0.02, H + 0.43 * KUP, m["dark"], parent=P)

    for s in (-1, 1):
        # 機関室のよろい戸 3 枚: 車体の 1 段下の面に、もう 1 段暗い太い横線 2 本
        for gc in FANS:
            x0, x1 = hold(L, gc - LOUVRE, gc + LOUVRE)
            y0, y1 = side_y(s, BF, 0.0, 0.02)
            box(f"gr{s}{gc}", x0, x1, y0, y1, *LOUVRE_Z, m["grille"], parent=P)
            ya, yb = side_y(s, BF, 0.01, 0.035)
            for k in (-1, 1):
                z = sum(LOUVRE_Z) / 2 + k * SLAT / 2
                box(f"sl{s}{gc}{k}", x0 + 0.18, x1 - 0.18, ya, yb, z - SLIT / 2, z + SLIT / 2, m["slat"], parent=P)
        # 運転室の側窓（両端）と戸（側窓と機関室の間。凹んだ面 + 小窓）。前後の位置は高さの比で写す
        for cx in (-1.0 * KUP, -L + 1.0 * KUP):
            y0, y1 = side_y(s, BF, -0.02, 0.03)
            box(f"cw{s}{cx}", cx - 0.6 * KUP, cx + 0.6 * KUP, y0, y1, zf(2.1), zf(3.1), m["dark"], bevel=0.03, parent=P)
            ya, yb = side_y(s, BF, -0.02, 0.04)
            box(f"cwg{s}{cx}", cx - 0.53 * KUP, cx + 0.53 * KUP, ya, yb, zf(2.17), zf(3.03), m["glass"], parent=P)
        for dxc in (-2.3 * KUP, -L + 2.3 * KUP):
            ya, yb = side_y(s, BF, 0.0, 0.02)
            box(f"cdo{s}{dxc}", dxc - 0.42 * KUP, dxc + 0.42 * KUP, ya, yb, zf(1.25), zf(3.1), m["body_d"], parent=P)
            ya, yb = side_y(s, BF, 0.0, 0.035)
            box(f"cdw{s}{dxc}", dxc - 0.28 * KUP, dxc + 0.28 * KUP, ya, yb, zf(2.3), zf(2.95), m["glass"], parent=P)
        # 台車: 灰の側枠と軸箱 3 つ、車輪 3 軸（鋼の輪 + 暗いハブ）。横の位置は標準軌の値を KY で写す
        for bx in BOGIE_X:
            yb0, yb1 = side_y(s, HW, -0.22 * KY, -0.06 * KY)
            box(f"sf{s}{bx}", bx - AXLE_PITCH - 0.45 * KLOW, bx + AXLE_PITCH + 0.45 * KLOW, yb0, yb1, zf(0.6), zf(0.98), m["bogie"], bevel=0.05, parent=P)
            for k in (-AXLE_PITCH, 0, AXLE_PITCH):
                yb0, yb1 = side_y(s, HW, -0.12 * KY, -0.05 * KY)
                box(f"ab{s}{bx}{k}", bx + k - 0.22 * KLOW, bx + k + 0.22 * KLOW, yb0, yb1, zf(0.35), zf(0.7), m["bogie"], bevel=0.03, parent=P)
                cyl(f"wh{s}{bx}{k}", bx + k, s * (HW - 0.45 * KY), WHEEL_R, WHEEL_R, 0.14 * KY, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{s}{bx}{k}", bx + k, s * (HW - 0.37 * KY), WHEEL_R, 0.27 * KLOW, 0.04, "y", m["dark"], verts=16, parent=P)
        # 運転室の下のステップ（台枠の下。踏み板だけ明るく）
        for sx in (-0.5, -L + 0.5):
            ya0, ya1 = side_y(s, HW, -0.3 * KY, -0.04 * KY)
            box(f"stepf{s}{sx}", sx - 0.25 * KLOW, sx + 0.25 * KLOW, ya0, ya1, zf(0.72), zf(0.86), m["frame"], parent=P)
            box(f"stept{s}{sx}", sx - 0.25 * KLOW, sx + 0.25 * KLOW, ya0, ya1 + 0.02, zf(0.72), zf(0.77), m["rail"], parent=P)

    # 両端: 前面窓・前照灯（暗い囲い + 淡い面）・数字板・緩衝梁（暗い灰）・黄の帯・連結器。
    # 前面の飾りは前面から 0.03m までしか出さない（真横の向き sw・ne で、端に 1px の縦の筋にならないように）
    for end, sgn in ((-XE, 1), (-L + XE, -1)):
        def xr(a, b):   # 運転室の前面から外へ a..b
            return (end + a, end + b) if sgn > 0 else (end - b, end - a)

        for sy in (-1, 1):
            xa, xb = xr(-0.02, 0.025)
            box(f"ws{end}{sy}", xa, xb, sy * 0.52 * KY - 0.45 * KY, sy * 0.52 * KY + 0.45 * KY, zf(2.15), zf(3.2), m["dark"], bevel=0.03, parent=P)
            xa, xb = xr(-0.01, 0.03)
            box(f"wsg{end}{sy}", xa, xb, sy * 0.52 * KY - 0.4 * KY, sy * 0.52 * KY + 0.4 * KY, zf(2.22), zf(3.12), m["glass"], parent=P)
            xa, xb = xr(-0.02, 0.025)
            box(f"hlh{end}{sy}", xa, xb, sy * 0.72 * KY - 0.24 * KY, sy * 0.72 * KY + 0.24 * KY, zf(1.6), zf(2.0), m["dark"], bevel=0.03, parent=P)
            xa, xb = xr(0.0, 0.03)
            box(f"hl{end}{sy}", xa, xb, sy * 0.72 * KY - 0.15 * KY, sy * 0.72 * KY + 0.15 * KY, zf(1.68), zf(1.92), m["lamp_lit"] if sgn > 0 else m["lamp"], bevel=0.03, parent=P)
        xa, xb = xr(-0.02, 0.03)
        box(f"np{end}", xa, xb, -0.3 * KY, 0.3 * KY, zf(1.62), zf(1.98), m["plate"], parent=P)
        xa, xb = xr(-0.03, 0.03)
        box(f"warn{end}", xa, xb, -BF + 0.07 * KY, BF - 0.07 * KY, zf(1.22), zf(1.45), m["yellow"], parent=P)
        # 緩衝梁は車両の端から 0.03m 内側まで。連結器の頭は梁の前面から 0.02m だけ出す
        xa, xb = xr(-0.3, XE - 0.03)
        box(f"beam{end}", xa, xb, -HW + 0.02, HW - 0.02, zf(0.8), zf(1.22), m["beam"], bevel=0.04, parent=P)
        if sgn < 0:   # 尾灯 2 つ（緩衝梁の左右。後ろの端だけ。約 2px 角。#963）
            xa, xb = xr(XE - 0.05, XE - 0.01)
            for sy in (-1, 1):
                box(f"tl{end}{sy}", xa, xb, sy * 0.73 * KY - 0.12 * KY, sy * 0.73 * KY + 0.12 * KY, zf(0.94), zf(1.2), m["tail_lit"], parent=P)
        xa, xb = xr(XE - 0.09, XE - 0.01)
        box(f"cph{end}", xa, xb, -0.28 * KY, 0.28 * KY, zf(0.84), zf(1.0), m["dark"], bevel=0.01, parent=P)
    gap.trim_ends(P, L)   # 連結のすき間（#818）。車体を前後で GAP_TRIM_M ずつ短くする
    player_paint(P, {m["body"]: 0, m["body_d"]: -2}, end_cap=(H - 0.18 * KUP - 0.15, m["roof"]))
    player_paint(P, {m["grille"]: -1, m["slat"]: -2}, steps={c: 4 for c in FACE_STEPS})   # よろい戸は面の向きによらず、側面の段（4）から 1 段下・横線は 2 段下
    return P
