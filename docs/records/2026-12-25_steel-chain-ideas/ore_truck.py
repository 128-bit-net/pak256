"""鉱石のトラックの案（1960 年代。#1171）の Blender モデル。MIT License。

今の貨物トラックの 2 代目（tools/blender/truck_1960_parts.py）の運転台と車台に、運転台の上まで庇を出した、深い岩用の荷台を載せる。
石炭のトラック 2 形（赤茶の四角いダンプ）とは、庇と、底が後ろへ跳ね上がる形・暗い黄の色で見分ける。行は empty・Eisenerz。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_load as Q
import vehicles as V
from common import box, mat
from road_vehicle_parts import lin, place, split_variant
from truck_1960_parts import FLOOR, HW, L, SCALE, cab, chassis, materials
from vehicle_parts import hull, side_y

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Eisenerz")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)


def bed(m):
    m["rock"] = mat("ot_rock", lin((176, 130, 52), 1.10), rough=0.55, spec=0.3, noise=(3.0, 0.07), bump=(30, 0.04))
    m["rock_dk"] = mat("ot_rock_dk", lin((122, 88, 38), 1.05), rough=0.6, noise=(3.0, 0.06))
    m["rock_in"] = mat("ot_rock_in", lin((104, 82, 62), 0.9), rough=0.8, noise=(5.0, 0.14))
    m.update(Q.load_mats("ot"))


def build(variant):
    row, d = split_variant(variant)
    P = place("ore_truck", d, SCALE)
    m = materials(bed)
    x0 = cab(P, m)
    chassis(P, m, x0)
    x0 -= 0.12
    xb = -L + 0.02
    t = 0.09
    top, tail = 2.12, 1.86
    prof = ((x0, FLOOR), (xb + 1.25, FLOOR), (xb, FLOOR + 0.46), (xb, tail), (x0, top))      # 底の後ろが跳ね上がる
    e = HW - 0.04
    for s in (-1, 1):
        hull(f"wall{s}", [(x, y, z) for x, z in prof for y in side_y(s, e, -t, 0.0)], m["rock"], P)
        for i in range(5):
            x = x0 - 0.16 - i * (x0 - xb - 0.5) / 4
            zf = FLOOR + 0.03 + max(0.0, (xb + 1.25 - x) / 1.25) * 0.46
            zt = top + (tail - top) * (x0 - x) / (x0 - xb)
            box(f"rib{s}{i}", x - 0.07, x + 0.07, *side_y(s, e, -0.02, 0.05), zf, zt - 0.09, m["rock_dk"], parent=P)
        hull(f"rim{s}", [(x, y, z + o) for x, z in ((x0 - 0.01, top), (xb - 0.0, tail)) for o in (-0.12, 0.01) for y in side_y(s, e, -t - 0.02, 0.045)], m["rock_dk"], P)
    hull("floor", [(x, y, z + o) for x, z in ((x0 - 0.05, FLOOR + 0.02), (xb + 1.25, FLOOR + 0.02), (xb + 0.02, FLOOR + 0.47)) for o in (0.0, 0.1) for y in (-e + t - 0.01, e - t + 0.01)], m["rock_in"], P)
    box("front", x0 - 0.08, x0 + 0.02, -e + 0.02, e - 0.02, FLOOR + 0.01, 2.74, m["rock"], bevel=0.02, parent=P)
    for y in (-0.7, 0.0, 0.7):
        box(f"fr{y}", x0 + 0.01, x0 + 0.06, y - 0.07, y + 0.07, FLOOR + 0.05, 2.7, m["rock_dk"], parent=P)
    box("canopy", x0 - 0.02, -0.62, -e + 0.04, e - 0.04, 2.74, 2.83, m["rock"], bevel=0.025, parent=P)      # 運転台の上の庇
    for y in (-0.62, 0.0, 0.62):
        box(f"cr{y}", x0 + 0.02, -0.68, y - 0.06, y + 0.06, 2.82, 2.87, m["rock_dk"], parent=P)
    if row == "Eisenerz":
        Q.mound("heap", x0 - 0.12, xb + 0.10, e - t - 0.02, tail - 0.5, tail - 0.06, 2.66, ((-0.62, 0.34, 0.72), (0.0, 0.42, 1.0), (0.62, 0.34, 0.92)), m["ore"], P, lumps=0.05, seed=1171)
    return P
