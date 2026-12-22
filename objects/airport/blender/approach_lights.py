"""進入灯（滑走路の端の飾りと、続けて並べる進入灯）の灯の列の Blender のモデル（docs/airport.md・#940）。舗装は描かず、灯の列だけ。MIT License。

灯の位置・間隔・柱の高さは ../draw_airport_large.py の approach_rows・LIGHT_PITCH・POLE_M と同じ（tools/test_air_large.py が見る）。
変種の名前は `<列><置く向き 0〜3>`、雪は後ろに `w`。列は次の 5 つで、どれも 1 升の絵:
- n = 狭い列、l・m・r = 広い列（3 升にわたる）の左・真ん中・右の升、s = 1 升に収めた広い列
モデルは向き 3（滑走路が西。東へ延びる）で書き、_frames と同じ順に回す。横木は升の辺で切る（隣の升の絵が続きを描く）。
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender"))
from common import box, cyl, mat  # noqa: E402

CELL, ORIGIN_Y = 256, 192
T = 26.4
PITCH, TOP = 0.09, 1.7                   # 灯の間（升）と、横木の高さ（m）
ROWS = {"n": (0.20, 0), "l": (0.62, -1), "m": (0.62, 0), "r": (0.62, 1), "s": (0.48, 0)}   # 列 → (横の半分の幅（升）, 横の何升目か)
VARIANTS = tuple(f"{k}{rot}{w}" for w in ("", "w") for k in ROWS for rot in range(4))


def build(variant):
    snow = variant.endswith("w")
    half, tile = ROWS[variant[0]]
    P = bpy.data.objects.new("site", None)
    bpy.context.scene.collection.objects.link(P)
    steel = mat("steel", (0.19, 0.195, 0.20), rough=0.6, spec=0.3)
    foot = mat("foot", (0.34, 0.335, 0.31), rough=0.9, spec=0.2)
    lamp = mat("lamp", (0.86, 0.84, 0.74), rough=0.4)
    hood = mat("hood", (0.62, 0.40, 0.05), rough=0.6)
    white = mat("snow", (0.80, 0.84, 0.90), rough=0.8, spec=0.2)
    n = int(half / PITCH)
    cs = [k * PITCH for k in range(-n, n + 1)]
    at = {c: (c - tile) * T for c in cs if -0.5 <= c - tile < 0.5}
    lo, hi = max(-T / 2, (cs[0] - tile) * T - 0.3), min(T / 2, (cs[-1] - tile) * T + 0.3)
    box("bar", -0.12, 0.12, lo, hi, TOP - 0.26, TOP, steel, parent=P)
    for c in (cs[0], 0.0, cs[-1]):
        if c in at:
            box("post", -0.14, 0.14, at[c] - 0.14, at[c] + 0.14, 0, TOP - 0.27, steel, parent=P)
            box("foot", -0.6, 0.6, at[c] - 0.6, at[c] + 0.6, 0, 0.16, foot, parent=P)
    for y in at.values():
        cyl("hood", 0.02, y, TOP + 0.34, 0.36, 0.62, "x", hood, parent=P)
        cyl("lamp", 0.36, y, TOP + 0.34, 0.33, 0.10, "x", lamp, parent=P)   # 灯は、着く飛行機の来る側（滑走路の反対）を向く
        if snow:
            box("sn", -0.26, 0.34, y - 0.24, y + 0.24, TOP + 0.66, TOP + 0.80, white, parent=P)
    # 向き 3 の外向き（+x = 東）を、2 = 南、1 = 西、0 = 北へ回す（Blender の y は南北が逆なので、時計回りが負）
    P.rotation_euler = (0, 0, -math.pi / 2 * (3 - int(variant[1])))
    bpy.context.view_layer.update()
    return P
