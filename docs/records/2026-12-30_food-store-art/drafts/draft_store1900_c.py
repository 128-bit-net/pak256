"""食料品店（1959 年まで）の案 C「中庭の市と角の塔」（#1606）。MIT License。

奥と左に L 字に続く 2 階建て、入り隅にとんがり屋根の八角の塔の入口。手前に開いた敷石の中庭に、屋台・荷馬車・大きな木。日よけが L 字に回る。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_food_store as D  # noqa: E402
from parts_food_store import B, F, N, Q, T, S, Z0  # noqa: E402

CELL, ORIGIN_Y = 512, 288
VARIANTS = D.turned_variants(("summer", "winter"))
TILES = (S / 2, S / 2, 2, 2)
XA, XB, YA, YB = 3.2, 14.4, 4.2, 14.8      # 左の棟の x、奥の棟の y
XE, YE, H, RISE = 49.4, 43.0, 7.9, 3.8
CX, CY = 15.6, 16.0                        # 塔


def build(variant):
    variant, layout = D.split_layout(variant)
    P = D.site("draft_store1900_c", S / 2, S / 2)
    m = D.mats(P, "sc_", (0.055, 0.105, 0.050))
    D.shingles(m, P, "shake", (0.235, 0.165, 0.110))
    m["shake_ridge"] = m["tile_ridge"]
    D.shingles(m, P, "copper", (0.150, 0.305, 0.245), moss=0.1)
    D.ground(m, P, "setts", (0.330, 0.285, 0.225), (1.1, 1.1), (("y", 41.0, 18, S),), 0.2)
    if variant == "winter":
        D.seed_winter(P, m, ("setts", "flag"))
    k = D.Kit(P, m, "sc")
    k.box("setts", 0, S, 0, 45.2, 0, Z0)
    k.box("flag", 0, S, 45.2, S - 0.55, 0, Z0 + 0.06)
    k.box("concrete", 0, S, S - 0.55, S, 0, Z0 + 0.08)
    wings(k)
    tower(k)
    back(k)
    court(k, P, m)
    k.flush()
    D.turn_site(P, layout)
    return P


def wings(k):
    # 奥の棟（正面 +y）
    k.box("brick", XA, XE, YA, YB - 1.45, Z0, 4.7)
    k.box("render", XA, XE, YA, YB - 1.45, 4.7, H)
    D.shopfront(k, "+y", YB, 19.4, XE, 0.95, 3.75, 4.7, "brick", (("w", 5), ("w", 5), ("d", 3.4), ("w", 5), ("w", 5)), "joinery_hi", base="joinery", seed=2)
    k.box("brick", XB, 19.4, YB - 1.45, YB, Z0, 4.7)
    k.box("render", XB, XE, YB - 1.45, YB, 4.7, H)
    # 左の棟（正面 +x、妻 +y）
    k.box("brick", XA, XB - 1.45, YB - 1.5, YE - 1.45, Z0, 4.7)
    k.box("render", XA, XB, YB - 1.5, YE, 4.7, H)
    D.shopfront(k, "+x", XB, 19.8, YE - 1.45, 0.95, 3.75, 4.7, "brick", (("w", 5), ("w", 5), ("d", 3.2), ("w", 5)), "joinery_hi", base="joinery", seed=3)
    k.box("brick", XB - 1.45, XB, YB, 19.8, Z0, 4.7)
    D.shopfront(k, "+y", YE, XA, XB, 0.95, 3.75, 4.7, "brick", (("w", 5), ("w", 5)), "joinery_hi", base="joinery", seed=4)
    for sd, p, a0, a1 in (("+y", YB, 19.0, XE), ("+x", XB, 19.4, YE), ("+y", YE, XA, XB)):
        k.wall("stone", sd, p, a0, a1, 0, 0.22, 4.55, 4.85)
    # 2 階の窓
    for i in range(7):
        Q.tall_window(k, "+y", YB, 21.6 + 4.2 * i, 5.45, 1.5, 1.75, "warm" if i in (1, 4) else None)
    for i in range(5):
        Q.tall_window(k, "+x", XB, 22.0 + 4.5 * i, 5.45, 1.5, 1.75, "warm" if i == 2 else None)
    for x in (6.0, 11.6):
        Q.tall_window(k, "+y", YE, x, 5.45, 1.5, 1.75)
    # 屋根
    T.gable_wall(k, "render", "y", YE - 0.4, 0.4, XA, XB, H - 0.01, H + RISE)
    T.gable_wall(k, "render", "x", XE - 0.4, 0.4, YA, YB, H - 0.01, H + RISE)
    T.gable_wall(k, "render", "x", XA, 0.4, YA, YB, H - 0.01, H + RISE)
    Q.gable_roof(k, "x", XA, XE, YA, YB, H, H + RISE, "shake", over=0.7, end=0.5, ridge="shake_ridge")
    Q.gable_roof(k, "y", YB - 4.6, YE, XA, XB, H, H + RISE, "shake", over=0.7, end=0.5, ridge="shake_ridge")
    D.roundel(k, "carrot", "+y", YE, (XA + XB) / 2, H + 1.45, 1.35)
    D.roundel(k, "bread", "+x", XE, (YA + YB) / 2, H + 1.35, 1.35)
    for x in (7.2, 12.0):
        F.window(k, "+x", XE, x, 1.4, 2.0, 2.0, 2, 2, frame="frame", sill="stone", lintel="stone")
        Q.tall_window(k, "+x", XE, x, 5.3, 1.4, 1.75)
    for x in (30.0, 43.0):
        Q.stack(k, x, x + 1.6, 8.2, 9.2, H + 2.0, H + RISE + 1.5, 2)
    Q.stack(k, 6.4, 7.4, 30.0, 31.6, H + 1.6, H + RISE + 1.5, 1)
    # 日よけと台
    D.awning(k, "+y", YB + 0.2, 20.2, XE - 0.3, 4.4, 2.6, 0.95, "aw_red")
    D.awning(k, "+x", XB + 0.2, 20.6, YE - 0.3, 4.4, 2.6, 0.95, "aw_red")
    D.awning(k, "+y", YE + 0.1, XA + 0.3, XB - 0.3, 4.4, 2.0, 0.8, "aw_red")
    for a, b, kd in ((20.6, 31.6, D.MIX), (37.2, 48.8, D.FRUIT)):
        D.stand(k, (a + b) / 2, YB + 0.2, b - a, 0, kd, 3)
    for a, b, kd in ((20.8, 32.2, D.VEG), (37.2, 42.2, D.BAKED)):
        D.stand(k, XB + 0.2, (a + b) / 2, b - a, 1, kd, 3)
    D.stand(k, (XA + XB) / 2, YE + 0.1, 9.6, 0, D.FRUIT, 2)


def tower(k):
    r, h = 4.3, 11.0
    q = math.radians(22.5)
    a = (q, q + D.TAU)

    def L(mt, prof):
        k.lathe(mt, (CX, CY, 0), prof, n=8, a0=a[0], a1=a[1])
    L("stone", ((r + 0.15, Z0), (r + 0.15, 0.9), (r, 0.9)))
    L("brick", ((r, 0.8), (r, 4.7)))
    L("stone", ((r, 4.6), (r + 0.3, 4.7), (r + 0.3, 5.0), (r, 5.0)))
    L("render", ((r, 5.0), (r, h)))
    L("stone", ((r, h - 0.3), (r + 0.35, h - 0.1), (r + 0.35, h + 0.1), (r, h + 0.1)))
    n = 7
    for i in range(n):                                   # 段のあるとんがり屋根
        r0, r1 = (r + 0.8) * (1 - i / n), (r + 0.8) * (1 - (i + 1) / n)
        z0, z1 = h + 5.4 * i / n, h + 5.4 * (i + 1) / n
        L("copper", ((r0 + 0.10, z0 - 0.05), (r0 + 0.10, z0 + 0.12), (max(r1, 0.0), z1 + 0.1)))
    k.rod("iron", CX, CY, h + 5.2, h + 6.3, 0.09, n=8)
    for ang in (0, 45, 90):                              # 3 つの見える面: 上の窓と、下の入口・印
        d = r * math.cos(q)
        k.rbox("frame", CX, CY, ang, d - 0.1, d + 0.12, -0.95, 0.95, 6.6, 10.1)
        for s in (-1, 1):
            k.rbox("glass_hi", CX, CY, ang, d - 0.1, d + 0.16, *sorted((s * 0.07, s * 0.80)), 6.75, 9.95)
    d = r * math.cos(q)
    k.rbox("joinery", CX, CY, 45, d - 0.1, d + 0.16, -1.45, 1.45, Z0, 3.6)
    for s in (-1, 1):
        k.rbox("glass_lo", CX, CY, 45, d - 0.1, d + 0.20, *sorted((s * 0.10, s * 1.25)), 0.5, 2.7)
        k.rbox("glass_hi", CX, CY, 45, d - 0.1, d + 0.20, *sorted((s * 0.10, s * 1.25)), 2.85, 3.45)
    k.rbox("joinery", CX, CY, 45, d, d + 2.4, -1.9, 1.9, 3.85, 4.2)
    k.rbox("frame", CX, CY, 45, d, d + 2.5, -2.0, 2.0, 4.2, 4.36)
    e = (d + 1.35) * math.cos(math.radians(45))
    D.big_apple(k, CX + e, CY + e, 4.34, 2.5)


def back(k):
    for i in range(9):
        x = 6.0 + 5.0 * i
        B.back_window(k, "-y", YA, x, 5.35, 1.5, 1.75, "warm" if i in (2, 6) else None)
        if i not in (2, 6):
            B.back_window(k, "-y", YA, x, 1.4, 2.0, 2.0, None, 3, 2)
    for x in (16.0, 36.0):
        Q.barn_door(k, "-y", YA - 0.05, x, Z0, 2.8, 3.0)
        D.awning(k, "-y", YA, x - 2.4, x + 2.4, 4.3, 1.5, 0.6, "aw_red")
    D.board(k, "-y", YA, 22.6, 29.4, 2.0, 4.4, ("apple", "bread", "fish"))
    for i in range(7):
        y = 7.2 + 5.2 * i
        B.back_window(k, "-x", XA, y, 5.35, 1.5, 1.75, "warm" if i == 3 else None)
        if i != 3:
            B.back_window(k, "-x", XA, y, 1.4, 2.0, 2.0, None, 3, 2)
    B.shop_door(k, "-x", XA, 22.8, 2.0, 2.8)
    D.awning(k, "-x", XA, 20.8, 24.8, 4.2, 1.3, 0.55, "aw_red")
    D.roundel(k, "fish", "-x", XA, (YA + YB) / 2, H + 1.35, 1.3)
    D.crates(k, 11.0, 2.2, 1)
    D.crates(k, 40.4, 2.2, 2)
    D.sacks(k, 31.6, 2.4, 3)
    for x in (19.0, 20.1):
        D.barrel(k, x, 3.0)


def court(k, P, m):
    for x, y, rot, aw, kd in ((25.5, 30.5, 0, "aw_leaf", D.VEG), (33.0, 30.5, 0, "aw_gold", D.FRUIT), (25.5, 39.0, 0, "aw_blue", D.MIX), (33.0, 39.0, 0, "aw_leaf", D.BAKED)):
        D.stall(k, x, y, 5.4, rot, aw, kd)
    D.farm_wagon(k, P, m, 46.4, 33.4, 0)
    D.handcart(k, P, m, 40.8, 24.6, ("lemon", "cabbage"))
    D.crates(k, 47.0, 22.6, 4)
    D.crates(k, 39.6, 41.6, 6)
    D.sacks(k, 20.4, 34.4, 3, 4)
    F.hedge(P, m, 51.0, 52.2, 17.0, 29.0, 1.0, 12)
    F.hedge(P, m, 51.0, 52.2, 37.0, 44.6, 1.0, 13)
    k.rod("stone", 41.6, 32.4, 0.1, Z0 + 0.5, 1.5, n=20)
    k.rod("soil", 41.6, 32.4, 0.2, Z0 + 0.55, 1.25, n=20)
    F.tree(k, P, m, 41.6, 32.4, 7.4, 2.3, 51)
    D.street(k, P, m, ((18.6, 5.2, 1.5), (50.0, 5.2, 1.5)), (3.0, 34.4), (24.0, 41.0))
