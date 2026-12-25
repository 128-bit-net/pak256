"""鋼材のトラックの案（1960 年代。#1171）の Blender モデル。MIT License。

今の貨物トラックの 2 代目の運転台と車台に、低い平らな鋼の荷台・頑丈な前の守りの枠・コイルのくさびを載せる。
長物用のトラック 2 形（骨組みに高い支柱）とは、支柱の無い平らな床で見分ける。行は empty・coil・beam。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_load as Q
import vehicles as V
from common import box, mat
from road_vehicle_parts import lin, place, split_variant
from truck_1960_parts import HW, L, SCALE, cab, chassis, materials
from vehicle_parts import side_y

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "coil", "beam")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)


def bed(m):
    m["plate"] = mat("stt_plate", lin((108, 106, 102), 1.1), rough=0.7, noise=(5.0, 0.12), bump=(30, 0.1))
    m["edge"] = mat("stt_edge", lin((62, 64, 68)), rough=0.6, noise=(4.0, 0.05))
    m["guard"] = mat("stt_guard", lin((166, 168, 170)), rough=0.55)
    m.update(Q.load_mats("stt"))


def build(variant):
    row, d = split_variant(variant)
    P = place("steel_truck", d, SCALE)
    m = materials(bed)
    x0 = cab(P, m)
    chassis(P, m, x0)
    x0 -= 0.12
    xb = -L + 0.02
    z = 1.10
    box("bed", xb + 0.04, x0 - 0.02, -HW + 0.10, HW - 0.10, 0.98, z, m["plate"], parent=P)
    for s in (-1, 1):
        box(f"edge{s}", xb, x0, *side_y(s, HW - 0.01, -0.12, 0.0), 0.92, z + 0.04, m["edge"], bevel=0.012, parent=P)
        for i in range(6):                                  # 縁の、荷締めの受け
            x = x0 - 0.45 - i * (x0 - xb - 0.9) / 5
            box(f"cleat{s}{i}", x - 0.07, x + 0.07, *side_y(s, HW - 0.01, -0.02, 0.014), 0.96, z, m["guard"], parent=P)
    box("tailb", xb - 0.0, xb + 0.09, -HW + 0.12, HW - 0.12, 0.92, z + 0.03, m["edge"], parent=P)
    for y in (-1.0, -0.34, 0.34, 1.0):                     # 前の守りの枠
        box(f"hp{y}", x0 - 0.08, x0 + 0.05, y - 0.08, y + 0.08, z - 0.05, 2.32, m["guard"], parent=P)
    for zz in (1.30, 1.76, 2.22):
        box(f"hb{zz}", x0 - 0.06, x0 + 0.035, -1.07, 1.07, zz, zz + 0.13, m["guard"], parent=P)
    r = 0.60
    xs = (x0 - 1.05, (x0 + xb) / 2 - 0.08, xb + 0.92)
    if row != "beam":
        Q.chocks(P, m, xs, z, r, 0.88)
    if row == "coil":
        for i, x in enumerate(xs):
            Q.coil(P, m, i, x, z + 0.03, r, 0.84, SCALE[0] / SCALE[2])
    elif row == "beam":
        Q.beams(P, m, x0 - 0.18, xb + 0.02, z, 4, 3, w=0.44, h=0.32, gap=0.07, t=0.075)
    return P
