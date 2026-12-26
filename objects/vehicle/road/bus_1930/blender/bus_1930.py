"""ボンネットバス（pak256_bus_1930）の Blender モデル（#1290）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（tools/vehicles.py の DIRECTIONS）。
1930 年に買える戦前の形: 鼻（縦長の放熱器・独立した前照灯・流れる黒い泥よけ）の後ろに、丸い屋根と角の丸い後ろの客室。
平らな前面のバスは pak256_bus・pak256_city_bus。屋根に空調は無い（低い換気のふたと、前の行先表示だけ）。

- 実物 12m × 2.5m × 3.2m。親の空オブジェクトを (14.85/12, 1.22, 1.30) 倍にする（長さ 9 単位 × 1.65m = 14.85m。pak256_bus と同じ長さ・幅・高さ）。
- 置き方: 車体の前の端（バンパー）を右側の車線の基準点に置き、進む向きに前を向ける（road_vehicle_parts.place）。
- 扉は右側（進む向きの右。右側通行で歩道の側）で、鼻のすぐ後ろと、後ろの車輪の後ろ。左の側面は運転席の窓と客席の窓だけ。
- 会社の色1（#821）: 窓の下（鼻と、客室の窓の下の面）。面の向きで前 = 段 5・左右 = 段 4・後ろ = 段 3（common.player_paint）、鼻の上の面は段 5。
  戸の下の板は 1 段下。窓から上の車体は淡い灰で、泥よけは黒。
- 夜の灯り（#963）: 客席の側窓・後ろの窓・前照灯・尾灯を光らせる。前の窓・運転席の横の窓・扉・行先表示は光らせない。
  光る窓は上の端の WIN_EDGE を元のガラスで残す。
"""
import math

import litwin
import vehicles as V
from body_parts import basics, dome, plan, side_box, stack
from bonnet_parts import bonnet_materials, fender, head_lamps, loft, radiator
from common import FACE_STEPS, PLAYER_UNDER, box, cyl, keep_color, light_mat, mat, player_paint
from road_vehicle_parts import place, skirt, wheel
from vehicle_parts import hull, side_y

CELL = 256
ORIGIN_Y = 192
VARIANTS = V.DIRECTIONS

SCALE = (9 * V.M_PER_UNIT / 12.0, 1.22, 1.30)
L = 12.0                           # 実物の長さ（m）
HW = 1.25
XF, XR = -2.45, -L + 0.12          # 客室の前と後ろの面（後ろは予備の車輪の厚みを残す）
FLOOR, BELT, EAVE, TOP = 0.42, 1.48, 2.66, 3.20
WHEELS = (-1.42, -8.75)
WHEEL_R = 0.5
WIN_Z = (1.60, 2.50)
WIN_EDGE = 0.13                    # 光る窓の上の端に残す、元のガラスの高さ（絵で約 1px。city_bus.py と同じ）
DOORS = ((-3.62, -2.72), (-11.30, -10.40))
DRIVER = (-3.50, -2.78)            # 左の側面の運転席の窓（光らせない）


def spread(x0, x1, n, gap):
    """x0〜x1（後ろ・前）に、柱 gap をあけて n 枚の窓を並べる"""
    w = (x1 - x0 + gap) / n
    return tuple((x0 + k * w, x0 + (k + 1) * w - gap) for k in range(n))


WINDOWS = {-1: spread(-11.45, -3.72, 7, 0.22), 1: spread(-10.18, -3.84, 6, 0.22)}


def materials():
    m = basics("bus1930")
    m.update(bonnet_materials("bus1930"))
    m["lamp"] = keep_color(m["lamp"])
    m["window"] = light_mat(m["glass"], "window")
    m["body"] = mat("bus1930_body", (0.62, 0.63, 0.64), rough=0.42, spec=0.5, noise=(3.0, 0.03), coat=0.3)
    m["roof"] = mat("bus1930_roof", (0.72, 0.72, 0.70), rough=0.6, noise=(2.0, 0.04), bump=(60, 0.03))
    m["vent"] = mat("bus1930_vent", (0.44, 0.44, 0.43), rough=0.6)
    m["gutter"] = mat("bus1930_gutter", (0.30, 0.31, 0.32), rough=0.6)
    m["amber"] = mat("bus1930_dest", (0.62, 0.42, 0.10), rough=0.4)
    m["band"] = mat("bus1930_band", PLAYER_UNDER, rough=0.4, spec=0.5)       # 会社の色（build の player_paint で段を付ける）
    m["band_low"] = mat("bus1930_band_low", PLAYER_UNDER, rough=0.4, spec=0.5)   # 戸の板・鼻の通風口（1 段下）
    return m


def saloon(P, m):
    """客室: 角の丸い平面を積み、肩から上を丸い屋根にする。窓の下は会社の色、上は淡い灰"""
    r, rr = (0.12, 0.22), (0.34, 0.36)
    rings = [(z, plan(XF, XR, HW, r, rr)) for z in (FLOOR, 0.9, BELT, 2.1, EAVE)]
    rings += [(z, plan(XF - d * 0.45, XR + d * 0.55, HW - d, r, rr)) for z, d in dome(EAVE, TOP, 0.85, k=7)[1:]]
    stack("saloon", rings, lambda x, y, z, k: "band" if z < BELT else "body" if z < EAVE + 0.1 else "roof", m, P, cap="roof")
    for s in (-1, 1):     # 雨どい（屋根と窓の上の壁の境の線。1px）
        side_box(P, f"gutter{s}", s, HW, XR + 0.36, XF - 0.12, EAVE - 0.05, EAVE + 0.08, m["gutter"], 0.012)
    for k, x in enumerate((-4.6, -7.1, -9.6)):     # 屋根の低い換気のふた
        box(f"vent{k}", x - 0.34, x + 0.34, -0.26, 0.26, TOP - 0.05, TOP + 0.08, m["vent"], bevel=0.05, parent=P)
    skirt(P, m, XF, XR, HW - 0.05, 0.05, FLOOR + 0.02, (WHEELS[1],), arch=0.70)


def nose(P, m):
    loft("hood", P, m["band"], [(-0.24, 0.50, 0.52, 1.42), (-1.0, 0.58, 0.52, 1.50), (-2.0, 0.72, 0.52, 1.57), (XF - 0.05, 0.98, 0.52, 1.60)])
    for s in (-1, 1):
        side_box(P, f"louver{s}", s, 0.63, -1.95, -1.2, 1.12, 1.32, m["band_low"], 0.05, depth=0.12)
        fender(P, f"fender{s}", s, m["fender"], WHEELS[0], WHEEL_R, 0.86, 0.68, 0.50, HW + 0.02, a1=110, tail=(-2.62, 0.42))
        box(f"step{s}", DOORS[0][0], -2.55, *side_y(s, HW - 0.25, 0.0, 0.28), 0.30, 0.42, m["fender"], bevel=0.02, parent=P)   # 踏み板
    radiator(P, m, -0.12, 0.50, 0.46, 1.48, (0.13, 0.14), "shell", depth=0.16)
    head_lamps(P, m, -0.34, 0.86, 1.14, 0.22, 0.36)
    box("bumper", -0.12, 0.0, -HW + 0.05, HW - 0.05, 0.18, 0.42, m["chrome"], bevel=0.04, parent=P)
    # バンパーと鼻・泥よけの間をふさぐ暗い台（すき間から地面が見えると、バンパーが浮いて見える）
    box("apron", -0.8, -0.10, -HW + 0.12, HW - 0.12, 0.08, 0.50, m["dark"], parent=P)


def front(P, m):
    """客室の前の面: 2 枚の立った窓と、上の行先表示"""
    for s in (-1, 1):
        y0, y1 = side_y(s, 0.06, 0.0, HW - 0.24)
        box(f"ws{s}", XF - 0.04, XF + 0.02, y0, y1, 1.68, 2.48, m["fglass"], bevel=0.02, parent=P)
    box("dest", XF - 0.5, XF + 0.008, -0.66, 0.66, 2.62, 2.94, m["dark"], bevel=0.03, parent=P)
    box("destl", XF - 0.1, XF + 0.018, -0.56, 0.56, 2.67, 2.90, m["amber"], parent=P)


def sides(P, m):
    top = WIN_Z[1] - WIN_EDGE
    for s, windows in WINDOWS.items():
        for k, (x0, x1) in enumerate(windows):
            side_box(P, f"wg{s}{k}", s, HW, x0, x1, WIN_Z[0], top, m["window"], 0.015)
            side_box(P, f"we{s}{k}", s, HW, x0, x1, top, WIN_Z[1], m["glass"], 0.015)
    side_box(P, "drvwin", -1, HW, *DRIVER, *WIN_Z, m["glass"], 0.015)
    for k, (x0, x1) in enumerate(DOORS):     # 戸: 暗い縁・下は会社の色の板・上はガラス
        side_box(P, f"door{k}", 1, HW, x0, x1, FLOOR + 0.02, 2.56, m["dark"], 0.012)
        side_box(P, f"doorp{k}", 1, HW, x0 + 0.12, x1 - 0.12, FLOOR + 0.12, 1.40, m["band_low"], 0.024, depth=0.02)
        side_box(P, f"doorg{k}", 1, HW, x0 + 0.12, x1 - 0.12, 1.56, 2.46, m["fglass"], 0.024, depth=0.02)


def back(P, m):
    """後ろの面: 小さな窓・予備の車輪・尾灯・バンパー"""
    top = 2.42 - WIN_EDGE
    box("rw", XR - 0.015, XR + 0.03, -0.60, 0.60, 1.72, top, m["window"], parent=P)
    box("rwe", XR - 0.015, XR + 0.03, -0.60, 0.60, top, 2.42, m["glass"], parent=P)
    cyl("spare", XR - 0.05, 0.0, 1.02, 0.40, 0.12, "x", m["rubber"], verts=32, parent=P)
    cyl("spareh", XR - 0.105, 0.0, 1.02, 0.22, 0.02, "x", m["hub"], verts=20, parent=P)
    for s in (-1, 1):
        box(f"tl{s}", XR - 0.03, XR + 0.10, *side_y(s, 0.70, 0.0, 0.28), 0.62, 0.96, m["tail"], parent=P)
    box("rbump", -L, XR + 0.1, -HW + 0.08, HW - 0.08, 0.20, 0.40, m["chrome"], bevel=0.04, parent=P)


def build(variant):
    P = place("bus_1930", variant, SCALE)
    m = materials()
    saloon(P, m)
    nose(P, m)
    front(P, m)
    sides(P, m)
    back(P, m)
    for k, x in enumerate(WHEELS):
        for s in (-1, 1):
            wheel(P, m, f"{k}{s}", x, s, HW + (0.075 if k else 0.01), r=WHEEL_R, dual=k == 1)
    for s in (-1, 1):
        # 後ろの車輪は車体に覆われる: 側面に暗い半円の口を開け、車輪をその外に出す
        y0, y1 = side_y(s, HW, -0.1, 0.012)
        arc = [(WHEELS[1] + 0.68 * math.cos(math.pi * i / 16), WHEEL_R + 0.58 * math.sin(math.pi * i / 16)) for i in range(17)]
        hull(f"arch{s}", [(x, y, z) for x, z in arc + [(WHEELS[1] - 0.68, 0.1), (WHEELS[1] + 0.68, 0.1)] for y in (y0, y1)], m["dark"], P)
        fender(P, f"rfender{s}", s, m["fender"], WHEELS[1], WHEEL_R, 0.72, 0.62, HW - 0.3, HW + 0.03, a0=2, a1=178, lip=0.12)
    litwin.align(P, edge=False)   # 光る面を向きごとに画素の境にそろえる（#1012）
    # 段はどの面も 3〜5（窓の下の帯の決まり）。1 段下の板は、縁の後ろ向きの細い面が段 2 にならないようにする
    player_paint(P, {m["band"]: 0}, steps=dict(FACE_STEPS, top=5))
    player_paint(P, {m["band_low"]: -1}, steps=dict(FACE_STEPS, top=5, rear=4, bottom=4))
    return P
