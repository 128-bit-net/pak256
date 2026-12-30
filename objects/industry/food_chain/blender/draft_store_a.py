"""食料品店（1960 年から）の案 A「弓なりの大屋根」（#1606）。MIT License。

間口いっぱいの弓なりの屋根が前へ張り出し、正面は半月形のガラス。張り出しの下に野菜と果物の台。手前が駐車場、右に低い荷受けの棟、角に大きなりんごの柱。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_food_store as D  # noqa: E402
from parts_food_store import B, F, N, Q, T, S, Z0  # noqa: E402

CELL, ORIGIN_Y = 512, 288
VARIANTS = D.turned_variants(("summer", "winter"))
TILES = (S / 2, S / 2, 2, 2)
X0, X1, Y0, Y1, H, RISE, OUT = 3.4, 38.6, 5.0, 28.6, 4.4, 4.9, 4.4
XM, R = (X0 + X1) / 2, ((X1 - X0 + 2.4) ** 2 / 4 + RISE ** 2) / (2 * RISE)


def arc(x, lift=0.0):
    return H + RISE - R + (R * R - (x - XM) ** 2) ** 0.5 + lift


def build(variant):
    variant, layout = D.split_layout(variant)
    P = D.site("draft_store_a", S / 2, S / 2)
    m = D.mats(P, "na_", (0.40, 0.050, 0.030))
    D.modern(m, P)
    D.asphalt(m, P, [(26, 38.0, 27, 3.2, 0.55), (45, 25, 4, 20, 0.4)])
    m["vault"] = D.bmat("na_vault", (0.560, 0.560, 0.520), P, rough=0.55, spec=0.3, noise=(0.9, 0.04), noise2=(0.2, 0.05, 0.35, 0.65))
    if variant == "winter":
        D.seed_winter(P, m, ("asphalt", "paving"))
    k = D.Kit(P, m, "na")
    k.box("asphalt", 0, S, 0, S, 0, Z0)
    k.box("paving", 0.6, 40.6, Y1 - 2, 34.6, 0.1, Z0 + 0.12)
    k.box("coping", 0.6, 40.6, 34.6, 34.85, 0.1, Z0 + 0.13)
    hall(k)
    service(k, P, m)
    parking(k, P, m)
    k.flush()
    D.turn_site(P, layout)
    return P


def hall(k):
    k.box("brick", X0, X1, Y0, Y1 - 1.45, Z0, H)
    D.shopfront(k, "+y", Y1, X0, X1, 0.75, 3.7, H, "brick", (("w", 6), ("w", 6), ("d", 5.4), ("w", 6), ("w", 6)), seed=1, panes=4)
    k.wall("joinery", "+y", Y1, X0, X1, 0, 0.18, 3.95, 4.55)
    # 半月形のガラス（表と裏）
    n = 24
    xs = [X0 + (X1 - X0) * i / n for i in range(n + 1)]
    for sd, p, d in (("+y", Y1 + OUT - 0.7, 0.0), ("-y", Y0, 0.0)):
        k.prism("glass_hi" if sd == "+y" else "white", sd, p, [(X1, H), (X0, H)] + [(x, arc(x, -0.1)) for x in xs], -0.3, d)
        for i in range(1, 12):
            x = X0 + (X1 - X0) * i / 12
            k.wall("frame", sd, p, x - 0.10, x + 0.10, 0, 0.12, H, arc(x, -0.1))
        if sd == "+y":
            k.wall("frame", sd, p, X0 + 4.6, X1 - 4.6, 0, 0.10, 6.45, 6.6)
    # 屋根: 薄い板と、前の縁の厚い帯、板の継ぎ目
    e0, e1, n = X0 - 1.2, X1 + 1.2, 26
    q = [e0 + (e1 - e0) * i / n for i in range(n + 1)]
    for a, b in zip(q, q[1:]):
        def rib(mt, y0, y1, lo, hi):
            k.convex(mt, [(x, y, arc(x, d)) for y in (y0, y1) for x, d in ((a, lo), (b, lo), (b, hi), (a, hi))], F.QUADS)
        rib("vault", Y0 - 0.8, Y1 + OUT, 0.0, 0.30)
        rib("joinery", Y1 + OUT - 0.02, Y1 + OUT + 0.30, -0.35, 0.42)
        rib("joinery", Y0 - 1.1, Y0 - 0.78, -0.25, 0.42)
        for i in range(1, 9):
            y = Y0 + (Y1 + OUT - Y0) * i / 9
            rib("coping", y - 0.09, y + 0.09, 0.28, 0.42)
        for y0, y1 in ((9.5, 12.0), (17.5, 20.0), (25.5, 28.0)):          # 明かり取りの帯
            if abs((a + b) / 2 - XM) < 8.0:
                rib("sky", y0, y1, 0.28, 0.40)
    for x in (X0 - 0.4, X0 + 8.5, X1 - 8.5, X1 + 0.4):                    # 張り出しの柱
        k.bar("white", (x, Y1 + OUT - 0.5, Z0), (x, Y1 + OUT - 0.5, arc(x) + 0.05), 0.42)
    k.wall("joinery", "+y", Y1 + OUT - 0.7, X0, X1, -0.3, 0.14, H - 0.35, H + 0.05)
    D.roundel(k, "apple", "+y", Y1 + OUT - 0.6, XM, 6.7, 1.9, "joinery")
    # 台
    for a, b, kd in ((X0 + 0.4, 9.4, D.FRUIT), (10.2, 16.6, D.VEG), (25.4, 31.8, D.MIX), (32.6, X1 - 0.4, D.FRUIT)):
        D.stand(k, (a + b) / 2, Y1 + 0.5, b - a, 0, kd, 3)
    # 右・左・裏の壁
    k.wall("frame", "+x", X1, Y0, Y1, 0, 0.12, H - 0.3, H)
    F.window(k, "+x", X1, 25.4, 1.2, 4.0, 2.2, 4, 1, frame="frame", sill="frame")
    D.board(k, "-x", X0, 9.0, 20.0, 1.3, 3.8, ("apple", "carrot", "bread", "fish"), rim="white")
    F.window(k, "-x", X0, 24.4, 1.0, 5.4, 2.6, 5, 1, frame="frame", sill="frame")
    D.doors(k, "-x", X0, 6.8, 1.4, 2.6)
    for c in (8.6, 14.6, 20.6):
        F.window(k, "-y", Y0, c, 2.0, 4.0, 1.4, 4, 1, frame="frame", sill="frame")
    D.roundel(k, "apple", "-y", Y0 - 0.12, XM, 6.7, 1.7, "joinery")
    for c in (27.0, 32.6):
        F.shutter(k, "-y", Y0, c, Z0, 3.4, 3.0)
    N.canopy(k, "-y", Y0, 24.6, 35.0, 1.6, 4.0, "joinery", "white")
    D.crates(k, 21.0, 2.4, 1)
    N.condenser(k, "-y", Y0, 5.4, Z0)
    N.condenser(k, "-y", Y0, 11.6, Z0)


def service(k, P, m):
    x0, x1, y0, y1, h = X1 + 0.9, 50.4, 5.0, 17.0, 4.9
    k.box("white", X1, x1, y0, y1, Z0, h)
    N.parapet(k, X1 + 0.4, x1, y0, y1, h - 0.1, h + 0.55, "white")
    k.box("rooftop", X1 + 0.8, x1 - 0.4, y0 + 0.4, y1 - 0.4, h - 0.05, h + 0.05)
    N.hvac(k, 42.6, 47.6, 7.0, 10.4, h, h + 1.7, 2, 0)
    for c in (43.0, 47.6):
        F.shutter(k, "+y", y1, c, Z0 + 0.2, 3.2, 3.0)
    N.canopy(k, "+y", y1, X1 + 1.2, 50.0, 1.8, 4.0, "joinery", "white")
    F.window(k, "+x", x1, 11.0, 2.0, 4.6, 1.4, 4, 1, frame="frame", sill="frame")
    F.window(k, "-y", y0, 44.6, 2.0, 5.0, 1.4, 5, 1, frame="frame", sill="frame")
    D.delivery(k, P, m, 43.2, 23.0, (0, 1))
    D.crates(k, 47.4, 19.6, 2)
    D.low_bins(k, 48.0, 23.0, 2, ("potato", "cabbage"), 1)


def parking(k, P, m):
    w = 3.96
    N.stalls(k, 4.2, 9, w, 41.0, 47.4)
    for i, c, d in ((0, 2, 1), (1, 5, -1), (3, 1, 1), (4, 0, 1), (6, 4, -1), (8, 3, 1)):
        F.car(P, m, 4.2 + w * (i + 0.5), 44.3, (0, d), f"car{c}", wagon=c in (1, 4))
    N.zebra(k, 18.0, 24.0, 35.4, 39.4, 6)
    N.arrow(k, 32.0, 37.4, -1)
    N.arrow(k, 10.0, 37.4, -1)
    D.trolleys(k, 27.4, 32.6, 5, 1)
    N.planter(k, P, m, 2.4, 41.4, 49.6, 51.4, 8, ((6.0, 50.5, 5.2, 1.6), (18.0, 50.5, 5.4, 1.6), (30.0, 50.5, 5.2, 1.6)))
    x, y = 46.6, 47.4                                                      # りんごの柱
    k.rod("coping", x, y, 0.1, Z0 + 0.45, 1.9, n=28)
    k.rod("soil", x, y, 0.1, Z0 + 0.5, 1.6, n=28)
    F.hedge(P, m, x - 1.3, x + 1.3, y - 0.5, y + 0.5, 0.7, 5)
    k.rod("white", x, y, Z0, 6.4, 0.26, n=16)
    D.big_apple(k, x, y, 6.2, 3.4)
