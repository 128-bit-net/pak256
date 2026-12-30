"""食料品店（1960 年から）の案 B「折れ板の屋根」（#1606）。MIT License。

左の辺いっぱいに奥行きの長い平屋。小さな山が 7 つ続く白い折れ板の屋根が、右の駐車場へ張り出し、山の下ごとに売り場の窓と野菜・果物の台。手前の端に三段の印の塔。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_food_store as D  # noqa: E402
from parts_food_store import B, F, N, Q, T, S, Z0  # noqa: E402

CELL, ORIGIN_Y = 512, 288
VARIANTS = D.turned_variants(("summer", "winter"))
TILES = (S / 2, S / 2, 2, 2)
X0, X1, Y0, Y1, H, RISE, OUT = 3.0, 23.0, 3.6, 45.6, 4.7, 2.3, 4.2
NF = 7
U = (Y1 - Y0) / NF


def build(variant):
    variant, layout = D.split_layout(variant)
    P = D.site("draft_store_b", S / 2, S / 2)
    m = D.mats(P, "nb_", (0.62, 0.270, 0.030))
    D.modern(m, P, (0.62, 0.270, 0.030))
    D.asphalt(m, P, [(34.5, 26, 3.2, 27, 0.55), (46, 6, 8, 4, 0.4)])
    m["fold"] = D.bmat("nb_fold", (0.660, 0.640, 0.570), P, rough=0.6, spec=0.3, noise=(0.9, 0.03), noise2=(0.2, 0.05, 0.35, 0.65))
    m["fold_dk"] = D.bmat("nb_fold_dk", (0.470, 0.460, 0.420), P, rough=0.6, spec=0.3, noise=(0.9, 0.03))
    if variant == "winter":
        D.seed_winter(P, m, ("asphalt", "paving"))
    k = D.Kit(P, m, "nb")
    k.box("asphalt", 0, S, 0, S, 0, Z0)
    k.box("paving", 0, 30.4, 0.0, S - 0.001, 0.1, Z0 + 0.12)
    k.box("coping", 30.4, 30.65, 0.0, S - 0.001, 0.1, Z0 + 0.13)
    hall(k)
    others(k)
    outside(k, P, m)
    k.flush()
    D.turn_site(P, layout)
    return P


def hall(k):
    k.box("buff", X0, X1 - 1.45, Y0, Y1, Z0, H)
    D.shopfront(k, "+x", X1, Y0, Y1, 0.75, 3.7, H, "buff", tuple(("d" if i == 3 else "w", 6) for i in range(NF)), seed=2, panes=4)
    k.wall("joinery", "+x", X1, Y0, Y1, 0, 0.18, 3.95, 4.55)
    xa, xb = X0 - 1.0, X1 + OUT
    for i in range(NF):
        a, c, b = Y0 + U * i, Y0 + U * (i + 0.5), Y0 + U * (i + 1)
        zl, zr = H + 0.05, H + RISE
        for y0, y1, mt in ((a, c, "fold_dk"), (b, c, "fold")):
            k.convex(mt, [(x, y, z) for x in (xa, xb) for y, z in ((y0, zl), (y0, zl + 0.26), (y1, zr + 0.26), (y1, zr))], F.QUADS)
            for x in (xb - 0.02, xa - 0.28):                            # 山形の縁の帯
                k.convex("joinery" if i % 2 == 0 else "frame", [(xx, y, z) for xx in (x, x + 0.30) for y, z in ((y0, zl - 0.22), (y0, zl + 0.34), (y1, zr + 0.36), (y1, zr - 0.22))], F.QUADS)
            for q in (0.33, 0.66):                                        # 板の継ぎ目
                y, z = y0 + (y1 - y0) * q, zl + (zr - zl) * q
                k.bar("coping", (xa + 0.1, y, z + 0.29), (xb - 0.1, y, z + 0.29), 0.12, 0.08)
        tri = [(a + 0.1, zl), (b - 0.1, zl), (c, zr - 0.05)]
        k.prism("glass_hi", "+x", X1, tri, -0.3, 0.0)                     # 山の下の三角のガラス
        k.prism("glass_hi", "-x", X0, tri, -0.3, 0.0)
        for sd, p in (("+x", X1), ("-x", X0)):
            k.wall("frame", sd, p, c - 0.09, c + 0.09, 0, 0.1, zl, zr)
        if i in (1, 3, 5):
            k.box("frame", 7.0, 12.0, c - 0.7, c + 0.7, zr - 0.1, zr + 0.75)     # 棟の明かり取り
            k.box("sky", 7.2, 11.8, c - 0.55, c + 0.55, zr + 0.7, zr + 0.85)
    for i in range(NF + 1):                                               # 谷ごとの V の柱
        y = min(Y1 - 0.2, max(Y0 + 0.2, Y0 + U * i))
        k.bar("white", (xb - 0.7, y, Z0), (xb - 0.7, y, H + 0.1), 0.34)
    kinds = (D.VEG, D.FRUIT, D.MIX, None, D.FRUIT, D.BAKED, D.VEG)
    for i, kd in enumerate(kinds):
        c = Y0 + U * (i + 0.5)
        if kd:
            D.stand(k, X1 + 0.4, c, 4.9, 1, kd, 3)
    D.roundel(k, "apple", "+x", X1 + OUT + 0.3, Y0 + U * 3.5, H + 1.5, 1.75, "joinery")


def others(k):
    """手前の妻（+y）・裏（-x）・奥（-y）"""
    k.wall("joinery", "+y", Y1, X0, X1, 0, 0.16, 3.95, 4.55)
    D.board(k, "+y", Y1, 12.2, 22.0, 1.0, 3.7, ("apple", "bread", "carrot"), rim="white")
    F.window(k, "+y", Y1, 7.4, 1.0, 6.6, 2.5, 5, 1, frame="frame", sill="frame")
    D.low_bins(k, 7.4, Y1 + 0.8, 4, ("orange", "cabbage", "apple", "potato"))
    for i in range(NF):
        c = Y0 + U * (i + 0.5)
        if i in (2, 4):
            F.shutter(k, "-x", X0, c, Z0, 3.4, 3.1)
        elif i == 3:
            D.board(k, "-x", X0, c - 2.6, c + 2.6, 1.2, 3.7, ("apple", "fish"), rim="white")
        else:
            F.window(k, "-x", X0, c, 1.9, 4.2, 1.6, 4, 1, frame="frame", sill="frame")
    N.canopy(k, "-x", X0, Y0 + U * 2, Y0 + U * 3, 1.5, 3.9, "joinery", "white")
    N.canopy(k, "-x", X0, Y0 + U * 4, Y0 + U * 5, 1.5, 3.9, "joinery", "white")
    N.condenser(k, "-x", X0, 6.6, Z0)
    D.crates(k, 1.4, 30.4, 3)
    F.window(k, "-y", Y0, 8.6, 1.8, 6.0, 1.7, 5, 1, frame="frame", sill="frame")
    D.doors(k, "-y", Y0, 18.0, 2.4, 2.7)
    N.canopy(k, "-y", Y0, 15.8, 20.2, 1.4, 3.6, "joinery", "white")


def outside(k, P, m):
    w = 3.96
    D.stalls_y(k, 8.4, 9, w, 40.6, 47.0)
    for i, c, d in ((0, 1, 1), (2, 3, 1), (3, 0, -1), (5, 2, 1), (6, 5, 1), (8, 4, -1)):
        F.car(P, m, 43.8, 8.4 + w * (i + 0.5), (d, 0), f"car{c}", wagon=c in (1, 4))
    for i in range(6):                                                    # 横断歩道
        k.box("line", 31.2, 35.4, 21.6 + 1.1 * i, 22.2 + 1.1 * i, Z0 - 0.05, D.MARK)
    N.planter(k, P, m, 49.6, 51.4, 7.0, 45.0, 8, ((50.5, 12.0, 5.2, 1.6), (50.5, 25.0, 5.4, 1.6), (50.5, 38.0, 5.2, 1.6)))
    D.trolleys(k, 28.9, 28.6, 5, 2)
    D.delivery(k, P, m, 36.6, 4.2, (-1, 0))
    D.parasol(k, 25.6, 49.0, 1.7, a="aw_gold")
    D.parasol(k, 20.6, 50.0, 1.7, a="aw_red")
    F.table(k, 25.6, 49.4, Z0 + 0.12, 0, 1.0)
    F.table(k, 20.6, 50.4, Z0 + 0.12, 0, 1.0)
    x, y = 33.2, 49.4                                                     # 三段の印の塔
    k.box("coping", x - 1.9, x + 1.9, y - 1.2, y + 1.2, 0.1, Z0 + 0.4)
    k.box("white", x - 1.45, x + 1.45, y - 0.45, y + 0.45, Z0, 9.2)
    k.box("joinery", x - 1.6, x + 1.6, y - 0.6, y + 0.6, 9.2, 9.5)
    for i, nm in enumerate(("apple", "carrot", "bread")):
        z = 6.75 - 2.35 * i
        for sd, p in (("+y", y + 0.45), ("-y", y - 0.45)):
            D.mark(k, nm, sd, p, x, z, 1.9 if nm != "bread" else 1.5, 0.14)
    F.hedge(P, m, 36.0, 47.5, 50.0, 51.3, 0.8, 9)
