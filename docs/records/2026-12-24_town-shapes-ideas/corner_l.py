"""案 C: 角地を囲む L 字の中層の建物（2×2。#1071）の Blender モデル。残る 1 升（画面の手前の角）は噴水のある広場。MIT License。

西の棟（x の小さい側）と北の棟（y の小さい側）が広場を 2 辺で囲み、折れ目の円い塔が目印。1 階は弓形の店先の列、2〜4 階は砂色のれんがの付け柱、
5 階は引っ込めて屋上の庭を回す。外の 2 面（−x・−y）も通りの面で、同じ店先を並べる。部品と座標は parts_shapes.py。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_shapes as S  # noqa: E402
from parts_shapes import Z0, H, TILE, pick, spread, walls, win  # noqa: E402

VARIANTS = S.VARIANTS
CELL, ORIGIN_Y = 512, 320
TILES = (TILE, TILE, 2, 2)
SITE = (2, 2)

A, D, E = 3.0, 20.4, 50.0      # 外の面・内の面・棟の端
G1, FH, N = 4.8, 3.5, 4        # 1 階の高さ・上の階の高さ・引っ込まない階の数
ZT = G1 + FH * (N - 1)
BACK = 2.3                     # 5 階の引っ込み
TC, TR = 18.9, 6.9             # 円い塔の中心（x = y）と半径


def build(variant):
    global TILES
    k, TILES = S.begin("corner_l", 2, 2, variant, lambda m, add: add("panel_b", (0.200, 0.150, 0.100), rough=0.5, spec=0.35))
    k.box("paveB", 0.06, 2 * TILE - 0.06, 0.06, 2 * TILE - 0.06, 0, Z0)
    wings(k)
    drum(k)
    roof(k)
    plaza(k)
    outside(k)
    k.flush()
    return k.P


def arcade(k, W, u0, u1, n, seed, doors=()):
    """1 階の弓形の店先の列"""
    w = (u1 - u0) / n
    for i, u in enumerate(spread(u0, u1, n)):
        half = w / 2 - 0.62
        light = "entrance"
        z0, zs = Z0 + 0.55, 2.75
        h = 0.95
        pts = lambda g: [(u + half + g, zs), *((u + (half + g) * math.cos(math.pi * j / 10), zs + (h + g) * math.sin(math.pi * j / 10)) for j in range(1, 10)), (u - half - g, zs)]  # noqa: E731
        W.prism("wstone", pts(0.34), -0.05, 0.16)
        W.box("wstone", u - half - 0.34, u - half, -0.05, 0.16, 0.5, zs)
        W.box("wstone", u + half, u + half + 0.34, -0.05, 0.16, 0.5, zs)
        W.prism("frame_d", pts(0.0), -0.05, 0.19)
        W.prism(k.lit("shop_hi", light), pts(-0.14), 0.0, 0.21)
        W.box("frame_d", u - half, u + half, -0.05, 0.19, Z0, zs)
        W.box(k.lit("shop_lo", light), u - half + 0.14, u + half - 0.14, 0.0, 0.21, z0, zs - 0.12)
        for c in ((u - half / 3, u + half / 3) if i not in doors else (u - 0.95, u, u + 0.95)):
            W.box("frame_d", c - 0.06, c + 0.06, 0.0, 0.25, z0 - 0.3, zs + h * 0.85)
        W.box("wstone", u - 0.24, u + 0.24, 0.0, 0.30, zs + h + 0.02, zs + h + 0.62)
        if i in doors:
            for s in (-1, 1):
                q = sorted((u + s * 0.08, u + s * 0.86))
                W.box(k.lit("shop_hi", light), q[0] + 0.1, q[1] - 0.02, 0.0, 0.24, Z0 + 0.30, 2.35)
            W.box("stone_s", u - 1.5, u + 1.5, 0.2, 1.0, 0.05, Z0 + 0.10)
        else:
            for j in range(3):
                q = u - half + 0.25 + j * (2 * half - 0.5) / 3
                W.box(S.GOODS[pick(seed, i, j) % 8], q + 0.05, q + (2 * half - 0.5) / 3 - 0.12, 0.2, 0.235, z0, z0 + 0.45 + 0.17 * (pick(seed, j, i) % 3))
        if (i + seed) % 3 == 0 and i not in doors:
            S.awning(W.sub(u - half, u + half, 0.2), 0.0, 2 * half, zs + 0.15, 1.15, 0.5, *((("wine", "wine"), ("navy", "ivory"), ("green", "green"))[(i // 3 + seed) % 3]), stripe=0.8)


def facade(k, W, u0, u1, n, seed, doors=(), zt=ZT):
    """2〜4 階: 付け柱で割った柱間に、窓の対を縦に通す"""
    arcade(k, W, u0, u1, n, seed, doors)
    w = (u1 - u0) / n
    W.box("wstone", u0 - 0.29, u1 + 0.29, -0.02, 0.30, G1 - 0.45, G1 + 0.04 + 0.02 * (seed % 2))
    W.cap(u0, u1, 0.02, 0.30, G1 + 0.05, 0.10, 0.0)
    for i, u in enumerate(spread(u0, u1, n)):
        g = w / 2 - 0.62
        for f in range(N - 1):
            z = G1 + FH * f
            light = "warm" if pick(seed, i, f) < 21 else None
            last = f == N - 2
            win(W, u, z + 0.80, 2 * g, 1.95 if not last else 1.70, 4, 2, "frame_d", sill="wstone" if f == 0 else None, arch=0.55 if last else 0.0, cur=400 + seed * 31 + i * 5 + f, light=light, bar=0.09)
            if not last:
                W.box("bronze", u - g, u + g, 0.0, 0.08, z + 2.90, z + FH + 0.64)
                W.box("panel_b", u - g + 0.18, u + g - 0.18, 0.0, 0.11, z + 3.15, z + 3.90)
    for i in range(n + 1):
        c = min(u1 - 0.45, max(u0 + 0.45, u0 + w * i))
        e0, e1 = 0.45 + 0.23 * (i == 0), 0.45 + 0.23 * (i == n)      # 端の柱は角を回して埋める（隣の面の柱と 1cm ずらす）
        W.box("sand", c - e0, c + e1, -0.02, 0.24, G1 + 0.05, zt - 0.5)
        W.box("wstone", c - e0 - 0.10, c + e1 + 0.10, -0.02, 0.34, zt - 0.95, zt - 0.5)
        W.box("stone_d", c - e0 - 0.07, c + e1 + 0.07, -0.02, 0.31, 0.0, 0.60 + 0.02 * (seed % 2))


def wings(k):
    for r in ((A, D, A, E), (D, E, A, D)):               # 西の棟（通して）・北の棟
        k.box("stone_d", *H.grow(r, 0.06) if r[0] == A else (r[0], r[1] + 0.06, r[2] - 0.06, r[3] + 0.06), 0, 0.5)
        k.box("sand", *r, 0.0, ZT)
    facade(k, S.Wall(k, (A, A), (A, E)), 0, E - A, 10, 1, (2, 7))           # 西の通り
    facade(k, S.Wall(k, (E, A), (A, A)), 0, E - A, 10, 2, (1, 6))           # 北の通り
    facade(k, S.Wall(k, (A, E), (D, E)), 0, D - A, 4, 3, (1,))              # 西の棟の端
    facade(k, S.Wall(k, (E, D), (E, A)), 0, D - A, 4, 4, (2,))              # 北の棟の端
    e = TC + math.sqrt(TR ** 2 - (D - TC) ** 2)                             # 塔の縁
    facade(k, S.Wall(k, (D, E), (D, e)), 0, E - e, 5, 5, (3,))              # 広場の側（西の棟）
    facade(k, S.Wall(k, (e, D), (E, D)), 0, E - e, 5, 6, (1,))              # 広場の側（北の棟）
    for r in ((A - 0.42, D + 0.42, A - 0.42, E + 0.42), (D + 0.42, E + 0.42, A - 0.42, D + 0.42)):   # 軒の蛇腹
        k.box("wstone", *r, ZT - 0.5, ZT - 0.02)
    # 5 階: 引っ込んだガラスと青銅色の階
    zb, z5 = ZT, ZT + 3.5
    for r in ((A + BACK, D - BACK, A + BACK, E - BACK), (D - BACK, E - BACK, A + BACK, D - BACK)):
        k.box("bronze", *r, zb - 0.1, z5)
        k.box("wstone", *((r[0] - 0.75, r[1] + 0.75, r[2] - 0.75, r[3] + 0.75) if r[0] < D - BACK else (D - BACK + 0.70, r[1] + 0.75, r[2] - 0.75, r[3] + 0.75)), z5, z5 + 0.34)
    a, d, q = A + BACK, D - BACK, E - BACK
    e = TC + math.sqrt(max(0.0, TR ** 2 - (d - TC) ** 2))
    for j, (p0, p1) in enumerate((((a, a), (a, q)), ((q, a), (a, a)), ((a, q), (d, q)), ((q, d), (q, a)), ((d, q), (d, e)), ((e, d), (q, d)))):
        W = S.Wall(k, p0, p1)
        n = max(2, round(W.L / 2.5))
        for i, u in enumerate(spread(0.3, W.L - 0.3, n)):
            win(W, u, zb + 0.35, (W.L - 0.6) / n - 0.50, 2.55, 2, 1, "frame_d", sill=None, lo="g1", hi="g3", cur=500 + j * 17 + i, light="warm" if pick(j, i, 7) < 22 else None, fw=0.10)


def drum(k):
    """折れ目の円い塔: 下は石の入口、上はガラスの帯、頂に緑青の浅い円屋根"""
    n = 28
    ztop = G1 + FH * 6
    k.rod("stone_d", TC, TC, 0, 0.62, TR + 0.12, n=n)
    k.rod("sand", TC, TC, 0.5, ztop, TR, n=n)
    p = S.disc_poly(TC, TC, TR, n, 0.0)
    for z0, z1, g in ((G1 - 0.75, G1 + 0.05, 0.34), *((G1 + FH * f - 0.30, G1 + FH * f + 0.12, 0.16) for f in range(1, 6)), (ztop - 0.6, ztop, 0.45)):
        k.rod("wstone", TC, TC, z0, z1, TR + g, n=n)
    for i in range(n):
        b, a = p[i], p[(i + 1) % n]
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        W = S.Wall(k, a, b)
        out = mx > D + 0.05 and my > D + 0.05            # 広場に出ている面
        L = W.L
        if out:
            W.box("frame_d", 0.0, L, 0.0, 0.05, Z0, G1 - 0.75)
            W.box(k.lit("shop_lo", "entrance"), 0.10, L - 0.10, 0.0, 0.08, Z0 + 0.25, 2.0)
            W.box(k.lit("shop_hi", "entrance"), 0.10, L - 0.10, 0.0, 0.08, 2.12, G1 - 0.9)
        for f in range(6):
            z = G1 + FH * f
            if z < ZT - 0.1 and not out:
                continue
            if z < ZT + 3.4 and not (mx > D - BACK + 0.3 and my > D - BACK + 0.3):
                continue
            light = "warm" if pick(i // 2, f, 12) < 20 else None
            win(W, L / 2, z + 0.55, L - 0.30, 2.30, 1, 2, "frame_d", sill=None, lo="g1", hi="g3", cur=560 + i * 3 + f, light=light, fw=0.08, bar=0.08)
        if out and i % 2 == 0:
            W.box("wstone", -0.12, 0.12, 0.0, 0.30, 0.5, G1 - 0.75)
    t = math.pi / 4                                       # 正面の円い庇
    c, s = math.cos(t), math.sin(t)
    q = [(TC + (TR + 2.6) * math.cos(t + v), TC + (TR + 2.6) * math.sin(t + v)) for v in (-0.42, -0.21, 0.0, 0.21, 0.42)]
    q += [(TC + (TR - 0.3) * math.cos(t + v), TC + (TR - 0.3) * math.sin(t + v)) for v in (0.42, -0.42)]
    k.poly("copper", q, 3.55, 3.95)
    if k.snowy:
        k.poly("snow", [(TC + (x - TC) * 0.985, TC + (y - TC) * 0.985) for x, y in q], 3.93, 4.1)
    for v in (-0.36, 0.36):
        k.rod("brass", TC + (TR + 2.2) * math.cos(t + v), TC + (TR + 2.2) * math.sin(t + v), Z0, 3.55, 0.13, n=8)
    k.poly("stone_s", [(TC + r * math.cos(t + v), TC + r * math.sin(t + v)) for r, v in ((TR + 1.2, -0.3), (TR + 1.35, 0.0), (TR + 1.2, 0.3), (TR - 0.2, 0.3), (TR - 0.2, -0.3))], 0.05, Z0 + 0.14)
    # 頂の円い展望の階と円屋根
    z = ztop
    k.rod("greyw", TC, TC, z, z + 0.25, TR - 0.1, n=n)
    if k.snowy:
        k.rod("snow", TC, TC, z + 0.2, z + 0.42, TR + 0.2, TR + 0.05, n=n)
    p = S.disc_poly(TC, TC, TR - 1.5, 20, 0.0)
    k.rod("frame_d", TC, TC, z + 0.2, z + 3.0, TR - 1.5, n=20)
    for i in range(20):
        W = S.Wall(k, p[(i + 1) % 20], p[i])
        W.box(k.lit("g4", "warm"), 0.12, W.L - 0.12, 0.0, 0.06, z + 0.75, z + 2.7)
    k.rod("wstone", TC, TC, z + 3.0, z + 3.4, TR - 1.0, n=28)
    for i in range(5):
        t0, t1 = math.pi / 2 * i / 5, math.pi / 2 * (i + 1) / 5
        R = TR - 1.35
        h0, h1 = z + 3.4 + 3.1 * math.sin(t0), z + 3.4 + 3.1 * math.sin(t1)
        k.rod("copper_d", TC, TC, h0 - 0.02, h0 + 0.10, R * math.cos(t0) + 0.10, n=28)
        k.rod("copper", TC, TC, h0 + 0.09, h1 + 0.02, R * math.cos(t0) + 0.09, max(0.1, R * math.cos(t1)), n=28)
        if k.snowy and i:
            k.rod("snow", TC, TC, h0 + 0.14, h1 + 0.13, R * math.cos(t0) + 0.06, max(0.1, R * math.cos(t1)), n=28)
    k.rod("brass", TC, TC, z + 6.4, z + 7.5, 0.36, 0.16, 10)


def roof(k):
    """4 階の上の庭（引っ込みの帯）と、5 階の屋上"""
    z = ZT
    for r in ((A - 0.15, D + 0.15, A - 0.15, E + 0.15), (D + 0.15, E + 0.15, A - 0.15, D + 0.15)):
        k.box("decking", *r, z - 0.05, z + 0.04)
    def rail(p0, p1):
        W = S.Wall(k, p0, p1)
        W.box("sand", 0, W.L, -0.28, 0.0, z, z + 0.75)
        W.box("wstone", -0.02, W.L + 0.02, -0.34, 0.06, z + 0.75, z + 0.90)
        W.cap(0, W.L, -0.34, 0.06, z + 0.90, 0.13, 0.0)
        return W
    g = 0.12
    e = TC + math.sqrt(TR ** 2 - (D - TC) ** 2)
    for p0, p1 in (((A - g, A - g), (A - g, E + g)), ((E + g, A - g), (A + 0.2, A - g)), ((A + 0.2, E + g), (D + g, E + g)), ((E + g, D + g), (E + g, A + 0.2)), ((D + g, E - 0.2), (D + g, e)), ((e, D + g), (E - 0.2, D + g))):
        rail(p0, p1)
    i = 0
    for (x0, x1, y0, y1) in ((A + 0.5, A + 1.35, 6, 14), (A + 0.5, A + 1.35, 18, 28), (A + 0.5, A + 1.35, 34, 46), (6, 16, E - 1.35, E - 0.5), (D - 1.35, D - 0.5, 29, 37), (D - 1.35, D - 0.5, 40, 47),
                             (29, 37, D - 1.35, D - 0.5), (40, 47, D - 1.35, D - 0.5), (E - 1.35, E - 0.5, 6, 15), (8, 20, A + 0.5, A + 1.35), (26, 44, A + 0.5, A + 1.35)):
        i += 1
        S.planter(k, x0, x1, y0, y1, z + 0.04, 0.45, "wood_l", 600 + i, "flower" if i % 2 else None)
    z = ZT + 3.84
    a, d, q = A + BACK - 0.7, D - BACK + 0.7, E - BACK + 0.7
    for r in ((a, d, a, q), (d, q, a, d)):
        k.box("deck", r[0] + (0.3 if r[0] == a else -0.5), r[1] - 0.3, r[2] + 0.3, r[3] - 0.3, z - 0.1, z + (0.05 if r[0] == a else 0.045))
        k.cap(r[0] + (0.1 if r[0] == a else -0.3), r[1] - 0.1, r[2] + 0.1, r[3] - 0.1, z + 0.05, 0.22, 0.0)
    z += 0.05
    S.solar(k, 31.0, 41.0, 6.2, 16.6, z, 4, 4)
    S.stair_head(k, 42.6, 46.4, 7.0, 11.4, z, 2.6, "sand", "-x")
    for j in range(2):
        H.hvac(k, 42.8 + j * 2.2, 44.5 + j * 2.2, 13.6, 15.4, z, z + 1.3, 1)
    k.box("lawn", 6.2, 16.8, 29.4, 37.6, z - 0.1, z + 0.12)
    k.cap(6.2, 16.8, 29.4, 37.6, z + 0.12, 0.2)
    k.box("wood_l", 5.9, 17.1, 29.1, 29.4, z - 0.1, z + 0.3)
    k.box("wood_l", 5.9, 17.1, 37.6, 37.9, z - 0.1, z + 0.3)
    k.tree(8.6, 33.0, z + 3.2, 1.3, 610)
    k.tree(14.0, 34.6, z + 3.4, 1.35, 611)
    S.stair_head(k, 6.6, 10.4, 41.2, 45.6, z, 2.6, "sand", "+x")
    H.hvac(k, 12.4, 16.0, 42.0, 44.2, z, z + 1.4, 2)
    S.tank(k, 9.0, 25.4, z, 1.2, 1.8, 0.5)


def plaza(k):
    """手前の升の広場: 円い噴水・輪の敷石・並木・ベンチ・喫茶の席・売店"""
    s = 2 * TILE
    c = 38.4
    k.box("clearA", D, s - 0.02, D, s - 0.02, 0, Z0 + 0.03)
    k.rod("clearC", c, c, 0, Z0 + 0.05, 10.6, n=48)
    k.rod("clearD", c, c, 0, Z0 + 0.07, 9.4, n=48)
    k.rod("clearC", c, c, 0, Z0 + 0.09, 6.6, n=40)
    k.rod("clearA", c, c, 0, Z0 + 0.11, 6.0, n=40)
    # 噴水
    k.rod("wstone", c, c, 0, Z0 + 0.62, 3.9, n=32)
    k.rod("water" if not k.snowy else "snow", c, c, 0.2, Z0 + 0.66, 3.45, n=32)
    k.rod("wstone", c, c, 0.2, Z0 + 1.7, 0.55, 0.40, n=12)
    k.rod("wstone", c, c, Z0 + 1.6, Z0 + 1.95, 0.6, 1.65, n=24)
    k.rod("water" if not k.snowy else "snow", c, c, Z0 + 1.8, Z0 + 2.0, 1.45, n=24)
    k.rod("wstone", c, c, Z0 + 1.9, Z0 + 2.8, 0.30, 0.22, n=10)
    k.rod("wstone", c, c, Z0 + 2.8, Z0 + 3.0, 0.3, 0.75, n=16)
    if not k.snowy:
        k.rod("foam", c, c, Z0 + 2.9, Z0 + 3.9, 0.34, 0.12, n=8)
        for i in range(8):
            t = math.pi * (i + 0.5) / 4
            k.bar("foam", (c + 2.9 * math.cos(t), c + 2.9 * math.sin(t), Z0 + 0.6), (c + 2.0 * math.cos(t), c + 2.0 * math.sin(t), Z0 + 1.65), 0.20)
            k.rod("foam", c + 2.9 * math.cos(t), c + 2.9 * math.sin(t), Z0 + 0.6, Z0 + 0.72, 0.42, n=8)
    for i in range(12):                                  # 輪に並ぶ木とベンチ（正面と棟の側は空ける）
        t = 2 * math.pi * (i + 0.5) / 12
        x, y = c + 10.0 * math.cos(t), c + 10.0 * math.sin(t)
        if i in (2, 3, 0, 5, 8, 9, 6, 11):
            if i in (0, 5, 2, 3):
                S.street_tree(k, x, y, 5.2 + 0.2 * (i % 3), 1.6, 620 + i)
            else:
                S.planter(k, x - 0.8, x + 0.8, y - 0.8, y + 0.8, Z0, 0.55, "wstone", 640 + i, "flower")
    for x, y, ax in ((c - 8.0, c, "y"), (c + 8.0, c, "y"), (c, c - 8.0, "x"), (c, c + 8.0, "x")):
        S.bench(k, x, y, 2.4, ax)
    for i, (x, y, b) in enumerate(((24.0, 41.5, "wine"), (24.4, 45.4, "wine"), (24.0, 37.4, "wine"), (41.5, 24.0, "navy"), (45.4, 24.4, "navy"), (37.4, 24.0, "navy"))):
        S.parasol(k, x, y, Z0, 1.35, "ivory", b)
    for x, y in ((28.6, 49.8), (49.8, 28.6), (49.8, 49.8)):
        S.lamp(k, x, y, 4.4)
    # 売店（円い小屋根）
    x, y = 30.0, 29.8
    k.rod("frame_g", x, y, Z0, Z0 + 2.6, 1.15, n=12)
    k.rod(k.lit("shop_hi", "entrance"), x, y, Z0 + 1.0, Z0 + 2.2, 1.19, n=12)
    k.rod("ivory", x, y, Z0 + 2.45, Z0 + 2.75, 1.6, n=12)
    k.rod("copper", x, y, Z0 + 2.75, Z0 + 3.7, 1.55, 0.1, n=12)
    k.disc(x, y, Z0 + 2.95, 1.3, 0.5)
    for q in ((44.6, 47.4, 50.6, 51.7), (50.6, 51.7, 44.6, 47.4)):
        S.planter(k, *q, Z0, 0.5, "wstone", int(q[0]) + 650, "flower")


def outside(k):
    """外の 2 つの通りの歩道と、棟の端の前"""
    s = 2 * TILE
    k.box("clearA", 0.02, A, 0.02, s - 0.02, 0, Z0 + 0.03)
    k.box("clearA", A, s - 0.02, 0.02, A, 0, Z0 + 0.03)
    k.box("clearA", A, D, E, s - 0.02, 0, Z0 + 0.03)
    k.box("clearA", E, s - 0.02, A, D, 0, Z0 + 0.03)
    for i, v in enumerate((9.6, 23.4, 37.6)):
        S.street_tree(k, 1.25, v, 4.6, 1.15, 660 + i)
        S.street_tree(k, v + 4.6, 1.25, 4.6, 1.15, 670 + i)
    for v in (16.4, 44.4):
        S.lamp(k, 1.0, v, 4.0)
        S.lamp(k, v, 1.0, 4.0)
