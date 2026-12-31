"""食料品店（1959 年まで）の案 A「三軒並びの切妻」（#1606）。MIT License。

妻を通りへ向けた 3 軒続きの店（八百屋・パン屋・魚屋）。高さと壁が 1 軒ずつ違い、日よけの下に野菜と果物のひな壇。右が荷さばき場、奥にパン焼き小屋と温室。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_food_store as D  # noqa: E402
from parts_food_store import B, F, N, Q, T, S, Z0  # noqa: E402

CELL, ORIGIN_Y = 512, 288
VARIANTS = D.turned_variants(("summer", "winter"))
TILES = (S / 2, S / 2, 2, 2)
Y1 = 40.4
#        x0    x1    y0   壁の高さ 棟の高さ 壁     屋根    日よけ    印      品
UNITS = ((2.4, 13.6, 24.0, 7.3, 4.6, "brick", "tile", "aw_leaf", "apple", D.MIX),
         (13.6, 26.0, 21.5, 9.0, 5.0, "render", "slate", "aw_gold", "bread", D.BAKED),
         (26.0, 37.0, 25.0, 6.7, 4.5, "buff", "tile", "aw_red", "fish", D.FRUIT))


def build(variant):
    variant, layout = D.split_layout(variant)
    P = D.site("draft_store1900_a", S / 2, S / 2)
    m = D.mats(P, "sa_", (0.150, 0.045, 0.030))
    D.shingles(m, P, "tile", (0.330, 0.125, 0.075))
    D.shingles(m, P, "slate", (0.165, 0.160, 0.165))
    D.ground(m, P, "setts", (0.255, 0.232, 0.200), (1.1, 1.1), (("y", 46.0, 14, S + 2),), 0.22)
    if variant == "winter":
        D.seed_winter(P, m, ("setts", "flag"))
    k = D.Kit(P, m, "sa")
    k.box("setts", 0, S, 0, 43.4, 0, Z0)
    k.box("flag", 0, S, 43.4, S - 0.55, 0, Z0 + 0.06)
    k.box("flag", 0, 38.0, Y1 - 1, 43.4, 0.1, Z0 + 0.05)
    k.box("concrete", 0, S, S - 0.55, S, 0, Z0 + 0.08)
    for i, u in enumerate(UNITS):
        unit(k, i, *u)
    side(k)
    bakehouse(k)
    greenhouse(k)
    yard(k, P, m)
    k.flush()
    D.turn_site(P, layout)
    return P


def unit(k, i, x0, x1, y0, H, rise, wall, roof, aw, icon, kinds):
    c, w = (x0 + x1) / 2, x1 - x0
    k.box(wall, x0, x1, y0, Y1 - 1.45, Z0, H)
    D.shopfront(k, "+y", Y1, x0, x1, 0.95, 3.75, H, wall, (("w", 4.0), ("d", 2.9), ("w", 4.0)), "joinery_hi", base="joinery", seed=i + 1)
    k.wall("joinery", "+y", Y1, x0 + 0.1, x1 - 0.1, 0, 0.2, 4.05, 4.75)
    k.wall("stone", "+y", Y1, x0, x1, 0, 0.32, 4.75, 4.95)
    for a in (x0 + 0.02, x1 - 0.42):
        k.wall("stone", "+y", Y1, a, a + 0.4, 0, 0.16, Z0, H)
    D.awning(k, "+y", Y1 + 0.2, x0 + 0.35, x1 - 0.35, 4.30, 2.5, 0.95, aw)
    # 2 階の窓
    n = 3
    for j in range(n):
        q = x0 + w * (j + 0.5) / n
        Q.tall_window(k, "+y", Y1, q, 5.35, 1.45, min(2.3, H - 6.2) if H > 7.5 else 1.35, "warm" if j == i else None)
    # 妻と屋根
    for y, t in ((y0, 0.4), (Y1 - 0.4, 0.4)):
        T.gable_wall(k, wall, "y", y, t, x0, x1, H - 0.01, H + rise)
    k.wall("stone", "+y", Y1, x0, x1, 0, 0.12, H - 0.25, H)
    Q.gable_roof(k, "y", y0, Y1, x0 + 0.1, x1 - 0.1, H, H + rise, roof, over=0.12, end=0.38, trim="stone", ridge="slate_ridge" if roof == "slate" else "tile_ridge")
    D.roundel(k, icon, "+y", Y1, c, H + rise * 0.36, 1.55)
    ch = (x0 + 1.6 if i == 0 else x1 - 3.4, y0 + 4.5)
    Q.stack(k, ch[0], ch[0] + 1.6, ch[1], ch[1] + 1.0, H + 0.4, H + rise + 1.3, 2)
    # 店先の台
    d = w * 2.9 / 10.9 / 2 + 0.15
    for a, b in ((x0 + 0.55, c - d), (c + d, x1 - 0.55)):
        D.stand(k, (a + b) / 2, Y1 + 0.2, b - a, 0, kinds if a < c or i else D.VEG, 3)
    # 裏: 窓・戸・小さな日よけ・箱
    for j in range(3):
        q = x0 + w * (j + 0.5) / 3
        B.back_window(k, "-y", y0, q, 5.2, 1.4, 1.5, "warm" if j == 1 else None)
        if j != 1:
            B.back_window(k, "-y", y0, q, 1.4, 1.5, 2.0)
    B.shop_door(k, "-y", y0, c, 1.8, 2.7)
    D.awning(k, "-y", y0, c - 1.9, c + 1.9, 3.9, 1.3, 0.55, aw)
    D.roundel(k, icon, "-y", y0, c, H + rise * 0.36, 1.2)
    D.crates(k, x0 + 2.2, y0 - 1.6, i)
    D.barrel(k, x1 - 1.6, y0 - 1.0)


def side(k):
    """両端の壁"""
    x = 37.0
    k.wall("stone", "+x", x, 25.0, Y1, 0, 0.08, Z0, 0.8)
    F.window(k, "+x", x, 37.3, 1.0, 3.6, 2.6, 3, 1, frame="joinery_hi", sill="stone")
    D.awning(k, "+x", x, 35.0, 39.8, 4.30, 1.8, 0.75, "aw_red")
    D.stand(k, x + 0.15, 37.4, 4.4, 1, D.VEG, 2)
    D.board(k, "+x", x, 26.6, 34.0, 3.55, 6.1, ("carrot", "bread", "apple"))
    Q.barn_door(k, "+x", x, 30.4, Z0, 2.5, 2.7)
    x = 2.4
    F.window(k, "-x", x, 36.6, 1.0, 4.0, 2.6, 4, 1, frame="joinery_hi", sill="stone")
    D.awning(k, "-x", x, 34.2, 39.0, 4.3, 1.6, 0.7, "aw_leaf")
    D.board(k, "-x", x, 26.0, 33.0, 3.8, 6.3, ("apple", "carrot", "fish"))
    B.shop_door(k, "-x", x, 29.4, 1.9, 2.7)


def bakehouse(k):
    """右奥のパン焼き小屋（太い煙突）"""
    x0, x1, y0, y1, h = 32.0, 49.0, 4.0, 14.0, 4.6
    k.box("brick", x0, x1, y0, y1, Z0, h)
    for a in (x0, x1 - 0.3):
        T.gable_wall(k, "brick", "x", a, 0.3, y0, y1, h - 0.01, h + 3.2)
    Q.gable_roof(k, "x", x0, x1, y0, y1, h, h + 3.2, "tile", over=0.6, end=0.4, trim="stone")
    k.frustum("brick", (43.2, 46.2, 5.0, 7.6), h, (43.7, 45.7, 5.4, 7.2), h + 6.2)
    k.box("stone", 43.5, 45.9, 5.2, 7.4, h + 6.2, h + 6.55)
    Q.barn_door(k, "+y", y1, 41.0, Z0, 3.0, 3.0, ajar=1)
    for x in (35.0, 46.6):
        F.window(k, "+y", y1, x, 1.6, 1.8, 1.8, 2, 2, frame="frame", sill="stone", lintel="stone")
    F.window(k, "+x", x1, 9.0, 1.7, 2.6, 1.8, 3, 2, frame="frame", sill="stone", lintel="stone")
    for x in (35.5, 40.5, 45.5):
        B.back_window(k, "-y", y0, x, 1.6, 1.7, 1.8, "warm")
    Q.barn_door(k, "-x", x0, 9.0, Z0, 2.4, 2.8)


def greenhouse(k):
    """左奥の温室と野菜の畝"""
    x0, x1, y0, y1 = 4.0, 17.0, 4.5, 11.0
    k.box("brick", x0, x1, y0, y1, Z0, 0.9)
    k.box("glass_hi", x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, 0.9, 2.7)
    ym = (y0 + y1) / 2
    k.convex("sky", [(x, y, z) for x in (x0, x1) for y, z in ((y0 - 0.1, 2.7), (y1 + 0.1, 2.7), (ym, 4.6))], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    for i in range(8):
        x = x0 + (x1 - x0) * i / 7
        for y in (y0 - 0.12, y1 + 0.12):
            k.bar("frame", (x, y, 0.9), (x, y, 2.7), 0.13)
            k.bar("frame", (x, y, 2.72), (x, ym, 4.66), 0.13)
    k.box("frame", x0, x1, ym - 0.12, ym + 0.12, 4.56, 4.76)
    for y in (y0 - 0.12, y1 + 0.12):
        k.box("frame", x0, x1, y - 0.09, y + 0.09, 2.6, 2.78)
    p = D.Put(k, 0, 0)
    for j, kind in enumerate(("cabbage", "lettuce", "carrot", "cabbage")):
        y = 13.0 + 1.9 * j
        k.box("soil", 4.0, 12.5, y - 0.65, y + 0.65, 0.1, Z0 + 0.12)
        for i in range(10):
            p.ball(("g_pale", "g_green")[j % 2], 4.6 + 0.82 * i, y, 0.08, 0.36)
    for j in range(3):
        x = 20.0 + 3.2 * j
        k.box("soil", x - 0.9, x + 0.9, 4.0, 14.0, 0.1, Z0 + 0.12)
        for i in range(8):
            p.ball(("g_green", "g_pale", "g_green")[j], x, 4.8 + 1.2 * i, 0.08, 0.45)


def yard(k, P, m):
    D.farm_wagon(k, P, m, 46.5, 32.0, 0)
    D.farm_wagon(k, P, m, 45.5, 22.0, 3, ("apple", "lettuce", "orange", "potato"), "aw_red")
    D.handcart(k, P, m, 41.6, 40.2)
    D.crates(k, 39.6, 25.0, 4)
    D.crates(k, 38.6, 17.2, 5)
    D.sacks(k, 45.0, 15.6, 3)
    D.barrel(k, 38.2, 33.6, "apple")
    D.barrel(k, 38.2, 32.4, "lemon")
    D.pickets(k, 52.0, 2.6, 43.0)
    D.street(k, P, m, ((4.0, 5.2, 1.5), (38.6, 5.2, 1.5), (50.4, 5.0, 1.4)), (13.6, 26.0), (8.6, 20.0))
    D.low_bins(k, 32.0, 48.6, 3, ("potato", "cabbage", "carrot"))
    for x in (29.4, 34.6):
        D.churn(k, x, 45.2, Z0 + 0.05)
    F.tree(k, P, m, 1.6, 20.0, 5.6, 1.5, 44)
    F.tree(k, P, m, 28.6, 2.6, 5.4, 1.5, 45)
