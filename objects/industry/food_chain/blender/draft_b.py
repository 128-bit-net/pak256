"""食品工場（3x3 タイル。#1605）の形の案 B: 奥に 6 階建ての製粉の棟（荷揚げの小屋・缶の形の水槽を載せた階段の塔）、左に L 字に伸びる低い缶詰の棟、右の奥に煙突。MIT License。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_food as D  # noqa: E402
from parts_food import B, F, S, T, Z0, site  # noqa: E402

CELL = 768
ORIGIN_Y = 320
VARIANTS = ("summer",)
TILES = (S / 2, S / 2, 3, 3)
STACK = (66.5, 13.0, 29.0)      # 煙突の中心と口の高さ（煙を出す所）
LANES = (("y", 45.0, 32.0, S + 2), ("x", 40.0, 30.0, 74.0))


def build(variant):
    P = site("food_b", S / 2, S / 2)
    m = D.food_mats(P, LANES)
    k = D.Kit(P, m, "fb")
    D.ground(k, ((3, 77, 6, 3), (4, 5, 5, 5), (67, 76, 10, 3.0), (76, 4, 3, 4)))
    mill(k, P, m)
    wing(k, P, m)
    boiler(k)
    yard(k, P, m)
    k.flush()


def mill(k, P, m):
    """6 階建ての棟。各階に窓、手前の面の真ん中に荷揚げの戸の列と、屋根から張り出した小屋"""
    x0, x1, y0, y1, h = 22.0, 45.0, 8.0, 23.0, 20.0
    D.walls(k, x0, x1, y0, y1, h, (6.7, 13.1))
    zs = tuple(1.3 + 3.2 * i for i in range(6))
    D.rows(k, "+y", y1, x0, x1, 7, zs, 1.7, 1.45, skip={(j, 3) for j in range(6)}, top=Z0 + h - 0.8, ny=2)
    D.rows(k, "+x", x1, y0, y1, 4, zs, 1.7, 1.45, skip={(j, i) for j in range(6) for i in (0, 1)}, top=Z0 + h - 0.8, ny=2)
    B.hip(k, x0, x1, y0, y1, Z0 + h, 5.0, "slate")
    # 荷揚げの戸と、張り出した小屋・綱と袋
    xm = (x0 + x1) / 2
    for z in zs[1:5]:
        F.plank_door(k, "+y", y1, xm, Z0 + z - 0.3, 1.9, 2.2, "joinery", "stone")
        k.wall("wood", "+y", y1, xm - 1.2, xm + 1.2, 0, 0.9, Z0 + z - 0.55, Z0 + z - 0.33)
    F.plank_door(k, "+y", y1, xm, Z0 + 0.3, 2.3, 2.9, "joinery", "stone")
    zb = Z0 + h - 2.4
    k.box("wood_hi", xm - 1.8, xm + 1.8, y1 - 2.0, y1 + 2.6, zb, zb + 4.4)
    for i in range(7):
        k.wall("wood", "+y", y1 + 2.6, xm - 1.8 + 0.6 * i - 0.05, xm - 1.8 + 0.6 * i + 0.05, 0, 0.06, zb, zb + 4.4)
    for i in range(5):
        k.wall("wood", "+x", xm + 1.8, y1 + 0.1 + 0.6 * i - 0.05, y1 + 0.1 + 0.6 * i + 0.05, 0, 0.06, zb, zb + 4.4)
    F.window(k, "+y", y1 + 2.6, xm, zb + 1.5, 1.5, 1.5, 2, 2, frame="frame", sill=None)
    T.gable_wall(k, "wood_hi", "y", y1 + 2.3, 0.3, xm - 1.8, xm + 1.8, zb + 4.39, zb + 6.0)
    B.gable_roof(k, "y", y1 - 4.6, y1 + 2.6, xm - 1.8, xm + 1.8, zb + 4.4, zb + 6.0, "slate", over=0.5, end=0.4)
    for s in (-1, 1):
        k.bar("wood", (xm + s * 1.5, y1 + 2.3, zb), (xm + s * 1.5, y1 + 0.1, zb - 2.0), 0.3)
    k.bar("wire", (xm, y1 + 1.9, Z0 + 9.2), (xm, y1 + 1.9, zb), 0.16)
    D.sacks(k, xm - 0.65, y1 + 1.4, 1, 1, 2, Z0 + 8.3, 3)
    # 階段の塔と、缶の形の水槽
    tx0, tx1, ty0, ty1, H = 45.0, 52.4, 7.4, 14.8, 21.6
    D.walls(k, tx0, tx1, ty0, ty1, H, (6.7, 13.1))
    for side, p, a in (("+y", ty1, (tx0 + tx1) / 2), ("+x", tx1, (ty0 + ty1) / 2)):
        D.piers(k, side, p, *((tx0, tx1) if side == "+y" else (ty0, ty1)), 1, Z0 + 0.8, Z0 + H - 0.8, w=0.9)
        for z in (2.6, 8.4, 14.6):
            D.arch(k, side, p, a, Z0 + z, 1.9, 2.8)
    k.box("roof", tx0 + 0.2, tx1 - 0.2, ty0 + 0.2, ty1 - 0.2, Z0 + H, Z0 + H + 0.1)
    D.big_can(k, (tx0 + tx1) / 2, (ty0 + ty1) / 2, Z0 + H + 1.0, 3.1, 5.6)
    # 荷受けのひさし（右の面の手前）と穀物の荷車
    D.canopy(k, 23.0, 44.6, y1 + 0.02, y1 + 5.0, Z0 + 4.6, posts=5)
    D.sacks(k, 24.0, y1 + 0.8, 4, 3, 4, seed=4)
    D.sacks(k, 38.0, y1 + 0.8, 4, 3, 3, seed=5)


def wing(k, P, m):
    """缶詰の棟: 平らな壁の上に、蒸気の抜ける筒の並ぶ切妻。棟は手前へ伸びる"""
    x0, x1, y0, y1, h, rise = 6.0, 21.6, 23.4, 66.0, 6.6, 4.8
    D.gabled(k, "y", y0, y1, x0, x1, h, rise)
    D.rows(k, "+x", x1, y0, y1, 11, (1.6,), 2.4, 2.8, skip={(0, i) for i in (3, 5, 7)} | {(0, 0)}, top=Z0 + h - 0.8)
    xm = (x0 + x1) / 2
    for a, w in ((xm - 4.9, 2.2), (xm + 4.9, 2.2)):
        D.arch(k, "+y", y1, a, Z0 + 1.6, w, 2.8)
    D.arch(k, "+y", y1, xm, Z0 + 1.6, 4.6, 3.0, 4, 3, rise=2.3)
    D.piers(k, "+y", y1, x0, x1, 1, Z0 + 0.8, Z0 + h - 0.8, w=0.9)
    D.vents(k, P, m, [(xm, 28.0 + 6.6 * i, Z0 + h + rise - 0.1) for i in range(6)], r=0.8, h=1.6)
    # 荷台・戸口・ひさし・看板
    z = Z0 + 1.1
    k.box("concrete", x1 + 0.3, x1 + 4.6, 33.0, 56.0, Z0, z - 0.16)
    k.box("coping", x1 + 0.3, x1 + 4.72, 32.9, 56.1, z - 0.16, z)
    st = (y1 - y0) / 11
    for i in (3, 5, 7):
        F.shutter(k, "+x", x1 + 0.05, y0 + st * (i + 0.5), z, 3.0, 2.6, slat="joinery_hi", slat2="joinery", rail="frame")
    k.convex("slate_dk", [(x, y, zz) for y in (33.6, 55.6) for x, zz in ((x1, Z0 + 5.3), (x1 + 3.2, Z0 + 4.7), (x1 + 3.2, Z0 + 4.92), (x1, Z0 + 5.52))], F.QUADS)
    k.box("frame", x1 + 3.2, x1 + 3.38, 33.5, 55.7, Z0 + 4.5, Z0 + 5.05)
    k.box("frame", x1, x1 + 3.2, 55.605, 55.77, Z0 + 4.6, Z0 + 5.4)
    for y in (34.2, 41.2, 48.2, 55.0):
        k.box("steel", x1 + 2.7, x1 + 3.0, y - 0.15, y + 0.15, z, Z0 + 4.8)
    D.board(k, "+x", x1 + 3.2, 44.6, Z0 + 5.0, 10.0, 3.1)
    for y in (40.4, 48.8):
        k.bar("steel", (x1 + 3.2, y, Z0 + 7.4), (x1 + 0.5, y, Z0 + 5.4), 0.16)
    for y, n in ((37.6, 2), (45.0, 2), (52.4, 2)):
        D.cans(k, x1 + 3.6, y, 2, n, z)


def boiler(k):
    x0, x1, y0, y1, h = 57.0, 74.5, 17.0, 29.0, 6.2
    x, y, z1 = STACK
    D.walls(k, x0, x1, y0, y1, h)
    k.box("roof", x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, Z0 + h, Z0 + h + 0.12)
    k.box("trim", 60.0, 71.5, 21.0, 25.0, Z0 + h, Z0 + h + 1.1)
    k.frustum("sky", (60.1, 71.4, 21.1, 24.9), Z0 + h + 1.1, (60.8, 70.7, 22.8, 23.2), Z0 + h + 2.2)
    D.rows(k, "+y", y1, x0, x1, 4, (1.4,), 2.6, 2.6, skip={(0, 1)}, top=Z0 + h - 0.8)
    F.plank_door(k, "+y", y1 + 0.1, x0 + 17.5 * 1.5 / 4, Z0, 2.8, 3.6, "joinery", "stone", "glass_hi")
    D.rows(k, "+x", x1, y0, y1, 3, (1.4,), 2.4, 2.6, top=Z0 + h - 0.8)
    k.box("brick", x - 2.4, x + 2.4, y - 2.4, y + 2.4, Z0, Z0 + 6.6)
    k.box("stone", x - 2.6, x + 2.6, y - 2.6, y + 2.6, Z0 + 6.6, Z0 + 7.0)
    T.chimney(k, x, y, z1, 1.75, 1.2, z0=Z0 + 7.0)


def yard(k, P, m):
    D.wagon(k, P, m, 31.4, 33.0, "x")
    D.wagon(k, P, m, 39.4, 32.6, "x", "sack", "weight")
    D.wagon(k, P, m, 55.0, 38.6, "x")
    # 量る前の穀物の置き場（低い囲い）
    for b in ((58.0, 74.6, 40.6, 41.0), (58.0, 58.4, 41.0, 50.0), (66.1, 66.5, 41.0, 50.0), (74.2, 74.6, 41.0, 50.0)):
        k.box("wood", *b, Z0, Z0 + 1.6)
    D.heap(k, 62.2, 45.4, 4.0, 3.3, Z0, 1.0, 1)
    D.heap(k, 70.3, 45.4, 4.0, 3.0, Z0, 1.0, 2)
    D.crates(k, ((31.0, 60.0, 2.6, 2.4, 2.2), (34.0, 60.2, 2.4, 2.4, 2.2), (31.2, 63.2, 2.4, 2.2, 1.5), (34.2, 63.4, 2.2, 2.2, 1.5)))
    for x, y in ((31.0, 67.4), (34.8, 67.6), (31.2, 70.8), (34.8, 71.0)):
        D.cans(k, x, y, 3, 2)
    D.gatehouse(k, 53.6, 60.6, 70.6, 76.4)
    D.sacks(k, 60.0, 58.4, 4, 3, 4, seed=7)
    D.sacks(k, 60.4, 63.4, 4, 3, 3, seed=9)
    D.sacks(k, 67.8, 58.8, 3, 3, 3, seed=8)
    D.wagon(k, P, m, 53.4, 62.0, "y", "crate", "weight")
    D.fence(k, "x", 0.6, 38.4, 78.4)
    D.fence(k, "x", 51.6, 78.7, 78.4)
    D.fence(k, "y", 0.6, 78.0, 78.4)
    for x in (39.0, 51.0):
        D.gate(k, "x", x, 78.2)
    D.trees(k, P, m, ((3.4, 74.6, 7.4, 2.3), (14.0, 73.6, 6.4, 2.0), (12.0, 10.0, 7.6, 2.4), (74.6, 74.6, 6.8, 2.1), (75.4, 35.0, 6.2, 1.9), (65.6, 74.8, 6.0, 1.8)))
    F.hedge(P, m, 7.0, 20.6, 67.0, 68.2, 1.0, 4)
