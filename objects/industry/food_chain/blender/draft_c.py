"""食品工場（3x3 タイル。#1605）の形の案 C: 切妻が 4 つ並ぶ大きなアーチ窓の棟、右の手前に緑の尖り屋根の昇降機の塔と運搬の廊下、奥に高い穀物の倉。MIT License。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_food as D  # noqa: E402
from parts_food import B, F, S, T, Z0, site  # noqa: E402

CELL = 768
ORIGIN_Y = 320
VARIANTS = ("summer",)
TILES = (S / 2, S / 2, 3, 3)
STACK = (8.4, 23.4, 27.0)      # 煙突の中心と口の高さ（煙を出す所）
LANES = (("x", 66.0, 2.0, S + 2), ("y", 72.0, 26.0, 66.0))


def build(variant):
    P = site("food_c", S / 2, S / 2)
    m = D.food_mats(P, LANES)
    k = D.Kit(P, m, "fc")
    D.ground(k, ((4, 76, 6, 3), (4, 5, 4, 5), (19, 77, 12, 1.8), (76, 4, 3, 4)))
    granary(k)
    gables(k, P, m)
    tower(k, P, m)
    stack(k)
    yard(k, P, m)
    k.flush()


def granary(k):
    """穀物の倉: 小さな通風の窓だけの高い棟と、急な屋根・屋根窓"""
    x0, x1, y0, y1, h, rise = 16.0, 62.0, 5.5, 18.5, 11.0, 7.0
    D.gabled(k, "x", x0, x1, y0, y1, h, rise, (3.7, 7.2))
    for side, p, a0, a1, n in (("+y", y1, x0, x1, 12), ("+x", x1, y0, y1, 3)):
        for z in (1.6, 4.9, 8.3):
            for i in range(n):
                a = a0 + (a1 - a0) * (i + 0.5) / n
                k.wall("stone", side, p, a - 0.95, a + 0.95, -0.02, 0.1, Z0 + z - 0.2, Z0 + z + 1.45)
                k.wall("joinery", side, p, a - 0.7, a + 0.7, 0, 0.14, Z0 + z, Z0 + z + 1.25)
        D.piers(k, side, p, a0, a1, n // 3 if n > 3 else 1, Z0 + 0.8, Z0 + h - 0.8, w=0.8)
    D.arch(k, "+x", x1, (y0 + y1) / 2, Z0 + h + 1.4, 1.9, 1.9)
    ym, sl = (y0 + y1) / 2, rise / ((y1 - y0) / 2)
    for i in range(5):                                                   # 屋根窓（換気のよろい戸）
        x, yf = x0 + 4.6 + 9.2 * i, y1 - 1.6
        zf = Z0 + h + sl * 1.6
        k.box("render", x - 1.25, x + 1.25, yf - 2.4, yf, zf - 0.6, zf + 1.8)
        k.wall("joinery", "+y", yf, x - 0.8, x + 0.8, 0, 0.1, zf + 0.2, zf + 1.6)
        T.gable_wall(k, "render", "y", yf - 0.3, 0.3, x - 1.25, x + 1.25, zf + 1.79, zf + 2.9)
        B.gable_roof(k, "y", yf - 2.9, yf, x - 1.25, x + 1.25, zf + 1.8, zf + 2.9, "slate", over=0.35, end=0.3)


def gables(k, P, m):
    """缶詰の棟: 棟を手前へ向けた切妻 4 つ。妻ごとに大きなアーチの窓"""
    y0, y1, h, rise, w, X = 27.0, 51.0, 7.0, 5.0, 13.0, 6.0
    k.box("stone", X + w - 0.4, X + 3 * w + 0.4, y0, y1 - 0.4, Z0 + h - 0.1, Z0 + h + 0.12)
    for i in range(4):
        a, b = X + w * i, X + w * (i + 1)
        c = (a + b) / 2
        k.box("brick", a, b, y0, y1, Z0, Z0 + h)
        T.gable_wall(k, "brick", "y", y1 - 0.4, 0.4, a, b, Z0 + h - 0.01, Z0 + h + rise)
        T.gable_wall(k, "brick", "y", y0, 0.4, a, b, Z0 + h - 0.01, Z0 + h + rise)
        B.gable_roof(k, "y", y0, y1 - 0.45, a, b, Z0 + h, Z0 + h + rise - 0.25, "slate", over=0.0, end=0.0)
        for s0, s1 in ((a, c), (b, c)):                                  # 妻の上の笠石
            k.bar("stone", (s0, y1 - 0.1, Z0 + h + 0.1), (s1, y1 - 0.1, Z0 + h + rise + 0.15), 0.7, 0.4)
        k.box("stone", c - 0.55, c + 0.55, y1 - 0.65, y1 + 0.4, Z0 + h + rise - 0.1, Z0 + h + rise + 0.9)
        D.arch(k, "+y", y1, c, Z0 + 4.9, 6.2, 0.9, 6, 1, rise=3.1)
        D.vents(k, P, m, [(c, y0 + 5.0, Z0 + h + rise - 0.3), (c, y0 + 13.0, Z0 + h + rise - 0.3)], r=0.8, h=1.6)
    for i in range(5):
        a = min(max(X + w * i, X + 0.5), X + 4 * w - 0.5)
        k.wall("brick", "+y", y1, a - 0.6, a + 0.6, -0.05, 0.4, Z0, Z0 + h + 0.3)
        k.wall("stone", "+y", y1, a - 0.75, a + 0.75, -0.05, 0.55, Z0 + h + 0.3, Z0 + h + 0.8)
    k.box("stone", X - 0.14, X + 4 * w + 0.14, y1 - 0.1, y1 + 0.14, Z0, Z0 + 0.8)
    x1 = X + 4 * w
    k.wall("stone", "+x", x1, y0, y1, -0.05, 0.14, Z0, Z0 + 0.8)
    k.wall("brick_hi", "+x", x1, y0, y1, -0.05, 0.18, Z0 + h - 0.75, Z0 + h - 0.3)
    k.wall("stone", "+x", x1, y0, y1, -0.05, 0.32, Z0 + h - 0.3, Z0 + h)
    D.rows(k, "+x", x1, y0, y1, 6, (1.6,), 2.3, 2.9, skip={(0, 5)}, top=Z0 + h - 0.8)
    # 長い荷台とひさし
    z = D.dock(k, X + 0.6, x1 - 0.6, y1 + 0.45, y1 + 5.4)
    for i in range(4):
        for s in (-3.0, 3.0):
            F.shutter(k, "+y", y1 + 0.05, X + w * (i + 0.5) + s, z, 3.0, 2.3, slat="joinery_hi", slat2="joinery", rail="frame")
    D.canopy(k, X + 0.6, x1 - 0.6, y1 + 0.42, y1 + 3.6, Z0 + 4.55, posts=9, drop=0.5)
    for i, x in enumerate((9.6, 16.0, 22.4, 35.6, 42.0, 48.0)):
        if i % 2:
            D.crates(k, ((x, y1 + 4.2, 2.2, 1.7, 1.5),), z)
        else:
            D.cans(k, x, y1 + 4.3, 3, 2, z)
    D.board(k, "+y", y1 + 3.8, X + 2 * w, Z0 + 4.2, 10.0, 3.0)


def tower(k, P, m):
    """昇降機の塔（荷受けの口）と、奥の倉へ渡る運搬の廊下"""
    x0, x1, y0, y1, H = 60.0, 68.6, 34.0, 42.6, 21.5
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    D.walls(k, x0, x1, y0, y1, H, (6.4, 11.4, 15.6))
    for side, p, a, q in (("+y", y1, xm, (x0, x1)), ("+x", x1, ym, (y0, y1))):
        D.piers(k, side, p, *q, 1, Z0 + 0.8, Z0 + H - 0.8, w=1.1)
        D.arch(k, side, p, a, Z0 + 7.6, 2.0, 2.4)
        for s in (-1.4, 1.4):
            D.arch(k, side, p, a + s, Z0 + 16.6, 1.5, 2.4, 2, 2)
        for mt, r, d in (("stone", 1.75, 0.12), ("cream", 1.5, 0.18)):        # 麦の穂の丸い印
            k.prism(mt, side, p, D.bow(a, Z0 + 13.75, r, r, 14) + D.bow(a, Z0 + 13.75, -r, -r, 14)[1:-1], -0.05, d)
        D.ear(k, "wood", side, p, a, Z0 + 12.6, 2.25, 0.18, 0.26)
    k.wall("stone", "+x", x1, ym - 2.3, ym + 2.3, -0.05, 0.12, Z0, Z0 + 4.7)
    k.wall("dark", "+x", x1, ym - 1.9, ym + 1.9, 0, 0.16, Z0, Z0 + 4.3)
    F.plank_door(k, "+y", y1 + 0.1, xm, Z0 + 0.2, 2.2, 3.0, "joinery", "stone", "glass_hi")
    D.pyramid(k, x0, x1, y0, y1, Z0 + H, 6.2)
    k.convex("slate_dk", [(x, y, zz) for y in (y0 + 0.6, y1 - 0.6) for x, zz in ((x1, Z0 + 5.6), (x1 + 4.0, Z0 + 4.9), (x1 + 4.0, Z0 + 5.15), (x1, Z0 + 5.85))], F.QUADS)
    k.box("frame", x1 + 4.0, x1 + 4.18, y0 + 0.5, y1 - 0.5, Z0 + 4.7, Z0 + 5.25)
    for y in (y0 + 1.0, y1 - 1.0):
        k.bar("steel", (x1 + 3.8, y, Z0 + 4.9), (x1 + 0.1, y, Z0 + 2.9), 0.22)
    T.gallery(k, (58.6, 17.6, Z0 + 12.4), (62.6, 34.6, Z0 + 12.4), w=2.8, h=2.7, legs=(0.5,), wall="render", roof="slate_dk")


def stack(k):
    x, y, z1 = STACK
    k.box("brick", x - 2.4, x + 2.4, y - 2.4, y + 2.4, Z0, Z0 + 8.0)
    k.box("stone", x - 2.6, x + 2.6, y - 2.6, y + 2.6, Z0 + 8.0, Z0 + 8.4)
    T.chimney(k, x, y, z1, 1.75, 1.2, z0=Z0 + 8.4)


def yard(k, P, m):
    D.wagon(k, P, m, 74.4, 38.4, "y")
    D.wagon(k, P, m, 74.4, 27.6, "y")
    D.wagon(k, P, m, 73.0, 16.4, "y", "sack", "weight")
    D.heap(k, 66.2, 48.6, 4.2, 3.3, Z0, 0.9, 1)
    D.sacks(k, 60.6, 54.6, 4, 3, 4, seed=7)
    D.sacks(k, 67.8, 54.8, 3, 3, 3, seed=8)
    D.wagon(k, P, m, 29.0, 62.6, "x", "crate", "weight")
    for x, y in ((12.0, 71.4), (15.8, 71.6), (12.2, 74.6)):
        D.cans(k, x, y, 3, 2)
    D.crates(k, ((21.0, 71.6, 2.6, 2.4, 2.2), (24.0, 71.8, 2.4, 2.4, 2.2), (21.4, 74.8, 2.4, 2.2, 1.5)))
    D.crates(k, ((55.0, 72.0, 2.6, 2.4, 2.2), (58.0, 72.2, 2.4, 2.4, 1.5)))
    D.cans(k, 62.6, 72.0, 3, 2)
    D.gatehouse(k, 25.6, 32.6, 70.8, 76.6)
    D.fence(k, "x", 0.6, 34.4, 78.4)
    D.fence(k, "x", 47.6, 78.7, 78.4)
    D.fence(k, "y", 0.6, 58.6, 78.4)
    D.fence(k, "y", 72.0, 78.0, 78.4)
    for x in (35.0, 47.0):
        D.gate(k, "x", x, 78.2)
    for y in (59.2, 71.4):
        D.gate(k, "y", y, 78.2)
    D.trees(k, P, m, ((3.4, 73.6, 7.4, 2.3), (3.2, 14.0, 7.0, 2.2), (74.8, 75.0, 6.4, 2.0), (52.0, 75.4, 6.0, 1.8), (75.0, 5.0, 6.8, 2.1)))
