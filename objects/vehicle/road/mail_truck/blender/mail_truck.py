"""郵便のトラック（pak256_mail_truck）の Blender モデル（#763）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（tools/vehicles.py の DIRECTIONS）。
- 1930 年代の郵便の箱車: 低い運転台（前の 3 割。前の平らな形）と、背の高い荷台の箱（後ろの 7 割）。赤の車体。
- 荷台の箱の下に帯（0.5〜1.12m）、側面に横の戸・板の継ぎ目・郵便の印の白い封筒（#1012）。後ろは観音開きの扉。
- 大きさは Blender にする前の PIL の絵（draw_vehicles.py の pak256_mail_truck）と同じ: 実物 7m × 2.2m を、親の拡大 (9.9 / 7, 1.62, 1.18) で描く。
  運転台 2.3m・荷台の箱 3.0m（モデルは箱を 3.05m・箱と運転台の半幅を 0.065m 細めて、外接枠と幅 24px をそろえた）。
- 会社の色（#821。鉄道の郵便車と同じ決まり）: 荷台の箱の車体は色2（決まりの段より 1 段下、線はその 1 段下。#1012）、下の帯は色1、運転台は色1（戸は 2 段下。屋根の縁まで）。荷台の箱の屋根は淡い灰。
  段は面の向きで決まる（common.player_paint）。下に塗る色は灰。
- 夜の灯り（#963）: 前照灯と尾灯だけを光らせる（road_vehicle_parts.lit_lamps）。運転台の窓は光らせない。荷台の箱の後ろの窓も光らせない（郵便の荷室）。
- 部品は tools/blender/road_vehicle_parts.py（道路の車両の共通部品）。
"""
import vehicles as V
from common import FACE_STEPS, box, player_paint
from road_vehicle_parts import base_materials, detail_materials, lit_lamps, mail_mark, paint, place, truck_1930
from vehicle_parts import side_y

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
BAND_TOP = 1.12                      # 箱の下の帯の上の端（後ろの尾灯 1.15m のすぐ下まで）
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
    m.update(detail_materials("mail", CAB_RED, sat=0.6))
    m["body"] = paint("mail_cab", CAB_RED, sat=0.6)
    m["door"] = paint("mail_door", CAB_RED, sat=0.6)   # 運転台の戸（車体より 2 段下にするため、材質を分ける）
    # 箱の側面は屋根より暗い塗り（光の決まりのままだと e・w 向きで側面が屋根より明るく、箱の角が読めなかった。
    # 前の PIL の絵は屋根 0.90・側面 0.67 の明るさ）
    m["van"] = paint("mail_van", VAN_RED, gain=0.95, height=3.0, sat=0.6)
    m["yellow"] = paint("mail_yellow", YELLOW, gain=1.15, sat=0.16)
    # 箱の側面の描き込み（#1012）。線・戸・帯の下の影は、会社の色の暗い段なので、材質を分ける（build の player_paint）
    for k in ("line", "vdoor", "low"):
        m[k] = paint(f"mail_{k}", VAN_RED)
    m["roof"] = paint("mail_roof", ROOF, gain=0.975, grime=0.0)   # 荷台の箱の屋根は淡い灰（会社の色にしない）（明るさは post_truck とほぼ同じ。0.98 だと本体の 15 ビットの丸めの境で薄い点が散った。既定の 1.25 だと白く飛ぶ）
    m["rseam"] = paint("mail_rseam", (206, 206, 214), gain=0.84, grime=0.0)   # 屋根の板の継ぎ目（屋根の 0.88 倍ほど）
    return m


def van(P, m):
    """荷台の箱: 箱・屋根の板（縁を丸める）・下の黄色の帯・細い黄色の線・後ろの観音開きの扉。"""
    x0, x1 = CAB_X - 0.04, -L
    HW = VAN_HW
    box("van", x1, x0, -HW, HW, Z_FLOOR, Z_VAN - 0.1, m["van"], bevel=0.08, parent=P)
    box("vanroof", x1 + 0.04, x0 - 0.04, -HW + 0.04, HW - 0.04, Z_VAN - 0.16, Z_VAN, m["roof"], bevel=0.08, seg=3, parent=P)
    for k in (1, 2, 3):   # 屋根の板の継ぎ目（薄い 1px の線。側面の線・印に比べて屋根だけが無地の広い面だった）
        x = x1 + (x0 - x1) * k / 4
        box(f"rseam{k}", x - 0.06, x + 0.06, -HW + 0.12, HW - 0.12, Z_VAN - 0.03, Z_VAN + 0.006, m["rseam"], parent=P)
    # 下の帯（4 面を巻く。前の面は運転台に隠れる）。1.6〜1.9m にあった細い線は、縮めた画面で側面に会社の色1 の点が散ったので無くした（#1012）
    box("band", x1 - 0.015, x0 + 0.008, -HW - 0.015, HW + 0.015, Z_FLOOR + 0.02, BAND_TOP, m["yellow"], parent=P)
    # 後ろの扉: 合わせ目（暗い）と取っ手、扉の上の小さな窓 2 枚
    box("rdseam", x1 - 0.02, x1 + 0.01, -0.03, 0.03, BAND_TOP + 0.01, Z_VAN - 0.3, m["dark"], parent=P)
    for s in (-1, 1):
        box(f"rwin{s}", x1 - 0.02, x1 + 0.01, s * 0.55 - 0.3, s * 0.55 + 0.3, 2.15, 2.65, m["glass"], parent=P)
        box(f"rhandle{s}", x1 - 0.04, x1 + 0.0, s * 0.12 - 0.05, s * 0.12 + 0.05, 1.3, 1.5, m["hub"], parent=P)
        box(f"rtail{s}", x1 - 0.03, x1 + 0.01, s * (HW - 0.18) - 0.1, s * (HW - 0.18) + 0.1, 1.15, 1.4, m["tail"], parent=P)


LINE = 0.11    # 継ぎ目・戸の縁の太さ（前後の向き。約 1px）
LINE_Z = 0.15  # 同（高さの向き）
DOOR = (-3.52, -2.42)           # 荷台の横の戸（後ろ・前の端の x）
JOINTS = (-6.1,)                # 側面の板の継ぎ目
MARK = (-4.8, 0.74, 1.2, 2.6)  # 封筒の印: 真ん中の x・半分の長さ・下・上


def details(P, m):
    """荷台の箱の描き込み（#1012）: 横の戸（縁と板）・板の継ぎ目・封筒の印・帯の下の縁の影、後ろの扉の縁。
    外の面は箱から 0.02m まで（正面・真後ろの幅を変えない）。"""
    HW, top = VAN_HW, Z_VAN - 0.33   # 線の上の端。後ろの扉の上の縁（さらに LINE_Z 上まで）が、箱の丸めた縁（2.87）より下（上へ出すと、奥の側の縁が屋根の外に 1px のぞく）
    for s in (-1, 1):
        def side(name, a, b, z0, z1, out, key, s=s):
            box(f"{name}{s}", a, b, *side_y(s, HW, -0.02 - out, out), z0, z1, m[key], parent=P)
        side("vdoor", DOOR[0], DOOR[1], BAND_TOP + 0.025, top - 0.015, 0.006, "vdoor")   # 上下の端は縁の線より 1.5cm 内（同じ平面で重ねない）
        for k, x in enumerate(DOOR):
            side(f"vdl{k}", x - LINE / 2, x + LINE / 2, BAND_TOP + 0.01, top, 0.016, "line")
        for k, x in enumerate(JOINTS):
            side(f"vj{k}", x - LINE / 2, x + LINE / 2, BAND_TOP + 0.01, top, 0.016, "line")
        side("vlow", -L + 0.01, CAB_X - 0.05, Z_FLOOR + 0.03, Z_FLOOR + 0.03 + LINE_Z * 1.2, 0.019, "low")
        xm, half, z0, z1 = MARK
        mail_mark(P, "mail", s, s, HW + 0.012, xm, half, z0, z1)
    # 後ろの扉の縁（尾灯の上から。尾灯の光る画素を変えない）
    x = -L
    for s in (-1, 1):
        box(f"rdl{s}", x - 0.016, x + 0.01, s * (HW - 0.09) - 0.04, s * (HW - 0.09) + 0.04, 1.55, top, m["line"], parent=P)
    box("rdt", x - 0.014, x + 0.01, -HW + 0.09, HW - 0.09, top, top + LINE_Z, m["line"], parent=P)


def build(variant):
    P = place("mail_truck", variant, SCALE)
    m = lit_lamps(materials())
    truck_1930(P, m, m["body"], L, CAB_HW, CAB_X, FRAME_HW, AXLES, Z_FLOOR, Z_CAB, sill_hw=VAN_HW, rear_arch=True, tanks=False)
    van(P, m)
    details(P, m)
    # 荷台の箱の車体は色2（明るい黄が浮くので 1 段下。#1012）。上の丸めた縁は側面と同じ段（上の段だと、屋根の下に明るい点が並ぶ）
    # 戸の板は周りと同じ段、継ぎ目は 1 段だけ下（戸を暗く・線を濃くすると、縮めた側面がまだらになった）
    player_paint(P, {m["van"]: -1, m["vdoor"]: -1, m["line"]: -2}, sub=True, steps=dict(FACE_STEPS, top=FACE_STEPS["side"]))
    player_paint(P, {m["body"]: 0, m["door"]: -2, m["doorline"]: -1, m["yellow"]: 0, m["low"]: -2})   # 運転台・下の帯は色1
    return P
