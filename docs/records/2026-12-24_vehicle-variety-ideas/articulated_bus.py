"""連節バスの案（#1074。1980 年ごろの角ばった連節バス）の Blender モデル。MIT License。

変種は "<車体>_<向き>"（front = 前の車体、rear = 後ろの車体）。前と後ろは別の車両で、つなぎ目の幌を半分ずつ持つ。
- 大きさ: 今の路線バスと同じ倍率（長さ 1.2375・幅 1.22・高さ 1.30）。length は前 8・後ろ 6（合わせて 14 = 23.1m。実物の約 18.7m）。
- 窓の下は会社の色1（裾は 1 段下）、上は淡い灰。扉は進む向きの右だけに 3 か所。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import litwin
import vehicles as V
from common import box, cyl, keep_color
from road_vehicle_parts import place
from variety_parts import basics, bellows, company, dome, end_box, face_panel, plan, road_wheel, side_box, stack, window

CELL = 256
ORIGIN_Y = 192
PARTS = {"front": 8, "rear": 6}     # length
VARIANTS = tuple(f"{p}_{d}" for p in PARTS for d in V.DIRECTIONS)

SCALE = (9 * V.M_PER_UNIT / 12.0, 1.22, 1.30)
HW = 1.25
SKIRT, LOW, BELT, EAVE, TOP = 0.34, 0.72, 1.42, 2.92, 3.24
WIN = (1.46, 2.64)
BEL = 0.52                          # 幌の、片側の車体が持つ長さ（実物の m）
WHEEL_R = 0.5
AXLES = {"front": (-2.45, -7.75), "rear": (-3.75,)}
DOORS = {"front": ((-0.22, -1.42), (-4.35, -5.75)), "rear": ((-1.15, -2.55),)}   # 右の側面


def materials():
    m = basics("abus")
    m["pc"] = company("abus_pc")
    m["pc_low"] = company("abus_pc_low", -1)
    m["pc_door"] = company("abus_pc_door", -2)
    m["lamp"] = keep_color(m["lamp"])
    return m


def rake(z):
    """前の面の、窓の段から上の後退"""
    return 0.16 * max(0.0, min(1.0, (z - BELT) / (EAVE - BELT)))


def shell(P, m, x0, x1, front, back):
    """車体: 角の丸い箱。前の面は窓の段から少し後ろへ傾ける。front・back は、そこが外の端（丸い角）か幌の側か"""
    rf, rb = ((0.16, 0.16) if front else (0.03, 0.03)), ((0.12, 0.14) if back else (0.03, 0.03))
    back_off = rake if front else (lambda z: 0.0)
    rings = [(z, plan(x0 - back_off(z), x1, HW, rf, rb)) for z in (SKIRT, LOW, BELT, 2.2, EAVE)]
    rings += [(z, plan(x0 - back_off(EAVE) - d * 0.6 * front, x1 + d * 0.6 * back, HW - d, rf, rb)) for z, d in dome(EAVE, TOP, 0.3)[1:]]
    inner = {}
    if not front:
        inner["f"] = x0 - 0.02
    if not back:
        inner["b"] = x1 + 0.02

    def pick(x, y, z, k):
        if ("f" in inner and x > inner["f"]) or ("b" in inner and x < inner["b"]):   # 幌の側の端の面
            return "frame"
        return ("pc_low", "pc", "light", "light")[k] if k < 4 else "roof"
    stack("shell", rings, pick, m, P, cap="roof")
    box("uframe", x1 + 0.1, x0 - 0.1, -HW + 0.12, HW - 0.12, 0.2, SKIRT + 0.02, m["frame"], parent=P)


def roof_gear(P, m, hatches, ac=None):
    for k, x in enumerate(hatches):
        box(f"hatch{k}", x - 0.42, x + 0.42, -0.42, 0.42, TOP - 0.02, TOP + 0.05, m["gear"], bevel=0.03, parent=P)
        box(f"hatcht{k}", x - 0.32, x + 0.32, -0.32, 0.32, TOP + 0.05, TOP + 0.065, m["light"], parent=P)
    if ac:
        x0, x1 = ac
        box("ac", x1, x0, -0.8, 0.8, TOP - 0.05, TOP + 0.16, m["light"], bevel=0.06, parent=P)
        for x in ((x0 * 3 + x1) / 4, (x0 + x1 * 3) / 4):
            cyl(f"acf{x:.2f}", x, 0.0, TOP + 0.165, 0.42, 0.02, "z", m["fan"], verts=24, parent=P)


def sides(P, m, part, x0, x1, bays):
    """窓の列: 暗いゴムの枠を通した上に、窓を 1 枚ずつ置く（細い柱が残る）。bays は側面ごとの窓の区切り"""
    for s in (-1, 1):
        for k, (a, b) in enumerate(bays[s]):
            side_box(P, f"wr{s}{k}", s, HW, a, b, WIN[0], WIN[1] + 0.04, m["dark"], 0.012, bevel=0.03)
            n = max(1, round(abs(a - b) / 1.5))
            w = (a - b) / n
            for i in range(n):
                window(P, m, f"{s}{k}{i}", s, HW, a - i * w - 0.07, a - (i + 1) * w + 0.07, WIN[0] + 0.05, WIN[1], out=0.024)
    for k, (a, b) in enumerate(DOORS[part]):
        side_box(P, f"dlow{k}", 1, HW, a, b, SKIRT + 0.06, BELT, m["pc_door"], 0.02)
        side_box(P, f"dup{k}", 1, HW, a, b, BELT, WIN[1] + 0.12, m["gear"], 0.02)
        mid, g = (a + b) / 2, 0.07
        for i, (u, v) in enumerate(((a - g, mid + g / 2), (mid - g / 2, b + g))):
            side_box(P, f"dg{k}{i}", 1, HW, u, v, 0.78, WIN[1] + 0.02, m["glass"], 0.034, depth=0.028)


def front_face(P, m):
    """前: 大きな 1 枚窓・上の行先表示・四角い前照灯・暗い下の帯（1980 年代の角ばった顔）"""
    fx = -0.02

    def face(y, z):
        return fx - rake(z)
    face_panel(P, "wsf", face, -1.12, 1.12, BELT - 0.04, 2.98, m["dark"], 0.008)     # 窓と行先表示を囲む黒い面
    for s in (-1, 1):
        face_panel(P, f"ws{s}", face, *((0.03, 1.04) if s > 0 else (-1.04, -0.03)), BELT + 0.04, 2.6, m["fglass"], 0.016, depth=0.036)
        end_box(P, f"hlf{s}", fx, 1, *sorted((s * 0.6, s * 1.1)), 0.76, 1.12, m["dark"], 0.008, bevel=0.02)
        end_box(P, f"hl{s}", fx, 1, *sorted((s * 0.66, s * 1.05)), 0.82, 1.06, m["lamp"], 0.018, depth=0.036)
    face_panel(P, "sign", face, -0.82, 0.82, 2.7, 2.9, m["amber"], 0.016, depth=0.024)
    end_box(P, "grille", fx, 1, -0.5, 0.5, 0.82, 1.02, m["frame"], 0.012)
    box("bump", -0.3, 0.0, -HW + 0.03, HW - 0.03, 0.26, 0.56, m["under"], bevel=0.05, parent=P)
    side_box(P, "drv", -1, HW, -0.28, -1.32, WIN[0], WIN[1] + 0.04, m["dark"], 0.012, bevel=0.03)
    side_box(P, "drvg", -1, HW, -0.36, -1.25, WIN[0] + 0.05, WIN[1], m["glass"], 0.024)


def rear_face(P, m, x):
    end_box(P, "rwf", x, -1, -0.95, 0.95, 1.6, 2.62, m["dark"], 0.012, bevel=0.04)
    end_box(P, "rwg", x, -1, -0.86, 0.86, 1.7, 2.41, m["window"], 0.022, depth=0.036)
    end_box(P, "rwe", x, -1, -0.86, 0.86, 2.41, 2.54, m["glass"], 0.022, depth=0.036)
    end_box(P, "rgr", x, -1, -0.62, 0.62, 0.66, 1.16, m["frame"], 0.014)
    for s in (-1, 1):
        end_box(P, f"tl{s}", x, -1, *sorted((s * 0.84, s * 1.1)), 0.7, 1.22, m["tail"], 0.02)
    box("rbump", x - 0.016, x + 0.25, -HW + 0.03, HW - 0.03, 0.26, 0.52, m["under"], bevel=0.05, parent=P)


def build(variant):
    part, d = variant.split("_")
    P = place("abus", d, SCALE)
    m = materials()
    L = PARTS[part] * V.M_PER_UNIT / SCALE[0]
    if part == "front":
        x0, x1 = -0.02, -L + BEL
        shell(P, m, x0, x1, True, False)
        front_face(P, m)
        bays = {-1: ((-1.5, x1 + 0.18),), 1: ((-1.55, -4.22), (-5.88, x1 + 0.18))}
        roof_gear(P, m, (-2.6, -8.6), ac=(-4.0, -7.2))
        bellows(P, m, "r", x1 + 0.02, -L, HW - 0.06, 0.42, TOP - 0.1)
    else:
        x0, x1 = -BEL, -L + 0.02
        shell(P, m, x0, x1, False, True)
        rear_face(P, m, x1)
        bays = {-1: ((x0 - 0.18, x1 + 0.25),), 1: ((-2.68, x1 + 0.25),)}
        roof_gear(P, m, (-1.6, -5.9))
        bellows(P, m, "f", 0.0, x0 - 0.02, HW - 0.06, 0.42, TOP - 0.1)
    sides(P, m, part, x0, x1, bays)
    for k, x in enumerate(AXLES[part]):
        for s in (-1, 1):
            side_box(P, f"arch{k}{s}", s, HW, x - 0.68, x + 0.68, 0.24, 1.16, m["dark"], 0.012, bevel=0.14, depth=0.3)
            road_wheel(P, m, f"{k}{s}", x, s, HW + 0.03, WHEEL_R, dual=False)
    litwin.align(P, edge=False)
    return P
