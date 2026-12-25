"""鉱石の貨車の案（標準軌。#1171）の Blender モデル。MIT License。

2 軸台車 2 つの、両端が斜めの漏斗の形の無蓋車（length 6 = 9.9m）。石炭の貨車（2 軸の四角い箱）とは、斜めの端と台車で見分ける。
会社の色は側面の板。縦の補強・上の縁・台枠は暗い決まった色。行は empty・Eisenerz、向きは V.DIRECTIONS。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gap
import parts_load as Q
import vehicles as V
from common import box, player_paint
from vehicle_parts import hull, side_y
from wagon_parts import coal_materials, ends, length_m, parse, place, running_gear

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Eisenerz")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)
REAL_LENGTH_M = 9.9
HW, FLOOR, TOP = 1.28, 0.92, 2.45
GEAR = (0.42, 0.72, 0.95, 0.70)


def build(variant):
    row, d = parse(variant)
    P = place("ore_wagon", d)
    L = length_m(REAL_LENGTH_M)
    m = coal_materials("orew")
    m.update(Q.load_mats("orew"))
    running_gear(P, m, L, FLOOR, GEAR)
    # 台枠と、両端の床
    for s in (-1, 1):
        box(f"solebar{s}", -L + 0.02, -0.02, *side_y(s, HW - 0.12, -0.12, 0.0), FLOOR, FLOOR + 0.22, m["sill"], parent=P)
    box("deckend", -L + 0.04, -0.04, -HW + 0.2, HW - 0.2, FLOOR + 0.02, FLOOR + 0.14, m["sill"], parent=P)
    xt0, xt1, xb0, xb1 = -0.30, -L + 0.30, -1.95, -L + 1.95        # 上の縁と底の前後
    zb = FLOOR + 0.18
    t = 0.07
    for s in (-1, 1):                                              # 側面の台形の板（外は会社の色、内は暗い鋼）
        for key, y in (("body", (-t / 2, 0.0)), ("inside", (-t, -t / 2))):
            hull(f"side{key}{s}", [(x, yy, z) for x, z in ((xt0, TOP - 0.06), (xt1, TOP - 0.06), (xt1, TOP - 0.45), (xb1, zb), (xb0, zb), (xt0, TOP - 0.45)) for yy in side_y(s, HW - 0.04, *y)], m[key], P)
        box(f"rim{s}", xt1 - 0.02, xt0 + 0.02, *side_y(s, HW - 0.04, -t - 0.05, 0.035), TOP - 0.13, TOP, m["rib"], bevel=0.02, parent=P)
        n = 6
        for i in range(n + 1):                                     # 縦の補強（端は斜めの板までの長さ）
            x = xt0 - 0.14 + (xt1 - xt0 + 0.28) * i / n
            edge = max(0.0, (x - xb0) / (xt0 - xb0), (xb1 - x) / (xb1 - xt1))
            z0 = zb + (TOP - 0.45 - zb) * min(1.0, edge) - (0.16 if edge <= 0 else 0.02)
            box(f"rib{s}{i}", x - 0.075, x + 0.075, *side_y(s, HW - 0.04, 0.0, 0.035), z0, TOP - 0.12, m["rib"], parent=P)
    for tag, (a, b) in (("f", (xt0, xb0)), ("r", (xt1, xb1))):     # 両端の斜めの板
        q = 1 if tag == "f" else -1
        e = HW - 0.04 - t
        hull(f"slope{tag}", [(x + q * o, y, z) for x, z in ((a, TOP - 0.45), (b, zb)) for o in (0.0, -0.06) for y in (-e, e)], m["body"], P)
        hull(f"slopein{tag}", [(x - q * o, y, z + 0.03) for x, z in ((a, TOP - 0.45), (b, zb)) for o in (0.065, 0.12) for y in (-e, e)], m["inside"], P)
        box(f"endup{tag}", *sorted((a, a - q * 0.06)), -e, e, TOP - 0.46, TOP - 0.06, m["body"], parent=P)
        box(f"endupin{tag}", *sorted((a - q * 0.05, a - q * 0.09)), -e, e, TOP - 0.52, TOP - 0.07, m["inside"], parent=P)
        box(f"endrim{tag}", *sorted((a + q * 0.02, a - q * 0.12)), -e, e, TOP - 0.12, TOP - 0.012, m["rib"], parent=P)
        for y in (-0.55, 0.55):                                    # 斜めの端を支える柱
            hull(f"prop{tag}{y}", [(x, y + o, z) for x, z in ((a - q * 0.10, TOP - 0.5), (a - q * 0.22, TOP - 0.5), (a - q * 0.02, FLOOR + 0.1), (a + q * 0.10, FLOOR + 0.1)) for o in (-0.06, 0.06)], m["rib"], P)
    box("hopfloor", xb1, xb0, -HW + 0.14, HW - 0.14, zb, zb + 0.1, m["inside"], parent=P)
    hull("chute", [(x, y, z) for x, y, z in ((xb0 - 0.1, 0.8, zb), (xb0 - 0.1, -0.8, zb), (xb1 + 0.1, 0.8, zb), (xb1 + 0.1, -0.8, zb), (xb0 - 0.9, 0.35, 0.42), (xb0 - 0.9, -0.35, 0.42), (xb1 + 0.9, 0.35, 0.42), (xb1 + 0.9, -0.35, 0.42))], m["frame"], P)
    gap.trim_ends(P, L)
    player_paint(P, {m["body"]: 0})
    if row == "Eisenerz":
        g = V.GAP_TRIM_M
        Q.mound("oreheap", xt0 - 0.10 - g, xt1 + 0.10 + g, HW - 0.14, TOP - 0.5, TOP - 0.16, TOP + 0.62, ((-0.52, 0.42, 1.0), (0.05, 0.3, 0.82), (0.52, 0.42, 0.96)), m["ore"], P, lumps=0.055, seed=1171)
    return P
