"""郵便馬車（pak256_horse_mail）の Blender モデル（#1456）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（tools/vehicles.py の DIRECTIONS）。馬は歩く姿勢。

馬 2 頭・御者台・車輪は乗合馬車と同じ部品。側面に窓の無い短い箱で、length 5（乗合馬車は 6）。
- 会社の色: 荷室の車体 = 色2（決まりの段より 1 段下）、下の帯 = 色1。屋根は淡い灰、側面に白い封筒の印。
  荷室の前の壁（御者の後ろ）は木の色（色2 だと、御者とランタンの間に切れ端が並んで見える）。
- 夜: 御者の脇のランタン 2 つと、後ろの赤い灯だけ（荷室の窓は光らせない）。
"""
import vehicles as V
from body_parts import dome, plan, side_box, stack
from carriage_parts import lantern, materials, person, spoke_wheel, team
from common import FACE_STEPS, PLAYER_UNDER, box, mat, player_paint
from road_vehicle_parts import mail_mark, place

CELL = 256
ORIGIN_Y = 192
VARIANTS = V.DIRECTIONS
SCALE = (9 * V.M_PER_UNIT / 12.0, 1.22, 1.30)
L = 5 * V.M_PER_UNIT / SCALE[0]          # 6.67m
XF, XR = -3.66, -L + 0.07
HW, HW_LOW = 0.98, 0.80
FLOOR, BELT, EAVE, TOP = 0.74, 1.36, 2.50, 2.84
WHEELS = ((-3.50, 0.50), (-5.66, 0.68))
SEAT = 1.56


def build(variant):
    P = place("horse_mail", variant, SCALE)
    m = materials("hmail")
    m["frame"] = m["dark"]                # body_parts.stack が使う
    m["van"] = mat("hmail_van", PLAYER_UNDER, rough=0.42, spec=0.5)
    m["line"] = mat("hmail_line", PLAYER_UNDER, rough=0.42, spec=0.5)
    m["band"] = mat("hmail_band", PLAYER_UNDER, rough=0.42, spec=0.5)
    m["roof"] = mat("hmail_roof", (0.60, 0.61, 0.62), rough=0.7, noise=(2.0, 0.04))
    m["seam"] = mat("hmail_seam", (0.40, 0.41, 0.42), rough=0.7)
    m["panel"] = mat("hmail_panel", (0.42, 0.25, 0.115), rough=0.6, noise=(6.0, 0.12))
    m["front"] = mat("hmail_front", (0.36, 0.225, 0.115), rough=0.7, noise=(6.0, 0.06))

    hands = (-3.02, 0.0, 2.02)
    team(P, m, "walk", hands, -3.4, coats=("chestnut", "chestnut"))
    person(P, m, "postman", -3.38, 0.0, SEAT, (0.150, 0.190, 0.290), hat="cap", hands=hands)

    # 荷室: 裾のすぼまった胴（車輪は膨らみの下に入る）
    r = (0.07, 0.08)
    rings = [(z, plan(XF, XR, hw, r)) for z, hw in ((FLOOR, HW_LOW), (0.95, 0.85), (1.18, 0.94), (BELT, HW), (1.9, HW), (EAVE, HW))]
    stack("van", rings, lambda x, y, z, k: "band" if z < BELT else "van", m, P, cap="van")
    # 屋根: 左右へ丸く下りる（両端は立つ）。前は御者の頭の後ろまで少し張り出す
    a, b = XF + 0.16, XR - 0.05
    stack("roof", [(EAVE - 0.03, plan(a, b, HW + 0.05, (0.06, 0.06)))] + [(z, plan(a - q * 0.12, b + q * 0.12, HW + 0.05 - q, (0.06, 0.06))) for z, q in dome(EAVE + 0.05, TOP, 0.66)],
          lambda x, y, z, k: "roof", m, P)
    for k in range(1, 3):               # 屋根の板の継ぎ目（丸みに沿う細い帯）
        x = b + (a - b) * k / 3
        stack(f"seam{k}", [(z + 0.012, plan(x + 0.05, x - 0.05, HW + 0.05 - q + 0.006, (0.01, 0.01))) for z, q in dome(EAVE + 0.05, TOP, 0.66)],
              lambda x, y, z, k: "seam", m, P)
    for s in (-1, 1):
        for k, x in enumerate((XR + 0.09, XF - 0.09)):      # 角の柱
            side_box(P, f"corner{s}{k}", s, HW, x - 0.055, x + 0.055, BELT + 0.01, EAVE - 0.03, m["line"], 0.014)
        mail_mark(P, "hmail", s, s, HW + 0.004, (XF + XR) / 2, 0.62, 1.55, 2.38)

    box("front", XF - 0.05, XF + 0.014, -HW + 0.015, HW - 0.015, BELT + 0.01, EAVE + 0.02, m["front"], parent=P)   # 前の壁

    # 後ろ: 観音開きの戸（合わせ目・小さい窓・取っ手）と踏み段
    box("rseam", XR - 0.02, XR + 0.02, -0.035, 0.035, BELT + 0.01, 2.42, m["dark"], parent=P)
    for s in (-1, 1):
        box(f"rwin{s}", XR - 0.022, XR + 0.02, s * 0.44 - 0.23, s * 0.44 + 0.23, 1.94, 2.30, m["glass"], parent=P)
        box(f"rhandle{s}", XR - 0.045, XR, s * 0.14 - 0.05, s * 0.14 + 0.05, 1.58, 1.78, m["brass"], parent=P)
    box("step", -L, XR + 0.10, -0.46, 0.46, 0.44, 0.55, m["wood"], parent=P)
    box("tl", XR - 0.05, XR + 0.04, -0.76, -0.46, 0.92, 1.238, m["tail"], parent=P)

    # 御者台
    box("foot", -3.40, -2.92, -0.64, 0.64, 1.06, 1.16, m["wood"], parent=P)
    box("toe", -2.97, -2.90, -0.625, 0.625, 1.10, 1.54, m["panel"], bevel=0.02, parent=P)
    box("boot", XF - 0.02, -3.34, -0.64, 0.64, 0.86, SEAT - 0.10, m["panel"], bevel=0.03, parent=P)
    box("seat", XF - 0.02, -3.26, -0.70, 0.70, SEAT - 0.10, SEAT + 0.02, m["leather"], bevel=0.04, parent=P)
    for s in (-1, 1):
        lantern(P, m, f"{s}", XF + 0.13, s * 1.10, 1.95)      # 箱の外へ張り出す（低く内側だと、後ろ向きで箱に隠れて夜の灯が欠ける）

    # 台車
    box("under", XR + 0.10, -3.05, -0.52, 0.52, 0.42, FLOOR + 0.02, m["dark"], parent=P)
    for k, (x, rad) in enumerate(WHEELS):
        box(f"axle{k}", x - 0.07, x + 0.07, -0.86, 0.86, rad - 0.07, rad + 0.07, m["iron"], parent=P)
        for s in (-1, 1):
            spoke_wheel(P, m, f"{k}{s}", x, s, 1.0, rad, spokes=8 if k == 0 else 10)
    player_paint(P, {m["van"]: -1, m["line"]: -2}, sub=True, steps=dict(FACE_STEPS, top=FACE_STEPS["side"]))
    player_paint(P, {m["band"]: 0}, steps=dict(FACE_STEPS, top=5, bottom=3))
    return P
