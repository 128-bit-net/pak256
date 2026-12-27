"""案 B: 端の丸い 1 枚の丸屋根で、前だけにガラスのある半円の運転台の、初期の路面電車（#1328）。長さ 8.25m（length 5）。MIT License。"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from early_tram_parts import (BELT, C, G, HW, L, V, XF, both, box, end_plan, finish, materials, mesh, platform, pole, saloon,  # noqa: E402
                              shell, sign, start, truck)

CELL, ORIGIN_Y = 256, 192
VARIANTS = V.DIRECTIONS
EAVE, RISE = 2.9, 0.46
RX, RY = 0.95, 0.95         # 運転台の丸み（ほぼ半円）
ROOF_HW = HW + 0.07


def dome_roof(P, m):
    """両端が半円に丸まる丸屋根: 前後の位置ごとの断面（端ほど細く低い）をつなぐ"""
    n, xe = 20, XF + 0.06
    rings = [(x, w) for x, w in ((xe - (RX + 0.1) * (1 - math.cos(math.pi / 2 * k / 12)), math.sin(math.pi / 2 * k / 12)) for k in range(13))]
    rings = [(x, max(w, 0.03)) for x, w in rings]
    rings += [(-L - x, w) for x, w in reversed(rings)]
    verts = []
    for x, w in rings:
        for i in range(n + 1):
            t = math.pi * i / n
            y = -ROOF_HW * w * math.copysign(abs(math.cos(t)) ** 0.8, math.cos(t))
            z = EAVE + RISE * (0.45 + 0.55 * w) * math.sin(t) ** 0.8
            verts.append(G(x, y, z))
    faces = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(len(rings) - 1) for i in range(n)]
    k = len(faces)
    o = len(verts)   # 下の面（平ら。暗い天井）
    verts += [G(x, s * ROOF_HW * w, EAVE) for x, w in rings for s in (-1, 1)]
    faces += [(o + 2 * j, o + 2 * j + 1, o + 2 * j + 3, o + 2 * j + 2) for j in range(len(rings) - 1)]
    return mesh("roof", verts, faces, m["roof"], P, smooth=range(k))


def build(variant):
    P = start(variant)
    m = materials()
    truck(P, m)
    platform(P, m, RX, RY)
    saloon(P, m, 4, 0.3, 2.6, EAVE)
    dome_roof(P, m)
    for tag, sgn, _x in both(0.0):
        plan = end_plan(XF - RX, RX, RY, HW - 0.01, sgn)
        glass = plan[3:-3]   # 前の丸い窓（横の、乗り口の側は開く）
        shell(f"screen{tag}", glass, 0.05, BELT + 0.02, 2.6, m["glass"], P)
        shell(f"over{tag}", end_plan(XF - RX, RX, RY, HW, sgn, inset=-0.01), 0.07, 2.57, EAVE + 0.02, m["body"], P)     # 窓の上の幕板
        shell(f"rail{tag}", end_plan(XF - RX - 0.01, RX, RY, HW, sgn, inset=-0.02), 0.09, BELT - 0.05, BELT + 0.06, m["wood"], P)
        n = len(plan)
        for k in (3, 8, n - 9, n - 4):   # 窓の間の柱
            x, y = plan[k]
            box(f"sp{tag}{k}", x - 0.09, x + 0.09, y - 0.075, y + 0.075, BELT, 2.62, m["body"], parent=P)
    sign(P, m, XF + 0.06, 2.6, 2.86, 0.42)
    top = EAVE + RISE
    for k, dx in enumerate((-2.35, 1.55, 2.6)):
        box(f"vent{k}", C + dx - 0.32, C + dx + 0.32, -0.2, 0.2, top - 0.06, top + 0.16, m["vent"], bevel=0.07, parent=P)
    pole(P, m, top)
    return finish(P, m)
