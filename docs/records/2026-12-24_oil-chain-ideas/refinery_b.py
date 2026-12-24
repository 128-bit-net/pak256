"""製油所の案 B（4x3 タイル。#1073）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。描くのは render_ideas.py。変種は summer・winter。
案 A（refinery.py）の 3x3 をそのまま右下へ 1 タイルずらして置き、左上に 1 列（4x3 の x = 0〜26.4m）を足す:
骨組みの中の接触分解装置（高さ 27m）、余ったガスを燃やす塔、タンク車の積み込み線 2 本。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402

import parts_oil as O  # noqa: E402
import refinery as A  # noqa: E402
from parts_oil import F, Z0  # noqa: E402
from parts_industry import G, site  # noqa: E402

CELL = 896
ORIGIN_Y = 380
SX = 105.6
SY = 79.2
VARIANTS = ("summer", "winter")
TILES = (SX / 2, SY / 2, 4, 3)
T = 26.4


def build(variant):
    P = site("refinery_b", SX / 2, SY / 2)
    Q = bpy.data.objects.new("refinery_a", None)
    bpy.context.scene.collection.objects.link(Q)
    Q.parent = P
    Q.location = G(T, 0, 0)
    A.build_on(Q, variant)
    m = A.materials(P, variant)
    k = O.Kit(P, m, "rb")
    k.box("yard", 0, T, 0, SY, 0, Z0)
    k.box("road", 0.03, T + 0.03, 50.6, 56.2, 0.1, Z0 + 0.02)
    for i in range(4):
        x = 2.4 + 6.6 * i
        k.box("line", x, x + 2.6, 53.3, 53.55, Z0 + 0.02, Z0 + 0.035)
    O.cracker(k, 6.6, 4.6)
    O.flare(k, 5.0, 42.0, 28.4)
    O.exchanger(k, 8.0, 17.0, 20.6, Z0 + 1.7, 1.1)
    k.tube("pipe", ((17.0, 15.6, Z0 + 3.2), (20.8, 15.6, Z0 + 3.2), (20.8, 26.0, Z0 + 3.2), (30.0, 26.0, Z0 + 3.2)), 0.3, 12)
    k.tube("pipe_r", ((5.0, 40.4, Z0 + 1.0), (5.0, 29.6, Z0 + 1.0), (29.6, 29.6, Z0 + 1.0), (29.6, 28.0, Z0 + 1.0)), 0.24)
    for y in (32, 35.5, 39):
        k.box("coping", 4.5, 5.5, y - 0.2, y + 0.2, Z0, Z0 + 0.8)
    O.shed(k, 10.6, 22.0, 34.6, 43.4, 5.2, 1.9, wall="brick")
    for i in range(3):
        a = 12.8 + 3.5 * i
        F.window(k, "+y", 43.4, a, Z0 + 1.5, 2.0, 2.3, 2, 2, frame="sash_w")
        if i:
            F.light_window(k, "+y", 43.4, a, Z0 + 1.5, 2.0, 2.3, 2, "warm", frame="sash_w")
    F.shutter(k, "+x", 22.0, 39.0, Z0 + 0.05, 3.6, 3.6)
    rail_rack(k)
    k.flush()
    return P


def rail_rack(k):
    """タンク車の積み込み線（道の手前。線路 2 本の間の台と腕）"""
    for x in (8.4, 17.2):
        O.track(k, x, 57.0, SY - 0.05)
        O.wagon(k, x, 72.4, "wire")
    zr = Z0 + 4.5
    for y in (58.6, 64.6, 70.6, 76.6):
        k.box("coping", 12.2, 13.4, y - 0.4, y + 0.4, Z0, Z0 + 0.4)
        k.box("frame", 12.6, 13.0, y - 0.2, y + 0.2, Z0 + 0.3, zr + 2.6)
        k.box("frame", 10.4, 15.2, y - 0.14, y + 0.14, zr + 2.4, zr + 2.7)
    k.box("deck", 11.7, 13.9, 57.8, 77.6, zr - 0.2, zr)
    O.rail(k, [(13.85, 57.9, zr), (13.85, 77.55, zr)], gap=3.3)
    k.convex("trim", [(9.6, 57.6, zr + 2.7), (16.0, 57.6, zr + 2.7), (16.0, 77.8, zr + 2.7), (9.6, 77.8, zr + 2.7),
                      (9.6, 57.6, zr + 2.95), (16.0, 57.6, zr + 2.95), (16.0, 77.8, zr + 2.95), (9.6, 77.8, zr + 2.95)], F.QUADS)
    k.cap(9.6, 16.0, 57.6, 77.8, zr + 2.95, 0.16)
    for i in range(1, 6):
        y = 57.6 + 20.2 * i / 6
        k.box("deck", 9.7, 15.9, y - 0.1, y + 0.1, zr + 2.9, zr + 3.03)
    for y, mt in ((67.0, "pipe"), (72.4, "pipe_y"), (75.4, "pipe_g")):
        k.tube(mt, ((12.8, y, zr), (12.8, y, zr + 1.7), (17.2, y, zr + 1.7), (17.2, y, zr + 0.2)), 0.14)
    k.tube("pipe", ((12.8, 57.8, zr - 0.5), (12.8, 56.6, zr - 0.5), (12.8, 56.6, Z0)), 0.22)
    for y in (61.6, 73.6):
        O.lamp(k, 16.05, y, zr + 2.8)
