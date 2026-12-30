"""食品工場（3x3 タイル。#1605）の形の案 A: 奥に煉瓦の円いサイロ 4 本と昇降機の塔、手前に切妻の缶詰の棟、左に煙突。MIT License。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_food as D  # noqa: E402
from parts_food import B, F, S, T, Z0, site  # noqa: E402

CELL = 768
ORIGIN_Y = 320
VARIANTS = ("summer",)
TILES = (S / 2, S / 2, 3, 3)
STACK = (10.5, 34.5, 28.0)      # 煙突の中心と口の高さ（煙を出す所）
LANES = (("x", 60.0, 14.0, S + 2), ("y", 74.6, 18.0, 62.0))


def build(variant):
    P = site("food_a", S / 2, S / 2)
    m = D.food_mats(P, LANES)
    k = D.Kit(P, m, "fa")
    D.ground(k, ((4, 76, 6, 3), (3, 5, 4, 5), (22, 77, 12, 1.8), (76, 3, 3, 3)))
    silos(k)
    intake(k, P, m)
    hall(k, P, m)
    boiler(k)
    office(k, P, m)
    yard(k, P, m)
    k.flush()


def silos(k):
    r, h, y = 4.6, 17.0, 12.5
    xs = [12.0 + 9.5 * i for i in range(4)]
    k.box("concrete", 6.6, 46.4, 7.2, 17.8, Z0, Z0 + 0.5)
    for x in xs:
        k.lathe("stone", (x, y, 0), ((r + 0.25, Z0 + 0.4), (r + 0.25, Z0 + 1.5), (r, Z0 + 1.6)), n=44)
        k.lathe("silo", (x, y, 0), ((r, Z0 + 1.5), (r, Z0 + h - 1.2)), n=44)
        for i in range(4):                                             # 鉄の締め輪
            z = Z0 + 4.0 + 3.1 * i
            k.lathe("shell_dk", (x, y, 0), ((r, z - 0.13), (r + 0.09, z - 0.11), (r + 0.09, z + 0.11), (r, z + 0.13)), n=44)
        k.lathe("brick_hi", (x, y, 0), ((r, Z0 + h - 1.3), (r + 0.22, Z0 + h - 1.0), (r + 0.22, Z0 + h - 0.4)), n=44)
        k.lathe("stone", (x, y, 0), ((r + 0.22, Z0 + h - 0.4), (r + 0.4, Z0 + h - 0.35), (r + 0.4, Z0 + h)), n=44)
        k.lathe("slate", (x, y, 0), ((r + 0.4, Z0 + h), (2.0, Z0 + h + 1.6), (0, Z0 + h + 1.7)), n=44)
        k.box("door", x - 0.8, x + 0.8, y + r - 0.3, y + r + 0.35, Z0 + 0.5, Z0 + 2.8)
    # サイロの上を渡る運搬の廊下
    z = Z0 + h + 0.7
    k.box("render", 8.5, 46.0, y - 1.9, y + 1.9, z, z + 3.0)
    k.box("frame", 8.4, 46.0, y - 2.0, y + 2.0, z - 0.05, z + 0.3)
    for i in range(12):
        F.window(k, "+y", y + 1.9, 10.4 + 3.05 * i, z + 0.95, 1.5, 1.3, 2, 1, frame="joinery", sill=None)
    T.gable_wall(k, "render", "x", 8.5, 0.3, y - 1.9, y + 1.9, z + 2.99, z + 4.3)
    B.gable_roof(k, "x", 8.5, 45.6, y - 1.9, y + 1.9, z + 3.0, z + 4.3, "slate", over=0.45, end=0.35)
    # 昇降機の塔
    x0, x1, y0, y1, H = 45.6, 52.6, 8.8, 16.2, 23.0
    D.walls(k, x0, x1, y0, y1, H, (5.6, 11.2, 16.8))
    for side, p, a in (("+y", y1, (x0 + x1) / 2), ("+x", x1, (y0 + y1) / 2)):
        for z in (7.0, 12.6):
            D.arch(k, side, p, a, Z0 + z, 1.9, 2.4)
        D.piers(k, side, p, *((x0, x1) if side == "+y" else (y0, y1)), 1, Z0 + 0.8, Z0 + H - 0.8, w=0.9)
        for s in (-1.15, 1.15):
            D.arch(k, side, p, a + s, Z0 + 18.4, 1.35, 2.0, 2, 2)
    D.pyramid(k, x0, x1, y0, y1, Z0 + H, 4.0)


def intake(k, P, m):
    """荷受けの上屋: 荷車から穀物を下ろす"""
    x0, x1, y0, y1, h = 54.4, 74.6, 7.0, 18.6, 5.6
    k.box("concrete", x0, x1, y0, y1, Z0, Z0 + 0.12)
    k.box("brick", x0, x1, y0, y0 + 0.4, Z0, Z0 + h)
    for i in range(4):
        x = x0 + 0.5 + (x1 - x0 - 1.0) * i / 3
        k.box("stone", x - 0.5, x + 0.5, y1 - 0.9, y1 + 0.1, Z0, Z0 + 0.7)
        k.box("wood", x - 0.24, x + 0.24, y1 - 0.64, y1 - 0.16, Z0 + 0.6, Z0 + h)
        for s in (-1, 1):
            if x0 < x + s * 1.5 < x1:
                k.bar("wood", (x, y1 - 0.4, Z0 + h - 1.6), (x + s * 1.5, y1 - 0.4, Z0 + h - 0.1), 0.24)
    for y in (y0 + 4.0,):
        k.box("wood", x1 - 0.74, x1 - 0.26, y - 0.24, y + 0.24, Z0, Z0 + h)
    k.box("wood", x0, x1, y1 - 0.6, y1 - 0.2, Z0 + h - 0.35, Z0 + h + 0.05)
    k.box("wood", x1 - 0.7, x1 - 0.3, y0, y1, Z0 + h - 0.35, Z0 + h + 0.05)
    T.gable_wall(k, "wood_hi", "x", x1 - 0.5, 0.25, y0, y1, Z0 + h, Z0 + h + 3.4)
    B.gable_roof(k, "x", x0, x1, y0, y1, Z0 + h + 0.05, Z0 + h + 3.4, "slate", over=0.8, end=0.5)
    D.heap(k, 60.0, 18.4, 4.6, 3.3, Z0 + 0.1, 0.95, 1)
    D.heap(k, 69.4, 18.6, 4.0, 2.8, Z0 + 0.1, 0.95, 2)
    D.wagon(k, P, m, 69.0, 26.2, "x")
    D.wagon(k, P, m, 60.6, 26.0, "x", "sack", "weight")


def hall(k, P, m):
    """缶詰の棟（2 階建て・切妻・蒸気の抜ける越屋根）と荷台"""
    x0, x1, y0, y1, h, rise = 26.0, 68.0, 30.0, 47.0, 9.6, 5.2
    D.gabled(k, "x", x0, x1, y0, y1, h, rise, (4.7,))
    D.rows(k, "+y", y1, x0, x1, 11, (1.7, 5.7), 2.1, 2.0, skip={(0, i) for i in range(3, 10)}, top=Z0 + h - 0.8)
    D.rows(k, "+x", x1, y0, y1, 4, (1.7, 5.7), 2.3, 2.0, top=Z0 + h - 0.8)
    ym = (y0 + y1) / 2
    k.prism("stone", "+x", x1, D.bow(ym, Z0 + h + 1.95, 1.95, 1.95, 16) + D.bow(ym, Z0 + h + 1.95, -1.95, -1.95, 16)[1:-1], -0.05, 0.12)
    k.prism("cream", "+x", x1, D.bow(ym, Z0 + h + 1.95, 1.65, 1.65, 16) + D.bow(ym, Z0 + h + 1.95, -1.65, -1.65, 16)[1:-1], -0.05, 0.17)
    D.ear(k, "wood", "+x", x1, ym, Z0 + h + 0.6, 2.6, 0.17, 0.24)
    # 越屋根（よろい戸）
    zr = Z0 + h + rise
    k.box("joinery", 33.0, 61.0, ym - 1.7, ym + 1.7, zr - 1.4, zr + 1.3)
    for i in range(14):
        k.wall("frame", "+y", ym + 1.7, 33.2 + 2.0 * i, 33.45 + 2.0 * i, 0, 0.1, zr - 1.1, zr + 1.3)
    k.wall("frame", "+y", ym + 1.7, 33.0, 61.0, 0, 0.08, zr + 0.15, zr + 0.4)
    T.gable_wall(k, "joinery", "x", 60.7, 0.3, ym - 1.7, ym + 1.7, zr + 1.29, zr + 2.4)
    B.gable_roof(k, "x", 33.0, 61.0, ym - 1.7, ym + 1.7, zr + 1.3, zr + 2.4, "slate", over=0.5, end=0.4)
    # 荷台
    z = D.dock(k, 37.0, 65.0, y1 + 0.3, y1 + 5.2)
    for x in (40.0, 47.4, 54.6, 61.8):
        F.shutter(k, "+y", y1 + 0.05, x, z, 3.3, 2.7, slat="joinery_hi", slat2="joinery", rail="frame")
    D.canopy(k, 37.0, 65.0, y1 + 0.02, y1 + 3.6, Z0 + 5.4, posts=5)
    for x, n in ((43.6, 2), (51.0, 2), (58.2, 3)):
        D.cans(k, x, y1 + 4.0, n, 2, z)
    D.sacks(k, 62.0, y1 + 3.2, 2, 2, 3, z, 5)
    D.board(k, "+y", y1 + 3.75, 51.0, Z0 + 5.15, 10.5, 3.1)
    for x in (46.4, 55.6):
        k.bar("steel", (x, y1 + 3.75, Z0 + 7.6), (x, y1 + 1.0, Z0 + 5.4), 0.16)


def boiler(k):
    x0, x1, y0, y1, h = 6.0, 21.0, 28.0, 41.0, 6.4
    x, y, z1 = STACK
    D.walls(k, x0 + 7.0, x1, y0, y1, h)
    k.box("roof", x0 + 7.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, Z0 + h, Z0 + h + 0.12)
    k.box("trim", 15.4, 18.6, 31.6, 37.4, Z0 + h, Z0 + h + 1.2)
    k.frustum("sky", (15.5, 18.5, 31.7, 37.3), Z0 + h + 1.2, (16.8, 17.2, 32.2, 36.8), Z0 + h + 2.1)
    D.rows(k, "+x", x1, y0, y1, 3, (1.5,), 2.3, 2.6, top=Z0 + h - 0.8)
    D.rows(k, "+y", y1, x0 + 7, x1, 2, (1.5,), 2.3, 2.6, top=Z0 + h - 0.8)
    k.box("brick", x - 2.3, x + 2.3, y - 2.3, y + 2.3, Z0, Z0 + 4.6)
    k.box("stone", x - 2.5, x + 2.5, y - 2.5, y + 2.5, Z0 + 4.6, Z0 + 5.0)
    T.chimney(k, x, y, z1, 1.75, 1.2, z0=Z0 + 5.0)


def office(k, P, m):
    x0, x1, y0, y1, h = 7.0, 21.0, 55.0, 66.0, 7.0
    D.walls(k, x0, x1, y0, y1, h, (3.5,))
    B.hip(k, x0, x1, y0, y1, Z0 + h, 3.6, "slate")
    D.rows(k, "+y", y1, x0, x1, 5, (1.3, 4.3), 1.45, 1.5, skip={(0, 2)}, pier=False, ny=2)
    D.rows(k, "+x", x1, y0, y1, 4, (1.3, 4.3), 1.45, 1.5, pier=False, ny=2)
    F.plank_door(k, "+y", y1 + 0.12, 14.0, Z0 + 0.4, 1.7, 2.3, "joinery", "stone", "glass_hi")
    k.box("stone", 12.4, 15.6, y1, y1 + 1.4, Z0 + 3.2, Z0 + 3.45)
    k.box("stone", 12.4, 15.6, y1 + 0.1, y1 + 1.5, Z0, Z0 + 0.35)
    B.stack(k, 8.6, 10.0, 57.4, 58.6, Z0 + h, Z0 + h + 4.2)
    F.hedge(P, m, 7.0, 12.0, y1 + 0.7, y1 + 1.8, 1.0, 3)
    F.hedge(P, m, 16.0, 21.0, y1 + 0.7, y1 + 1.8, 1.0, 4)


def yard(k, P, m):
    D.crates(k, ((30.5, 53.5, 2.4, 2.2, 2.2), (33.2, 53.8, 2.0, 2.0, 1.5), (30.8, 56.6, 2.2, 2.0, 1.4)))
    D.cans(k, 40.0, 68.0, 3, 2)
    D.cans(k, 44.0, 68.2, 3, 2)
    D.cans(k, 40.4, 71.2, 3, 2)
    D.crates(k, ((48.6, 68.4, 2.6, 2.4, 2.2), (51.8, 68.2, 2.4, 2.4, 2.2), (50.0, 71.6, 2.4, 2.2, 1.5)))
    D.sacks(k, 58.0, 67.4, 4, 3, 4, seed=7)
    D.sacks(k, 65.4, 67.8, 3, 3, 3, seed=8)
    D.wagon(k, P, m, 32.0, 63.6, "x", "crate", "weight")
    D.wagon(k, P, m, 73.6, 42.0, "y")
    D.cans(k, 36.6, 71.4, 3, 2)
    D.fence(k, "x", 0.6, 46.0, 78.4)
    D.fence(k, "x", 58.0, 78.7, 78.4)
    D.fence(k, "y", 0.6, 52.0, 78.4)
    D.fence(k, "y", 64.0, 78.0, 78.4)
    for x in (46.6, 57.4):
        D.gate(k, "x", x, 78.2)
    for y in (52.6, 63.4):
        D.gate(k, "y", y, 78.2)
    D.trees(k, P, m, ((3.6, 72.0, 7.4, 2.3), (27.0, 74.6, 6.6, 2.0), (3.4, 48.0, 7.0, 2.1), (75.0, 74.6, 6.4, 2.0), (3.6, 22.0, 6.6, 2.0)))
