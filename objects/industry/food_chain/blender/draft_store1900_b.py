"""食料品店（1959 年まで）の案 B「市場の館」（#1606）。MIT License。

高い身廊の両脇に低い側廊の付く、れんがの市場の建物。正面に大きな半円の窓、棟に換気の小塔。右の側廊のアーチの前と右の広場に、縞の屋根の屋台が並ぶ。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_food_store as D  # noqa: E402
from parts_food_store import B, F, N, Q, T, S, Z0  # noqa: E402

CELL, ORIGIN_Y = 512, 288
VARIANTS = D.turned_variants(("summer", "winter"))
TILES = (S / 2, S / 2, 2, 2)
X0, XA, XB, X1, Y0, Y1 = 2.6, 9.4, 24.6, 31.4, 5.0, 40.0    # 側廊・身廊・側廊
HA, HB, H, RISE = 4.7, 6.7, 9.0, 4.2


def build(variant):
    variant, layout = D.split_layout(variant)
    P = D.site("draft_store1900_b", S / 2, S / 2)
    m = D.mats(P, "sb_", (0.045, 0.075, 0.125))
    D.shingles(m, P, "slate", (0.215, 0.255, 0.235))
    D.ground(m, P, "setts", (0.300, 0.262, 0.215), (1.1, 1.1), (("y", 44.6, 3, S),), 0.22)
    if variant == "winter":
        D.seed_winter(P, m, ("setts", "flag"))
    k = D.Kit(P, m, "sb")
    k.box("setts", 0, S, 0, 44.4, 0, Z0)
    k.box("flag", 0, S, 44.4, S - 0.55, 0, Z0 + 0.06)
    k.box("concrete", 0, S, S - 0.55, S, 0, Z0 + 0.08)
    hall(k)
    front(k)
    sides(k)
    rear(k, P, m)
    market(k, P, m)
    k.flush()
    D.turn_site(P, layout)
    return P


def hall(k):
    k.box("brick", X0, X1, Y0, Y1, Z0, HA)
    k.box("stone", X0 - 0.1, X1 + 0.1, Y0 - 0.1, Y1 + 0.1, Z0, 0.8)
    k.box("brick", XA, XB, Y0, Y1, Z0, H)
    for y in (Y0, Y1 - 0.4):
        T.gable_wall(k, "brick", "y", y, 0.4, XA, XB, H - 0.01, H + RISE)
        for x0, x1, a in ((X0, XA, 0), (XB, X1, 1)):                     # 側廊の妻の三角
            hi, lo = (x1, x0) if a == 0 else (x0, x1)
            k.convex("brick", [(x, yy, z) for yy in (y, y + 0.4) for x, z in ((lo, HA), (hi, HA), (hi, HB))], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    Q.gable_roof(k, "y", Y0, Y1, XA, XB, H, H + RISE, "slate", over=0.7, end=0.45, trim="stone", ridge="slate_ridge")
    for bE, bR in ((X0 - 0.7, XA), (X1 + 0.7, XB)):
        Q.courses(k, "y", Y0 - 0.4, Y1 + 0.4, bE, HA - 0.15, bR, HB, "slate")
        for y in (Y0 - 0.38, Y1 + 0.2):
            k.convex("stone", [(b, yy, z) for yy in (y, y + 0.2) for b, z in ((bE, HA - 0.55), (bE, HA + 0.08), (bR, HB + 0.25), (bR, HB - 0.4))], F.QUADS)
        w = sorted((bE, bE + (0.14 if bE < bR else -0.14)))
        k.box("frame", *w, Y0 - 0.3, Y1 + 0.3, HA - 0.45, HA - 0.02)
    # 高窓の列
    for i in range(7):
        y = Y0 + (Y1 - Y0) * (i + 0.5) / 7
        for sd, p in (("+x", XB), ("-x", XA)):
            F.window(k, sd, p, y, HB + 0.35, 3.4, 1.35, 4, 1, frame="frame", sill=None)
    # 棟の換気の小塔 1 つと、ガラスの越屋根
    xm = (XA + XB) / 2
    k.box("render", xm - 1.5, xm + 1.5, 20.6, 23.6, H + RISE - 1.0, H + RISE + 1.9)
    for sd, p, a in (("+y", 23.6, xm), ("-y", 20.6, xm), ("+x", xm + 1.5, 22.1), ("-x", xm - 1.5, 22.1)):
        for q in (-0.7, 0.7):
            D.arch(k, "interior", sd, p, a + q, H + RISE + 0.35, 0.9, 1.3, 0, 0.05)
    Q.hip(k, xm - 1.5, xm + 1.5, 20.55, 23.65, H + RISE + 1.9, 1.7, "slate", o=0.45, step=0.45, ridge="slate_ridge")
    k.rod("iron", xm, 22.1, H + RISE + 3.6, H + RISE + 4.8, 0.09, n=8)


def front(k):
    xm = (XA + XB) / 2
    for a in (XA, XB - 0.7):
        k.wall("brick_hi", "+y", Y1, a, a + 0.7, 0, 0.3, Z0, H + 0.3)
        k.wall("stone", "+y", Y1, a - 0.1, a + 0.8, 0, 0.42, H + 0.3, H + 0.65)
    # 大きな半円の窓と 3 つの入口
    D.arch(k, "stone", "+y", Y1, xm, 4.9, 10.6, 5.9, 0, 0.16, 20)
    D.arch(k, "glass_hi", "+y", Y1, xm, 5.15, 9.7, 5.2, 0, 0.20, 20)
    for q in (-3.2, -1.6, 0.0, 1.6, 3.2):
        top = 5.15 + 0.35 + (4.85 ** 2 - q * q) ** 0.5
        k.wall("frame", "+y", Y1, xm + q - 0.09, xm + q + 0.09, 0, 0.28, 5.15, top)
    for z in (6.7, 8.3):
        w = (4.85 ** 2 - max(0, z - 5.5) ** 2) ** 0.5
        k.wall("frame", "+y", Y1, xm - w, xm + w, 0, 0.26, z - 0.08, z + 0.08)
    D.roundel(k, "apple", "+y", Y1 + 0.25, xm, 8.0, 1.75, "joinery")
    for q in (-4.7, 0.0, 4.7):
        D.arch(k, "stone", "+y", Y1, xm + q, Z0, 3.9, 4.0, 0, 0.14)
        D.arch(k, "interior", "+y", Y1, xm + q, Z0, 3.2, 3.55, 0, 0.17)
    D.doors(k, "+y", Y1 + 0.05, xm, 2.8, 2.5, "joinery_hi")
    for q in (-4.7, 4.7):
        D.stand(k, xm + q, Y1 + 0.1, 3.7, 0, D.MIX if q < 0 else D.FRUIT, 3)
    # 側廊の正面: アーチ・日よけ・台
    for x0, x1, aw, kd in ((X0, XA, "aw_gold", D.VEG), (XB, X1, "aw_gold", D.MIX)):
        c = (x0 + x1) / 2
        D.arch(k, "stone", "+y", Y1, c, Z0, 5.2, 4.2, 0, 0.14)
        D.arch(k, "interior", "+y", Y1, c, Z0, 4.5, 3.8, 0, 0.17)
        D.awning(k, "+y", Y1 + 0.15, c - 2.9, c + 2.9, 3.95, 2.4, 0.9, aw)
        D.stand(k, c, Y1 + 0.2, 5.2, 0, kd, 3)


def sides(k):
    n = 6
    for i in range(n):
        y = Y0 + (Y1 - Y0) * (i + 0.5) / n
        for sd, p in (("+x", X1), ("-x", X0)):
            D.arch(k, "stone", sd, p, y, Z0, 4.7, 4.05, 0, 0.12)
            D.arch(k, "interior", sd, p, y, Z0, 4.0, 3.65, 0, 0.15)
        D.stand(k, X1 + 0.2, y, 4.2, 1, (D.FRUIT, D.VEG, D.BAKED)[i % 3], 2, z0=0.6)
        if i % 2:
            D.stand(k, X0 - 0.2, y, 4.0, 3, (D.VEG, D.MIX)[i % 4 // 2], 2, z0=0.6, deep=0.7)
        else:
            k.wall("joinery", "-x", X0, y - 1.9, y + 1.9, 0, 0.18, Z0, 2.3)
    for i in range(n + 1):
        y = Y0 + (Y1 - Y0) * i / n
        for sd, p in (("+x", X1), ("-x", X0)):
            k.wall("brick_hi", sd, p, max(Y0, y - 0.35), min(Y1, y + 0.35), 0, 0.22, Z0, HA - 0.4)


def rear(k, P, m):
    xm = (XA + XB) / 2
    D.arch(k, "stone", "-y", Y0, xm, 4.9, 8.4, 4.9, 0, 0.16, 20)
    D.arch(k, "glass_hi", "-y", Y0, xm, 5.15, 7.5, 4.2, 0, 0.20, 20)
    for q in (-2.4, -0.8, 0.8, 2.4):
        k.wall("frame", "-y", Y0, xm + q - 0.08, xm + q + 0.08, 0, 0.27, 5.15, 5.6 + (3.75 ** 2 - q * q) ** 0.5)
    k.wall("frame", "-y", Y0, xm - 3.6, xm + 3.6, 0, 0.25, 6.6, 6.76)
    for q, aj in ((-4.6, 0), (0, 1), (4.6, 0)):
        Q.barn_door(k, "-y", Y0 - 0.1, xm + q, Z0, 3.0, 3.1, ajar=aj)
    D.awning(k, "-y", Y0 - 0.1, xm - 6.6, xm + 6.6, 4.5, 1.7, 0.7, "aw_gold")
    for c in ((X0 + XA) / 2, (XB + X1) / 2):
        B.back_window(k, "-y", Y0, c, 1.5, 2.6, 2.0, "warm", 3, 2)
    D.crates(k, 9.0, 2.0, 1)
    D.crates(k, 20.8, 2.0, 2)
    D.sacks(k, 14.6, 2.2, 3)
    D.barrel(k, 4.4, 3.0)
    D.barrel(k, 5.5, 3.0)


def market(k, P, m):
    """右の広場の屋台 2 列"""
    aws = ("aw_red", "aw_leaf", "aw_gold", "aw_blue", "aw_red", "aw_leaf")
    kd = (D.VEG, D.FRUIT, D.BAKED, D.MIX, D.VEG, D.FRUIT)
    for i in range(5):
        D.stall(k, 40.0, 8.0 + 7.0 * i, 5.0, 1, aws[i], kd[i])
    for i in range(4):
        D.stall(k, 49.4, 11.4 + 7.0 * i, 5.0, 1, aws[i + 2], kd[i + 1])
    D.farm_wagon(k, P, m, 48.4, 39.8, 1)
    D.handcart(k, P, m, 43.6, 4.4, ("apple", "cabbage"))
    D.crates(k, 47.6, 4.0, 3)
    for i, y in enumerate((14.5, 28.5)):
        D.barrel(k, 44.6, y, "apple")
        D.barrel(k, 44.6, y + 1.1, "potato")
    D.street(k, P, m, ((3.6, 5.2, 1.5), (30.6, 5.2, 1.5), (50.2, 5.0, 1.4)), (12.0, 40.6), (7.6, 35.4))
    D.low_bins(k, 17.0, 47.2, 4, ("cabbage", "orange", "potato", "apple"))
    D.sacks(k, 24.0, 46.6, 3, 5)
