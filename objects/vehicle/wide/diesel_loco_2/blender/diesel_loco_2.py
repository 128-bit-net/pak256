"""広軌のディーゼル機関車 2 形（#726。標準軌のディーゼル機関車 2 形 pak256_diesel_loco_2 の広軌版）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形と色は標準軌のディーゼル機関車 2 形（objects/vehicle/rail/diesel_loco_2/blender/diesel_loco_2.py）と同じ作り（前の端にだけ全幅の運転室、
幅を絞った機関室を後ろの端まで、両脇に全幅の歩み板、2 軸台車 2 つ、朱と淡い灰の 2 色塗り）で、大きさだけを広軌の寸法
（objects/vehicle/wide/draw_wide.py の pak256_wide_diesel_loco と同じ値）に拡げる。標準軌のモデルは読まない（どの車両も読む共通の部品は tools/blender/vehicle_parts.py）。
見分けは大きさでつけ、色は標準軌と同じ朱と淡い灰（ユーザーの決定）。車体の朱は #818 で会社の色1 になった（標準軌と同じ。連結のすき間は trim_ends と trim_rear）。

拡げ方:
- 高さは zf で写す（床より下は 1.1 / 0.9、床から屋根までは (4.2 − 1.1) / (3.5 − 0.9)。床と屋根が辞書の値に来る）。
- 幅は 2.2m → 2.78m（KY）。前面の窓・灯り・台車の側枠・車輪の横の位置は KY で拡げる。ただし機関室を絞る量 HOOD_IN は 0.28m
  （標準軌は 0.38m。外接枠の上端は s・e で機関室の後ろの角が決め、絞りを 0.1m 増やすと約 1px 下がる。0.38m では +2.6px で ±2px を外れ、
  0.28m で +1.6px（標準軌の 2 形は +1.7px））。機関室は幅 2.22m（運転室 2.68m。標準軌は 1.44m と 2.1m）、歩み板は片側 0.28m。
- 長さ方向は、運転室を 3.1m → 3.75m に、機関室の側面のよろい戸 3 枚と点検の戸（#1029）・屋根の放熱器のファン 2 つ・排気筒・通風器・床下のタンクを
  機関室の長さに合わせて置き直す。台車・車輪・前面は標準軌と同じ作りで、大きさを高さの比で拡げる。
夜の灯り（#963。docs/player-color.md「夜と灯りの色」）: 標準軌と同じ。運転室の前面の前照灯と、機関室の後面の尾灯（裾の帯の左右）だけを光らせる。運転室の窓は光らせない（機関室の窓は無い）。
外接枠は標準軌と同じ決まり（tools/test_vehicle_wide.py・test_vehicle_rail.py の check_sheet。全長 × 全幅 × 床〜屋根の箱の四隅）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import gap
from common import FACE_STEPS, PLAYER_UNDER, box, cyl, keep_color, light_mat, mat, pivot, player_paint
from roof_parts import FANBOX, SLOT, VENT, disc, fan_box, hold, roof_mat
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
BOGIE_WIDTH_M = 2.3   # 外接枠の検査の決まり（draw_wide.py の辞書の bogie_width_m）。この絵の台車の側枠は幅 WIDTH_M の中

# 標準軌の 2 形の大きさ（拡げる元）
STD_HEIGHT_M = 3.5
STD_FLOOR_M = 0.9
STD_WIDTH_M = 2.2
KLOW = FLOOR_M / STD_FLOOR_M                                     # 床より下の高さの比（1.22）
KUP = (HEIGHT_M - FLOOR_M) / (STD_HEIGHT_M - STD_FLOOR_M)        # 床から屋根までの比（1.19）
KY = WIDTH_M / STD_WIDTH_M                                       # 幅の比（1.26）


def zf(z):
    """標準軌の 2 形の高さ z（m）を、この車両の高さにする"""
    return z * KLOW if z <= STD_FLOOR_M else FLOOR_M + (z - STD_FLOOR_M) * KUP


L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 16.5m（length 10）
HW = WIDTH_M / 2
H = HEIGHT_M
XE = 0.2              # 運転室の前面・機関室の後面の、車両の端から内側への距離（標準軌と同じ）
DECK = zf(1.2)        # 歩み板の上面
BAND = (DECK, zf(1.62))   # 車体の裾を巻く淡い灰の帯
CAB_BACK = -3.95      # 運転室の後ろの面（運転室の長さ 3.75m。標準軌 3.1m の高さの比）
HOOD_IN = 0.28        # 機関室の幅を片側で絞る量（外接枠の上端の余裕で決まる。0.38m（標準軌の値）では s・e の上端が +2.6px で外れた）
HHW = HW - HOOD_IN    # 機関室の幅の半分
BOGIE_FRONT = -1.5 * V.M_PER_UNIT
WHEEL_R = 0.5 * KLOW
HALF_WB = 1.2 * KLOW  # 2 軸台車の軸距の半分（軸距 2.93m）
# 前の台車の前の軸が台車の箱の前の端から 0.1m 内側に来るよう置く。後ろは前後対称
BOGIE_X = (BOGIE_FRONT - 0.1 - HALF_WB, -L - (BOGIE_FRONT - 0.1 - HALF_WB))
LOUVRES = ((-4.7, -7.6), (-9.0, -11.7), (-12.1, -16.0))   # 機関室の側面のよろい戸（x の範囲。後ろの 1 つは放熱器）
DOOR = (-7.9, -8.7)           # 機関室の側面の点検の戸（よろい戸の間）
LOUVRE_Z = (zf(1.7), zf(3.22))   # よろい戸の下端・上端
# よろい戸の横線は約 7px おきに 2 本（標準軌の 6px を高さの比で拡げる。間隔を 2〜4px にすると、斜めの向きや 1/2 の縮小でれんが積み・市松に見える）
SLAT = 6 / (V.PX_PER_M_Z * V.RAIL_HEIGHT_SCALE) * KUP   # 1.00m
SLIT = SLAT * 0.53            # 暗い横線の太さ（約 3.8px。0.53m）
FAN_BOX = (-15.85, -12.15)    # 屋根の放熱器の箱（後ろ寄り）
FANS = (-14.95, -13.05)       # 放熱器のファン
EXH_X = -7.05                 # 排気筒の真ん中（機関室の中ほどの前寄り）
SEAMS = (-5.2, -9.3, -11.6)   # 機関室の上面の継ぎ目
SOOT = (EXH_X, 2.8, 1.35, 0.5)   # 排気筒のまわりの煤（真ん中・前後の半径・左右の半径・濃さ）
VENT_X = -10.45               # 機関室の上の丸い通風器
CAB_VENT_X = -2.07            # 運転室の上の丸い通風器
TANK = (-6.6, -9.95)          # 床下のタンク（台車の間）


def materials():
    """標準軌のディーゼル機関車 2 形と同じ値（車体は会社の色1、帯は淡い灰、屋根は中くらいの灰）"""
    m = {}
    m["body"] = mat("wloco2_body", PLAYER_UNDER, rough=0.42, spec=0.6)   # 車体は会社の色1 の面（末尾の player_paint で面の向きごとの段に替える。ここの色は下に描く灰。#818）
    m["body_d"] = mat("wloco2_body_d", PLAYER_UNDER, rough=0.5)   # 戸・点検扉（会社の色1 の、車体より 2 段下の面。#818）
    m["slat"] = mat("wloco2_slat", PLAYER_UNDER, rough=0.5)  # よろい戸の面。どの向きの面も同じ段にする（面の向きで段が違うと縦の点々に見えた。#818）
    m["grey"] = mat("wloco2_grey", (0.42, 0.43, 0.42), rough=0.5, spec=0.5, noise=(3.0, 0.04))   # 2 色目（帯）
    m["roof"] = roof_mat("wloco2_roof")                                              # 運転室の屋根
    m["hoodroof"] = roof_mat("wloco2_hoodroof", seams=SEAMS, soot=(SOOT,), origin=(-L + XE + CAB_BACK - 0.01) / 2)   # 機関室の上面（継ぎ目と煤つき）
    m["vent"] = mat("wloco2_vent", VENT, rough=0.6, spec=0.3)                       # 丸い通風器
    m["fanbox"] = mat("wloco2_fanbox", FANBOX, rough=0.6, spec=0.3)                 # 放熱器の箱
    m["slot"] = mat("wloco2_slot", SLOT, rough=0.7)                                  # ファン
    m["slit"] = mat("wloco2_slit", PLAYER_UNDER, rough=0.5)                          # よろい戸の暗い横線（会社の色1 の、車体より 2 段下）
    m["bar"] = keep_color(mat("wloco2_bar", (0.50, 0.51, 0.52), rough=0.5))          # 手すり（淡い灰。会社の色に食われないように）
    m["gear"] = mat("wloco2_gear", (0.17, 0.172, 0.177), rough=0.6)                 # 床下の燃料タンク
    m["deck"] = mat("wloco2_deck", (0.10, 0.10, 0.105), rough=0.6, noise=(4.0, 0.06), bump=(60, 0.08))   # 歩み板の上面
    m["glass"] = mat("wloco2_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["eave"] = mat("wloco2_eave", (0.10, 0.045, 0.03), rough=0.7)   # 屋根の縁の暗い帯（決まった暗い色。会社の色に塗り替えても変わらない。#799）
    m["dark"] = mat("wloco2_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["beam"] = mat("wloco2_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))
    m["steel"] = mat("wloco2_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["rail"] = mat("wloco2_rail", (0.55, 0.56, 0.58), rough=0.4, metal=0.8)
    m["lamp"] = mat("wloco2_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)                # 前照灯（淡い面。光る方は lit）
    m["plate"] = mat("wloco2_plate", (0.26, 0.26, 0.25), rough=0.45, metal=0.5)             # 数字板（暗い銀）
    m["frame"] = mat("wloco2_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("wloco2_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["tank"] = mat("wloco2_tank", (0.05, 0.05, 0.055), rough=0.6)
    return m


def lit(m):
    """夜に灯る灯（tools/lights.py。#963）。元の材質も残し、光らせる部品だけに *_lit を使う。
    尾灯は元の形に無かったので、光る面だけを後ろの端に足す。"""
    tail = mat("wloco2_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)
    return dict(m, lamp_lit=light_mat(m["lamp"], "lamp"), tail_lit=light_mat(tail, "tail"))


def _front_face(P, m, x_face, sgn, tag, half, windows):
    """端の面（運転室の前面か機関室の後面）の飾り。標準軌の値を、横は KY、高さは zf で写す。面から 0.03m までしか出さない"""
    def xr(a, b):
        return (x_face + a, x_face + b) if sgn > 0 else (x_face - b, x_face - a)

    if windows:   # 運転室の前面窓 2 枚
        for sy in (-1, 1):
            xa, xb = xr(-0.02, 0.02)   # 前の面はガラス（0.03）より 1cm 内（#799）
            box(f"ws{tag}{sy}", xa, xb, sy * 0.52 * KY - 0.45 * KY, sy * 0.52 * KY + 0.45 * KY, zf(2.2), zf(3.15), m["dark"], bevel=0.03, parent=P)
            xa, xb = xr(-0.01, 0.03)
            box(f"wsg{tag}{sy}", xa, xb, sy * 0.52 * KY - 0.4 * KY, sy * 0.52 * KY + 0.4 * KY, zf(2.27), zf(3.08), m["glass"], parent=P)
    # 前照灯 2 つ（暗い囲い + 淡い面）と数字板
    lx = min(0.72 * KY, half - 0.3 * KY)
    for sy in (-1, 1):
        xa, xb = xr(-0.02, 0.02)   # 前の面は灯り（0.03）より 1cm 内（同じ平面で近づけない。#799）
        box(f"hlh{tag}{sy}", xa, xb, sy * lx - 0.24 * KY, sy * lx + 0.24 * KY, zf(1.68), zf(2.08), m["dark"], bevel=0.03, parent=P)
        xa, xb = xr(0.0, 0.03)
        box(f"hl{tag}{sy}", xa, xb, sy * lx - 0.15 * KY, sy * lx + 0.15 * KY, zf(1.76), zf(2.0), m["lamp_lit"] if sgn > 0 else m["lamp"], bevel=0.03, parent=P)
        if sgn < 0:   # 尾灯 2 つ（裾の淡い灰の帯の左右。後ろの端だけ。約 2px 角。#963）
            xa, xb = xr(-0.01, 0.03)
            box(f"tl{tag}{sy}", xa, xb, sy * lx - 0.13 * KY, sy * lx + 0.13 * KY, zf(1.28), zf(1.54), m["tail_lit"], parent=P)
    xa, xb = xr(-0.02, 0.03)
    if windows:
        box(f"np{tag}", xa, xb, -0.3 * KY, 0.3 * KY, zf(1.7), zf(2.06), m["plate"], parent=P)
    else:   # 機関室の後面: 数字板は灯りの上
        box(f"np{tag}", xa, xb, -0.3 * KY, 0.3 * KY, zf(2.5), zf(2.86), m["plate"], parent=P)


def _roof(P, m):
    """屋根の上の物: 後ろに暗いファン 2 つの放熱器の箱、排気筒、丸い通風器 2 つ（機関室と運転室）。継ぎ目と煤は材質。標準軌と同じ作り"""
    fan_box(P, L, FAN_BOX[0], FAN_BOX[1], 0.9, H, FANS, 0.75, m["fanbox"], m["slot"])
    xa, xb = hold(L, EXH_X - 0.29, EXH_X + 0.29)
    box("exh", xa, xb, -0.25, 0.25, H - 0.02, H + 0.35 * KUP, m["dark"], parent=P)
    disc(P, L, "vent", VENT_X, 0.4 * KLOW, H - 0.04, H + 0.16, m["vent"])
    disc(P, L, "cabvent", CAB_VENT_X, 0.42 * KLOW, H - 0.08, H + 0.12, m["vent"])


def _louvre(P, m, s, eh, tag, x0, x1):
    """よろい戸 1 枚: 車体の 1 段下の面に、もう 1 段暗い太い横線 2 本（面から前へ出して、同じ面で重ねない）。"""
    x0, x1 = hold(L, x0, x1)
    ya, yb = side_y(s, eh, 0.0, 0.03)
    box(f"lv{tag}{s}", x0, x1, ya, yb, LOUVRE_Z[0], LOUVRE_Z[1], m["slat"], parent=P)
    ya, yb = side_y(s, eh, 0.02, 0.045)
    for k in (-1, 1):
        z = sum(LOUVRE_Z) / 2 + k * SLAT / 2
        box(f"ls{tag}{s}{k}", x0 + 0.15, x1 - 0.15, ya, yb, z - SLIT / 2, z + SLIT / 2, m["slit"], parent=P)


def _hood_side(P, m, s, eh):
    """機関室の側面: よろい戸 3 枚（後ろの 1 枚は放熱器）と、その間の点検の戸 1 枚。床下は燃料タンクの手前の面。"""
    for i, (x0, x1) in enumerate(LOUVRES):
        _louvre(P, m, s, eh, i, x0, x1)
    xa, xb = hold(L, *DOOR)
    ya, yb = side_y(s, eh, 0.0, 0.03)
    box(f"hd{s}", xa, xb, ya, yb, BAND[1] + 0.03, zf(3.1), m["body_d"], parent=P)
    ya, yb = side_y(s, HW, -0.3 * KY, -0.06 * KY)
    box(f"fuel{s}", TANK[1] + 0.2, TANK[0] - 0.2, ya, yb, zf(0.36), zf(0.84), m["gear"], bevel=0.06, parent=P)


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("wloco2", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = lit(materials())

    # 台枠（全幅）・歩み板（上面は暗い灰の板）・歩み板の縁の淡い灰の帯（2 色目。両端にも回す）
    box("frame", -L + 0.1, -0.1, -HW + 0.12, HW - 0.12, zf(0.85), zf(1.05), m["frame"], parent=P)
    box("sill", -L + 0.15, -0.15, -HW, HW, zf(1.05), DECK - 0.03, m["grey"], bevel=0.02, parent=P)
    box("deck", -L + 0.17, -0.17, -HW + 0.02, HW - 0.02, DECK - 0.04, DECK, m["deck"], parent=P)
    box("tank", TANK[1], TANK[0], -0.8 * KY, 0.8 * KY, zf(0.35), zf(0.85), m["tank"], bevel=0.08, parent=P)

    # 運転室（全幅・全高）と屋根（中くらいの灰。上面が H で、前の角が決まりの箱の角に来る）
    box("cab", CAB_BACK, -XE - 0.02, -HW + 0.07, HW - 0.07, DECK - 0.02, H - 0.1, m["body"], bevel=0.08, seg=3, parent=P)   # 屋根の面より 2cm 内（前と両脇。同じ平面で重ねない。#799）
    # 屋根の縁の暗い帯（高さ 0.16m ≒ 1px。屋根の下の縁の 1 画素）。以前は運転室と屋根の同じ面が重なって偶然出ていた暗い線を、帯として明示する（#799）。
    # 外の面は屋根の面より 1cm 外（窓などの飾りと同じ 0.03m 以内。どの面とも同じ平面にならない）。色は決まった暗い色（会社の色に塗り替えても変わらない）
    box("eave", CAB_BACK + 0.02, -XE + 0.01, -HW + 0.04, HW - 0.04, H - 0.32, H - 0.16, m["eave"], parent=P)
    box("cabroof", CAB_BACK - 0.005, -XE, -HW + 0.05, HW - 0.05, H - 0.32, H, m["roof"], bevel=0.04, parent=P)
    # 機関室（幅を絞る。高さは H のまま、後ろの端まで）と上面の中くらいの灰の板
    box("hood", -L + XE, CAB_BACK + 0.05, -HHW, HHW, DECK - 0.02, H - 0.1, m["body"], bevel=0.06, seg=3, parent=P)
    box("hoodtop", -L + XE, CAB_BACK - 0.01, -HHW, HHW, H - 0.2, H, m["hoodroof"], bevel=0.05, parent=P)
    # 車体の裾の淡い灰の帯（運転室と機関室を 1 つずつ巻く箱。面から 0.02m だけ出し、同じ面に重ねない）
    box("cabband", CAB_BACK + 0.01, -XE + 0.02, -HW + 0.03, HW - 0.03, BAND[0], BAND[1], m["grey"], bevel=0.02, parent=P)
    box("hoodband", -L + XE - 0.02, CAB_BACK + 0.03, -HHW - 0.02, HHW + 0.02, BAND[0], BAND[1], m["grey"], bevel=0.02, parent=P)
    _roof(P, m)

    for s in (-1, 1):
        e = HW - 0.06       # 運転室の側窓・戸を置く面（標準軌は HW − 0.04。ガラスの出 0.05m を足しても、描く半幅が上限 1.95m を超えないよう 0.02m 内へ）
        eh = HHW + 0.01     # 機関室の側面
        # 運転室の側窓 2 枚（前寄りの大きい窓と、後ろ寄りの戸の窓）。標準軌の位置を運転室の長さの比（3.75 / 3.1）で写す
        kc = (-CAB_BACK - XE) / 3.1
        for cx, half in ((-XE - 0.95 * kc, 0.6 * kc), (-XE - 2.4 * kc, 0.35 * kc)):
            y0, y1 = side_y(s, e, -0.02, 0.04)
            box(f"cw{s}{cx}", cx - half, cx + half, y0, y1, zf(2.15), zf(3.1), m["dark"], bevel=0.03, parent=P)
            ya, yb = side_y(s, e, -0.02, 0.05)
            box(f"cwg{s}{cx}", cx - half + 0.07, cx + half - 0.07, ya, yb, zf(2.22), zf(3.03), m["glass"], parent=P)
        # 運転室の戸（後ろ寄りの窓の下まで。少し暗い面）
        dx = -XE - 2.4 * kc
        ya, yb = side_y(s, e, 0.0, 0.03)
        box(f"cdo{s}", dx - 0.42 * kc, dx + 0.42 * kc, ya, yb, BAND[1] + 0.03, zf(2.1), m["body_d"], parent=P)
        _hood_side(P, m, s, eh)
        # 運転室の戸の両脇の縦の手すり（約 1px。車体の前なので、縮めても点線にならない）
        for gx in (-2.38, -3.74):
            ya, yb = side_y(s, e, 0.0, 0.05)
            box(f"grab{s}{gx}", gx - 0.08, gx + 0.08, ya, yb, zf(1.75), zf(2.95), m["bar"], parent=P)
        # 台車: 灰の側枠と軸箱 2 つ、車輪 2 軸（鋼の輪 + 暗いハブ）。横の位置は標準軌の値を KY で写す
        for bx in BOGIE_X:
            yb0, yb1 = side_y(s, HW, -0.22 * KY, -0.06 * KY)
            box(f"sf{s}{bx}", bx - HALF_WB - 0.45 * KLOW, bx + HALF_WB + 0.45 * KLOW, yb0, yb1, zf(0.6), zf(0.98), m["bogie"], bevel=0.05, parent=P)
            for k in (-HALF_WB, HALF_WB):
                yb0, yb1 = side_y(s, HW, -0.12 * KY, -0.05 * KY)
                box(f"ab{s}{bx}{k}", bx + k - 0.24 * KLOW, bx + k + 0.24 * KLOW, yb0, yb1, zf(0.35), zf(0.72), m["bogie"], bevel=0.03, parent=P)
                cyl(f"wh{s}{bx}{k}", bx + k, s * (HW - 0.45 * KY), WHEEL_R, WHEEL_R, 0.14 * KY, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{s}{bx}{k}", bx + k, s * (HW - 0.37 * KY), WHEEL_R, 0.28 * KLOW, 0.04, "y", m["dark"], verts=16, parent=P)
            # 台車の中ほどの、灰のばね箱（2 軸台車の目印）
            yb0, yb1 = side_y(s, HW, -0.2 * KY, -0.04 * KY)
            box(f"sp{s}{bx}", bx - 0.35 * KLOW, bx + 0.35 * KLOW, yb0, yb1, zf(0.45), zf(0.9), m["bogie"], bevel=0.04, parent=P)
        # 両端のステップ（台枠の下。踏み板だけ明るく）
        for sx in (-0.5, -L + 0.5):
            ya0, ya1 = side_y(s, HW, -0.3 * KY, -0.04 * KY)
            box(f"stepf{s}{sx}", sx - 0.25 * KLOW, sx + 0.25 * KLOW, ya0, ya1, zf(0.72), zf(0.86), m["frame"], parent=P)
            box(f"stept{s}{sx}", sx - 0.25 * KLOW + 0.01, sx + 0.25 * KLOW - 0.01, ya0 + 0.01, ya1 + 0.02, zf(0.72), zf(0.77), m["rail"], parent=P)

    # 運転室の後ろの面（機関室の両脇に出る所）: 歩み板へ出る戸（暗い面）
    for s in (-1, 1):
        yc = s * (HHW + (HW - 0.05 - HHW) / 2)
        box(f"cbd{s}", CAB_BACK - 0.03, CAB_BACK + 0.01, yc - 0.12, yc + 0.12, zf(1.3), zf(2.9), m["body_d"], parent=P)

    # 前面（運転室）と後面（機関室）の飾り
    _front_face(P, m, -XE, 1, "f", HW - 0.05, True)
    _front_face(P, m, -L + XE, -1, "r", HHW, False)

    # 両端の緩衝梁（暗い灰）と連結器
    for end, sgn in ((-XE, 1), (-L + XE, -1)):
        def xr(a, b):
            return (end + a, end + b) if sgn > 0 else (end - b, end - a)

        xa, xb = xr(-0.3, XE - 0.03)
        box(f"beam{end}", xa, xb, -HW + 0.02, HW - 0.02, zf(0.8), zf(1.04), m["beam"], bevel=0.04, parent=P)
        xa, xb = xr(XE - 0.09, XE - 0.01)
        box(f"cph{end}", xa, xb, -0.28 * KY, 0.28 * KY, zf(0.84), zf(1.0), m["dark"], bevel=0.01, parent=P)
    gap.trim_ends(P, L)   # 連結のすき間（#818）。車体を前後で GAP_TRIM_M ずつ短くする
    gap.trim_rear(P, L, ("hood", "hoodtop", "hoodband"))   # 機関室は後ろの端だけに届くので、後ろの端を縮める
    player_paint(P, {m["body"]: 0, m["body_d"]: -2}, end_cap=(H - 0.47, m["roof"]))
    player_paint(P, {m["slat"]: -1, m["slit"]: -2}, steps={c: 4 for c in FACE_STEPS})   # よろい戸は向きによらず同じ段（面の向きで段が違うと点々に見える）
    return P
