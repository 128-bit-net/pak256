"""バス（pak256_bus）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（tools/vehicles.py の DIRECTIONS）。
形と材質は #670 の試作（精細化ラウンド 2 で採った形）を整理して写した。

- 実物 12m × 2.5m × 3.2m の路線バス。親の空オブジェクトを (14.85/12, 1.22, 1.30) 倍にして、前の PIL の仮の絵と同じ大きさにする
  （長さ 9 単位 × 1.65m = 14.85m。幅・高さは実物の 1.22・1.30 倍。draw_vehicles.py の pak256_bus の scale）。
- 置き方: 車体の前の端を右側の車線の基準点（V.lane_point × 26.4m）に置き、進む向き（V.HEADING）に前を向ける。
  親のローカルは x = 前（前の端が 0、後ろへ負）、y = 右、z = 上（m。拡大の前の実物の値）。
- 扉は右側（進む向きの右。右側通行で歩道の側）に前の戸と中の戸。左の側面は窓だけ。
- 窓の下（帯の下から窓の枠の下端まで）は会社の色1 の面（common.player_mat。#821。路面電車・モノレールと同じ「窓の下だけ」）で、窓から上の車体は淡い灰。面の向きで段が違うので、前・左・右・後ろの 4 枚に分け、
  段は前の PIL の仮の絵（draw_vehicles.py の visible_faces と playercolor.step）と同じ: 前 = 5、左右 = 4、後ろ = 3。
  帯の下に塗る色は灰（縮めた縁に混ざる色）。会社の色の面はこの帯だけ。
- 灯り（前照灯・尾灯・行先表示）は昼に光らせない（前の仮の絵と同じく、暗い囲いの中の淡い面で読ませる）。
- 夜の灯り（#963。路線バス city_bus.py と同じ決まり）: 客席の側窓・後ろの窓・前照灯・尾灯を光らせる。光る窓は上の端の WIN_EDGE を元のガラスで残す。
  前の窓・左の側面のいちばん前の窓（運転席の横）・扉・行先表示は光らせない。
- 屋根は白。空調の上に凝縮器の格子 2 つ。
"""
import bpy

import litwin
import vehicles as V
from common import PLAYER_UNDER, box, cyl, light_mat, mat, pivot, player_mat

CELL = 256
ORIGIN_Y = 192
VARIANTS = V.DIRECTIONS

SCALE = (9 * V.M_PER_UNIT / 12.0, 1.22, 1.30)
L, W = 12.0, 2.5                  # 実物の長さ・幅（m）
H = 3.12                           # 車体（屋根の縁）の高さ。屋根の板と空調を載せた全体を、決まりの枠（3.2m × 1.30 倍）に収める
HW = W / 2
BAND_Z = (0.62, 1.44)              # 窓の下の帯の高さ（側面・後ろ。上の端は窓の枠の下端 1.46m の少し下。#821）
FRONT_BAND_Z = (0.40, 1.44)        # 前の帯は下へ広げる（前から見える向き se で、色1 の面積を車体の 5% より大きくする）
SKIRT_Z = (0.02, 0.5)              # 車体の下の暗いスカート（前の PIL の仮の絵の地面まである暗い帯。車輪のアーチの所は空ける）
AC = (-7.4, -4.2, 0.85, H + 0.04, H + 0.28)   # 屋根の空調（前・後ろの x、半幅、下・上の z）。薄く載せる
WIN_EDGE = 0.13                    # 光る窓の上の端に残す、元のガラスの高さ（絵で約 1px。city_bus.py と同じ）
LIT_Z = (1.52 - 0.043, 2.58 - WIN_EDGE + 0.043)   # 光る側窓の下・上の端。標本 1 つ分（0.043m）ずつ広げて画素の境にそろえる（端が画素の 2/3 だと、四隅が光らず、夜に角の欠けた窓になる。#963）
LIT_W = 1.5                        # 右側面の光る面の幅の上限（m）。窓の幅（1.45〜1.6m）の差で夜の窓の幅が 1px ずつ違い、前の戸の出に端が隠れるのをなくす（#1012）
BAND_STEP = {"front": 5, "left": 4, "right": 4, "back": 3}

# 右側面（扉の側）: 前の戸・窓 2・中の戸・窓 3。左側面は窓 6 枚。x は前の端からの位置（m、後ろが負）。
# 前の戸は前輪の前、中の戸は軸の間（試作の右の配置 = 前輪 -2.0m では前の戸が前輪のアーチに重なったので、
# 試作のラウンド 1 で確かめた左の配置を右へ写した。前後の張り出し 2.5m・3.4m）
DOORS = ((-1.8, -0.55), (-6.55, -5.4))   # 前の戸の後ろの端は前輪のアーチ（-1.78）に掛け、間に帯の切れ端を残さない
WINDOWS_LEFT = tuple((-0.35 - k * 1.88 - 1.7, -0.35 - k * 1.88) for k in range(6))
WINDOWS_RIGHT = ((-3.45, -1.85), (-5.2, -3.65), (-8.35, -6.75), (-10.1, -8.55), (-11.75, -10.3))
WHEELS = (-2.5, -8.6)


def side_y(s, e, d0, d1):
    """側面 s（+1 = 右、-1 = 左）の外面 e から外へ d0〜d1 の y の範囲。"""
    return (e + d0, e + d1) if s > 0 else (-e - d1, -e - d0)


def materials():
    m = {
        "body": mat("bus_body", (0.62, 0.63, 0.64), rough=0.38, spec=0.6, noise=(3.0, 0.035), grime=0.30, height=3.2, coat=0.4),
        "roof": mat("bus_roof", (0.86, 0.86, 0.84), rough=0.55, noise=(2.0, 0.05), bump=(60, 0.04)),
        "ac": mat("bus_ac", (0.55, 0.56, 0.56), rough=0.5, metal=0.5, bump=(40, 0.1)),
        "mesh": mat("bus_ac_mesh", (0.15, 0.16, 0.17), rough=0.6, metal=0.3, bump=(120, 0.3)),
        "glass": mat("bus_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25),
        "dark": mat("bus_dark", (0.02, 0.02, 0.022), rough=0.7),
        "rubber": mat("bus_rubber", (0.015, 0.015, 0.016), rough=0.9),
        "steel": mat("bus_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05)),
        "lamp": mat("bus_lamp", (0.80, 0.78, 0.68), rough=0.25, spec=0.6),
        "tail": mat("bus_tail", (0.50, 0.05, 0.04), rough=0.3),
        "amber": mat("bus_dest", (0.62, 0.42, 0.10), rough=0.4),
    }
    for face, step in BAND_STEP.items():
        # 下の色は灰（縮めた縁に混ざる色。どの会社の色にも合う）。材質は名前で使い回されるので、面ごとに名前を分ける
        m["band_" + face] = player_mat(mat("bus_band_" + face, PLAYER_UNDER, rough=0.35, spec=0.6, coat=0.4), step)
    return m


def lit(m):
    """夜に灯る窓と灯（tools/lights.py。車両には front が無いので、不透明の光る色に置き換える）。"""
    return dict(m, window=light_mat(m["glass"], "window"), lamp=light_mat(m["lamp"], "lamp"), tail=light_mat(m["tail"], "tail"))


def body(P, m):
    box("body", -L, 0, -HW, HW, 0.45, H, m["body"], bevel=0.14, parent=P, seg=3)
    box("roofcap", -L + 0.25, -0.25, -HW + 0.2, HW - 0.2, H - 0.02, H + 0.06, m["roof"], bevel=0.04, parent=P)
    # 屋根の空調と、上の凝縮器の格子 2 つ（中ぐらいの灰の網。暗い穴に見せない）
    x0, x1, hw, z0, z1 = AC
    box("ac", x0, x1, -hw, hw, z0, z1, m["ac"], bevel=0.08, parent=P)
    for i, x in enumerate((-6.6, -5.0)):
        box(f"acg{i}", x - 0.5, x + 0.5, -0.5, 0.5, z1 - 0.01, z1 + 0.02, m["mesh"], parent=P)
    # 車体の下の暗いスカート: 前輪の前・軸の間・後輪の後ろの 3 つ。車体の幅と前後の端まで（地面の枠の角に届く）
    arches = sorted((wx - 0.72, wx + 0.72) for wx in WHEELS)
    edges = [-L] + [e for a in arches for e in a] + [0.0]
    for k in range(0, len(edges), 2):
        box(f"skirt{k}", max(edges[k], -L + 0.005), min(edges[k + 1], -0.005), -HW + 0.005, HW - 0.005, *SKIRT_Z, m["dark"], parent=P)


def band(P, m):
    """窓の下の帯（会社の色）を前・左・右・後ろの 4 枚で巻く。帯どうし・帯と上に載る物の面を同じ平面に置かない
    （マスクは 1 サンプルで描くので、同じ平面だと段がちらつく）。側面の帯は前後の端まで伸ばし、車体の丸い角を覆う。"""
    z0, z1 = BAND_Z
    for s, face in ((1, "right"), (-1, "left")):
        y0, y1 = side_y(s, HW, -0.02, 0.025)
        box(f"band_{face}", -L - 0.02, 0.02, y0, y1, z0, z1, m["band_" + face], parent=P)
    # 前の帯の左右の端は前照灯の囲い（車体の角まで）の内に収める。外へ出すと、側面の帯より下の分（0.40〜0.62m）が側面から見える
    box("band_front", -0.02, 0.03, -HW + 0.03, HW - 0.03, *FRONT_BAND_Z, m["band_front"], parent=P)
    box("band_back", -L - 0.03, -L + 0.02, -HW - 0.02, HW + 0.02, z0, z1, m["band_back"], parent=P)


def sides(P, m):
    e = HW + 0.005
    for s, windows, doors in ((-1, WINDOWS_LEFT, ()), (1, WINDOWS_RIGHT, DOORS)):
        for k, (x0, x1) in enumerate(windows):
            yf0, yf1 = side_y(s, e, -0.03, 0.0)
            box(f"wf{s}{k}", x0 - 0.06, x1 + 0.06, yf0, yf1, 1.46, 2.64, m["dark"], bevel=0.03, parent=P)
            yg0, yg1 = side_y(s, e, -0.03, 0.02)
            if s < 0 and k == 0:   # 運転席の横の窓は光らせない
                box(f"wg{s}{k}", x0, x1, yg0, yg1, 1.52, 2.58, m["glass"], parent=P)
                continue
            pad = max(0.0, (x1 - x0 - LIT_W) / 2) if s > 0 else 0.0
            box(f"wg{s}{k}", x0 + pad, x1 - pad, yg0, yg1, *LIT_Z, m["window"], parent=P)
            if pad:   # 光る面の左右に残る元のガラス
                box(f"wa{s}{k}", x0, x0 + pad, yg0, yg1, *LIT_Z, m["glass"], parent=P)
                box(f"wb{s}{k}", x1 - pad, x1, yg0, yg1, *LIT_Z, m["glass"], parent=P)
            box(f"we{s}{k}", x0, x1, yg0, yg1, LIT_Z[1], 2.58, m["glass"], parent=P)
        for k, (x0, x1) in enumerate(doors):
            # 戸（帯を切って下まで）と、2 枚の戸のガラス
            y0, y1 = side_y(s, e, -0.03, 0.035)
            box(f"door{s}{k}", x0, x1, y0, y1, 0.5, 2.7, m["dark"], bevel=0.03, parent=P)
            xm = (x0 + x1) / 2
            y0, y1 = side_y(s, e, -0.02, 0.04)
            box(f"dg{s}{k}", x0 + 0.09, xm - 0.04, y0, y1, 0.7, 2.6, m["glass"], parent=P)
            box(f"dg2{s}{k}", xm + 0.04, x1 - 0.09, y0, y1, 0.7, 2.6, m["glass"], parent=P)


def front(P, m):
    box("ws", -0.03, 0.03, -1.12, 1.12, 1.4, 2.7, m["dark"], bevel=0.03, parent=P)
    box("wsg", -0.02, 0.05, -1.06, 1.06, 1.46, 2.64, m["glass"], parent=P)
    # 行先表示（光らない淡い橙の面と暗い枠）
    box("dest", -0.02, 0.05, -1.0, 1.0, 2.72, 2.96, m["dark"], parent=P)
    box("destl", 0.0, 0.06, -0.88, 0.88, 2.75, 2.93, m["amber"], parent=P)
    # 前照灯: 暗い囲いの中の淡い面（昼は光らせずに前照灯と読ませる）。囲いは帯の高さを全部覆い、車体の角まで寄せる。
    # 帯の残りが囲いの上下・外に 1px 未満の切れ端として出ない（前の帯は前照灯の間の 1 枚になる）。試作の格子は帯を隠すので省く
    for s in (-1, 1):
        box(f"hlh{s}", -0.02, 0.05, s * 1.0 - 0.25, s * 1.0 + 0.25, FRONT_BAND_Z[0] - 0.03, FRONT_BAND_Z[1] + 0.03, m["dark"], bevel=0.03, parent=P)
        box(f"hl{s}", -0.02, 0.06, s * 1.0 - 0.16, s * 1.0 + 0.16, 0.64, 0.96, m["lamp"], bevel=0.03, parent=P)
    box("bumper", -0.1, 0.12, -HW + 0.1, HW - 0.1, 0.2, FRONT_BAND_Z[0], m["dark"], bevel=0.04, parent=P)


def back(P, m):
    box("rw", -L - 0.03, -L + 0.03, -0.9, 0.9, 1.5, 2.5, m["dark"], bevel=0.03, parent=P)
    box("rwg", -L - 0.05, -L + 0.02, -0.84, 0.84, 1.56, 2.44 - WIN_EDGE, m["window"], parent=P)
    box("rwe", -L - 0.05, -L + 0.02, -0.84, 0.84, 2.44 - WIN_EDGE, 2.44, m["glass"], parent=P)
    for s in (-1, 1):
        box(f"tl{s}", -L - 0.06, -L + 0.0, s * 1.0 - 0.15, s * 1.0 + 0.15, 0.8, 1.3, m["tail"], parent=P)
    box("rbump", -L - 0.14, -L + 0.1, -HW + 0.1, HW - 0.1, 0.28, 0.55, m["dark"], bevel=0.06, parent=P)


def wheels(P, m):
    """車輪と泥よけの暗いアーチ。ホイールはタイヤの外へ出す（埋まると黒い塊に見える）。"""
    for wx in WHEELS:
        for s in (-1, 1):
            y0, y1 = side_y(s, HW, -0.04, 0.045)   # 帯（外面 +0.025）・戸（+0.04）より外に出し、帯を車輪の上で切る
            box(f"arch{s}{wx}", wx - 0.72, wx + 0.72, y0, y1, 0.4, 1.2, m["dark"], bevel=0.1, parent=P)
            cyl(f"tire{s}{wx}", wx, s * (HW - 0.11), 0.5, 0.5, 0.34, "y", m["rubber"], parent=P)   # 下端は地面（z = 0）
            cyl(f"hub{s}{wx}", wx, s * (HW + 0.04), 0.5, 0.3, 0.08, "y", m["steel"], verts=16, parent=P)


def build(variant):
    lx, ly = V.lane_point(variant)
    P = pivot("bus", (lx * V.M_PER_TILE, ly * V.M_PER_TILE, 0), V.HEADING[variant])
    P.scale = SCALE
    m = lit(materials())
    body(P, m)
    band(P, m)
    sides(P, m)
    front(P, m)
    back(P, m)
    wheels(P, m)
    litwin.align(P, edge=False)   # 光る面を向きごとに画素の境にそろえる（斜めの向きで窓の列ごとの高さがそろわず、角が欠けていた。#1012）
    bpy.context.view_layer.update()
    return P
