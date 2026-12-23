"""跨座式モノレールの車両（pak256_monorail。#764）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
大きさ・裾・桁の切り欠きは objects/vehicle/monorail/draw_monorail.py の値と同じにする（同じ値をここにも書く）。色は、会社の色1 の面（窓の下）以外は前の仮の絵の系統で、描いた後の見え方に合わせた値。
- 淡い灰の車体の窓の下（床から窓の下端まで）を会社の色1（1 周。#820）、下は暗い灰の裾（地面まで下ろして AMI の跨座式の桁の側面を隠す）。
- 前後同形。両端に大きな前面ガラスと、会社の色の面の中に前照灯（暗い囲いの中の淡い面）。
- 夜の灯り（#963。docs/player-color.md「夜と灯りの色」）: 客室の側窓（上の端の WIN_EDGE は元のガラス。光る面は litwin.align で向きごとに画素の境へそろえる。#1012）と、前の端の前照灯・後ろの端の尾灯だけを光らせる。
  前面のガラスと乗降口の窓は光らせない。前照灯はもともと窓の下（編成の途中では隣の車両に隠れる高さ）なので移していない。
- 側面: 両端に乗降口（車体より暗い灰の面に窓。帯を戸で切る。電車 emu と同じ作り）、その間に側窓 5 枚（乗降口の分を詰めた）。
- 屋根に低い機器の箱 3 つ（屋根より暗い灰）。裾の側面に点検蓋 3 枚（暗い縁の中の、裾より少し明るい板）と板の継ぎ目 2 本、裾の下端に暗い影の帯（#1012）。
- 屋根は中くらいの灰で、丸い肩の断面を押し出した物（vehicle_parts.extrude_roof。長い屋根の明るさを端から端までそろえる）。板の継ぎ目 4 本（#1012）。
- 端の面の裾は、桁の通る所（前の仮の絵の 切り欠き と同じ幅・高さ）を空ける。裾の中の溝（桁の入る所）は「抜き」（holdout）の箱で埋め、
  切り欠きから見える所を透明にする（ゲームでは、そこに桁の絵が見える）。
- 桁の向こう側（カメラから見て奥）の裾は描かない（#806。far_side）。手前側は残す。端が正面を向く向き（se・nw）は両方残す。
- 会社の色の面は窓の下だけ（乗降口は窓の下の半分が色1 の 2 段下、上は灰。連結のすき間は gap.trim_ends）。線路の中心に描く（footprint centered=True）。車輪は地面より下げない（z = 0 が地面）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。親の拡大は (1, 幅の倍率, 高さの倍率)。
"""
import math

import bpy

import gap
import litwin
import vehicles as V
from common import PLAYER_UNDER, box, keep_color, light_mat, mat, pivot, player_paint
from road_vehicle_parts import lin
from vehicle_parts import extrude_roof, roof_profile, side_y

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（draw_monorail.py と同じ値）
REAL_LENGTH_M = 15.0
WIDTH_M = 3.0
HEIGHT_M = 5.0        # 裾の下端（地面）から屋根の頂まで
FLOOR_M = 2.0         # 客室の床の下面（裾の上端）。駅のホームと合わせてある
BEAM_WIDTH_M = 0.85 / 10 * V.M_PER_TILE   # AMI の桁の幅（描いた m。約 2.24m）
BEAM_TOP_M = 0.7 / 10 * V.M_PER_TILE      # AMI の桁の上面（描いた m。約 1.85m）

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 14.85m
HW = WIDTH_M / 2
NOTCH_HW = BEAM_WIDTH_M / V.RAIL_WIDTH_SCALE / 2    # 切り欠きの半幅（拡大前。前の仮の絵の 切り欠き と同じ）
NOTCH_TOP = BEAM_TOP_M / V.RAIL_HEIGHT_SCALE        # 切り欠きの上（拡大前）
XE = 0.03             # 車体の端の面の、車両の端から内側への距離（前面の飾りを端の内に収める）
BAND = (FLOOR_M, 3.2)   # 会社の色1 の面（床の上から窓の下まで。WIN_Z[0] と同じ）
ROOF_D = 0.30         # 屋根の肩から頂（外接の上端を決まりの ±2px に収める丸み）
ROOF_N = 5.0          # 屋根の断面の超楕円の指数
EAVE = HEIGHT_M - ROOF_D
SIDE = HW + 0.015     # 側面（車体・屋根の肩・裾）の外の面。帯と同じ面に出す（端の向き（se・nw）で、帯・裾より車体・屋根が 1px 細い段を出さない）
SIDE_WINDOWS = 5
WIN_Z = (3.2, 4.4)    # 側窓（前の仮の絵と同じ高さ）
WIN_EDGE = 0.073      # 光る窓の上の端に残す、元のガラスの高さ（昼に灰色一色で平らに見えないように。光る面の上端が画素の境に来る値。0.12 では端が画素の 2/3 で、四隅が画素の 4/9 になって光らず、夜に角の欠けた窓になる。#963）
DOOR_W = 1.1          # 乗降口（両開き）の幅（電車 emu と同じ）
DOOR_C = 1.05         # 乗降口の中心の、車両の端からの距離（両側面の両端。前後同形の車両の決まり）
DOOR_Z = (FLOOR_M + 0.03, 4.5)    # 乗降口の下端・上端（帯を戸で切る。電車 emu と同じ作り）
WIN_SPAN = (2.05, L - 2.05)       # 側窓の列（端からの距離）。乗降口の分を詰めた
WIN_GAP = 0.65        # 窓の間の柱（約 4.5px。モアレを出さない）
ROOF_BOX = ((3.2, 1.5), (L / 2, 2.0), (L - 3.2, 1.5))   # 屋根の機器の箱（端からの中心の距離, 長さ）。前後対称
ROOF_BOX_HW = 0.55    # 屋根の機器の箱の半幅
ROOF_BOX_TOP = HEIGHT_M + 0.22    # 屋根の機器の箱の上（外接の上端は奥の端の肩で決まるので、0.22m 上げても上端は動かない。画素で確かめた）
LAMP_BOX = (0.88, 1.38)           # 前照灯の暗い囲いの y（片側。内・外）
HEAD_Y = (0.95, 1.31)             # 前照灯の y（約 3.5px）
TAIL_Z = (2.2, 2.48)              # 尾灯の下端・上端（後ろの端だけ。前照灯の囲いの下。横に並べると点線に見える）
SKIRT_LID = ((2.6, 1.8), (L / 2, 2.6), (L - 2.6, 1.8))  # 裾の点検蓋（端からの中心の距離, 長さ）。台車と床下の機器の位置
SKIRT_LID_Z = (0.45, 1.5)         # 点検蓋の下端・上端（約 7.5px）
LID_EDGE = 0.15                   # 点検蓋の縁・裾の継ぎ目の太さ（約 1px）
FOOT_H = 0.28                     # 裾の下端の影の高さ（2px）
SKIRT_JOINT = (4.6, L - 4.6)      # 裾の板の継ぎ目（端からの距離。点検蓋の間）
ROOF_JOINT = (1.6, 5.2, L - 5.2, L - 1.6)   # 屋根の板の継ぎ目（端からの距離。機器の箱の間）
FRONT_WIN = (3.1, 4.5, 0.1, 0.9)   # 前面ガラス: 下・上・幅の割合の始め・終わり（前の仮の絵と同じ）


def side_windows():
    """側窓の (x0, x1)（x0 < x1）。片側 5 枚を、両端の乗降口の間（WIN_SPAN）に等間隔で並べる（前後対称）。
    前の仮の絵の窓（幅 1.8m）より 0.17m 狭い 1.63m（乗降口の分を詰めた）"""
    span = WIN_SPAN[1] - WIN_SPAN[0]
    w = (span - WIN_GAP * (SIDE_WINDOWS - 1)) / SIDE_WINDOWS
    return [(-(WIN_SPAN[0] + i * (w + WIN_GAP) + w), -(WIN_SPAN[0] + i * (w + WIN_GAP))) for i in range(SIDE_WINDOWS)]


def materials():
    m = {}
    # 屋根・裾・戸の上などの色は前の仮の絵の系統から。描くと光と空の映り込みで暗く・彩度が落ちる分を値で寄せた（sw の向きの側面を前の仮の monorail.png と画素で比べた）
    m["roof"] = mat("mono_roof", lin((190, 193, 194), 1.0), rough=0.6, noise=(3.0, 0.03))   # 白に近いと周りから浮いた（#1012）
    m["seam"] = mat("mono_seam", lin((146, 149, 152), 1.0), rough=0.7)                      # 屋根の板の継ぎ目
    m["skirt"] = mat("mono_skirt", lin((105.5, 114.0, 121.5), 1.0), rough=0.55)   # 値とむら無しは、本体の 15 ビットの丸めで、どの向きの裾も紫や緑に寄らないように選んだ（緑 111 は真横が紫、116 は w・e が緑）
    m["lid"] = mat("mono_lid", lin((118, 125, 134), 1.0), rough=0.6, noise=(4.0, 0.04))     # 裾の点検蓋（暗い縁の中の、裾より少し明るい板。#1012）
    m["gap"] = mat("mono_gap", lin((58, 62, 70), 1.0), rough=0.8)                           # 点検蓋の縁・裾の板の継ぎ目
    m["foot"] = mat("mono_foot", lin((52, 55, 62), 1.0), rough=0.8)                         # 裾の下端の影
    m["door_up"] = mat("mono_door_up", lin((168, 171, 172), 1.0), rough=0.45, noise=(2.5, 0.02))   # 乗降口の窓の上（車体より暗い灰）
    m["equip"] = mat("mono_equip", lin((160, 163, 167), 1.0), rough=0.55, noise=(4.0, 0.03))  # 屋根の機器（屋根より少し暗い灰）
    m["grille"] = mat("mono_grille", lin((124, 128, 134), 1.0), rough=0.6)                   # 屋根の機器の上の送風口（暗くすると暗い四角に見えた）
    # 会社の色（#820。docs/player-color.md）: 窓の下だけ色1（面は build の終わりの player_paint で面の向きごとの段に替える。ここの色は下に描く灰）。窓の上の車体は淡い灰
    m["pc"] = mat("mono_pc", PLAYER_UNDER, rough=0.4, spec=0.5)
    m["body"] = mat("mono_light", (0.55, 0.56, 0.55), rough=0.4, spec=0.5)
    m["band"] = m["pc"]
    m["door"] = mat("mono_pc_door", PLAYER_UNDER, rough=0.45)   # 乗降口の窓の下の半分（色1 の 2 段下）
    m["glass"] = mat("mono_glass", (0.04, 0.065, 0.10), rough=0.12, spec=0.25)
    m["dark"] = mat("mono_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["lamp"] = keep_color(mat("mono_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6))        # 前照灯（淡い面。光る方は lit）
    return m


def lit(m):
    """夜に灯る窓と灯（tools/lights.py。#963）。元の材質も残し、光らせる部品だけに window・*_lit を使う。
    尾灯は元の形に無かったので、光る面だけを後ろの端に足す。"""
    tail = keep_color(mat("mono_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5))
    return dict(m, window=light_mat(m["glass"], "window"), lamp_lit=light_mat(m["lamp"], "lamp"), tail_lit=light_mat(tail, "tail"))


def holdout_mat():
    """抜きの材質: この面が見える画素は透明になる（切り欠きの奥。桁の入る所）"""
    m = bpy.data.materials.new("mono_holdout")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    h = nt.nodes.new("ShaderNodeHoldout")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(h.outputs[0], out.inputs["Surface"])
    return m


def end_face(P, m, x_face, sgn, tag):
    """端の面（x_face は面の x、sgn は外の向き）: 前面ガラス（暗い枠の中）と、会社の色の面の中の前照灯。
    面から出すのは 0.003〜0.006m だけ（真横の向き（sw・ne）で、端の面から出た暗い板が縁の列を暗い縦の筋にした。0.03m 出すと約 25 暗い）"""
    def xr(a, b):
        return (x_face + a, x_face + b) if sgn > 0 else (x_face - b, x_face - a)

    z0, z1, t0, t1 = FRONT_WIN
    y0, y1 = -HW + WIDTH_M * t0, -HW + WIDTH_M * t1
    xa, xb = xr(-0.02, 0.003)
    box(f"fw{tag}", xa, xb, y0, y1, z0, z1, m["dark"], parent=P)
    xa, xb = xr(-0.01, 0.006)
    box(f"fwg{tag}", xa, xb, y0 + 0.08, y1 - 0.08, z0 + 0.08, z1 - 0.08, m["glass"], parent=P)
    for sy in (-1, 1):   # 片側に前照灯 1 つ（暗い囲いの中）。尾灯は横に並べると、約 3px の点が 4 つ並んで点線に見えたので、後ろの端だけ、灯りの下に置く（#963）
        xa, xb = xr(-0.02, 0.02)   # 会社の色の帯（前の面は −0.015）より前へ出す。帯の裏に埋まると灯りが消える（#820）
        box(f"lh{tag}{sy}", xa, xb, sy * LAMP_BOX[0], sy * LAMP_BOX[1], 2.64, 3.0, m["dark"], parent=P)
        xa, xb = xr(-0.01, 0.024)
        box(f"hl{tag}{sy}", xa, xb, sy * HEAD_Y[0], sy * HEAD_Y[1], 2.69, 2.95, m["lamp_lit"] if sgn > 0 else m["lamp"], parent=P)
        if sgn < 0:
            box(f"tl{tag}{sy}", xa, xb, sy * HEAD_Y[0], sy * HEAD_Y[1], *TAIL_Z, m["tail_lit"], parent=P)


CAM_DIR = (-1.0, 1.0)   # 場面のカメラ（tools/blender/common.py の setup_scene）から車両への水平の向き。描いた絵で確かめた。common.box は y を反転して置くので、下の far_side の n は本物の外向きの逆（逆だと手前の裾が消える）


def far_side(P, s):
    """側面 s（+1 = 右、−1 = 左）が、カメラから見て奥（桁の向こう側）なら True。
    n は親の向き P で回した Blender の y 軸（box が y を反転するので、ゲームの右 s=+1 の外向きの逆）。n とカメラの向きの内積が負なら奥。端が正面を向く向き（se・nw）は内積が 0 で、
    左右の裾は桁の両脇に同じ奥行きで並ぶので奥は無い（両方残す）。"""
    a = P.rotation_euler.z
    nx, ny = -math.sin(a) * s, math.cos(a) * s
    return (nx * CAM_DIR[0] + ny * CAM_DIR[1]) / math.hypot(*CAM_DIR) < -0.1


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    P = pivot("monorail", (heading[0] * front, heading[1] * front, 0.0), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = lit(materials())
    x0, x1 = -L + XE, -XE

    # 裾: 桁の両脇の 2 つの箱と、桁の上の箱（端の面に切り欠きが空く）。溝は抜きの箱で埋める
    for s in (-1, 1):
        if far_side(P, s):   # 桁の奥になる側の裾は描かない（桁の絵の手前に出てしまう。#806）。点検蓋も同じ側にあるので一緒に省く
            continue
        ya, yb = side_y(s, NOTCH_HW, 0.0, SIDE - NOTCH_HW)
        box(f"skirt{s}", x0, x1, ya, yb, FOOT_H, FLOOR_M, m["skirt"], parent=P)
        box(f"foot{s}", x0, x1, ya, yb, 0.0, FOOT_H, m["foot"], parent=P)   # 下端の影（#1012）
        # 点検蓋（裾の側面に 3 枚。暗い縁の中に、裾より少し明るい板。面から 0.008m・0.014m 出す。端の面と切り欠きには掛けない）
        for k, (c, ln) in enumerate(SKIRT_LID):
            ya, yb = side_y(s, SIDE, -0.01, 0.008)
            box(f"lidf{s}{k}", -c - ln / 2, -c + ln / 2, ya, yb, SKIRT_LID_Z[0], SKIRT_LID_Z[1], m["gap"], parent=P)
            ya, yb = side_y(s, SIDE, -0.02, 0.014)
            box(f"lid{s}{k}", -c - ln / 2 + LID_EDGE, -c + ln / 2 - LID_EDGE, ya, yb, SKIRT_LID_Z[0] + LID_EDGE, SKIRT_LID_Z[1] - LID_EDGE, m["lid"], parent=P)
        for k, c in enumerate(SKIRT_JOINT):   # 裾の板の継ぎ目
            ya, yb = side_y(s, SIDE, -0.01, 0.006)
            box(f"joint{s}{k}", -c - LID_EDGE / 2, -c + LID_EDGE / 2, ya, yb, FOOT_H, FLOOR_M - 0.02, m["gap"], parent=P)
    box("skirt_top", x0, x1, -NOTCH_HW, NOTCH_HW, NOTCH_TOP, FLOOR_M, m["skirt"], parent=P)
    ho = box("channel", x0 + 0.002, x1 - 0.002, -NOTCH_HW, NOTCH_HW, -0.01, NOTCH_TOP, holdout_mat(), parent=P)
    ho.visible_shadow = False
    ho.visible_diffuse = False
    ho.visible_glossy = False
    ho.visible_transmission = False

    # 車体と丸い屋根（頂が HEIGHT_M）、会社の色1 の面（窓の下を 1 周巻く箱。側面から 0.012m、端の面から 0.015m 出す）
    box("body", x0, x1, -SIDE, SIDE, FLOOR_M, EAVE + 0.01, m["body"], parent=P)
    extrude_roof("roof", roof_profile(SIDE, EAVE, ROOF_D, ROOF_N), x0, x1, m["roof"], P)
    for k, c in enumerate(ROOF_JOINT):   # 屋根の板の継ぎ目（屋根の断面より 2cm 外の細い帯。これより近いと面が重なる（coplanar.py）。機器の箱の間。#1012）
        extrude_roof(f"rseam{k}", roof_profile(SIDE + 0.02, EAVE, ROOF_D + 0.02, ROOF_N), -c - 0.08, -c + 0.08, m["seam"], P)
    box("band", x0 - 0.015, x1 + 0.015, -SIDE - 0.012, SIDE + 0.012, BAND[0], BAND[1], m["band"], parent=P)

    # 屋根の機器（低い箱 3 つ。屋根より少し暗い灰。上の面に暗い送風口）。前後対称
    for k, (c, ln) in enumerate(ROOF_BOX):
        box(f"equip{k}", -c - ln / 2, -c + ln / 2, -ROOF_BOX_HW, ROOF_BOX_HW, HEIGHT_M - 0.1, ROOF_BOX_TOP, m["equip"],
            bevel=0.05, seg=2, parent=P)
        box(f"grille{k}", -c - ln / 2 + 0.25, -c + ln / 2 - 0.25, -ROOF_BOX_HW + 0.15, ROOF_BOX_HW - 0.15,
            ROOF_BOX_TOP - 0.01, ROOF_BOX_TOP + 0.005, m["grille"], parent=P)

    for s in (-1, 1):
        # 側窓（暗い枠 + ガラス）。片側 5 枚、前後対称。帯より外に出さない（端の向きで縁の列を作らない）
        for k, (wa, wb) in enumerate(side_windows()):
            ya, yb = side_y(s, SIDE, -0.03, 0.004)
            box(f"w{s}{k}", wa, wb, ya, yb, WIN_Z[0], WIN_Z[1], m["dark"], parent=P)
            ya, yb = side_y(s, SIDE, -0.03, 0.008)
            box(f"wg{s}{k}", wa + 0.08, wb - 0.08, ya, yb, WIN_Z[0] + 0.08, WIN_Z[1] - 0.07 - WIN_EDGE, m["window"], parent=P)
            ya, yb = side_y(s, SIDE, -0.02, 0.008)   # 内の面は窓の枠（−0.03）とずらす（同じ平面で重ねない）
            box(f"we{s}{k}", wa + 0.08, wb - 0.08, ya, yb, WIN_Z[1] - 0.07 - WIN_EDGE, WIN_Z[1] - 0.07, m["glass"], parent=P)
        # 乗降口（両側面の両端。車体より暗い面 + 戸の窓。戸の面は帯より外に出して帯を戸で切る）。
        # 戸の窓は 1 枚（両開きの 2 枚にすると、窓が 2.5px・間の柱が 1px の縦の線になった）
        for tag, dc in (("f", -DOOR_C), ("r", -L + DOOR_C)):
            xa, xb = dc - DOOR_W / 2, dc + DOOR_W / 2
            ya, yb = side_y(s, SIDE, -0.01, 0.02)
            box(f"door{s}{tag}", xa, xb, ya, yb, DOOR_Z[0], WIN_Z[0], m["door"], parent=P)
            box(f"doorup{s}{tag}", xa, xb, ya, yb, WIN_Z[0], DOOR_Z[1], m["door_up"], parent=P)
            ya, yb = side_y(s, SIDE, -0.01, 0.026)
            box(f"dwin{s}{tag}", xa + 0.14, xb - 0.14, ya, yb, WIN_Z[0], WIN_Z[1] - 0.1, m["glass"], parent=P)

    # 両端（前後同形）
    for end, sgn in ((x1, 1), (x0, -1)):
        end_face(P, m, end, sgn, "f" if sgn > 0 else "r")
    gap.trim_ends(P, L)
    litwin.align(P, edge=False)   # 光る窓を向きごとに画素の境へそろえる（斜めの向きで窓の高さが 1px ずつ違って見えた。#1012）
    player_paint(P, {m["pc"]: 0, m["door"]: -2}, end_cap=(EAVE - 0.15, m["roof"]))
    return P
