"""乗合馬車（pak256_horse_omnibus）の Blender モデル（#1410）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（tools/vehicles.py の DIRECTIONS）。馬は歩く姿勢。

2 頭立ての箱形。客室の中に向かい合わせの長い腰掛け（8 人ずつ）と、後ろの乗り口に立つ人で、20 人くらい。
- 実物 8.0m（馬を含む。客室 3.6m）× 2.0m（車輪のこしきを入れて 2.15m）× 2.86m（明かり取りの上まで）。拡大はバスと同じ（1.2375・1.22・1.30）で、描く長さ 9.9m = `length` 6。
- 会社の色1: 窓の下の胴（前 = 段 5・側面 = 4・後ろ = 3。今のバスと同じ「窓の下だけ」）。窓から上は淡い灰、屋根は淡い布の色。
- 夜: 側窓（油の灯の暖色。後ろの戸のガラスは光らせない）、御者の脇のランタン 2 つ、後ろの赤い灯。
"""
import litwin
import vehicles as V
from body_parts import dome, plan, side_box, stack
from carriage_parts import lantern, materials, person, spoke_wheel, team
from common import FACE_STEPS, PLAYER_UNDER, box, cyl, light_mat, mat, player_paint
from road_vehicle_parts import place
from vehicle_parts import side_y

CELL = 256
ORIGIN_Y = 192
VARIANTS = V.DIRECTIONS
SCALE = (9 * V.M_PER_UNIT / 12.0, 1.22, 1.30)
L = 6 * V.M_PER_UNIT / SCALE[0]          # 8.0m
XF, XR = -3.86, -7.36                    # 客室の前と後ろの面
HW, HW_LOW = 1.0, 0.80
FLOOR, BELT, EAVE, TOP = 0.72, 1.46, 2.36, 2.68
WIN_Z, WIN_EDGE = (1.58, 2.24), 0.13
WHEELS = ((-3.48, 0.50), (-6.42, 0.68))
SEAT = 1.52


def build(variant):
    P = place("horse_omnibus", variant, SCALE)
    m = materials("omni")
    m["window"] = light_mat(m["glass"], "window")
    m["frame"] = m["dark"]
    m["body"] = mat("omni_body", (0.62, 0.61, 0.57), rough=0.42, spec=0.5, noise=(3.0, 0.03), coat=0.3)
    m["roof"] = mat("omni_roof", (0.50, 0.47, 0.40), rough=0.75, noise=(2.0, 0.05))
    m["panel"] = mat("omni_panel", (0.42, 0.25, 0.115), rough=0.6, noise=(6.0, 0.12))
    m["lining"] = mat("omni_lining", (0.72, 0.58, 0.27), rough=0.5)
    m["band"] = mat("omni_band", PLAYER_UNDER, rough=0.4, spec=0.5)

    hands = (-3.02, 0.0, 1.98)
    team(P, m, "walk", hands, -3.4)
    person(P, m, "driver", -3.48, 0.0, SEAT, (0.050, 0.075, 0.055), hands=hands)

    # 客室: 裾のすぼまった胴（車輪は膨らみの下に入る）と、丸い屋根
    r = (0.10, 0.12)
    rings = [(FLOOR, plan(XF, XR, HW_LOW, r)), (0.92, plan(XF, XR, 0.86, r)), (1.18, plan(XF, XR, 0.95, r)), (BELT, plan(XF, XR, HW, r)), (1.9, plan(XF, XR, HW, r)), (EAVE, plan(XF, XR, HW, r))]
    stack("saloon", rings, lambda x, y, z, k: "band" if z < BELT else "body", m, P, cap="body")
    stack("roof", [(EAVE - 0.02, plan(XF + 0.12, -7.96, HW + 0.05, (0.2, 0.2)))] + [(z, plan(XF + 0.12 - q * 0.5, -7.96 + q * 0.5, HW + 0.05 - q, (0.2, 0.2))) for z, q in dome(EAVE + 0.05, TOP, 0.62)],
          lambda x, y, z, k: "roof", m, P)
    # 屋根の真ん中の、低い明かり取り（この時代の客車に多い形。上の面が広いので、ここで時代を読ませる）
    box("clere", -7.05, XF - 0.35, -0.36, 0.36, TOP - 0.06, TOP + 0.10, m["dark"], parent=P)
    box("clereroof", -7.13, XF - 0.27, -0.42, 0.42, TOP + 0.10, TOP + 0.18, m["roof"], bevel=0.03, parent=P)
    for s in (-1, 1):
        side_box(P, f"lining{s}", s, HW, XR + 0.05, XF - 0.05, BELT - 0.02, BELT + 0.07, m["lining"], 0.03)      # 帯の上の飾り線
        side_box(P, f"gutter{s}", s, HW + 0.05, -7.80, XF - 0.05, EAVE - 0.05, EAVE + 0.05, m["wood"], 0.012)

    # 窓: 片側 5 枚
    n, x0, x1, gap = 5, XR + 0.20, XF - 0.20, 0.16
    w = (x1 - x0 + gap) / n
    top = WIN_Z[1] - WIN_EDGE
    for s in (-1, 1):
        for k in range(n):
            a = x0 + k * w
            side_box(P, f"wg{s}{k}", s, HW, a, a + w - gap, WIN_Z[0], top, m["window"], 0.015)
            side_box(P, f"we{s}{k}", s, HW, a, a + w - gap, top, WIN_Z[1], m["glass"], 0.015)
    # 前の壁に窓は付けない（暗い窓の前だと、御者が見えなくなる）

    # 後ろの乗り口: 床・踏み段・戸・丸い手すり板・柱・車掌
    box("deck", -7.94, XR, -0.88, 0.88, 0.60, 0.72, m["wood"], parent=P)
    box("step", -L, -7.70, -0.50, 0.50, 0.26, 0.38, m["wood"], parent=P)
    box("stepback", -7.86, -7.40, -0.60, 0.60, 0.20, 0.62, m["dark"], parent=P)
    box("rdoor", XR - 0.02, XR + 0.02, -0.36, 0.36, 0.76, 2.22, m["wood"], parent=P)
    box("rdoorg", XR - 0.035, XR + 0.02, -0.27, 0.27, 1.56, 2.12, m["glass"], parent=P)
    for s in (-1, 1):
        box(f"dashs{s}", -7.90, XR, *side_y(s, 0.84, 0.0, 0.055), 0.735, 1.42, m["band"], parent=P)
        box(f"dashl{s}", -7.93, XR, *side_y(s, 0.84, 0.0, 0.08), 1.42, 1.50, m["lining"], parent=P)
        cyl(f"post{s}", -7.86, s * 0.90, 1.50, 0.055, 1.76, "z", m["brass"], verts=10, parent=P)
    # 後ろの板は左の 2/3。右の 1/3 が乗り口（右側通行の歩道の側）
    box("dash", -7.93, -7.86, -0.90, 0.28, 0.70, 1.42, m["band"], bevel=0.02, parent=P)
    box("dashr", -7.95, -7.85, -0.92, 0.30, 1.42, 1.508, m["lining"], parent=P)
    person(P, m, "guard", -7.62, -0.22, 0.72, (0.045, 0.060, 0.115), sit=False)
    # 後ろの灯: 真後ろの向きで 3×2 画素ちょうど（端が画素の途中だと角が欠けて、赤い十字に見えた）
    box("tl", -7.975, -7.93, -0.837, -0.478, 0.886, 1.145, m["tail"], parent=P)

    # 御者台: 足を置く板と、反った前の板、腰掛けの箱
    box("foot", -3.42, -2.98, -0.62, 0.62, 1.04, 1.14, m["wood"], parent=P)
    box("dashf", -3.03, -2.965, -0.605, 0.605, 1.08, 1.52, m["leather"], bevel=0.02, parent=P)
    box("boot", XF - 0.02, -3.42, -0.62, 0.62, 0.86, SEAT - 0.10, m["panel"], bevel=0.03, parent=P)
    box("seat", XF - 0.02, -3.34, -0.68, 0.68, SEAT - 0.10, SEAT + 0.02, m["leather"], bevel=0.04, parent=P)
    for s in (-1, 1):
        lantern(P, m, f"{s}", XF + 0.13, s * 0.90, 1.52)

    # 台車: 暗い下回り・車軸・車輪
    box("under", -7.30, -3.05, -0.52, 0.52, 0.42, FLOOR + 0.02, m["dark"], parent=P)
    for k, (x, rad) in enumerate(WHEELS):
        box(f"axle{k}", x - 0.07, x + 0.07, -0.86, 0.86, rad - 0.07, rad + 0.07, m["iron"], parent=P)
        for s in (-1, 1):
            spoke_wheel(P, m, f"{k}{s}", x, s, 1.0, rad, spokes=8 if k == 0 else 10)
    litwin.align(P, edge=False)
    player_paint(P, {m["band"]: 0}, steps=dict(FACE_STEPS, top=5, bottom=3))
    return P
