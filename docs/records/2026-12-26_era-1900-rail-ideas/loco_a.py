"""案 A: 炭水車の無い、タンク式の小型の蒸気機関車（#1328）。長さ 9.9m（length 6）、動輪 3 軸。MIT License。

前から、煙室・ボイラー（両脇に水槽）・運転室・石炭庫。会社の色1 は水槽・運転室・石炭庫。背の高い煙突（銅の口）と大きな真鍮のドームが目印。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import steam_parts as T  # noqa: E402
import vehicles as V  # noqa: E402
from common import box, cyl  # noqa: E402
from vehicle_parts import side_y  # noqa: E402

CELL, ORIGIN_Y = 512, 320
VARIANTS = V.DIRECTIONS
UNITS = 6
L = UNITS * V.M_PER_UNIT
HW = 1.2                    # 梁の幅の半分
AXLES, R = (-2.95, -4.55, -6.15), 0.6
Z, BR = 2.12, 0.62          # ボイラーの中心の高さと半径
TANK = (-2.75, -6.3, 0.66, 1.14, 1.42, 2.42)     # 水槽: 前・後・内・外・下・上
CAB = (-6.3, -8.15, 1.14, 1.3, 3.2)              # 運転室: 前・後・幅の半分・下・上
BUNK = (-8.15, -9.6, 1.06, 1.3, 2.4)             # 石炭庫


def build(variant):
    P = T.start(variant)
    m = T.materials()
    T.ends(P, m, L, HW)
    box("frame", -L + 0.4, -0.4, -0.62, 0.62, 0.72, 1.3, m["black"], parent=P)
    box("deck", -L + 0.22, -0.22, -HW, HW, 1.28, 1.42, m["plate"], parent=P)
    box("rearframe", -L + 0.45, -7.0, -0.95, 0.95, 0.62, 1.3, m["black"], bevel=0.04, parent=P)      # 後ろの張り出しの下
    T.boiler(P, m, -1.7, CAB[0] + 0.02, Z, BR, (-2.35,), (-0.62, -1.72), 0.68)
    T.chimney(P, m, -1.17, 2.6, 4.0, 0.25, 0.4)
    T.S.dome("dome", -3.55, 0.4, 2.5, 3.42, m["brass"], P)
    T.S.dome("sand", -2.42, 0.27, 2.5, 3.05, m["boiler"], P)
    box("vbase", -5.55, -5.05, -0.2, 0.2, 2.6, 2.86, m["boiler"], bevel=0.04, parent=P)
    for k, x in enumerate((-5.42, -5.18)):
        cyl(f"valve{k}", x, 0.0, 2.98, 0.09, 0.26, "z", m["brass"], verts=12, parent=P)
    T.headlamp(P, m, -0.36, 1.42)

    x0, x1, yi, yo, z0, z1 = TANK
    for s in (-1, 1):
        ya, yb = sorted((s * yi, s * yo))
        box(f"tank{s}", x1, x0, ya, yb, z0, z1, m["body"], bevel=0.05, parent=P)
        ya, yb = side_y(s, yo, 0.0, 0.02)
        box(f"tpanel{s}", x1 + 0.24, x0 - 0.24, ya, yb, z0 + 0.19, z1 - 0.2, m["panel"], parent=P)
        box(f"tlid{s}", x1, x0 - 0.05, *sorted((s * yi, s * (yo - 0.05))), z1 - 0.02, z1 + 0.025, m["plate"], parent=P)   # 水槽の上は暗い板（奥の水槽の上の面が、ボイラーの向こうに色のかけらで出ないように）
        box(f"tcap{s}", x0 - 0.03, x0 + 0.012, *sorted((s * yi, s * (yo - 0.1))), z1 - 0.3, z1 + 0.02, m["plate"], parent=P)   # 水槽の前の面の上の内側も同じ
        cyl(f"filler{s}", x0 - 0.75, s * (yi + yo) / 2, z1 + 0.06, 0.15, 0.14, "z", m["plate"], verts=16, parent=P)   # 水の口
        ya, yb = side_y(s, 0.98, 0.0, 0.18)
        for k, x in enumerate((-6.75, -7.95)):
            box(f"step{s}{k}", x - 0.2, x + 0.2, ya, yb, 0.5, 0.62, m["plate"], parent=P)
            box(f"stepb{s}{k}", x - 0.18, x + 0.18, ya, yb - 0.1 if s > 0 else yb, 0.6, 1.3, m["black"], parent=P)

    c0, c1, hw, cz0, cz1 = CAB
    box("cab", c1, c0, -hw, hw, cz0, cz1, m["cab"], parent=P)
    T.roof(P, m, c0 + 0.24, c1 - 0.3, hw + 0.1, cz1 + 0.02, 0.3)
    for s in (-1, 1):
        ya, yb = side_y(s, hw, -0.03, 0.02)
        box(f"open{s}", c1 + 0.32, c0 - 0.42, ya, yb, 2.3, 3.02, m["dark"], bevel=0.05, parent=P)      # 横の開いた口
        ya, yb = side_y(s, hw, -0.03, 0.035)
        box(f"cdoor{s}", c1 + 0.62, c0 - 0.68, ya, yb, 1.5, 2.3, m["panel"], parent=P)                # 低い戸
        for tag, x, sg in (("f", c0, 1), ("r", c1, -1)):                                             # 前と後ろの丸窓
            cyl(f"eye{tag}{s}", x + sg * 0.02, s * 0.66, 2.86, 0.25, 0.06, "x", m["band"], verts=20, parent=P)
            cyl(f"eyeg{tag}{s}", x + sg * 0.04, s * 0.66, 2.86, 0.18, 0.06, "x", m["glass"], verts=20, parent=P)
    b0, b1, hw, bz0, bz1 = BUNK
    box("bunk", b1, b0 + 0.02, -hw, hw, bz0, bz1, m["cab"], bevel=0.05, parent=P)
    box("bunktrim", b1 - 0.015, b0, -hw - 0.02, hw + 0.02, bz1 - 0.08, bz1 + 0.03, m["black"], parent=P)
    for s in (-1, 1):
        ya, yb = side_y(s, hw, 0.0, 0.02)
        box(f"bpanel{s}", b1 + 0.2, b0 - 0.2, ya, yb, bz0 + 0.24, bz1 - 0.24, m["panel"], parent=P)
    T.coal(P, m, b0 - 0.06, b1 + 0.1, hw - 0.1, bz1 + 0.02, 0.36)

    T.drive(P, m, AXLES, R, 10, 0.27, (-1.0, -1.95, 0.78, 0.29), 1)
    T.finish(P, m, 2.2)
    return P
