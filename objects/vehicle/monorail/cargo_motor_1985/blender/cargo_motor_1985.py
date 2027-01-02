"""モノレールの貨物の動力車の 2 代目（1985 年、速い形。#1808）の Blender モデル。MIT License。tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。

共有の部品は ../../monorail/blender/parts_monorail.py。長さ（10m、length 6）・位置・高さは 1930 年の動力車と同じ。両端に運転室のある前後同形。
- 前面: 腰から屋根まで長く倒れたくさび形に、横いっぱいの一枚窓。灯りは横長の四角。
- 側面: 会社の色の車体に、長いよろい戸 1 枚。屋根: 低く長い放熱器の箱と、大きな送風機 2 つ。裾: 台車の覆いをつないだ、真ん中を切り上げた裾。
- 会社の色1 は車体の側面と前後（1930 年の動力車と同じ流儀）。下の端の細い帯と屋根は灰。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "..", "..", "monorail", "blender"))
import gap  # noqa: E402
import parts_monorail as K  # noqa: E402
import vehicles as V  # noqa: E402
from common import cyl  # noqa: E402
from vehicle_parts import hull, side_y  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS

L = V.length_units(10.0) * V.M_PER_UNIT
SILL_BAND = 2.26                         # 車体の下の端の灰の帯の上
GLASS = (3.02, 4.20)                     # 前の窓の下端・上端
TOP = 4.50                               # 車体の肩
SLANT = 1.40                             # 肩での後退
BOW, NOSE_N = 0.18, 6.0
CUT = ((0.0, 0.0), (3.45, 0.0), (4.00, 0.75), (4.8, 0.75))
GEAR = (2.30, 0.84, 4.96)                # 放熱器の箱: 半分の長さ・半幅・上端


def back(z):
    return SLANT * max(0.0, z - 2.84) / (TOP - 2.84)


def rows():
    zs = (K.FLOOR, SILL_BAND, 2.84, GLASS[0], 3.90, GLASS[1], TOP)
    out = [(z, K.SHW, 0.12 if z == K.FLOOR else back(z), BOW) for z in zs]
    return out + [(4.64, K.SHW - 0.12, SLANT + 0.16, BOW), (4.72, K.SHW - 0.40, SLANT + 0.36, BOW)]


def pick(where, at, z):
    if where == "top" or z > TOP:
        return "roof"
    if z < SILL_BAND:
        return "body"
    if where == "end" and GLASS[0] < z < GLASS[1] and abs(at) < 0.955:
        return "dark" if abs(at) > 0.90 else ("glass_hi" if z > 3.90 else "glass")
    return "pc"


def build(variant):
    P, m = K.car(variant), K.materials()
    sh = K.Shell(L, rows(), NOSE_N, sides=(2.0,))
    sh.build(P, m, pick)
    sh.skirt(P, m, CUT)
    for sgn in (1, -1):
        for s in (-1, 1):
            a, b = sorted((s * 0.66, s * 1.32))
            sh.panel(P, f"lbox{sgn}{s}", sgn, a, b, 2.38, 2.80, 0.012, m["dark"])
            a, b = sorted((s * 0.74, s * 1.24))
            sh.lamp(P, f"lamp{sgn}{s}", sgn, ((a, 2.45), (b, 2.45), (b, 2.73), (a, 2.73)), 0.022, m["lamp_lit"] if sgn > 0 else m["tail_lit"])
    gap.trim_ends(P, L)

    S = K.Side(P, m, L)
    for s in (-1, 1):
        for e in (-1, 1):
            a, b = sorted((e * 2.36, e * 3.22))                                     # 運転室の戸と、その前の三角の側窓
            S.plate("door", s, a, b, SILL_BAND + 0.02, 4.26, -0.01, 0.014, "door")
            S.plate("dwin", s, a + 0.12, b - 0.12, 3.20, 4.06, -0.005, 0.022, "glass")
            for name, grow, d1, key in (("cwin", 0.07, 0.008, "dark"), ("cglass", 0.0, 0.016, "glass")):
                ys = side_y(s, K.SHW, -0.02, d1)
                edge = ((3.44 - grow, 3.20 - grow), (4.12 + 1.6 * grow, 3.20 - grow), (3.44 - grow, 4.06 + grow), (3.50 + grow, 4.06 + grow))
                hull(f"{name}{s}{e}", [(S.c + e * u, y, z) for u, z in edge for y in ys], m[key], P)
            S.lid(s, *sorted((e * 1.75, e * 4.15)), 0.50, 1.50)
        S.plate("louver", s, -2.06, 2.06, 2.78, 4.14, -0.01, 0.014, "door")
        for z in (3.02, 3.62):
            S.plate(f"bar{z}", s, -1.92, 1.92, z, z + 0.30, -0.005, 0.026, "grille")
    u, hw, top = GEAR
    S.roof_box("gear", -u, u, hw, 4.68, top, "equip", 0.30, 0.10)
    for e in (-1, 1):
        cyl(f"fan{e}", S.c + e * 0.98, 0.0, top, 0.60, 0.03, "z", m["gap"], parent=P)
        cyl(f"hub{e}", S.c + e * 0.98, 0.0, top + 0.01, 0.18, 0.04, "z", m["equip"], verts=12, parent=P)
    return K.finish(P, m)
