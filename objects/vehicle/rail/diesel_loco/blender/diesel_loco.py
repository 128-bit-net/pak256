"""ディーゼル機関車（pak256_diesel_loco）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（s,w,sw,se,n,e,ne,nw。dat の emptyimage の順）。
#670 の試作（精細化ラウンド 2 の build_loco）で採った形を、切り替えを外して写した: 青の車体と屋根、屋根に灰の網の冷却ファン 3 つと排気筒、
側面の通風口（暗めの面に羽根）、両端の運転室（前面窓・側窓・戸）、3 軸の台車 2 つ、前後の緩衝梁（暗い灰）と黄の細い帯。前後同形。
#818 で、車体（運転室の戸は 2 段下、通風口は 1 段下の 1 色）を会社の色1 にし（common.player_paint。旧の青は会社の色に置き換わった）、屋根は灰、車体を前後で GAP_TRIM_M ずつ短くした（gap.trim_ends。連結のすき間）。

夜の灯り（#963。docs/player-color.md「夜と灯りの色」）: 前の端の前照灯と、後ろの端の緩衝梁の尾灯だけを光らせる。運転室の窓・戸の窓は光らせない（機械室の窓は無い）。

大きさと位置は draw_trains.py の PIL の絵と同じ決まり（tools/vehicles.py）:
- 車体の長さは length × 1.65m（13.2m）。基準点から前の端までが FRONT_UNITS（0）で、車体は後ろへ伸びる。線路の中心に描く（centered）。
- 幅・高さは実物（2.2m・3.5m）に RAIL_WIDTH_SCALE（1.40）・RAIL_HEIGHT_SCALE（1.20）を掛ける（親の拡大で掛ける）。
- 床より下の物（台車・車輪）は、PIL の台車の箱（長さ − 3 単位・前から 1.5 単位）の中に置く。PIL の絵と外接枠を合わせるため
  （tools/test_vehicle_rail.py の check_sheet。緩衝梁・連結器は床の高さの近くなので、車体の端まで出してよい）。
- 車輪の下端は地面（RAIL_WHEEL_DROP_PX だけ下げる）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import importlib.util
import os

import gap
from common import FACE_STEPS, PLAYER_UNDER, box, cyl, light_mat, mat, pivot, player_paint
from vehicle_parts import side_y

_VEH = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", "tools", "vehicles.py"))
_spec = importlib.util.spec_from_file_location("pak256_vehicles", _VEH)
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")

# 実物の大きさ（draw_trains.py の "pak256_diesel_loco" と同じ値。tools/test_blender_art.py が見比べる）
REAL_LENGTH_M = 13.2
WIDTH_M = 2.2
HEIGHT_M = 3.5
FLOOR_M = 0.9
BOGIE_WIDTH_M = 1.7

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ（連結のすき間を出さない長さ）
HW = WIDTH_M / 2
H = HEIGHT_M
# PIL の台車の箱（前から 1.5 単位、長さ − 3 単位）。床より下の物はこの中に置く
BOGIE_FRONT = -1.5 * V.M_PER_UNIT
BOGIE_BACK = BOGIE_FRONT - (V.length_units(REAL_LENGTH_M) - 3) * V.M_PER_UNIT
WHEEL_R = 0.48
AXLE_PITCH = 1.38
# 前の台車の前の車輪が台車の箱の前の端から 0.1m 内側に来るよう置く。後ろは前後対称
BOGIE_X = (BOGIE_FRONT - 0.1 - AXLE_PITCH, -L - (BOGIE_FRONT - 0.1 - AXLE_PITCH))
XE = 0.2            # 車体（運転室の前面）の、車両の端から内側への距離
FANS = (-4.0, -L / 2, -L + 4.0)   # 屋根の冷却ファン（通風口もこの下）


def materials():
    m = {}
    m["body"] = mat("loco_body", PLAYER_UNDER, rough=0.42, spec=0.6)   # 車体は会社の色1 の面（末尾の player_paint で面の向きごとの段に替える。ここの色は下に描く灰。#818）
    m["body_d"] = mat("loco_body_d", PLAYER_UNDER, rough=0.5)   # 運転室の戸（会社の色1 の、車体より 2 段下の面。#818）
    m["grille"] = mat("loco_grille", PLAYER_UNDER, rough=0.5)   # 通風口（放熱器の格子）。羽根も同じ 1 つの段の面（#818）
    m["slat"] = mat("loco_slat", PLAYER_UNDER, rough=0.5)  # 格子の羽根。どの向きの面も格子と同じ段にする（面の向きで段が違うと縦の点々に見えた。#818）
    m["roof"] = mat("loco_roof", (0.17, 0.17, 0.16), rough=0.6, noise=(3.0, 0.06), bump=(60, 0.05))   # 屋根の灰（決まった色。#818）
    m["band"] = mat("loco_band", (0.03, 0.03, 0.035), rough=0.5, noise=(4.0, 0.05))
    m["yellow"] = mat("loco_yellow", (0.75, 0.55, 0.02), rough=0.45)
    m["beam"] = mat("loco_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))     # 緩衝梁（暗い灰）
    m["glass"] = mat("loco_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["dark"] = mat("loco_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["steel"] = mat("loco_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["rail"] = mat("loco_rail", (0.55, 0.56, 0.58), rough=0.4, metal=0.8)
    m["lamp"] = mat("loco_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)                # 前照灯（淡い面。光る方は lit）
    m["plate"] = mat("loco_plate", (0.26, 0.26, 0.25), rough=0.45, metal=0.5)             # 数字板（暗い銀）
    m["frame"] = mat("loco_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("loco_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["tank"] = mat("loco_tank", (0.05, 0.05, 0.055), rough=0.6)
    m["fanmesh"] = mat("loco_fanmesh", (0.15, 0.16, 0.17), rough=0.6, metal=0.3, bump=(120, 0.3))
    return m


def lit(m):
    """夜に灯る灯（tools/lights.py。#963）。元の材質も残し、光らせる部品だけに *_lit を使う。
    尾灯は元の形に無かったので、光る面だけを後ろの端に足す。"""
    tail = mat("loco_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)
    return dict(m, lamp_lit=light_mat(m["lamp"], "lamp"), tail_lit=light_mat(tail, "tail"))


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("loco", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = lit(materials())

    # 台枠・走り板・車体・屋根
    box("frame", -L + 0.1, -0.1, -HW + 0.12, HW - 0.12, 0.85, 1.05, m["frame"], parent=P)
    box("tank", -7.5, -L + 7.5, -0.8, 0.8, 0.3, 0.8, m["tank"], bevel=0.08, parent=P)
    box("skirt", -L + 0.15, -0.15, -HW, HW, 1.05, 1.2, m["band"], bevel=0.03, parent=P)
    box("body", -L + XE, -XE, -HW + 0.05, HW - 0.05, 1.05, H - 0.1, m["body"], bevel=0.12, seg=3, parent=P)
    # 屋根の板は車体の幅と長さいっぱい。上面が車体の高さ（H）で、四隅が PIL の絵の車体の箱の角に来る（外接枠を合わせる）
    box("roofcap", -L + XE, -XE, -HW + 0.05, HW - 0.05, H - 0.18, H, m["roof"], bevel=0.04, parent=P)
    # 屋根の冷却ファン（鋼の輪 + 灰の網）と排気筒（試作と同じ、屋根から 0.08・0.10・0.43m 出す）。屋根の中ほどの物は、
    # どの向きでも外接枠の上端（屋根の後ろの角・奥の縁）より下に描かれる（tools/test_vehicle_rail.py の check_sheet で確かめる）
    for i, fx in enumerate(FANS):
        cyl(f"fan{i}", fx, 0, H + 0.02, 0.62, 0.12, "z", m["steel"], verts=20, parent=P)
        cyl(f"fanh{i}", fx, 0, H + 0.08, 0.55, 0.04, "z", m["fanmesh"], verts=20, parent=P)
    box("exh", -3.0, -2.6, -0.2, 0.2, H - 0.02, H + 0.43, m["dark"], parent=P)

    for s in (-1, 1):
        e = HW - 0.04
        # 機関室の横の通風口: 1 段下の面に、同じ段の羽根 4 枚（0.3m おき）
        for gc in FANS:
            y0, y1 = side_y(s, e, 0.0, 0.03)
            box(f"gr{s}{gc}", gc - 1.1, gc + 1.1, y0, y1, 1.8, 3.05, m["grille"], parent=P)
            for k in range(4):
                z = 1.95 + k * 0.3
                ya, yb = side_y(s, e, 0.02, 0.08)
                box(f"sl{s}{gc}{k}", gc - 1.05, gc + 1.05, ya, yb, z, z + 0.1, m["slat"], parent=P)
        # 運転室の側窓（両端）と戸（側窓と機関室の間。凹んだ面 + 小窓）
        for cx in (-1.0, -L + 1.0):
            y0, y1 = side_y(s, e, -0.02, 0.04)
            box(f"cw{s}{cx}", cx - 0.6, cx + 0.6, y0, y1, 2.1, 3.1, m["dark"], bevel=0.03, parent=P)
            ya, yb = side_y(s, e, -0.02, 0.05)
            box(f"cwg{s}{cx}", cx - 0.53, cx + 0.53, ya, yb, 2.17, 3.03, m["glass"], parent=P)
        for dxc in (-2.3, -L + 2.3):
            ya, yb = side_y(s, e, 0.0, 0.03)
            box(f"cdo{s}{dxc}", dxc - 0.42, dxc + 0.42, ya, yb, 1.25, 3.1, m["body_d"], parent=P)
            ya, yb = side_y(s, e, 0.0, 0.045)
            box(f"cdw{s}{dxc}", dxc - 0.28, dxc + 0.28, ya, yb, 2.3, 2.95, m["glass"], parent=P)
        # 台車: 灰の側枠（車体の面の近くまで）と軸箱 3 つ、車輪 3 軸（鋼の輪 + 暗いハブ）
        for bx in BOGIE_X:
            yb0, yb1 = side_y(s, HW, -0.22, -0.06)
            box(f"sf{s}{bx}", bx - AXLE_PITCH - 0.45, bx + AXLE_PITCH + 0.45, yb0, yb1, 0.6, 0.98, m["bogie"], bevel=0.05, parent=P)
            for k in (-AXLE_PITCH, 0, AXLE_PITCH):
                yb0, yb1 = side_y(s, HW, -0.12, -0.05)
                box(f"ab{s}{bx}{k}", bx + k - 0.22, bx + k + 0.22, yb0, yb1, 0.35, 0.7, m["bogie"], bevel=0.03, parent=P)
                cyl(f"wh{s}{bx}{k}", bx + k, s * (HW - 0.45), WHEEL_R, WHEEL_R, 0.14, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{s}{bx}{k}", bx + k, s * (HW - 0.37), WHEEL_R, 0.27, 0.04, "y", m["dark"], verts=16, parent=P)
        # 運転室の下のステップ（台枠の下。踏み板だけ明るく）
        for sx in (-0.5, -L + 0.5):
            ya0, ya1 = side_y(s, HW, -0.3, -0.04)
            box(f"stepf{s}{sx}", sx - 0.25, sx + 0.25, ya0, ya1, 0.72, 0.86, m["frame"], parent=P)
            for z in (0.72,):
                box(f"stept{s}{sx}{z}", sx - 0.25, sx + 0.25, ya0, ya1 + 0.02, z, z + 0.05, m["rail"], parent=P)

    # 両端: 前面窓・前照灯（暗い囲い + 淡い面）・数字板・緩衝梁（暗い灰）・黄の帯・連結器。
    # 前面の飾りは前面から 0.03m までしか出さない（真横の向き sw・ne で、端に 1px の縦の筋にならないように）
    for end, sgn in ((-XE, 1), (-L + XE, -1)):
        def xr(a, b):   # 運転室の前面から外へ a..b
            return (end + a, end + b) if sgn > 0 else (end - b, end - a)

        for sy in (-1, 1):
            xa, xb = xr(-0.02, 0.025)
            box(f"ws{end}{sy}", xa, xb, sy * 0.52 - 0.45, sy * 0.52 + 0.45, 2.15, 3.2, m["dark"], bevel=0.03, parent=P)
            xa, xb = xr(-0.01, 0.03)
            box(f"wsg{end}{sy}", xa, xb, sy * 0.52 - 0.4, sy * 0.52 + 0.4, 2.22, 3.12, m["glass"], parent=P)
            xa, xb = xr(-0.02, 0.025)
            box(f"hlh{end}{sy}", xa, xb, sy * 0.72 - 0.24, sy * 0.72 + 0.24, 1.6, 2.0, m["dark"], bevel=0.03, parent=P)
            xa, xb = xr(0.0, 0.03)
            box(f"hl{end}{sy}", xa, xb, sy * 0.72 - 0.15, sy * 0.72 + 0.15, 1.68, 1.92, m["lamp_lit"] if sgn > 0 else m["lamp"], bevel=0.03, parent=P)
        xa, xb = xr(-0.02, 0.03)
        box(f"np{end}", xa, xb, -0.3, 0.3, 1.62, 1.98, m["plate"], parent=P)
        xa, xb = xr(-0.03, 0.03)
        box(f"warn{end}", xa, xb, -HW + 0.12, HW - 0.12, 1.22, 1.45, m["yellow"], parent=P)
        # 緩衝梁は車両の端から 0.03m 内側まで（PIL の絵の車体の端と同じ長さ）。連結器の頭は梁の前面から 0.02m だけ出す
        # （細い物が梁より前に出ると、真横の向きで 1 画素だけ飛び出す）
        xa, xb = xr(-0.3, XE - 0.03)
        box(f"beam{end}", xa, xb, -HW + 0.02, HW - 0.02, 0.8, 1.22, m["beam"], bevel=0.04, parent=P)
        if sgn < 0:   # 尾灯 2 つ（緩衝梁の左右。後ろの端だけ。約 2px 角。#963）
            xa, xb = xr(XE - 0.05, XE - 0.01)
            for sy in (-1, 1):
                box(f"tl{end}{sy}", xa, xb, sy * 0.73 - 0.12, sy * 0.73 + 0.12, 0.94, 1.2, m["tail_lit"], parent=P)
        xa, xb = xr(XE - 0.09, XE - 0.01)
        box(f"cph{end}", xa, xb, -0.28, 0.28, 0.84, 1.0, m["dark"], bevel=0.01, parent=P)
    gap.trim_ends(P, L)   # 連結のすき間（#818）。車体を前後で GAP_TRIM_M ずつ短くする
    player_paint(P, {m["body"]: 0, m["body_d"]: -2, m["grille"]: -1}, end_cap=(H - 0.33, m["roof"]))
    player_paint(P, {m["slat"]: -1}, steps={c: 4 for c in FACE_STEPS})   # 羽根は向きによらず格子の側面と同じ段（4 − 1）
    return P
