"""鋼材の平らな貨車の案（標準軌。#1171）の Blender モデル。MIT License。

コイルを横に寝かせて受ける、くさびの並んだ低い床の平らな貨車（length 8 = 13.2m）。長物用の貨車（側板と杭のある板の床）とは、深い側ばりと、
杭の無い開いた床で見分ける。会社の色は側ばり。行は empty・coil（丸めた鋼板）・beam（形鋼）。貨物 1 種に絵は 1 つなので、本番では coil か beam を選ぶ。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gap
import parts_load as Q
import vehicles as V
from common import FACE_STEPS, box, mat, player_paint
from vehicle_parts import side_y
from wagon_parts import dark_gear, gear_materials, length_m, parse, place, running_gear
from road_vehicle_parts import lin

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "coil", "beam")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)
REAL_LENGTH_M = 13.2
HW, FLOOR = 1.2, 0.86
GEAR = (0.43, 0.72, 0.9, 0.9)


def build(variant):
    row, d = parse(variant)
    P = place("steel_wagon", d)
    L = length_m(REAL_LENGTH_M)
    m = gear_materials("stw")
    m.update(dark_gear("stw"))
    m.update(Q.load_mats("stw"))
    m["girder"] = mat("stw_girder", (0.2, 0.2, 0.2), rough=0.5)
    m["deck"] = mat("stw_deck", lin((92, 90, 88), 1.1), rough=0.75, noise=(5.0, 0.12), bump=(30, 0.1))
    running_gear(P, m, L, FLOOR, GEAR)
    top = FLOOR + 0.36
    for s in (-1, 1):
        box(f"girder{s}", -L + 0.03, -0.03, *side_y(s, HW, -0.10, 0.0), FLOOR - 0.04, top, m["girder"], bevel=0.015, parent=P)
        for i in range(7):                                    # 側ばりの縦の補強と、締め具の輪
            x = -0.9 - (L - 1.8) * i / 6
            box(f"stiff{s}{i}", x - 0.07, x + 0.07, *side_y(s, HW, 0.0, 0.03), FLOOR, top - 0.05, m["sill"], parent=P)
    box("deck", -L + 0.10, -0.10, -HW + 0.09, HW - 0.09, FLOOR, top - 0.12, m["deck"], parent=P)
    for tag, (a, b) in (("f", (-0.16, -0.05)), ("r", (-L + 0.05, -L + 0.16))):
        box(f"endp{tag}", a, b, -HW + 0.1, HW - 0.1, FLOOR, top + 0.22, m["rib"] if "rib" in m else m["sill"], parent=P)
    xs = [-L / 2 + (i - 2) * 2.28 for i in range(5)]
    r = 0.80
    z = top - 0.12
    gap.trim_ends(P, L)
    player_paint(P, {m["girder"]: 0}, steps=dict(FACE_STEPS, top=FACE_STEPS["side"]))
    if row != "beam":
        Q.chocks(P, m, xs, z, r, 0.82)
    if row == "coil":
        for i, x in enumerate(xs):
            Q.coil(P, m, i, x, z + 0.06, r, 0.80, 1 / V.RAIL_HEIGHT_SCALE)
    elif row == "beam":
        Q.beams(P, m, -0.75, -L + 0.75, z, 5, 3, w=0.36, h=0.36, gap=0.06, t=0.08)
    return P
