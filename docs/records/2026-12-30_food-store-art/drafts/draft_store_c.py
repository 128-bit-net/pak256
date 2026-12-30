"""食料品店（1960 年から）の案 C「深い軒の市場」（#1606）。MIT License。

四方に深い軒の出た、ゆるい寄棟の平屋。棟に長いガラスの越屋根。軒下を木の柱が囲み、野菜と果物の台が角を回って続く。前と右の L 字の駐車場、角に苗と日傘の売り場。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_food_store as D  # noqa: E402
from parts_food_store import B, F, N, Q, T, S, Z0  # noqa: E402

CELL, ORIGIN_Y = 512, 288
VARIANTS = D.turned_variants(("summer", "winter"))
TILES = (S / 2, S / 2, 2, 2)
X0, X1, Y0, Y1, H, E = 6.0, 35.0, 6.0, 28.0, 4.6, 3.5


def build(variant):
    variant, layout = D.split_layout(variant)
    P = D.site("draft_store_c", S / 2, S / 2)
    m = D.mats(P, "nc_", (0.090, 0.150, 0.045))
    D.modern(m, P, (0.150, 0.250, 0.070))
    D.asphalt(m, P, [(26, 38.0, 27, 3.2, 0.5), (42, 22, 3.2, 22, 0.5)])
    D.shingles(m, P, "cedar", (0.350, 0.215, 0.115), var=0.16, moss=0.15)
    m["cedar_ridge"] = m["wood"]
    if variant == "winter":
        D.seed_winter(P, m, ("asphalt", "paving"))
    k = D.Kit(P, m, "nc")
    k.box("asphalt", 0, S, 0, S, 0, Z0)
    k.box("paving", 1.2, X1 + E + 0.8, 1.2, Y1 + E + 1.4, 0.1, Z0 + 0.12)
    k.box("coping", 1.2, X1 + E + 1.05, Y1 + E + 1.4, Y1 + E + 1.65, 0.1, Z0 + 0.13)
    k.box("coping", X1 + E + 0.8, X1 + E + 1.05, 1.2, Y1 + E + 1.4, 0.1, Z0 + 0.13)
    hall(k)
    rear(k)
    outside(k, P, m)
    k.flush()
    D.turn_site(P, layout)
    return P


def hall(k):
    k.box("stone", X0, X1 - 1.45, Y0, Y1 - 1.45, Z0, H)
    D.shopfront(k, "+y", Y1, X0, X1 - 1.45, 0.75, 3.7, H, "stone", (("w", 6), ("w", 6), ("d", 4.6), ("w", 6), ("w", 6)), "joinery_hi", seed=3, panes=4)
    D.shopfront(k, "+x", X1, Y0, Y1, 0.75, 3.7, H, "stone", (("w", 6), ("w", 6), ("w", 6), ("s", 1.6)), "joinery_hi", seed=4, panes=4)
    Q.hip(k, X0, X1, Y0, Y1, H - 0.35, 5.5, "cedar", o=E, step=0.80, ridge="cedar_ridge")
    for y in (Y0 - E + 0.02, Y1 + E - 0.22):
        k.box("frame", X0 - E, X1 + E, y, y + 0.2, H - 0.72, H - 0.30)
    for x in (X0 - E + 0.02, X1 + E - 0.22):
        k.box("frame", x, x + 0.2, Y0 - E, Y1 + E, H - 0.72, H - 0.30)
    # 棟の越屋根（ガラスの帯と、軒の出た小屋根）
    xa, xb, ya, yb, z = 11.0, 30.0, 14.2, 19.8, H + 3.0
    k.box("frame", xa, xb, ya, yb, z, z + 1.0)
    k.box("frame", xa, xb, ya, yb, z + 1.0, z + 2.9)
    for sd, p, a0, a1, n in (("+y", yb, xa, xb, 10), ("-y", ya, xa, xb, 10), ("+x", xb, ya, yb, 3), ("-x", xa, ya, yb, 3)):
        for i in range(n):
            c0, c1 = a0 + (a1 - a0) * i / n + 0.12, a0 + (a1 - a0) * (i + 1) / n - 0.12
            k.wall("glass_hi", sd, p, c0, c1, -0.05, 0.04, z + 1.1, z + 2.6)
    Q.hip(k, xa, xb, ya, yb, z + 2.85, 1.7, "cedar", o=0.95, step=0.62, ridge="cedar_ridge")
    # 正面の切妻の玄関
    c = X0 + (X1 - 1.45 - X0) * 0.5
    T.gable_wall(k, "frame", "y", Y1 + E - 0.1, 0.35, c - 4.6, c + 4.6, H - 0.4, H + 3.5)
    Q.gable_roof(k, "y", Y1 - 6.0, Y1 + E + 0.25, c - 4.6, c + 4.6, H - 0.4, H + 3.6, "cedar", over=0.5, end=0.35, step=0.62, trim="joinery", ridge="cedar_ridge")
    D.mark(k, "apple", "+y", Y1 + E + 0.25, c, H - 0.1, 2.5, 0.14)
    # 柱
    for i in range(7):
        x = X0 - E + 0.6 + (X1 - X0 + 2 * E - 1.2) * i / 6
        for y in (Y1 + E - 0.6, Y0 - E + 0.6):
            if abs(x - c) > 1.5:
                k.box("wood_hi", x - 0.17, x + 0.17, y - 0.17, y + 0.17, Z0, H - 0.4)
    for i in range(1, 5):
        y = Y0 - E + 0.6 + (Y1 - Y0 + 2 * E - 1.2) * i / 5
        for x in (X1 + E - 0.6, X0 - E + 0.6):
            k.box("wood_hi", x - 0.17, x + 0.17, y - 0.17, y + 0.17, Z0, H - 0.4)
    # 軒下の台（前へ出して、軒の影から光へ）
    for a, b, kd in ((5.0, 15.0, D.MIX), (24.4, 34.4, D.FRUIT)):
        D.stand(k, (a + b) / 2, Y1 + 1.6, b - a, 0, kd, 3)
    for a, b, kd in ((5.0, 14.4, D.VEG), (15.6, 25.6, D.MIX)):
        D.stand(k, X1 + 1.6, (a + b) / 2, b - a, 1, kd, 3)


def rear(k):
    for x in (9.5, 15.5, 30.0):
        F.window(k, "-y", Y0, x, 1.4, 4.0, 1.9, 4, 1, frame="frame", sill="frame")
    for x in (21.0, 25.4):
        F.shutter(k, "-y", Y0, x, Z0, 3.2, 3.0)
    D.crates(k, 11.0, 3.4, 1)
    D.crates(k, 30.0, 3.4, 2)
    D.board(k, "-x", X0, 14.0, 22.0, 1.4, 3.7, ("fish", "bread", "apple"))
    F.window(k, "-x", X0, 10.0, 1.4, 4.0, 1.9, 4, 1, frame="frame", sill="frame")
    D.doors(k, "-x", X0, 25.0, 2.4, 2.7)
    D.stand(k, X0 - 1.0, 17.5, 9.0, 3, D.VEG, 2)
    D.low_bins(k, 16.0, 4.4, 2, ("potato", "cabbage"), 2)


def outside(k, P, m):
    w = 3.96
    N.stalls(k, 13.8, 7, w, 41.4, 47.8)
    for i, c, d in ((0, 0, 1), (2, 1, 1), (3, 2, -1), (5, 5, 1)):
        F.car(P, m, 13.8 + w * (i + 0.5), 44.7, (0, d), f"car{c}", wagon=c in (1, 4))
    D.stalls_y(k, 5.6, 6, w, 44.6, 51.0)
    for i, c, d in ((1, 4, 1), (2, 3, -1), (4, 1, 1)):
        F.car(P, m, 47.8, 5.6 + w * (i + 0.5), (d, 0), f"car{c}", wagon=c in (1, 4))
    N.zebra(k, 17.2, 22.8, 33.9, 39.6, 6)
    N.arrow(k, 32.0, 37.6, -1)
    D.trolleys(k, 24.4, 31.9, 4, 1)
    N.planter(k, P, m, 13.4, 50.6, 50.0, 51.6, 8, ((24.0, 50.8, 5.2, 1.6), (36.0, 50.8, 5.4, 1.6), (48.0, 50.8, 5.2, 1.6)))
    # 左の角の、日傘と苗の売り場
    k.box("paving", 1.2, 12.0, 34.0, 51.4, 0.1, Z0 + 0.12)
    k.box("coping", 12.0, 12.25, 36.0, 51.4, 0.1, Z0 + 0.13)
    for x, y, aw, kd in ((4.6, 38.6, "aw_gold", D.FRUIT), (4.6, 45.2, "aw_leaf", D.VEG)):
        D.stand(k, x, y, 4.6, 0, kd, 2)
        D.parasol(k, x - 0.2, y - 0.3, 2.3, 2.7, 0.9, aw)
    D.low_bins(k, 9.8, 38.0, 2, ("potato", "orange"), 0, rows=2)
    D.low_bins(k, 9.8, 44.6, 2, ("cabbage", "apple"), 0, rows=2)
    D.delivery(k, P, m, 47.2, 34.6, (0, 1))
