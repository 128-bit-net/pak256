"""郵便バン（pak256_post_truck。郵便のトラックの世代 2）の Blender モデル（#763）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（tools/vehicles.py の DIRECTIONS）。
- 1957 年ごろの郵便バン: 黄色の車体、前の平らなキャブオーバーの運転台（屋根は箱より少し低い）と荷台の箱。縁を丸めた屋根は淡い黄色。
- 荷台の箱の側面の下の端に帯、横の戸の縁と継ぎ目、郵便の印の白い封筒（#1012）、後ろは観音開きの扉（合わせ目・取っ手・尾灯）。運転台は前に 2 枚の大きな窓・前照灯・格子・
  明るいバンパー。扉は右（進む向きの右）の側面。
- 屋根の継ぎ目 1 本と、後ろの扉の縁と合わせ目（会社の色2 の 1 段下。#1243）。
- 大きさは Blender にする前の PIL の絵（draw_vehicles.py の pak256_post_truck）と同じ: 実物 7m × 2.2m を、親の拡大 (9.9 / 7, 1.62, 1.18) で描く。
  運転台は前の 25%・高さ 2.5m、荷台の箱 3.1m（モデルは車体を 0.06m 細め、箱を 3.14m にして外接枠をそろえた）。
- 会社の色（#821。鉄道の郵便車と同じ決まり）: 荷台の箱の車体は色2、箱の細い帯は色1、運転台は色1（屋根は含まない）。屋根は運転台・箱とも淡い灰。
  段は面の向きで決まる（common.player_paint）。下に塗る色は灰。
- 夜の灯り（#963）: 前照灯と尾灯だけを光らせる（road_vehicle_parts.lit_lamps）。運転台の窓は光らせない。
- 部品は tools/blender/road_vehicle_parts.py（道路の車両の共通部品）。
"""
import vehicles as V
from common import FACE_STEPS, box, mat, player_paint
from road_vehicle_parts import arch_wheel, base_materials, head_lamp, lit_lamps, mail_mark, paint, place, skirt
from vehicle_parts import side_y

CELL = 256
ORIGIN_Y = 192
VARIANTS = V.DIRECTIONS

L = 7.0
DRAW_L = 6 * V.M_PER_UNIT
SCALE = (DRAW_L / L, 1.62, 1.18)
W = 2.2
HW = W / 2 - 0.06                     # 車体の半幅。車輪のアーチとホイール（外 0.085m）を前の PIL の絵の幅に収める
CAB_X = -0.25 * L
Z_FLOOR, Z_CAB, Z_VAN = 0.5, 2.5, 3.14   # 箱は 3.14m（車体を細くした分、後ろの上の角が下がるので外接枠をそろえる）
ROUND = 0.26                          # 屋根の縁の丸み（m）
AXLES = (-0.95, -5.5)
YELLOW = (240, 200, 60)
ROOF = (208, 210, 212)               # 屋根は淡い灰（会社の色にしない）
RED = (196, 40, 36)
WIN_Z = (1.4, 2.1)
PILLAR = (-0.07, 0.07)
BAND_Z = (0.62, 0.95)                 # 箱の下の帯（色1）の高さ
JOINTS = (-2.15, -3.35, -6.1)         # 横の戸の前後の縁と、後ろの板の継ぎ目の x
ROOF_SEAM = -4.4                      # 荷台の箱の屋根の継ぎ目の x（箱の真ん中。#1243）
MARK = (-4.75, 0.74, 1.25, 2.6)       # 郵便の印: 真ん中の x・長さの半分・下・上（mail_truck と同じ大きさ）


# 塗りの彩度（sat）は、描くと前の PIL の絵より 0.1 ほど淡くなる分を先に上げる（road_vehicle_parts.vivid）
def materials():
    m = base_materials("post")
    m["body"] = paint("post_body", YELLOW, gain=1.0, height=3.1, sat=0.95)   # 荷台の箱の車体（色2）
    m["cab"] = paint("post_cab", YELLOW, gain=1.0, height=3.1, sat=0.95)     # 運転台の車体（色1。箱と段を分けるため材質を分ける）
    m["line"] = paint("post_line", YELLOW)   # 戸の縁と継ぎ目
    m["roof"] = paint("post_roof", ROOF, gain=0.975, grime=0.0)   # 0.98 だと本体の 15 ビットの丸めの境で薄い点が散る（mail_truck と同じ値）
    m["rseam"] = paint("post_rseam", (210, 207, 207), gain=0.84, grime=0.0)   # 屋根の板の継ぎ目（空の青みを打ち消す、わずかに暖かい灰）
    # 前照灯は昼に光らせず、淡い黄色の塗りで前の PIL の絵の灯りに見えるようにする（灰色の小さい面では見えなかった）
    m["lamp"] = mat("post_lampface", (0.92, 0.82, 0.50), rough=0.7, spec=0.2)
    m["red"] = paint("post_red", RED, gain=1.2, sat=0.5)
    m["chrome"] = mat("post_chrome", (0.40, 0.41, 0.43), rough=0.5, metal=0.5)   # 鏡面だと 1px の白い点が散った
    return m


def cab(P, m):
    x0, x1 = 0.0, CAB_X
    box("cab", x1, x0, -HW, HW, Z_FLOOR, Z_CAB - 0.06, m["cab"], bevel=ROUND, seg=4, parent=P)
    box("cabroof", x1 + 0.12, x0 - 0.2, -HW + 0.14, HW - 0.14, Z_CAB - 0.12, Z_CAB, m["roof"], bevel=0.1, seg=3, parent=P)
    # 前: 2 枚の大きな窓（間に柱）・前照灯 2 つ・横の格子・明るいバンパー
    box("wsf", -0.04, 0.012, -HW + 0.12, HW - 0.12, WIN_Z[0] - 0.05, WIN_Z[1] + 0.05, m["dark"], bevel=0.03, parent=P)
    for s in (-1, 1):
        y0, y1 = (0.05, HW - 0.18) if s > 0 else (-HW + 0.18, -0.05)
        box(f"wsg{s}", -0.03, 0.02, y0, y1, WIN_Z[0], WIN_Z[1], m["glass"], parent=P)
        head_lamp(P, m, f"{s}", 0.02, s * (HW - 0.3), 0.86, r=0.21)
    # 2 枚の窓の間の柱（車体の色）。前の PIL の絵の 1px の柱に合わせ、画素の列にそろうように中心から少しずらす
    box("wspost", -0.04, 0.03, PILLAR[0], PILLAR[1], WIN_Z[0] - 0.05, WIN_Z[1] + 0.05, m["cab"], parent=P)
    box("grillf", -0.03, 0.012, -0.55, 0.55, 0.7, 1.05, m["dark"], bevel=0.02, parent=P)
    box("grill", -0.02, 0.02, -0.5, 0.5, 0.74, 1.01, m["mesh"], parent=P)
    box("bumper", -0.1, 0.03, -HW + 0.06, HW - 0.06, 0.3, 0.5, m["chrome"], bevel=0.04, parent=P)
    # 側面: 右は扉（窓と、後ろの合わせ目）、左は窓。運転台の後ろの壁に沿う
    for s in (-1, 1):
        ys = (HW - 0.02, HW + 0.012) if s > 0 else (-HW - 0.012, -HW + 0.02)
        box(f"swg{s}", x1 + 0.35, -0.3, *ys, WIN_Z[0], WIN_Z[1], m["glass"], parent=P)
    ys = (HW - 0.02, HW + 0.01)
    box("doorseam", x1 + 0.2, x1 + 0.26, *ys, 0.62, WIN_Z[1], m["dark"], parent=P)
    box("doorhandle", x1 + 0.32, x1 + 0.48, HW, HW + 0.025, 1.22, 1.3, m["chrome"], parent=P)


def van(P, m):
    x0, x1 = CAB_X - 0.02, -L
    box("van", x1, x0, -HW, HW, Z_FLOOR, Z_VAN - 0.06, m["body"], bevel=ROUND, seg=4, parent=P)
    box("vanroof", x1 + 0.12, x0 - 0.12, -HW + 0.14, HW - 0.14, Z_VAN - 0.12, Z_VAN, m["roof"], bevel=0.1, seg=3, parent=P)
    box("rseam", ROOF_SEAM - 0.07, ROOF_SEAM + 0.07, -HW + 0.24, HW - 0.24, Z_VAN - 0.03, Z_VAN + 0.006, m["rseam"], parent=P)   # 屋根の板の継ぎ目
    for s in (-1, 1):
        # 色1 の帯は箱の下の端に置く（1.12〜1.3m の細い線だと、縮めた側面に点が散った。#1012）
        box(f"stripe{s}", x1 + 0.2, x0 - 0.02, *side_y(s, HW, -0.01, 0.016), *BAND_Z, m["red"], parent=P)
        for k, x in enumerate(JOINTS):   # 横の戸の縁と板の継ぎ目（1 段下の線）
            box(f"line{s}{k}", x - 0.055, x + 0.055, *side_y(s, HW, -0.02, 0.009), BAND_Z[1] + 0.006, Z_VAN - 0.45, m["line"], parent=P)
        mail_mark(P, "post", s, s, HW + 0.002, MARK[0], MARK[1], MARK[2], MARK[3])
    # 後ろ: 観音開きの扉の合わせ目・取っ手・尾灯・バンパー
    # 合わせ目と縁は車体の 1 段下の線（#1243。前の暗い線は 1px に満たず、縮めると消えた）。縁は尾灯の上から
    top = Z_VAN - 0.45
    box("rdseam", x1 - 0.015, x1 + 0.01, -0.09, 0.09, 0.62, top - 0.03, m["line"], parent=P)
    for s in (-1, 1):
        box(f"rdl{s}", x1 - 0.013, x1 + 0.01, *side_y(s, HW - 0.2, -0.05, 0.05), 1.05, top - 0.03, m["line"], parent=P)
    box("rdt", x1 - 0.011, x1 + 0.01, -HW + 0.15, HW - 0.15, top - 0.02, top + 0.12, m["line"], parent=P)
    for s in (-1, 1):
        box(f"rhandle{s}", x1 - 0.035, x1 + 0.0, s * 0.13 - 0.05, s * 0.13 + 0.05, 1.3, 1.5, m["chrome"], parent=P)
        box(f"rtail{s}", x1 - 0.03, x1 + 0.01, s * (HW - 0.2) - 0.09, s * (HW - 0.2) + 0.09, 0.7, 0.95, m["tail_off"], parent=P)
        box(f"rtailf{s}", x1 - 0.036, x1 - 0.03, *side_y(s, HW - 0.2, -0.13, 0.09), 0.69, 0.95, m["tail"], parent=P)   # 夜に光るのは後ろの面だけ（丸い角の外に、前の見える向きでも横の面が映る。#963）
    box("rbumper", x1 - 0.06, x1 + 0.08, -HW + 0.08, HW - 0.08, 0.28, 0.48, m["dark"], bevel=0.04, parent=P)


def build(variant):
    P = place("post_truck", variant, SCALE)
    m = lit_lamps(materials())
    cab(P, m)
    van(P, m)
    skirt(P, m, -0.12, -L + 0.06, HW - 0.04, 0.08, Z_FLOOR + 0.05, AXLES, arch=0.55)
    for k, x in enumerate(AXLES):
        for s in (-1, 1):
            arch_wheel(P, m, f"{k}{s}", x, s, HW, r=0.42, arch=0.55)
    # 荷台の箱の車体は色2（明るい黄が浮くので 1 段下、線はその 1 段下。上の丸い縁は側面と同じ段。#1012）
    player_paint(P, {m["body"]: -1, m["line"]: -2}, sub=True, steps=dict(FACE_STEPS, top=FACE_STEPS["side"]))
    player_paint(P, {m["cab"]: 0, m["red"]: 0})           # 運転台と箱の細い帯は色1
    return P
