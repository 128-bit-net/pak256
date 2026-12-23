"""電車（世代 1）の電動車（pak256_emu）と付随車（pak256_emu_trailer）が共有する車体の部品（#714）。MIT License。

1950 年代の 20m 級の通勤形の電車。電動車と付随車は同じ作り（車体の断面・窓・戸・台車）で、形は全部この `build_car` で作り、
2 つのモデル（emu.py・emu_trailer.py）は大きさの定数と呼び出しだけを持つ。
- 色: 車体の側面と前面（妻）は会社の色1（#814。段は面の向きで前 5・側 4・後ろ 3、戸は 2 段下、機器の面は 1 段下。
  common.player_paint。下に描く色は灰）。窓の下の白の帯・屋根のやや濃い灰・床下の暗い灰は決まった色。#714 の見本の車体は淡い水色だった。
- 形: 客車 2 形と同じ丸い屋根（超楕円）。両側面に両開きの戸 3 つ、戸の間に等間隔の窓。
  電動車は両端に運転台（前面に大きな窓 2 枚・前照灯と尾灯・数字板）と、運転台の後ろに窓の無い機器の面（よろい戸）。前後同形。
  屋根の真ん中にパンタグラフ 1 つ（菱形の枠 + 集電舟。今の電気機関車の PIL の絵と同じ高さ。台（碍子）を高くして先を合わせる）。
  付随車は両端が妻（幌・貫通戸・緩衝梁・連結器。客車 2 形と同じ作り）。
外接枠: 車体は今の客車と同じ箱（全長 × 全幅 × 床〜屋根 3.6m）、電動車はそれにパンタグラフの箱（集電舟の上 PANTO_TOP）を足した外接
（電気機関車の検査と同じ考え。tools/test_vehicle_rail.py の check_sheet の style: electric）。
夜の灯り（#963。docs/player-color.md「夜と灯りの色」）: 客室の側窓（上の端の WIN_EDGE は元のガラス）と、前の端の前照灯・後ろの端の尾灯だけを光らせる。
  前面・運転台の側窓・乗務員の戸・乗降口の窓は光らせない。
連結のすき間（#814）: 車体を前後で gap.GAP_TRIM_M ずつ短く描く（gap.trim_ends。連結器の頭は端に残す）。L（length × 1.65m）は変えない。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import gap
import litwin
from common import PLAYER_UNDER, box, cyl, light_mat, mat, pivot, player_paint
from vehicle_parts import extrude_roof, mirror, pantograph, roof_profile, side_y

import vehicles as V

# 大きさ（今の客車・気動車と同じ。docs/standards.md の 4 章の「気動車・付随車」の行。各モデルにも同じ値を書く）
REAL_LENGTH_M = 20.0
WIDTH_M = 2.8
FLOOR_M = 0.9
BOGIE_WIDTH_M = 2.2

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 本体の並べる間隔 19.8m（length × 1.65m）。車体は trim_ends で前後を GAP_TRIM_M ずつ短くする
HW = WIDTH_M / 2
ROOF_TOP = 3.6        # 屋根の頂（客車 2 形の H と同じ。決まりの車体の箱の上の面）
H = ROOF_TOP
BODY_Z = 1.0          # 車体の側面の下端
ROOF_D = 0.45         # 屋根の高さ（肩から頂まで。客車 2 形と同じ）
ROOF_N = 4.0          # 屋根の断面の超楕円の指数（客車 2 形と同じ）
EAVE = H - ROOF_D
BAND = (1.45, 1.85)   # 窓の下の白の帯（0.4m ≒ 3px。客車 2 形の帯と同じ高さ）
WIN_Z = (2.05, 2.95)  # 側窓の下端・上端（客車 2 形と同じ）
WIN_EDGE = 0.10       # 光る窓の上の端に残す、元のガラスの高さ（絵で約 1px。昼に灰色一色で平らに見えないように。#963）
DOOR_W = 1.1          # 乗降口（両開き）の幅
DOOR_C = (-3.65, -L / 2, -L + 3.65)   # 乗降口の中心（前から。前後対称）
# 側窓 (x0, x1)（前の半分。後ろの半分は前後対称に写す）。柱は 0.4〜0.6m（2〜4px）でモアレを出さない
WIN_MID = ((-4.6, -5.65), (-6.25, -7.3), (-7.9, -8.95))   # 戸 1 と真ん中の戸の間（電動車・付随車で同じ）
WIN_END = ((-0.6, -1.5), (-1.9, -2.8))                    # 付随車の端と戸 1 の間
CAB_WIN = (-0.45, -1.1)        # 電動車の運転台の側窓
CREW_DOOR = (-1.25, -1.85)     # 電動車の乗務員の戸
EQUIP = (-2.05, -2.9)          # 電動車の機器の面（窓の無い、よろい戸の面）
BOGIE_FRONT = -1.5 * V.M_PER_UNIT
WHEEL_R = 0.43
HALF_WB = 1.2         # 2 軸台車の軸距の半分（軸距 2.4m）
BOGIE_X = (BOGIE_FRONT - 0.1 - HALF_WB, -L - (BOGIE_FRONT - 0.1 - HALF_WB))   # 台車の箱の中（前後対称）
WHEEL_Y = 0.9
WHEEL_T = 0.16
FRAME_Y = (0.99, 1.12)
PANTO_X = -L / 2      # パンタグラフの位置。屋根の真ん中（前後同形。形と値は vehicle_parts.py の pantograph）
PANTO_TOP = 5.08      # 集電舟の上（電動車の外接枠の上。今の電気機関車の ELEC_TOP と同じ）
PLAYER_DOOR_SHIFT = -2     # 戸の会社の色の段（車体の段からのずらし。docs/player-color.md の決定）
PLAYER_END_CAP_M = 0.15   # 妻・前面の、肩（EAVE）から下のこの幅を会社の色にせず屋根の色にする（連結の継ぎ目で、すき間から会社の色の点線がのぞかないように。#814）
PLAYER_LOUVER_SHIFT = -1   # 電動車の機器の面（よろい戸。羽根も同じ段）の段


def windows(motor):
    """側窓の (x0, x1)（x0 > x1）の並び"""
    return mirror(WIN_MID + (() if motor else WIN_END), L)


def materials():
    m = {}
    # 車体・戸・機器の面は会社の色1 の面（build_car の終わりの player_paint で面の向きごとの段に替える）。ここの色は下に描く灰
    m["body"] = mat("emu_body", PLAYER_UNDER, rough=0.45, spec=0.5)
    m["body_d"] = mat("emu_body_d", PLAYER_UNDER, rough=0.45, spec=0.5)   # 戸（車体の 2 段下。#714 では車体より 6 割暗い水色）
    m["louver"] = mat("emu_louver", PLAYER_UNDER, rough=0.45, spec=0.5)   # 機器の面（車体の 1 段下。#714 では車体より 1 割強暗い水色）
    m["band"] = mat("emu_band", (0.90, 0.91, 0.89), rough=0.42, spec=0.5, noise=(2.5, 0.03))   # 白に近い帯
    m["roof"] = mat("emu_roof", (0.20, 0.205, 0.21), rough=0.6, noise=(3.0, 0.05), bump=(60, 0.05))
    m["vent"] = mat("emu_vent", (0.32, 0.33, 0.335), rough=0.55, noise=(4.0, 0.05))
    m["glass"] = mat("emu_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["dark"] = mat("emu_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["bellows"] = mat("emu_bellows", (0.035, 0.035, 0.04), rough=0.8, bump=(40, 0.2))
    m["beam"] = mat("emu_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))
    m["steel"] = mat("emu_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["lamp"] = mat("emu_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)        # 前照灯（淡い面。光る方は lit）
    m["tail"] = mat("emu_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)        # 尾灯（暗い赤。光る方は lit）
    m["plate"] = mat("emu_plate", (0.26, 0.26, 0.25), rough=0.45, metal=0.5)     # 数字板（暗い銀）
    m["frame"] = mat("emu_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("emu_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["tank"] = mat("emu_tank", (0.05, 0.05, 0.055), rough=0.6)
    m["panto"] = mat("emu_panto", (0.04, 0.042, 0.05), rough=0.5, metal=0.4)    # パンタグラフ（暗い灰。機関車の (52,54,60)）
    m["insul"] = mat("emu_insul", (0.42, 0.40, 0.36), rough=0.4, spec=0.5)      # 碍子（淡い灰）
    return m


def lit(m):
    """夜に灯る窓と灯（tools/lights.py。#963）。元の材質も残し、光らせる部品だけに *_lit・window を使う。"""
    return dict(m, window=light_mat(m["glass"], "window"), lamp_lit=light_mat(m["lamp"], "lamp"), tail_lit=light_mat(m["tail"], "tail"))


def cab_face(P, m, x_face, sgn, tag):
    """運転台の前面（x_face は面の x、sgn は外の向き）: 大きな窓 2 枚・前照灯と尾灯（暗い囲いの中）・数字板（帯の上）。
    飾りは面から 0.03m までしか出さない（ディーゼル機関車 2 形と同じ。真横の向きで端に縦の筋を出さない）。
    前の端（sgn > 0）は前照灯だけ、後ろの端は尾灯だけを光らせる（#963）"""
    lamp, tail = (m["lamp_lit"], m["tail"]) if sgn > 0 else (m["lamp"], m["tail_lit"])

    def xr(a, b):
        return (x_face + a, x_face + b) if sgn > 0 else (x_face - b, x_face - a)

    for sy in (-1, 1):
        xa, xb = xr(-0.02, 0.025)
        box(f"fw{tag}{sy}", xa, xb, sy * 0.62 - 0.48, sy * 0.62 + 0.48, 2.12, 3.05, m["dark"], bevel=0.03, parent=P)
        xa, xb = xr(-0.01, 0.03)
        box(f"fwg{tag}{sy}", xa, xb, sy * 0.62 - 0.42, sy * 0.62 + 0.42, 2.18, 2.99, m["glass"], parent=P)
        xa, xb = xr(-0.02, 0.025)
        box(f"hlh{tag}{sy}", xa, xb, sy * 0.95 - 0.27, sy * 0.95 + 0.27, 1.06, 1.42, m["dark"], bevel=0.03, parent=P)
        xa, xb = xr(0.0, 0.03)
        box(f"hl{tag}{sy}", xa, xb, sy * 1.05 - 0.13, sy * 1.05 + 0.13, 1.12, 1.36, lamp, bevel=0.03, parent=P)
        # 尾灯は、縮めても画素の過半を占めるように 0.16 × 0.20m から少し広げた（#963）
        box(f"tl{tag}{sy}", xa, xb, sy * 0.8 - 0.11, sy * 0.8 + 0.11, 1.11, 1.37, tail, parent=P)
    xa, xb = xr(-0.02, 0.035)
    box(f"np{tag}", xa, xb, -0.28, 0.28, 1.5, 1.8, m["plate"], parent=P)


def build_car(variant, motor):
    """1 方向（variant）の車両を作る。motor=True が電動車、False が付随車。"""
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("emu", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = lit(materials())
    xe = 0.2 if motor else 0.25   # 端の面（運転台の前面か妻）の、車両の端から内側への距離
    if motor:   # 屋根の通風器（中心線。パンタグラフの前後を空ける）
        vents = (-3.0, -5.0, -7.0, -12.8, -14.8, -16.8)
    else:
        vents = tuple(-3.0 - i * (L - 6.0) / 7 for i in range(8))

    # 台枠（暗い）と床下の機器箱（台車の間）
    box("frame", -L + 0.1, -0.1, -HW + 0.12, HW - 0.12, 0.85, BODY_Z + 0.02, m["frame"], parent=P)
    if motor:   # 制御器・抵抗器の大きな箱
        box("ctrl", -4.6, -8.9, -1.0, 1.0, 0.42, 0.85, m["tank"], bevel=0.06, parent=P)
        box("resist", -10.9, -15.2, -0.95, 0.95, 0.45, 0.85, m["bogie"], bevel=0.05, parent=P)
    else:
        box("tank", -7.0, -12.8, -0.95, 0.95, 0.45, 0.85, m["tank"], bevel=0.06, parent=P)
        box("tank2", -14.0, -15.0, -0.7, 0.7, 0.5, 0.85, m["tank"], bevel=0.05, parent=P)
        box("tank3", -4.8, -5.8, -0.7, 0.7, 0.5, 0.85, m["tank"], bevel=0.05, parent=P)

    # 車体と丸い屋根（頂が ROOF_TOP）、窓の下の白の帯（1 周巻く箱。面から 0.015m 出す）
    box("body", -L + xe, -xe, -HW, HW, BODY_Z, EAVE + 0.01, m["body"], bevel=0.05, seg=3, parent=P)
    extrude_roof("roof", roof_profile(HW, EAVE, ROOF_D, ROOF_N), -L + xe - 0.01, -xe + 0.01, m["roof"], P)
    box("band", -L + xe - 0.015, -xe + 0.015, -HW - 0.015, HW + 0.015, BAND[0], BAND[1], m["band"], parent=P)
    for i, vx in enumerate(vents):
        box(f"vent{i}", vx - 0.28, vx + 0.28, -0.2, 0.2, H - 0.04, H + 0.16, m["vent"], bevel=0.07, seg=3, parent=P)
    if motor:
        pantograph(P, m, PANTO_X, PANTO_TOP)

    for s in (-1, 1):
        e = HW
        cabin = windows(motor)   # 客室の窓（夜に灯る。運転台の側窓は灯らない）
        wins = cabin + (mirror((CAB_WIN,), L) if motor else ())
        for k, (x1, x0) in enumerate(wins):   # (前の端, 後の端) → x0 < x1
            y0, y1 = side_y(s, e, -0.03, 0.02)
            box(f"w{s}{k}", x0, x1, y0, y1, WIN_Z[0], WIN_Z[1], m["dark"], bevel=0.03, parent=P)
            ya, yb = side_y(s, e, -0.03, 0.025)
            z0, z1 = WIN_Z[0] + (0.03 if k < len(cabin) else 0.06), WIN_Z[1] - 0.05
            if k < len(cabin):
                box(f"wg{s}{k}", x0 + 0.06, x1 - 0.06, ya, yb, z0, z1 - WIN_EDGE, m["window"], parent=P)
                z0 = z1 - WIN_EDGE
            box(f"we{s}{k}", x0 + 0.06, x1 - 0.06, ya, yb, z0, z1, m["glass"], parent=P)
        # 乗降口（両開き。車体より暗い面 + 戸の窓 2 枚）。戸の面は帯より 0.015m 外に出して帯を戸で切る（帯が戸の上を通ると、
        # 水色の上では戸の面が 1px しか見えず、戸の窓 2 枚が小窓に見えた）
        for k, dc in enumerate(DOOR_C):
            xa, xb = dc - DOOR_W / 2, dc + DOOR_W / 2
            ya, yb = side_y(s, e, 0.0, 0.03)
            box(f"door{s}{k}", xa, xb, ya, yb, BODY_Z + 0.03, WIN_Z[1], m["body_d"], parent=P)
            ya, yb = side_y(s, e, -0.02, 0.04)
            for j, (u0, u1) in enumerate(((xa + 0.16, dc - 0.09), (dc + 0.09, xb - 0.16))):
                box(f"dwin{s}{k}{j}", u0, u1, ya, yb, 2.15, 2.85, m["glass"], parent=P)
        if motor:
            for tag, (c0, c1) in (("f", CREW_DOOR), ("r", (-L - CREW_DOOR[1], -L - CREW_DOOR[0]))):
                xa, xb = min(c0, c1), max(c0, c1)
                ya, yb = side_y(s, e, 0.0, 0.03)
                box(f"crew{s}{tag}", xa, xb, ya, yb, BODY_Z + 0.03, WIN_Z[1], m["body_d"], parent=P)
                ya, yb = side_y(s, e, -0.02, 0.04)
                box(f"crewin{s}{tag}", xa + 0.12, xb - 0.12, ya, yb, 2.15, 2.85, m["glass"], parent=P)
            # 機器の面（車体より暗い面に、羽根 3 枚を 0.3m おき。ディーゼル機関車の通風口と同じ作り）。羽根も面と同じ材質にする:
            # 会社の色は描いた陰でなく段の番号で塗るので、羽根を車体の段（側 4）にすると面（段 3）と 1px ずつの縞になり、点々に見えた（#814）。
            # 同じ材質なら機器の面は 1 段暗い会社の色の 1 枚の四角になる（形は残す）
            for tag, (c0, c1) in (("f", EQUIP), ("r", (-L - EQUIP[1], -L - EQUIP[0]))):
                xa, xb = min(c0, c1), max(c0, c1)
                ya, yb = side_y(s, e, 0.0, 0.01)
                box(f"eq{s}{tag}", xa, xb, ya, yb, 2.0, 2.95, m["louver"], parent=P)
                for j in range(3):
                    z = 2.12 + j * 0.3
                    ya, yb = side_y(s, e, 0.01, 0.03)
                    box(f"eqs{s}{tag}{j}", xa + 0.05, xb - 0.05, ya, yb, z, z + 0.1, m["louver"], parent=P)
        # 台車（客車 2 形と同じ）
        for bx in BOGIE_X:
            yb0, yb1 = (FRAME_Y[0], FRAME_Y[1]) if s > 0 else (-FRAME_Y[1], -FRAME_Y[0])
            box(f"sf{s}{bx}", bx - HALF_WB - 0.4, bx + HALF_WB + 0.4, yb0, yb1, 0.5, 0.88, m["bogie"], bevel=0.05, parent=P)
            for k in (-HALF_WB, HALF_WB):
                ya, yb = (FRAME_Y[1] - 0.02, FRAME_Y[1] + 0.02) if s > 0 else (-FRAME_Y[1] - 0.02, -FRAME_Y[1] + 0.02)
                box(f"ab{s}{bx}{k}", bx + k - 0.22, bx + k + 0.22, ya, yb, 0.3, 0.62, m["bogie"], bevel=0.03, parent=P)
                cyl(f"wh{s}{bx}{k}", bx + k, s * WHEEL_Y, WHEEL_R, WHEEL_R, WHEEL_T, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{s}{bx}{k}", bx + k, s * (WHEEL_Y + WHEEL_T / 2 + 0.01), WHEEL_R, 0.24, 0.03, "y", m["dark"], verts=16, parent=P)
            ya, yb = (FRAME_Y[1] - 0.02, FRAME_Y[1] + 0.03) if s > 0 else (-FRAME_Y[1] - 0.03, -FRAME_Y[1] + 0.02)
            box(f"sp{s}{bx}", bx - 0.4, bx + 0.4, ya, yb, 0.42, 0.85, m["bogie"], bevel=0.04, parent=P)

    # 両端（前後同形）: 電動車は運転台の前面、付随車は妻（貫通戸・幌）。どちらも緩衝梁・連結器
    for end, sgn in ((-xe, 1), (-L + xe, -1)):
        def xr(a, b, end=end, sgn=sgn):
            return (end + a, end + b) if sgn > 0 else (end - b, end - a)

        if motor:
            cab_face(P, m, end, sgn, "f" if sgn > 0 else "r")
        else:
            xa, xb = xr(-0.02, 0.02)
            box(f"gdoor{end}", xa, xb, -0.42, 0.42, BODY_Z + 0.05, 2.95, m["dark"], parent=P)
            xa, xb = xr(0.0, xe - 0.04)
            box(f"bellows{end}", xa, xb, -0.55, 0.55, BODY_Z + 0.02, 3.0, m["bellows"], bevel=0.06, seg=2, parent=P)
        xa, xb = xr(-0.3, xe - 0.03)
        box(f"beam{end}", xa, xb, -HW + 0.02, HW - 0.02, 0.8, 1.04, m["beam"], bevel=0.04, parent=P)
        xa, xb = xr(xe - 0.09, xe - 0.01)
        box(f"cph{end}", xa, xb, -0.28, 0.28, 0.84, 1.0, m["dark"], bevel=0.01, parent=P)
    gap.trim_ends(P, L)
    litwin.align(P, edge=False)   # 光る面を向きごとに画素の境にそろえる（斜めの向きで窓の列ごとの高さがそろわず、角が欠けていた。#1012）
    player_paint(P, {m["body"]: 0, m["body_d"]: PLAYER_DOOR_SHIFT, m["louver"]: PLAYER_LOUVER_SHIFT}, end_cap=(EAVE - PLAYER_END_CAP_M, m["roof"]))
    return P
