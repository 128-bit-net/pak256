"""滑走路の端の飾りの進入灯（#930 の案。A・B で共通）の Blender のモデル。舗装は描かず、灯の列だけ。MIT License。

置く向きは 3（滑走路が西 = 画面の左上。東へ延びる）だけ。灯の位置・間隔・柱の高さは objects/airport/draw_airport_large.py の
approach_rows・LIGHT_PITCH・POLE_PX と同じ（列は端から 2.5・3.5 升、灯は 0.09 升ごと、灯の高さは約 1.7m）。
変種の名前は `t<x>_<y>`（端の飾りの中の升）。雪は後ろに `w`。横木は升の辺で切る（隣の升の絵が続きを描く）。
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender"))
from common import box, cyl, mat  # noqa: E402

CELL, ORIGIN_Y = 256, 192
T = 26.4
ROWS = ((2.5, 0.20), (3.5, 0.62))       # 端からの距離（升）と、横の半分の幅（升）
PITCH, TOP = 0.09, 1.7                   # 灯の間（升）と、横木の高さ（m）
PIECES = ((2, 1), (3, 0), (3, 1), (3, 2))
VARIANTS = tuple(f"t{x}_{y}{w}" for w in ("", "w") for x, y in PIECES)


def build(variant):
    snow = variant.endswith("w")
    x, y = (int(c) for c in variant.strip("tw").split("_"))
    P = bpy.data.objects.new("site", None)
    bpy.context.scene.collection.objects.link(P)
    steel = mat("steel", (0.19, 0.195, 0.20), rough=0.6, spec=0.3)
    foot = mat("foot", (0.34, 0.335, 0.31), rough=0.9, spec=0.2)
    lamp = mat("lamp", (0.86, 0.84, 0.74), rough=0.4)
    hood = mat("hood", (0.62, 0.40, 0.05), rough=0.6)
    white = mat("snow", (0.80, 0.84, 0.90), rough=0.8, spec=0.2)
    a, half = next(r for r in ROWS if int(r[0]) == x)
    gx = (a - x - 0.5) * T
    n = int(half / PITCH)
    cs = [k * PITCH for k in range(-n, n + 1)]
    here = [c for c in cs if 0 <= c + 1.5 - y < 1]
    at = {c: (c + 1.5 - y - 0.5) * T for c in here}
    lo, hi = max(-T / 2, (cs[0] + 1.0 - y) * T - 0.3), min(T / 2, (cs[-1] + 1.0 - y) * T + 0.3)
    box("bar", gx - 0.12, gx + 0.12, lo, hi, TOP - 0.26, TOP, steel, parent=P)
    for c in (cs[0], 0.0, cs[-1]):
        if c in at:
            box("post", gx - 0.14, gx + 0.14, at[c] - 0.14, at[c] + 0.14, 0, TOP - 0.27, steel, parent=P)
            box("foot", gx - 0.6, gx + 0.6, at[c] - 0.6, at[c] + 0.6, 0, 0.16, foot, parent=P)
    for c, gy in at.items():
        cyl("hood", gx + 0.02, gy, TOP + 0.34, 0.36, 0.62, "x", hood, parent=P)
        cyl("lamp", gx + 0.36, gy, TOP + 0.34, 0.33, 0.10, "x", lamp, parent=P)   # 灯は、着く飛行機の来る側（東）を向く
        if snow:
            box("sn", gx - 0.26, gx + 0.34, gy - 0.24, gy + 0.24, TOP + 0.66, TOP + 0.80, white, parent=P)
    return P
