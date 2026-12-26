"""案 A: 二重屋根で、前が吹きさらしの運転台の、初期の路面電車（#1328）。長さ 8.25m（length 5）。MIT License。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from early_tram_parts import (C, HW, L, SALOON, V, XF, both, box, end_plan, extrude_roof, finish, materials, platform, pole,  # noqa: E402
                              roof_profile, saloon, side_y, sign, slab, start, truck)

CELL, ORIGIN_Y = 256, 192
VARIANTS = V.DIRECTIONS
EAVE = 2.98                 # 屋根の下の段の軒
UP = (-L + 1.6, -1.6, 0.5)  # 上の段: 後ろ・前・幅の半分
TOP = 3.52


def build(variant):
    P = start(variant)
    m = materials()
    truck(P, m)
    platform(P, m, 0.35, 0.35)
    saloon(P, m, 5, 0.27, 2.62, EAVE)
    # 下の段: 運転台の上まで延びる浅い屋根。運転台の所は下が開いているので、暗い軒の板を付ける
    for tag, sgn, _x in both(0.0):
        slab(f"canopy{tag}", end_plan(SALOON[0] - 0.05, 0.3, 0.3, HW + 0.03, sgn), EAVE - 0.1, EAVE + 0.02, m["wood_d"], P)
    extrude_roof("roof", roof_profile(HW + 0.06, EAVE, 0.24, 2.4), -L - XF - 0.03, XF + 0.03, m["roof"], P)
    x0, x1, hw = UP
    box("clere", x0, x1, -hw, hw, 3.1, TOP - 0.1, m["body"], parent=P)
    for s in (-1, 1):   # 上の段の小窓
        for k in range(6):
            xc = C + (k - 2.5) * 0.8
            box(f"cw{s}{k}", xc - 0.27, xc + 0.27, *side_y(s, hw, -0.02, 0.02), 3.22, TOP - 0.13, m["glass"], parent=P)
    extrude_roof("roof2", roof_profile(hw + 0.1, TOP - 0.1, 0.12, 2.4), x0 - 0.08, x1 + 0.08, m["roof2"], P)
    for tag, sgn, x in both(XF - 0.14):   # 前の角の柱と、乗り口の握り棒
        for s in (-1, 1):
            box(f"post{tag}{s}", x - 0.11, x + 0.11, *side_y(s, HW - 0.22, 0.0, 0.16), 1.5, EAVE, m["post"], parent=P)
    sign(P, m, XF + 0.04, 2.94, 3.2, 0.5)
    pole(P, m, TOP)
    return finish(P, m)
