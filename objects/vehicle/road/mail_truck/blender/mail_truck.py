"""郵便のトラック（pak256_mail_truck）の Blender モデル（#763）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（tools/vehicles.py の DIRECTIONS）。
- 1930 年代の郵便の箱車: 低い運転台（前の 3 割。前の平らな形）と、背の高い荷台の箱（後ろの 7 割）。赤の車体。
- 荷台の箱の下に黄色の帯（前の PIL の絵の 0.5〜1.0m）、側面と後ろに細い黄色の線（1.6〜1.9m）。後ろは観音開きの扉。
- 大きさは Blender にする前の PIL の絵（draw_vehicles.py の pak256_mail_truck）と同じ: 実物 7m × 2.2m を、親の拡大 (9.9 / 7, 1.62, 1.18) で描く。
  運転台 2.3m・荷台の箱 3.0m（モデルは箱を 3.05m・箱と運転台の半幅を 0.065m 細めて、外接枠と幅 24px をそろえた）。
- 会社の色（#821。鉄道の郵便車と同じ決まり）: 荷台の箱の車体は色2、下の帯と細い線は色1、運転台は色1（戸は 2 段下。屋根の縁まで）。荷台の箱の屋根は淡い灰。
  段は面の向きで決まる（common.player_paint）。下に塗る色は灰。
- 夜の灯り（#963）: 前照灯と尾灯だけを光らせる（road_vehicle_parts.lit_lamps）。運転台の窓は光らせない。荷台の箱の後ろの窓も光らせない（郵便の荷室）。
- 部品は tools/blender/road_vehicle_parts.py（道路の車両の共通部品）。
"""
import vehicles as V
from common import box, player_paint
from road_vehicle_parts import base_materials, lit_lamps, paint, place, truck_1930

CELL = 256
ORIGIN_Y = 192
VARIANTS = V.DIRECTIONS

L = 7.0
DRAW_L = 6 * V.M_PER_UNIT
SCALE = (DRAW_L / L, 1.62, 1.18)
W = 2.2
HW = W / 2
CAB_X = -0.3 * L                     # 運転台の後ろの端（車体の長さの 3 割）
Z_FLOOR, Z_CAB, Z_VAN = 0.5, 2.3, 3.05   # 箱は 3.05m（屋根の縁を丸めた分、前の PIL の絵の 3.0m の箱と外接枠をそろえる）
FRAME_HW = 0.9
VAN_HW = HW - 0.065                  # 荷台の箱と運転台の半幅（後ろの車輪のホイール（外 0.085m）まで前の PIL の絵の幅 24px に収める。
CAB_HW = VAN_HW                      # 運転台を箱より広くすると、後ろから運転台の側面が箱の脇に 1px 見えた）
AXLES = (-0.8, -5.6)
CAB_RED = (190, 52, 44)
VAN_RED = (200, 62, 52)
YELLOW = (236, 220, 120)
ROOF = (208, 210, 212)


# 塗りの彩度（sat）は、描くと前の PIL の絵より 0.1 ほど淡くなる分を先に上げる（road_vehicle_parts.vivid）
def materials():
    m = base_materials("mail")
    m["body"] = paint("mail_cab", CAB_RED, sat=0.6)
    m["door"] = paint("mail_door", CAB_RED, sat=0.6)   # 運転台の戸（車体より 2 段下にするため、材質を分ける）
    # 箱の側面は屋根より暗い塗り（光の決まりのままだと e・w 向きで側面が屋根より明るく、箱の角が読めなかった。
    # 前の PIL の絵は屋根 0.90・側面 0.67 の明るさ）
    m["van"] = paint("mail_van", VAN_RED, gain=0.95, height=3.0, sat=0.6)
    m["yellow"] = paint("mail_yellow", YELLOW, gain=1.15, sat=0.16)
    m["roof"] = paint("mail_roof", ROOF, gain=0.98, grime=0.0)   # 荷台の箱の屋根は淡い灰（会社の色にしない）（明るさは post_truck と同じ gain 0.98。既定の 1.25 だと白く飛ぶ）
    return m


def van(P, m):
    """荷台の箱: 箱・屋根の板（縁を丸める）・下の黄色の帯・細い黄色の線・後ろの観音開きの扉。"""
    x0, x1 = CAB_X - 0.04, -L
    HW = VAN_HW
    box("van", x1, x0, -HW, HW, Z_FLOOR, Z_VAN - 0.1, m["van"], bevel=0.08, parent=P)
    box("vanroof", x1 + 0.04, x0 - 0.04, -HW + 0.04, HW - 0.04, Z_VAN - 0.16, Z_VAN, m["roof"], bevel=0.08, seg=3, parent=P)
    # 下の黄色の帯（4 面を巻く。前の面は運転台に隠れる）と、側面・後ろの細い線
    box("band", x1 - 0.015, x0 + 0.0, -HW - 0.015, HW + 0.015, Z_FLOOR + 0.02, 1.0, m["yellow"], parent=P)
    for s in (-1, 1):
        y0, y1 = (HW - 0.01, HW + 0.012) if s > 0 else (-HW - 0.012, -HW + 0.01)
        box(f"stripe{s}", x1 + 0.25, x0 - 0.25, y0, y1, 1.6, 1.9, m["yellow"], parent=P)
    box("stripeb", x1 - 0.012, x1 + 0.01, -HW + 0.2, HW - 0.2, 1.6, 1.9, m["yellow"], parent=P)
    # 後ろの扉: 合わせ目（暗い）と取っ手、扉の上の小さな窓 2 枚
    box("rdseam", x1 - 0.02, x1 + 0.01, -0.03, 0.03, 1.02, Z_VAN - 0.3, m["dark"], parent=P)
    for s in (-1, 1):
        box(f"rwin{s}", x1 - 0.02, x1 + 0.01, s * 0.55 - 0.3, s * 0.55 + 0.3, 2.15, 2.65, m["glass"], parent=P)
        box(f"rhandle{s}", x1 - 0.04, x1 + 0.0, s * 0.12 - 0.05, s * 0.12 + 0.05, 1.3, 1.5, m["hub"], parent=P)
        box(f"rtail{s}", x1 - 0.03, x1 + 0.01, s * (HW - 0.18) - 0.1, s * (HW - 0.18) + 0.1, 1.15, 1.4, m["tail"], parent=P)


def build(variant):
    P = place("mail_truck", variant, SCALE)
    m = lit_lamps(materials())
    truck_1930(P, m, m["body"], L, CAB_HW, CAB_X, FRAME_HW, AXLES, Z_FLOOR, Z_CAB, sill_hw=VAN_HW, rear_arch=True)
    van(P, m)
    player_paint(P, {m["van"]: 0}, sub=True)                       # 荷台の箱の車体は色2
    player_paint(P, {m["body"]: 0, m["door"]: -2, m["yellow"]: 0})   # 運転台・下の帯・細い線は色1
    return P
