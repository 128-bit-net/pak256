"""案 D: 再開発の複合ビル（3×3。#1071）の Blender モデル。3 階建ての低層部の上に、高さの違う塔 2 本。足元の広場は手前。MIT License。

北西の塔は事務所（11 階、角の丸いガラスの壁に白い縦のひれ）、東の塔は住宅かホテル（8 階、れんが色の板とバルコニー）。低層部は L 字で広場を囲み、
屋上は庭と天窓。4 つの面とも 1 階は店先か入口。部品と座標は parts_shapes.py。塔は 512 のセルに入る 43m までにする。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_shapes as S  # noqa: E402
from parts_shapes import Z0, H, TILE, pick, spread, storefront, walls, win  # noqa: E402

VARIANTS = S.VARIANTS
CELL, ORIGIN_Y = 768, 520
TILES = (1.5 * TILE, 1.5 * TILE, 3, 3)
SITE = (3, 3)

U = 3 * TILE
P0, P1 = 3.4, 75.8           # 低層部の外の面
W1, N1 = 30.6, 34.0          # 西の翼の内の面・北の翼の内の面
FL = (5.2, 4.4, 4.2)         # 低層部の階の高さ
ZP = sum(FL) + Z0            # 低層部の屋上
FO, FR = 3.7, 3.15           # 事務所・住宅の階の高さ


def build(variant):
    global TILES
    k, TILES = S.begin("twin_towers", 3, 3, variant, extra)
    k.box("paveB", 0.06, U - 0.06, 0.06, U - 0.06, 0, Z0)
    podium(k)
    office(k, 6.4, 23.6, 6.2, 24.4, 7)
    flats(k, 54.6, 73.4, 6.4, 24.6, 6)
    podium_roof(k)
    plaza(k)
    sides(k)
    k.flush()
    return k.P


def extra(m, add):
    for i, c in enumerate(((0.050, 0.120, 0.165), (0.066, 0.150, 0.200), (0.090, 0.190, 0.245), (0.125, 0.240, 0.300), (0.175, 0.305, 0.365), (0.245, 0.385, 0.440), (0.330, 0.470, 0.520))):
        add(f"s{i}", c, rough=0.10, spec=0.5)
    add("fin", (0.72, 0.73, 0.72), rough=0.5, spec=0.35)
    add("blind_l", (0.52, 0.55, 0.55), rough=0.7, spec=0.2)


# ---------- 低層部 ----------
def curtain(k, W, u0, u1, seed, doors=(), n=None, awn=True):
    """低層部の壁: 1 階は店先、2・3 階は大きなガラスの箱と、明るい板の帯"""
    L = u1 - u0
    n = n or max(2, round(L / 5.4))
    w = L / n
    storefront(W, u0, u1, Z0 + 0.05, FL[0] - 0.7, "frame_d", n * 3, [u0 + w * (i + 0.5) for i in doors], seed=seed, door_w=2.2, transom=0.8)
    W.box("panel", u0, u1, -0.02, 0.55, FL[0] - 0.7, FL[0] + 0.25)
    W.cap(u0, u1, 0.02, 0.55, FL[0] + 0.25, 0.12, 0.0)
    for i in range(n):
        a, b = u0 + w * i, u0 + w * (i + 1)
        base, band = (("teal", "ivory"), ("ivory", "wine"), ("orange", "ivory"), ("navy", "yellow"), ("ivory", "green"), ("wine", "ivory"))[pick(seed, i) % 6]
        S.sign(W, a + 0.7, b - 0.7, FL[0] - 0.58, FL[0] + 0.12, base, band, 0.68)
        for f in (0, 1):
            z = Z0 + FL[0] + (FL[1] if f else 0) + 0.35
            h = FL[1 + f] - 1.05
            c = pick(seed, i, f + 5)
            if c < 20:                                   # 板の壁に縦の細い窓
                W.box("sand", a + 0.20, b - 0.20, -0.02, 0.10, z, z + h)
                for u in spread(a + 0.4, b - 0.4, 4):
                    W.box("s1", u - 0.22, u + 0.22, 0.0, 0.14, z + 0.35, z + h - 0.35)
            else:
                light = "warm" if c % 4 == 0 else None
                g = ("s1", "s2", "s3")[c % 3]
                W.box("frame_d", a + 0.20, b - 0.20, -0.02, 0.06, z, z + h)
                for j, u in enumerate(spread(a + 0.28, b - 0.28, 4)):
                    e = (w - 0.56) / 8 - 0.05
                    W.box(k.lit(g, light), u - e, u + e, 0.0, 0.10, z + 0.08, z + h * 0.62)
                    W.box(k.lit("s4", light), u - e, u + e, 0.0, 0.10, z + h * 0.62 + 0.06, z + h - 0.08)
        W.box("panel", a - (0.20 if i else 0.49), a + 0.20, -0.02, 0.30, FL[0] + 0.25, ZP + 0.1)
    W.box("panel", u1 - 0.20, u1 + 0.49, -0.02, 0.30, FL[0] + 0.25, ZP + 0.1)
    W.box("panel", u0, u1, -0.02, 0.32, Z0 + FL[0] + FL[1] - 0.72, Z0 + FL[0] + FL[1] + 0.34)


def podium(k):
    for i, r in enumerate(((P0, W1, P0, 64.0), (W1, P1, P0, N1))):
        k.box("panel", *r, 0, ZP)
        k.box("kick", r[0] - 0.12 * (i == 0), r[1] + 0.12, r[2] - 0.12, r[3] + 0.12, 0, Z0 + 0.3)
    q = lambda a, b: S.Wall(k, a, b)  # noqa: E731
    curtain(k, q((P0, P0), (P0, 64.0)), 0.2, 64.0 - P0 - 0.2, 1, (2, 7))
    curtain(k, q((P1, P0), (P0, P0)), 0.2, P1 - P0 - 0.2, 2, (2, 6, 10))
    curtain(k, q((P0, 64.0), (W1, 64.0)), 0.2, W1 - P0 - 0.2, 3, (1, 3))
    curtain(k, q((P1, N1), (P1, P0)), 0.2, N1 - P0 - 0.2, 4, (1, 4))
    curtain(k, q((W1, 64.0), (W1, N1 + 6.5)), 0.2, 64.0 - N1 - 6.7, 5, (2,))
    curtain(k, q((W1 + 6.5, N1), (P1, N1)), 0.2, P1 - W1 - 6.7, 6, (3, 6))
    atrium(k)


def atrium(k):
    """折れ目の、曲がったガラスの吹き抜け（主な入口）"""
    c, r, n = (W1 + 6.5, N1 + 6.5), 6.5, 9
    pts = [(c[0] - r * math.sin(math.pi / 2 * i / n), c[1] - r * math.cos(math.pi / 2 * i / n)) for i in range(n + 1)]   # 北の翼 → 西の翼（へこんだ弧）
    zt = ZP + 2.6
    for i in range(n):
        a, b = pts[i + 1], pts[i]
        W = S.Wall(k, a, b)
        k.poly("panel", [a, b, (W1 - 0.2, N1 - 0.2)], 0, zt - 0.45)
        W.box("frame_d", 0, W.L, 0.0, 0.06, Z0, zt - 0.5)
        m = 7
        for j in range(m):
            z0, z1 = Z0 + 0.3 + (zt - 1.0 - Z0) * j / m, Z0 + 0.3 + (zt - 1.0 - Z0) * (j + 1) / m
            W.box(k.lit(f"s{min(6, 2 + j // 2 + (pick(i, j) % 2))}", "entrance" if j < 2 else "warm_dim"), 0.06, W.L - 0.06, 0.0, 0.11, z0 + 0.05, z1 - 0.05)
        W.box("fin", -0.10, 0.10, 0.0, 0.40, Z0, zt - 0.5)
    ring = [(c[0] - (r - 1.7) * math.sin(math.pi / 2 * i / n), c[1] - (r - 1.7) * math.cos(math.pi / 2 * i / n)) for i in range(n + 1)]
    for i in range(n):                                   # 屋根と、入口の上のガラスの庇
        k.poly("fin", [ring[i], ring[i + 1], pts[i + 1], pts[i]], 4.3, 4.6)
        k.poly("fin", [pts[i], pts[i + 1], (W1 - 0.6, N1 - 0.6)], zt - 0.5, zt - 0.15)
        if k.snowy:
            k.poly("snow", [ring[i], ring[i + 1], pts[i + 1], pts[i]], 4.58, 4.74)
            k.poly("snow", [pts[i], pts[i + 1], (W1 - 0.6, N1 - 0.6)], zt - 0.17, zt)


# ---------- 事務所の塔 ----------
def rounded(x0, x1, y0, y1, r, n=5):
    """角の丸い矩形（上から見て、画面の時計回りに Wall の外が外になる並び）"""
    out = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0.0), (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi), (x1 - r, y0 + r, 3 * math.pi / 2)):
        out += [(cx + r * math.cos(a0 + math.pi / 2 * i / n), cy + r * math.sin(a0 + math.pi / 2 * i / n)) for i in range(n + 1)]
    return out


def office(k, x0, x1, y0, y1, floors):
    z0, zt = ZP, ZP + FO * floors + 0.5
    pts = rounded(x0, x1, y0, y1, 4.2)
    k.poly("frame_d", rounded(x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, 4.2), z0 - 0.2, zt)
    m = len(pts)
    for i in range(m):
        W = S.Wall(k, pts[(i + 1) % m], pts[i])
        n = max(1, round(W.L / 1.55))
        for j in range(n):
            u0, u1 = W.L * j / n, W.L * (j + 1) / n
            for f in range(floors):
                z = z0 + 0.4 + FO * f
                r = pick(i, j, f)
                tone = min(6, max(0, round(1.0 + 3.4 * f / floors + (r % 5 - 2) * 0.35)))
                lit = "warm" if pick(i // 2, j // 3, f, 21) < 22 and r < 92 else None
                W.box(k.lit(f"s{tone}", lit), u0 + 0.05, u1 - 0.05, 0.0, 0.07, z + 0.95, z + FO - 0.32)
                W.box("s0", u0 + 0.05, u1 - 0.05, 0.0, 0.06, z + 0.06, z + 0.84)
                if not lit and pick(i, j // 3, f, 8) < 13:
                    W.box("blind_l", u0 + 0.09, u1 - 0.09, 0.0, 0.085, z + 1.9, z + FO - 0.34)
            if n > 1 or i % 2 == 0:
                W.box("fin", u0 - 0.10, u0 + 0.10, 0.0, 0.48, z0 + 0.3, zt + 1.7)
        for f in range(floors + 1):
            z = z0 + 0.4 + FO * f - 0.30
            W.box("fin", 0, W.L, 0.0, 0.16, z, z + 0.34)
        W.box("fin", -0.02, W.L + 0.02, -0.10, 0.52, zt + 1.6, zt + 1.95)
        W.box("s4", 0, W.L, -0.05, 0.05, zt - 0.2, zt + 1.6)
        W.cap(0, W.L, -0.12, 0.54, zt + 1.95, 0.13, 0.0)
    k.poly("deck", rounded(x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2, 4.0), zt - 0.1, zt + 0.06)
    if k.snowy:
        k.poly("snow", rounded(x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2, 4.0), zt + 0.03, zt + 0.28)
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    k.box("panel", xm - 4.4, xm + 2.6, ym - 4.6, ym + 2.0, zt, zt + 2.9)
    k.box("fin", xm - 4.6, xm + 2.8, ym - 4.8, ym + 2.2, zt + 2.9, zt + 3.1)
    k.cap(xm - 4.6, xm + 2.8, ym - 4.8, ym + 2.2, zt + 3.1, 0.18)
    for W in walls(k, (xm - 4.4, xm + 2.6, ym - 4.6, ym + 2.0)).values():
        for u in spread(0.3, W.L - 0.3, 4):
            W.box("unit_d", u - 0.55, u + 0.55, 0.0, 0.06, zt + 0.7, zt + 2.3)
    for j in range(3):
        H.hvac(k, xm + 3.8, xm + 6.4, ym - 5.6 + j * 3.4, ym - 3.2 + j * 3.4, zt + 0.06, zt + 1.6, 1)
    H.hvac(k, xm - 4.4, xm + 1.8, ym + 3.4, ym + 6.0, zt + 0.06, zt + 1.7, 2)


# ---------- 住宅の塔 ----------
def flats(k, x0, x1, y0, y1, floors):
    """れんが色の板の壁と、角を回るバルコニー。上の 2 階は引っ込めて庭にする"""
    z0, zt = ZP, ZP + FR * floors + 0.3
    k.box("terra", x0, x1, y0, y1, z0 - 0.2, zt)
    for si, (side, W) in enumerate(walls(k, (x0, x1, y0, y1)).items()):
        L = W.L
        n = 5
        w = L / n
        for f in range(floors):
            z = z0 + 0.3 + FR * f
            for i, u in enumerate(spread(0, L, n)):
                corner = i == n - 1 if side in ("+y", "-y") else i == 0          # 角を回るバルコニーの側
                light = "warm" if pick(si, f, i, 2) < 22 else None
                if corner:
                    win(W, u, z + 0.10, w - 0.9, 2.45, 3, 1, "frame_d", sill=None, cur=700 + si * 41 + f * 5 + i, light=light)
                elif (i + f // 2) % 2:
                    win(W, u, z + 0.65, w - 1.5, 1.85, 2, 1, "frame_d", sill="fin", cur=700 + si * 41 + f * 5 + i, light=light)
                else:
                    win(W, u, z + 0.10, w - 1.3, 2.4, 2, 1, "frame_d", sill=None, cur=700 + si * 41 + f * 5 + i, light=light)
                    S.balcony(W, u - w / 2 + 0.35, u + w / 2 - 0.35, z + 0.02, 1.0, "rail_g", "fin", 1.0, 0.10, True)
            W.box("fin", 0, L, -0.02, 0.12, z - 0.28, z + 0.02)
    for x, y, sx, sy in ((x1, y1, 1, 1), (x0, y0, -1, -1)):                      # 角のバルコニー（手前の角と奥の角）
        for f in range(floors):
            z = z0 + 0.3 + FR * f
            w = (x1 - x0) / 5 - 0.15
            o = 1.55
            xs, ys = sorted((x - sx * w, x + sx * o)), sorted((y - sy * w, y + sy * o))
            k.box("fin", xs[0], xs[1], *sorted((y, y + sy * o)), z - 0.24, z)
            k.box("fin", *sorted((x, x + sx * o)), *sorted((y - sy * w, y)), z - 0.236, z - 0.004)
            k.box("rail_g", xs[0], xs[1], *sorted((y + sy * (o - 0.12), y + sy * o)), z, z + 1.0)
            k.box("rail_g", *sorted((x + sx * (o - 0.12), x + sx * o)), *sorted((y - sy * w, y + sy * (o - 0.13))), z, z + 1.0)
            k.box("fin", xs[0], xs[1], *sorted((y + sy * (o - 0.16), y + sy * (o + 0.03))), z + 1.0, z + 1.1)
            k.box("fin", *sorted((x + sx * (o - 0.16), x + sx * (o + 0.03))), *sorted((y - sy * w, y + sy * (o - 0.17))), z + 1.0, z + 1.1)
    S.parapet(k, (x0, x1, y0, y1), zt, 0.75, "terra", "fin", deck="decking")
    a, b, c, d = x0 + 2.4, x1 - 3.2, y0 + 2.4, y1 - 3.4                          # 引っ込んだ上の 2 階
    zu = zt + 3.3
    k.box("fin", a, b, c, d, zt, zu)
    for si, W in enumerate(walls(k, (a, b, c, d)).values()):
        for i, u in enumerate(spread(0.3, W.L - 0.3, 5)):
            win(W, u, zt + 0.25, (W.L - 0.6) / 5 - 0.5, 2.5, 2, 1, "frame_d", sill=None, lo="s2", hi="s4", cur=790 + si * 7 + i, light="warm" if (si + i) % 4 == 0 else None)
    k.box("fin", a - 1.0, b + 1.0, c - 1.0, d + 1.0, zu, zu + 0.32)
    k.cap(a - 1.0, b + 1.0, c - 1.0, d + 1.0, zu + 0.32, 0.2)
    k.box("deck", a - 0.5, b + 0.5, c - 0.5, d + 0.5, zu + 0.3, zu + 0.36)
    zu += 0.36
    if k.snowy:
        k.cap(a - 0.6, b + 0.6, c - 0.6, d + 0.6, zu, 0.2)
    S.solar(k, a + 0.6, a + 7.6, c + 0.6, d - 0.6, zu, 3, 4)
    S.stair_head(k, b - 4.2, b - 0.8, c + 0.8, c + 4.4, zu, 2.5, "terra", "+y")
    S.tank(k, b - 2.4, d - 2.0, zu, 1.15, 1.6, 0.4)
    for i, q in enumerate(((x0 + 0.5, x0 + 1.4, y0 + 2, y1 - 2), (x0 + 2, x1 - 2, y1 - 1.4, y1 - 0.5), (x1 - 1.4, x1 - 0.5, y0 + 2, y1 - 2), (x0 + 2, x1 - 2, y0 + 0.5, y0 + 1.4))):
        S.planter(k, *q, zt + 0.04, 0.5, "wood_l", 800 + i, "flower" if i % 2 else None)


# ---------- 低層部の屋上 ----------
def podium_roof(k):
    z = ZP
    for i, r in enumerate(((P0, W1, P0, 64.0), (W1, P1, P0, N1))):
        k.box("deck", r[0] + 0.3 * (i == 0), r[1] - 0.3 * (i == 1), r[2] + 0.3, r[3] - 0.3, z - 0.1, z + 0.05 - 0.004 * i)
        k.cap(r[0] + 0.3 * (i == 0), r[1] - 0.3 * (i == 1), r[2] + 0.3, r[3] - 0.3, z + 0.05, 0.2, 0.0)
    for a, b in (((P0, P0), (P0, 64.0)), ((P1, P0), (P0 + 0.4, P0)), ((P0 + 0.4, 64.0), (W1, 64.0)), ((P1, N1), (P1, P0 + 0.4)), ((W1, 63.6), (W1, N1 + 6.4)), ((W1 + 6.4, N1), (P1 - 0.4, N1))):
        W = S.Wall(k, a, b)
        W.box("panel", 0, W.L, -0.35, 0.0, z - 0.004, z + 0.85)
        W.box("fin", -0.02, W.L + 0.02, -0.42, 0.36, z + 0.85, z + 1.02)
        W.cap(0, W.L, -0.42, 0.36, z + 1.02, 0.13, 0.0)
    z += 0.05
    # 西の翼: 庭（芝・木・遊歩道・つる棚・席）
    k.box("decking", P0 + 1.4, W1 - 1.4, 27.6, 62.4, z - 0.05, z + 0.07)
    if k.snowy:
        k.cap(P0 + 1.4, W1 - 1.4, 27.6, 62.4, z + 0.07, 0.14)
    for q in ((6.2, 16.4, 29.4, 41.0), (6.2, 16.4, 44.4, 60.2), (20.0, 28.2, 43.8, 50.4)):
        k.box("wood_l", *H.grow(q, 0.22), z, z + 0.36)
        k.box("lawn", *q, z, z + 0.44)
        k.cap(*q, z + 0.44, 0.16)
    for i, (x, y) in enumerate(((8.6, 32.2), (13.8, 38.0), (8.8, 47.2), (14.0, 51.2), (8.6, 57.0), (24.2, 47.2))):
        k.tree(x, y, z + 4.0 + 0.3 * (i % 3), 1.65, 820 + i)
    for i, (x, y) in enumerate(((21.6, 55.0), (26.0, 57.8), (21.4, 60.0), (26.6, 53.2))):
        S.parasol(k, x, y, z + 0.07, 1.4, "ivory", ("teal", "orange")[i % 2])
    for x in (19.6, 28.2):
        for y in (31.0, 40.2):
            k.box("wood_l", x - 0.12, x + 0.12, y - 0.12, y + 0.12, z, z + 2.6)
    for i in range(15):
        y = 30.6 + i * 0.72
        k.box("wood_l", 19.0, 28.8, y - 0.11, y + 0.11, z + 2.6, z + 2.8)
    for x in (19.6, 28.2):
        k.box("wood_l", x - 0.1, x + 0.1, 30.4, 40.9, z + 2.5, z + 2.62)
    S.planter(k, 17.8, 18.9, 30, 41, z, 0.5, "fin", 831, "flower")
    # 北の翼: 天窓の列・設備・住宅の庭
    for i in range(4):
        y = 7.6 + i * 6.2
        zc = z + 1.7
        for s in (-1, 1):
            v = [(x, y + s * 2.1, z + 0.4) for x in (33.6, 47.0)] + [(x, y, zc) for x in (47.0, 33.6)]
            k.convex("s4" if s > 0 else "s3", v + [(a, b, c - 0.15) for a, b, c in v], S.QUADS)
        k.box("fin", 33.3, 47.3, y - 2.3, y + 2.3, z - 0.02, z + 0.42)
        k.box("fin", 33.4, 47.2, y - 0.12, y + 0.12, zc - 0.05, zc + 0.1)
        for x in spread(33.6, 47.0, 6):
            for s in (-1, 1):
                k.bar("fin", (x, y + s * 2.1, z + 0.45), (x, y, zc + 0.03), 0.16)
        for w in (walls(k, (33.6, 47.0, y - 2.1, y + 2.1))["+x"], walls(k, (33.6, 47.0, y - 2.1, y + 2.1))["-x"]):
            w.prism("s2", [(0.05, z + 0.4), (w.L - 0.05, z + 0.4), (w.L / 2, zc - 0.03)], -0.1, 0.03)
        if k.snowy:
            for s in (-1, 1):
                v = [(x, y + s * 1.2, z + 1.05) for x in (33.8, 46.8)] + [(x, y, zc + 0.12) for x in (46.8, 33.8)]
                k.convex("snow", v + [(a, b, c + 0.13) for a, b, c in v], S.QUADS)
    for j in range(3):
        H.hvac(k, 49.4, 52.4, 6.4 + j * 4.4, 9.4 + j * 4.4, z, z + 1.7, 1)
    for i, q in enumerate(((38.6, 51.6, N1 - 2.0, N1 - 1.0), (54.6, 73.6, N1 - 2.0, N1 - 1.0))):
        S.planter(k, *q, z, 0.55, "fin", 840 + i, "flower")
    k.box("decking", 54.0, 74.0, 27.0, 31.6, z - 0.05, z + 0.07)
    k.cap(54.0, 74.0, 27.0, 31.6, z + 0.07, 0.14)
    for i, x in enumerate((57.0, 62.0, 67.0, 72.0)):
        S.parasol(k, x, 29.6, z + 0.07, 1.3, "ivory", "wine" if i % 2 else "teal")


# ---------- 広場 ----------
def plaza(k):
    k.box("clearA", 0.02, U - 0.02, 64.0, U - 0.02, 0, Z0 + 0.03)
    k.box("clearA", W1 - 0.1, U - 0.02, N1 - 0.1, 64.0, 0, Z0 + 0.03)
    cx, cy = 55.4, 57.0
    for i in range(6):                                   # 入口から角へ向かう、明るい敷石の帯
        a = 38.6 + i * 6.4
        k.poly("clearD", [(a, a + 1.4), (a + 1.4, a), (a + 4.4, a + 3.0), (a + 3.0, a + 4.4)], 0, Z0 + 0.05)
    k.rod("clearC", cx, cy, 0, Z0 + 0.07, 11.6, n=56)
    k.rod("clearD", cx, cy, 0, Z0 + 0.09, 10.6, n=56)
    # 浅い水盤と、輪の彫刻
    k.rod("stone_d", cx, cy, 0, Z0 + 0.24, 7.0, n=48)
    k.rod("water" if not k.snowy else "snow", cx, cy, 0, Z0 + 0.30, 6.5, n=48)
    k.rod("concrete_l", cx, cy, 0, Z0 + 0.9, 1.9, 1.5, n=24)
    n, R = 40, 2.7
    k.rod("fin", cx, cy, Z0 + 0.8, Z0 + 0.95 + R * 0.32, 0.45, 0.30, n=12)
    for i in range(n):                                   # 傾いた 2 つの輪（橙と白）
        for mt, tilt, rr, turn in (("orange", 0.25, R, 0.75), ("fin", -0.35, R * 0.68, 2.2)):
            def pt(t):
                u, v = rr * math.cos(t), rr * math.sin(t)
                return cx + math.cos(turn) * u + math.sin(tilt) * v * 0.4, cy + math.sin(turn) * u - math.sin(tilt) * v * 0.4, Z0 + 0.8 + R + v
            k.bar(mt, pt(2 * math.pi * i / n), pt(2 * math.pi * (i + 1.15) / n), 0.55, 0.42)
    if not k.snowy:
        for i in range(12):
            t = 2 * math.pi * i / 12
            x, y = cx + 4.7 * math.cos(t), cy + 4.7 * math.sin(t)
            k.rod("foam", x, y, Z0 + 0.2, Z0 + 1.5, 0.20, 0.10, n=6)
            k.rod("foam", x, y, Z0 + 0.28, Z0 + 0.34, 0.55, n=10)
    # 並木の植え込み
    for i, q in enumerate(((35.0, 45.0, 67.6, 70.2), (35.0, 45.0, 73.4, 76.0), (66.6, 69.2, 38.4, 47.4), (72.6, 75.2, 38.4, 47.4), (66.0, 75.6, 67.0, 69.6), (66.0, 75.6, 73.0, 75.6))):
        k.box("stone", *q, 0, Z0 + 0.42)
        k.box("lawn", *H.grow(q, -0.28), 0, Z0 + 0.5)
        k.cap(*H.grow(q, -0.28), Z0 + 0.5, 0.14)
        along = q[1] - q[0] > q[3] - q[2]
        for j in range(3):
            t = (j + 0.5) / 3
            x, y = (q[0] + (q[1] - q[0]) * t, (q[2] + q[3]) / 2) if along else ((q[0] + q[1]) / 2, q[2] + (q[3] - q[2]) * t)
            k.tree(x, y, 6.0 + 0.4 * ((i + j) % 3), 1.65, 850 + i * 3 + j)
    for x, y, ax in ((43.0, 57.0, "y"), (67.8, 57.0, "y"), (55.4, 44.6, "x"), (55.4, 69.4, "x"), (40.0, 65.8, "x")):
        S.bench(k, x, y, 2.6, ax)
    for i, (x, y) in enumerate(((34.2, 46.6), (34.2, 51.4), (34.2, 56.2), (37.6, 49.0), (37.6, 53.8), (47.0, 37.6), (51.8, 37.6), (56.6, 37.6), (49.4, 41.0), (54.2, 41.0))):
        S.parasol(k, x, y, Z0, 1.45, "ivory", "teal" if i < 5 else "orange")
    for x, y in ((46.8, 47.4), (64.2, 48.0), (46.4, 66.0), (64.0, 66.4), (32.4, 76.4), (77.0, 34.6)):
        S.lamp(k, x, y, 4.8)
    k.box("frame_d", 71.4, 77.0, 57.4, 60.2, Z0, Z0 + 2.7)          # 地下への入口のガラスの屋根
    k.box("s4", 71.2, 77.2, 57.2, 60.4, Z0 + 2.7, Z0 + 2.9)
    k.cap(71.2, 77.2, 57.2, 60.4, Z0 + 2.9)
    for W in walls(k, (71.4, 77.0, 57.4, 60.2)).values():
        W.box(k.lit("s3", "entrance"), 0.15, W.L - 0.15, 0.0, 0.05, Z0 + 0.3, Z0 + 2.4)


def sides(k):
    """外の歩道"""
    k.box("clearA", 0.02, P0, 0.02, 64.0, 0, Z0 + 0.03)
    k.box("clearA", P0, U - 0.02, 0.02, P0, 0, Z0 + 0.03)
    k.box("clearA", P1, U - 0.02, P0, N1 - 0.1, 0, Z0 + 0.03)
    for i, v in enumerate((9.0, 22.4, 35.6, 48.8, 61.4)):
        S.street_tree(k, 1.4, v, 4.9, 1.2, 880 + i)
        S.street_tree(k, v + 6.0, 1.4, 4.9, 1.2, 890 + i)
    for i, x in enumerate((8.0, 19.0, 28.6)):
        S.street_tree(k, x, 74.6, 5.8, 1.7, 900 + i)
        S.planter(k, x + 3.0, x + 7.4, 74.0, 75.2, Z0, 0.5, "stone", 905 + i, "flower")
    for v in (15.6, 42.2):
        S.lamp(k, 1.1, v, 4.2)
        S.lamp(k, v, 1.1, 4.2)
    S.bench(k, 13.0, 69.6)
    S.bench(k, 22.0, 69.6)
