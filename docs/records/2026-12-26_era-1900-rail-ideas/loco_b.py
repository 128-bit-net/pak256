"""案 B: 炭水車付きの、背の高い煙突と大きな動輪の小型の蒸気機関車（#1328）。長さ 13.2m（length 8）、先輪 2 軸・動輪 2 軸。MIT License。

炭水車まで 1 両の絵に含める（今の蒸気機関車と同じ）。会社の色1 は動輪の覆い・運転室・炭水車。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import steam_parts as T  # noqa: E402
import vehicles as V  # noqa: E402
from common import box, cyl  # noqa: E402
from vehicle_parts import hull, side_y  # noqa: E402

CELL, ORIGIN_Y = 512, 320
VARIANTS = V.DIRECTIONS
UNITS = 8
L = UNITS * V.M_PER_UNIT
HW = 1.2
AXLES, R = (-4.3, -6.5), 0.92
LEAD, LR = (-1.45, -2.65), 0.42
Z, BR = 2.34, 0.6
CAB = (-6.95, -8.35, 1.1, 1.45, 3.25)
TEND = (-8.85, -12.9, 1.08, 1.2, 2.12)
TAX, TR = (-9.6, -10.85, -12.1), 0.46


def splasher(P, m, k, x, s):
    """動輪の上の半円の覆い（横の面だけ会社の色、上は暗い板）と、真鍮の縁"""
    for tag, r, ya, yb, mt in (("", R + 0.13, 0.62, 1.04, m["plate"]), ("e", R + 0.17, 0.98, 1.08, m["band"])):
        pts = []
        for i in range(17):
            a = math.pi * i / 16
            for y in (s * ya, s * yb):
                pts.append((x + r * math.cos(a), y, max(R + r * math.sin(a), 1.5)))
        hull(f"spl{tag}{k}{s}", pts, mt, P)
    pts = []
    for i in range(17):
        a = math.pi * i / 16
        for y in (s * 1.05, s * 1.12):
            pts.append((x + (R + 0.07) * math.cos(a), y, max(R + (R + 0.07) * math.sin(a), 1.5)))
    hull(f"splf{k}{s}", pts, m["body"], P)


def build(variant):
    P = T.start(variant)
    m = T.materials()
    T.ends(P, m, L, HW)
    box("frame", CAB[1], -0.4, -0.6, 0.6, 0.8, 1.42, m["black"], parent=P)
    box("deck", CAB[1] + 0.02, -0.22, -HW + 0.02, HW - 0.02, 1.4, 1.52, m["plate"], parent=P)
    box("leadframe", LEAD[1] - 0.5, LEAD[0] + 0.5, -0.99, 0.99, 0.5, 0.74, m["black"], bevel=0.04, parent=P)
    T.boiler(P, m, -2.05, CAB[0] + 0.02, Z, BR, (-2.95, -4.15, -5.35), (-0.95, -2.08), 0.67)
    T.chimney(P, m, -1.52, 2.82, 4.3, 0.25, 0.42)
    T.S.dome("dome", -4.75, 0.43, 2.7, 3.78, m["brass"], P)
    T.S.dome("sand", -3.35, 0.27, 2.7, 3.3, m["boiler"], P)
    T.lathe("vcone", -6.25, [(0.3, 2.8), (0.2, 3.0), (0.13, 3.2), (0.17, 3.36)], m["brass"], P)
    T.headlamp(P, m, -0.5, 1.52)
    for k, x in enumerate(AXLES):
        for s in (-1, 1):
            splasher(P, m, k, x, s)

    c0, c1, hw, cz0, cz1 = CAB
    box("cab", c1 + 0.35, c0, -hw, hw, cz0, cz1, m["cab"], parent=P)
    box("cabfront", c0 - 0.02, c0 + 0.012, -hw - 0.005, hw + 0.005, cz0, cz1, m["black"], parent=P)   # 運転室の前の面は黒（動輪の覆いの上に色のかけらを出さない）
    for s in (-1, 1):   # 後ろの開いた口の柱と低い壁
        ya, yb = sorted((s * (hw - 0.12), s * hw))
        box(f"post{s}", c1 - 0.02, c1 + 0.14, ya, yb, cz0, cz1, m["black"], parent=P)
        ya, yb = side_y(s, hw, -0.03, 0.02)
        box(f"open{s}", c1 + 0.42, c0 - 0.3, ya, yb, 2.4, 3.05, m["dark"], bevel=0.05, parent=P)
        ya, yb = side_y(s, hw, 0.0, 0.02)
        box(f"cpanel{s}", c1 + 0.5, c0 - 0.2, ya, yb, 1.66, 2.22, m["panel"], parent=P)
        cyl(f"eye{s}", c0 + 0.02, s * 0.68, 2.98, 0.24, 0.06, "x", m["band"], verts=20, parent=P)
        cyl(f"eyeg{s}", c0 + 0.04, s * 0.68, 2.98, 0.17, 0.06, "x", m["glass"], verts=20, parent=P)
        ya, yb = side_y(s, 0.96, 0.0, 0.18)
        box(f"step{s}", c1 - 0.05, c1 + 0.36, ya, yb, 0.55, 0.67, m["plate"], parent=P)
        box(f"stepb{s}", c1 - 0.02, c1 + 0.3, ya, yb - 0.1 if s > 0 else yb, 0.65, 1.45, m["black"], parent=P)
    box("cabback", c1 + 0.3, c1 + 0.37, -hw + 0.05, hw - 0.05, 1.5, 3.2, m["dark"], parent=P)
    T.roof(P, m, c0 + 0.25, c1 - 0.18, hw + 0.1, cz1 + 0.02, 0.32)
    box("fall", TEND[0] - 0.05, c1 + 0.4, -0.85, 0.85, 0.85, 1.55, m["black"], parent=P)

    t0, t1, hw, tz0, tz1 = TEND
    box("tframe", t1 - 0.02, t0 + 0.05, -0.98, 0.98, 0.72, 1.22, m["black"], parent=P)
    box("tender", t1, t0, -hw, hw, tz0, tz1, m["cab"], bevel=0.05, parent=P)
    box("tfront", t0 - 0.05, t0 + 0.02, -hw - 0.01, hw + 0.01, tz0, tz1 + 0.02, m["black"], parent=P)   # 炭水車の前の面は黒（運転室との間に色のかけらを出さない）
    for s in (-1, 1):
        ya, yb = side_y(s, hw, 0.0, 0.02)
        box(f"tpanel{s}", t1 + 0.28, t0 - 0.28, ya, yb, tz0 + 0.2, tz1 - 0.2, m["panel"], parent=P)
    # 上の縁（外へ少し開いた、背の低い囲い）
    box("trim", t1 - 0.02, t0 + 0.02, -hw - 0.05, hw + 0.05, tz1 - 0.05, tz1 + 0.08, m["black"], bevel=0.03, parent=P)
    T.coal(P, m, t0 - 0.12, t1 + 1.1, hw - 0.1, tz1 + 0.06, 0.5)
    box("water", t1 + 0.08, t1 + 1.05, -hw + 0.08, hw - 0.08, tz1, tz1 + 0.12, m["plate"], bevel=0.03, parent=P)   # 後ろの水槽の上と、水の口
    cyl("filler", t1 + 0.55, 0.0, tz1 + 0.2, 0.24, 0.18, "z", m["black"], verts=20, parent=P)

    T.drive(P, m, AXLES, R, 14, 0.32, (-1.55, -2.6, 0.98, 0.29), 0)
    for s in (-1, 1):
        for k, x in enumerate(LEAD):
            T.S.wheel(P, m, f"lead{s}{k}", x, s, LR, 8, wy=T.WY - 0.02)
        for k, x in enumerate(TAX):
            T.S.wheel(P, m, f"tw{s}{k}", x, s, TR, 8, wy=T.WY)
        ya, yb = side_y(s, T.WY + T.WT / 2, 0.04, 0.12)
        box(f"tside{s}", t1 + 0.15, t0 - 0.1, ya, yb, 0.74, 1.12, m["black"], bevel=0.04, parent=P)   # 炭水車の外の台枠（車輪の上だけを隠す）
        for k, x in enumerate(TAX):
            box(f"axle{s}{k}", x - 0.15, x + 0.15, *side_y(s, T.WY + T.WT / 2, 0.1, 0.16), 0.36, 0.78, m["plate"], bevel=0.03, parent=P)
    T.finish(P, m, 1.95)
    return P
