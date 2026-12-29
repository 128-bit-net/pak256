"""ボンネット型の郵便のトラック（pak256_mail_truck_1930）の Blender モデル（#1456）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（tools/vehicles.py の DIRECTIONS）。
- 運転台は tools/blender/bonnet_parts.py の bonnet_cab（明るい枠の放熱器・車輪だけを覆う丸い泥よけ）。前後はほかのボンネット型の 0.86 倍（length 6 で荷室の長さを取る）。
  色・放熱器・バンパー・車輪（黒いタイヤと灰のホイール）は、同じ年代のトラック（furniture_truck_1930 など）と同じ材質。
- 荷室は左右へ丸く下りる屋根の箱。後ろの車輪も黒い弧の泥よけで覆う。
- 会社の色と印は mail_truck と同じ決まり: 運転台と下の帯 = 色1、箱 = 色2、屋根 = 淡い灰、白い封筒。
- 大きさ: 実物 7m × 2.5m を、親の拡大 (9.9 / 7, 1.40, 1.30) で描く（length 6。幅 24px は mail_truck と同じ）。
- 夜: 前照灯と、下の帯の尾灯だけ。
"""
import bonnet_parts as B
import vehicles as V
from body_parts import dome, plan, side_box, stack
from common import FACE_STEPS, PLAYER_UNDER, box, mat, player_paint
from road_vehicle_parts import ladder_frame, mail_mark, place, tail_lamps, wheel

CELL = 256
ORIGIN_Y = 192
VARIANTS = V.DIRECTIONS
L = 7.0
SCALE = (6 * V.M_PER_UNIT / L, 1.40, 1.30)
HW = 1.25
VAN_HW = 1.20
CAB_SCALE = B.X_SCALE * 0.86           # 運転台と鼻の前後の倍率
WHEEL_R = 0.50
AXLES = (-0.86, -5.45)
FLOOR, BAND_TOP, EAVE, TOP = 0.80, 1.22, 2.62, 2.92


def build(variant):
    P = place("mail_truck_1930", variant, SCALE)
    m = B.truck_materials("m1930")
    m["van"] = mat("m1930_van", PLAYER_UNDER, rough=0.45, spec=0.5)
    m["line"] = mat("m1930_line", PLAYER_UNDER, rough=0.45, spec=0.5)
    m["band"] = mat("m1930_band", PLAYER_UNDER, rough=0.45, spec=0.5)
    m["roof"] = mat("m1930_roof", (0.60, 0.61, 0.62), rough=0.7, noise=(2.0, 0.04))
    m["seam"] = mat("m1930_seam", (0.40, 0.41, 0.42), rough=0.7)

    xc = B.bonnet_cab(P, m, HW, AXLES[0], WHEEL_R, top=2.42, grille="shell", fender_style="round", x_scale=CAB_SCALE)
    x0, x1 = xc - 0.05, -L + 0.03
    ladder_frame(P, m, -0.4, -L + 0.06, 0.62, 0.45, FLOOR + 0.02, AXLES, arch=0.58, under_hw=0.98, under_z=(0.28, FLOOR + 0.02))
    box("arch", AXLES[1] - 0.6, AXLES[1] + 0.6, -0.90, 0.90, 0.40, FLOOR + 0.05, m["dark"], parent=P)
    box("rsill", -L + 0.012, -L + 0.30, -HW + 0.14, HW - 0.14, 0.34, FLOOR + 0.02, m["under"], bevel=0.03, parent=P)
    tail_lamps(P, m, -L, 0.94, z0=0.88, z1=1.14, half=0.15)     # 下の帯の中（車体の下に下げると、垂れて見える）
    for k, x in enumerate(AXLES):
        for s in (-1, 1):
            wheel(P, m, f"{k}{s}", x, s, HW - 0.02, r=WHEEL_R, dual=k == 1)

    # 荷室の箱と、左右へ丸く下りる屋根
    r = (0.06, 0.06)
    stack("van", [(z, plan(x0, x1, VAN_HW, r)) for z in (FLOOR, BAND_TOP, 1.9, EAVE)], lambda x, y, z, k: "band" if z < BAND_TOP else "van", m, P, cap="van")
    a, b = x0 + 0.22, x1 - 0.02          # 屋根の前は運転台の上へ少し張り出す
    stack("roof", [(EAVE - 0.02, plan(a, b, VAN_HW + 0.04, (0.05, 0.05)))] + [(z, plan(a - q * 0.1, b + q * 0.1, VAN_HW + 0.04 - q, (0.05, 0.05))) for z, q in dome(EAVE + 0.05, TOP, 0.75)],
          lambda x, y, z, k: "roof", m, P)
    for k in range(1, 4):               # 屋根の板の継ぎ目（丸みに沿う細い帯）
        x = b + (a - b) * k / 4
        stack(f"seam{k}", [(z + 0.012, plan(x + 0.05, x - 0.05, VAN_HW + 0.04 - q + 0.006, (0.01, 0.01))) for z, q in dome(EAVE + 0.05, TOP, 0.75)],
              lambda x, y, z, k: "seam", m, P)
    xm = (x0 + x1) / 2 + 0.05
    for s in (-1, 1):
        for k, x in enumerate((x1 + 0.10, xm - 0.98, xm + 0.98, x0 - 0.10)):       # 板の継ぎ目（角の柱と、印の前後）
            side_box(P, f"post{s}{k}", s, VAN_HW, x - 0.05, x + 0.05, BAND_TOP + 0.01, EAVE - 0.03, m["line"], 0.016)
        mail_mark(P, "m1930", s, s, VAN_HW + 0.004, xm, 0.72, 1.40, 2.42)
        B.fender(P, f"rfender{s}", s, m["fender"], AXLES[1], WHEEL_R, 0.62, 0.64, 0.80, HW + 0.01, a0=2, a1=178)
    # 後ろの観音開きの扉
    box("rseam", x1 - 0.02, x1 + 0.02, -0.035, 0.035, BAND_TOP + 0.01, EAVE - 0.08, m["dark"], parent=P)
    for s in (-1, 1):
        box(f"rwin{s}", x1 - 0.022, x1 + 0.02, s * 0.56 - 0.28, s * 0.56 + 0.28, 1.98, 2.38, m["glass"], parent=P)
        box(f"rhandle{s}", x1 - 0.028, x1, s * 0.15 - 0.05, s * 0.15 + 0.05, 1.52, 1.74, m["chrome"], parent=P)
    player_paint(P, {m["van"]: -1, m["line"]: -2}, sub=True, steps=dict(FACE_STEPS, top=FACE_STEPS["side"]))
    player_paint(P, {m["band"]: 0})
    return P
