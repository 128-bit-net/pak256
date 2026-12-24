"""L 字の角地（2×2 升。#1092）の Blender モデル。5 階建ての 2 棟が噴水の広場（1 升）を囲み、折れ目に円い塔と緑青の円屋根が立つ。MIT License。

西の棟（x の小さい側）と北の棟（y の小さい側）が広場を 2 辺で囲む。1 階は弓形の店先の列、2〜4 階は砂色の付け柱と青銅色の腰壁、
5 階は引っ込めて、テラスを回す。外の 2 面（−x・−y）と棟の端も通りの面で、同じ店先を並べる。配置 0 は広場が画面の手前の角に来る。
1920 年から建つので、屋上に載せるのは煙突・天窓・換気の筒・水の樽・庭だけにする（冷房の室外機や太陽光の板は載せない）。
部品と座標は parts_blocks.py。元の案は docs/records/2026-12-24_town-shapes-ideas/corner_l.py。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_blocks as S  # noqa: E402
from parts_blocks import Z0, H, TILE, pick, spread, win  # noqa: E402

VARIANTS = S.VARIANTS
CELL, ORIGIN_Y = 512, 320
TILES = (TILE, TILE, 2, 2)

SITE = 2 * TILE
A, D, E = 3.0, 20.4, 50.0      # 外の面・内の面・棟の端
G1, FH, N = 4.8, 3.5, 4        # 1 階の高さ・上の階の高さ・引っ込まない階の数
ZT = G1 + FH * (N - 1)
BACK = 2.3                     # 5 階の引っ込み
Z5 = ZT + 3.89                 # 5 階の屋上の床
TC, TR = 18.9, 6.9             # 円い塔の中心（x = y）と半径
C = 38.4                       # 噴水の中心（x = y）
RED, NAVY, GREEN = ("wine", "wine"), ("navy", "ivory"), ("green", "green")


def extra(m, add):
    add("bronze", (0.115, 0.088, 0.066), rough=0.9, spec=0.14, noise=(2.2, 0.05), noise2=(0.5, 0.035, 0.35, 0.65))
    add("panel_b", (0.200, 0.150, 0.100), rough=0.5, spec=0.35)
    add("g1", (0.082, 0.122, 0.155), rough=0.10, spec=0.5)
    add("g3", (0.150, 0.215, 0.262), rough=0.10, spec=0.5)
    add("water", (0.075, 0.235, 0.270), rough=0.12, spec=0.5, noise=(1.6, 0.14))
    add("foam", (0.62, 0.72, 0.74), rough=0.5, spec=0.3)


def build(variant):
    global TILES
    k, TILES = S.begin("corner_l", 2, 2, variant, extra)
    if k.snowy:
        S.F.snowy(k.m["bronze"], k.P, 0.7)
    k.box("paveB", 0.06, SITE - 0.06, 0.06, SITE - 0.06, 0, Z0)
    wings(k)
    drum(k)
    dome(k)
    terrace(k)
    roof(k)
    plaza(k)
    outside(k)
    k.flush()
    return k.P


# ---------- 棟 ----------
STEP = {1: 0, 3: 1, 5: 2, 6: 0, 4: 1, 2: 2}   # 面の番号 → 帯の上端をずらす段（角で隣り合う面の上端を、同じ平面で重ねない）


def arcade(k, W, u0, u1, n, seed, doors=(), awnings=None):
    """1 階の弓形の店先の列。awnings = {柱間: 布の 2 色}（棟の端の柱間には付けない。角から布が突き出て、浮いて見える）"""
    w = (u1 - u0) / n
    z0, zs, h, light = Z0 + 0.55, 2.75, 0.95, "entrance"
    for i, u in enumerate(spread(u0, u1, n)):
        half = w / 2 - 0.62

        def arch(g):
            return [(u + half + g, zs), *((u + (half + g) * math.cos(math.pi * j / 10), zs + (h + g) * math.sin(math.pi * j / 10)) for j in range(1, 10)), (u - half - g, zs)]
        W.prism("wstone", arch(0.34), -0.05, 0.16)
        for a, b in ((u - half - 0.34, u - half), (u + half, u + half + 0.34)):
            W.box("wstone", a, b, -0.05, 0.16, 0.5, zs)
        W.prism("frame_g", arch(0.0), -0.05, 0.19)
        W.prism(k.lit("shop_hi", light), arch(-0.14), 0.0, 0.21)
        W.box("frame_g", u - half, u + half, -0.05, 0.19, Z0, zs)
        W.box(k.lit("shop_lo", light), u - half + 0.14, u + half - 0.14, 0.0, 0.21, z0, zs - 0.12)
        W.box(k.lit("frame_g", "floor"), u - half + 0.14, u + half - 0.14, 0.0, 0.20, zs - 0.13, zs + 0.01)      # 横の桟も弱く灯す（残すと、夜に黒い点の並びに見える）
        bars = (u - half / 3, u + half / 3) if i not in doors else (u - 0.95, u, u + 0.95)
        for c in bars:
            W.box("frame_g", c - 0.07, c + 0.07, 0.0, 0.25, z0 - 0.3, zs + h * 0.85)
        W.box("wstone", u - 0.24, u + 0.24, 0.0, 0.30, zs + h + 0.02, zs + h + 0.62)
        if i in doors:
            for s in (-1, 1):
                q = sorted((u + s * 0.08, u + s * 0.86))
                W.box(k.lit("shop_hi", light), q[0] + 0.1, q[1] - 0.02, 0.0, 0.24, Z0 + 0.30, 2.35)
            W.box("stone_s", u - 1.5, u + 1.5, 0.2, 1.0, 0.05, Z0 + 0.10)
        else:                                            # 商品の塊（ガラス 1 枚に 1 つ。大小を交ぜる）
            e = [u - half + 0.14, *bars, u + half - 0.14]
            for j in range(3):
                q = pick(seed, i, j)
                W.box(k.lit(S.GOODS[(q + 3 * j) % 8], "warm_dim"), e[j] + 0.13, e[j + 1] - 0.13, 0.2, 0.235, z0, z0 + (0.80 if (q + j) % 2 else 0.48))
        if awnings and i in awnings:
            S.awning(W.sub(u - half, u + half, 0.2), 0.0, 2 * half, zs + 0.15, 1.10, 0.46, *awnings[i], stripe=0.8)


def facade(k, W, u0, u1, n, seed, doors=(), awnings=None):
    """2〜4 階: 付け柱で割った柱間に、窓の対を縦に通す"""
    arcade(k, W, u0, u1, n, seed, doors, awnings)
    w = (u1 - u0) / n
    W.box("wstone", u0 - 0.29, u1 + 0.29, -0.02, 0.30, G1 - 0.45, G1 + 0.04 + 0.02 * STEP[seed])
    W.cap(u0, u1, 0.02, 0.30, G1 + 0.04 + 0.02 * STEP[seed], 0.10, 0.0)
    for i, u in enumerate(spread(u0, u1, n)):
        g = w / 2 - 0.62
        for f in range(N - 1):
            z = G1 + FH * f
            last = f == N - 2
            light = "warm" if pick(seed, i, f) < 21 else None
            cur = 400 + seed * 31 + i * 5 + f if pick(seed, f, i, 3) < 45 else None      # カーテンのある窓は少なめ（多いと白い点が散る）
            win(W, u, z + 0.80, 2 * g, 1.95 if not last else 1.70, 4, 2, "frame_d", sill="wstone" if f == 0 else None, arch=0.55 if last else 0.0, cur=cur, light=light, bar=0.09)
            if not last:
                W.box("bronze", u - g, u + g, 0.0, 0.08, z + 2.90, z + FH + 0.64)
                W.box("panel_b", u - g + 0.18, u + g - 0.18, 0.0, 0.11, z + 3.15, z + 3.90)
            else:
                W.box("wstone", u - 0.20, u + 0.20, 0.0, 0.20, z + 3.0, z + 3.45)        # 弓形の窓の要石
    for i in range(n + 1):
        c = min(u1 - 0.45, max(u0 + 0.45, u0 + w * i))
        e0, e1 = 0.45 + 0.23 * (i == 0), 0.45 + 0.23 * (i == n)      # 端の柱は角を回して埋める（隣の面の柱と 1cm ずらす）
        W.box("sand", c - e0, c + e1, -0.02, 0.24, G1 + 0.05, ZT - 0.5)
        W.box("wstone", c - e0 - 0.10, c + e1 + 0.10, -0.02, 0.34, ZT - 0.95, ZT - 0.5)
        W.box("stone_d", c - e0 - 0.07, c + e1 + 0.07, -0.02, 0.31, 0.0, 0.60 + 0.02 * STEP[seed])


def rim(d):
    """塔の円が、直線 x = d（か y = d）と交わる所の、もう一方の座標"""
    return TC + math.sqrt(max(0.0, TR ** 2 - (d - TC) ** 2))


def wings(k):
    for i, r in enumerate(((A, D, A, E), (D, E, A, D))):               # 西の棟（通して）・北の棟
        k.box("stone_d", *H.grow(r, 0.06) if i == 0 else (r[0], r[1] + 0.06, r[2] - 0.06, r[3] + 0.06), 0, 0.5)
        k.box("sand", *r, 0.0, ZT)
    e = rim(D)
    facade(k, S.Wall(k, (A, A), (A, E)), 0, E - A, 10, 1, (2, 7), {1: RED, 4: NAVY, 5: NAVY, 8: RED})     # 西の通り
    facade(k, S.Wall(k, (E, A), (A, A)), 0, E - A, 10, 2, (2, 7), {1: RED, 4: NAVY, 5: NAVY, 8: RED})     # 北の通り
    facade(k, S.Wall(k, (A, E), (D, E)), 0, D - A, 4, 3, (1,), {2: NAVY})             # 西の棟の端
    facade(k, S.Wall(k, (E, D), (E, A)), 0, D - A, 4, 4, (2,), {1: NAVY})             # 北の棟の端
    facade(k, S.Wall(k, (D, E), (D, e)), 0, E - e, 5, 5, (3,), {1: GREEN, 2: GREEN})          # 広場の側（西の棟）
    facade(k, S.Wall(k, (e, D), (E, D)), 0, E - e, 5, 6, (1,), {2: GREEN, 3: GREEN})          # 広場の側（北の棟）
    for r in ((A - 0.42, D + 0.42, A - 0.42, E + 0.42), (D + 0.42, E + 0.42, A - 0.42, D + 0.42)):   # 軒の蛇腹
        k.box("wstone", *r, ZT - 0.5, ZT - 0.02)
    # 5 階: 引っ込んだガラスと青銅色の階
    a, d, q = A + BACK, D - BACK, E - BACK
    for r in ((a, d, a, q), (d, q, a, d)):
        k.box("bronze", *r, ZT - 0.1, ZT + 3.5)
        k.box("wstone", r[0] - 0.75 if r[0] == a else d + 0.70, r[1] + 0.75, a - 0.75, r[3] + 0.75, ZT + 3.5, ZT + 3.84)
    e = rim(d)
    for j, (p0, p1) in enumerate((((a, a), (a, q)), ((q, a), (a, a)), ((a, q), (d, q)), ((q, d), (q, a)), ((d, q), (d, e)), ((e, d), (q, d)))):
        W = S.Wall(k, p0, p1)
        n = max(2, round(W.L / 2.5))
        for i, u in enumerate(spread(0.3, W.L - 0.3, n)):
            win(W, u, ZT + 0.35, (W.L - 0.6) / n - 0.50, 2.55, 2, 1, "frame_d", sill=None, lo="g1", hi="g3", cur=500 + j * 17 + i if pick(i, j, 4) < 35 else None,
                light="warm" if pick(j, i, 7) < 22 else None, fw=0.10)


# ---------- 円い塔 ----------
def drum(k):
    """折れ目の円い塔: 下は石の入口、上は石の細い柱で割ったガラスの帯"""
    n = 28
    ztop = G1 + FH * 6
    k.rod("stone_d", TC, TC, 0, 0.62, TR + 0.12, n=n)
    k.rod("sand", TC, TC, 0.5, ztop, TR, n=n)
    for z0, z1, g in ((G1 - 0.75, G1 + 0.05, 0.34), *((G1 + FH * f - 0.30, G1 + FH * f + 0.12, 0.16) for f in range(1, 6)), (ztop - 0.95, ztop - 0.5, 0.24), (ztop - 0.5, ztop, 0.50)):
        k.rod("wstone", TC, TC, z0, z1, TR + g, n=n)
    p = S.disc_poly(TC, TC, TR, n, 0.0)
    for i in range(n):
        b, a = p[i], p[(i + 1) % n]
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        W = S.Wall(k, a, b)
        L = W.L
        out = mx > D + 0.05 and my > D + 0.05            # 広場に出ている面
        if out:
            W.box("frame_g", 0.0, L, 0.0, 0.05, Z0, G1 - 0.75)
            W.box(k.lit("shop_lo", "entrance"), 0.10, L - 0.10, 0.0, 0.08, Z0 + 0.25, 2.0)
            W.box(k.lit("shop_hi", "entrance"), 0.10, L - 0.10, 0.0, 0.08, 2.12, 3.46)
        for f in range(6):
            z = G1 + FH * f
            if z < ZT - 0.1 and not out:
                continue
            if z < ZT + 3.4 and not (mx > D - BACK + 0.3 and my > D - BACK + 0.3):
                continue
            light = "warm" if pick(i // 2, f, 12) < 20 else None
            win(W, L / 2, z + 0.55, L - 0.30, 2.05 if f == 5 else 2.30, 1, 2, "frame_d", sill=None, lo="g1", hi="g3", light=light, fw=0.08, bar=0.08)
            if i % 2 == 0:
                W.box("wstone", -0.17, 0.17, -0.1, 0.17, z + 0.10, z + FH - 0.28)
        if out and i % 2 == 0:
            W.box("wstone", -0.14, 0.14, 0.0, 0.30, 0.5, G1 - 0.75)
    t = math.pi / 4                                       # 正面の円い庇

    def at(r, v):
        return TC + r * math.cos(t + v), TC + r * math.sin(t + v)
    q = [at(TR + 2.6, v) for v in (-0.42, -0.21, 0.0, 0.21, 0.42)] + [at(TR - 0.3, v) for v in (0.42, -0.42)]
    k.poly("copper", q, 3.62, 3.95)
    k.poly("copper_d", [at(TR + 2.68, v) for v in (-0.425, -0.21, 0.0, 0.21, 0.425)] + [at(TR - 0.3, v) for v in (0.425, -0.425)], 3.50, 3.64)
    if k.snowy:
        k.poly("snow", [(TC + (x - TC) * 0.985, TC + (y - TC) * 0.985) for x, y in q], 3.93, 4.1)
    for v in (-0.36, 0.36):
        k.rod("brass", *at(TR + 2.2, v), Z0, 3.55, 0.15, n=8)
    k.poly("stone_s", [at(r, v) for r, v in ((TR + 1.2, -0.3), (TR + 1.35, 0.0), (TR + 1.2, 0.3), (TR - 0.2, 0.3), (TR - 0.2, -0.3))], 0.05, Z0 + 0.14)


def dome(k):
    """塔の頂: 手すりの回る円い展望の階、筋の入った緑青の円屋根、頂の小さな塔"""
    z = G1 + FH * 6
    n = 32
    k.rod("greyw", TC, TC, z - 0.02, z + 0.10, TR + 0.2, n=n)
    if k.snowy:
        k.rod("snow", TC, TC, z + 0.05, z + 0.30, TR + 0.15, TR + 0.05, n=n)
    p = S.disc_poly(TC, TC, TR + 0.32, 28, 0.0)           # 石の手すり（柱と笠木）
    for i in range(28):
        W = S.Wall(k, p[(i + 1) % 28], p[i])
        W.box("wstone", -0.02, W.L + 0.02, -0.26, 0.0, z + 0.62, z + 0.82)
        W.box("wstone", W.L / 2 - 0.16, W.L / 2 + 0.16, -0.22, -0.04, z - 0.05, z + 0.64)
        W.cap(-0.02, W.L + 0.02, -0.26, 0.0, z + 0.82, 0.10, 0.0)
    R = TR - 1.35
    k.rod("frame_d", TC, TC, z + 0.05, z + 3.2, R - 0.2, n=20)
    p = S.disc_poly(TC, TC, R - 0.2, 20, 0.0)
    for i in range(20):
        W = S.Wall(k, p[(i + 1) % 20], p[i])
        W.box("wstone", 0, W.L, -0.05, 0.10, z + 0.05, z + 0.75)
        W.box(k.lit("g3", "warm"), 0.16, W.L - 0.16, 0.0, 0.06, z + 0.85, z + 2.75)
        W.box("wstone", -0.13, 0.13, -0.1, 0.16, z + 0.05, z + 3.0)
    for z0, z1, g in ((z + 2.9, z + 3.15, 0.18), (z + 3.15, z + 3.5, 0.42)):
        k.rod("wstone", TC, TC, z0, z1, R + g, n=n)
    zb, rise, m = z + 3.5, 4.3, 7
    r0, top = R + 0.10, 1.25

    def ring(j):
        t = math.acos(top / r0) * j / m
        return r0 * math.cos(t), zb + 0.30 + rise * math.sin(t) / math.sin(math.acos(top / r0))
    k.rod("copper_d", TC, TC, zb - 0.02, zb + 0.32, r0 + 0.12, n=n)
    for j in range(m):
        (ra, za), (rb, zc) = ring(j), ring(j + 1)
        k.rod("copper", TC, TC, za - 0.01, zc, ra, rb, n)
        if k.snowy and j >= 2:                            # 雪は上の緩い所に残り、下の急な所は滑り落ちる
            k.rod("snow", TC, TC, za + (0.10 if j > 2 else 0.0), zc + 0.10, ra + (0.05 if j > 2 else 0.01), rb + 0.05, n)
        for i in range(16):                               # 縦の筋
            c, s = math.cos(math.pi * (i + 0.5) / 8), math.sin(math.pi * (i + 0.5) / 8)
            k.bar("copper_d" if not (k.snowy and j >= 2) else "copper", (TC + ra * c, TC + ra * s, za), (TC + rb * c, TC + rb * s, zc), 0.20)
    zt = zb + 0.30 + rise
    k.rod("wstone", TC, TC, zt - 0.10, zt + 0.22, top + 0.22, n=16)      # 頂の小塔
    k.rod("frame_d", TC, TC, zt + 0.2, zt + 1.35, top - 0.38, n=12)
    for i in range(8):
        c, s = math.cos(math.pi * (i + 0.5) / 4), math.sin(math.pi * (i + 0.5) / 4)
        k.rod("wstone", TC + (top - 0.24) * c, TC + (top - 0.24) * s, zt + 0.2, zt + 1.35, 0.15, n=6)
    k.rod("wstone", TC, TC, zt + 1.32, zt + 1.55, top + 0.10, n=16)
    k.rod("copper", TC, TC, zt + 1.55, zt + 2.50, top - 0.02, 0.14, 16)
    if k.snowy:
        k.rod("snow", TC, TC, zt + 1.72, zt + 2.45, top - 0.14, 0.24, 16)
    k.rod("brass", TC, TC, zt + 2.40, zt + 3.5, 0.17, 0.07, 8)


# ---------- 屋上 ----------
def terrace(k):
    """4 階の上のテラス（引っ込みの帯）: 板の床・石の手すり壁・植え込み"""
    z = ZT
    for r in ((A - 0.15, D + 0.15, A - 0.15, E + 0.15), (D + 0.15, E + 0.15, A - 0.15, D + 0.15)):
        k.box("decking", *r, z - 0.05, z + 0.04)
    g, e = 0.12, rim(D)
    for p0, p1 in (((A - g, A - g), (A - g, E + g)), ((E + g, A - g), (A + 0.2, A - g)), ((A + 0.2, E + g), (D + g, E + g)), ((E + g, D + g), (E + g, A + 0.2)), ((D + g, E - 0.2), (D + g, e)), ((e, D + g), (E - 0.2, D + g))):
        W = S.Wall(k, p0, p1)
        W.box("sand", 0, W.L, -0.28, 0.0, z, z + 0.75)
        W.box("wstone", -0.02, W.L + 0.02, -0.34, 0.06, z + 0.75, z + 0.90)
        W.cap(0, W.L, -0.34, 0.06, z + 0.90, 0.13, 0.0)
    for i, (a, b) in enumerate(((6, 14), (18, 28), (34, 46))):           # 外の 2 面
        S.planter(k, A + 0.5, A + 1.35, a, b, z + 0.04, 0.45, "wood_l", 601 + i, "flower" if i != 1 else None)
        S.planter(k, a + 1, b + 1, A + 0.5, A + 1.35, z + 0.04, 0.45, "wood_l", 611 + i, "flower" if i != 1 else None)
    for i, (a, b) in enumerate(((28.5, 33), (35, 39.5), (41.5, 46))):    # 広場の側
        S.planter(k, D - 1.35, D - 0.5, a, b, z + 0.04, 0.45, "wood_l", 621 + i, "flower")
        S.planter(k, a, b, D - 1.35, D - 0.5, z + 0.04, 0.45, "wood_l", 631 + i, "flower")
    for i, (a, b) in enumerate(((5.5, 10.5), (12.5, 17.5))):             # 棟の端
        S.planter(k, a, b, E - 1.35, E - 0.5, z + 0.04, 0.45, "wood_l", 641 + i, "flower")
        S.planter(k, E - 1.35, E - 0.5, a, b, z + 0.04, 0.45, "wood_l", 651 + i, "flower")


def roof(k):
    """5 階の屋上: 石の縁・西の棟の芝の庭・北の棟の板のテラス・天窓・煙突・換気の筒・水の樽"""
    a, d, q, z, t = A + BACK - 0.78, D - BACK + 0.78, E - BACK + 0.78, Z5, 0.45
    k.box("roof_l", a + 0.2, d - 0.2, a + 0.2, q - 0.2, z - 0.1, z)
    k.box("roof_l", d - 0.2, q - 0.2, a + 0.2, d - 0.2, z - 0.1, z)
    k.cap(a + t, d - t, a + t, q - t, z, 0.20, 0.0)
    k.cap(d - t, q - t, a + t, d - t, z, 0.20, 0.0)
    for r in ((a, a + t, a, q), (a + t, q, a, a + t), (q - t, q, a + t, d), (d, q - t, d - t, d), (a + t, d, q - t, q), (d - t, d, d, q - t)):   # 縁（角は重ねない）
        k.box("wstone", *r, z - 0.06, z + 0.36)
        k.cap(*r, z + 0.36, 0.12, 0.0)
    # 西の棟: 芝の庭
    x0, x1, y0, y1 = 6.6, 16.6, 28.6, 38.6
    k.box("stone", x0, x1, y0, y1, z - 0.05, z + 0.26)
    k.box("lawn", x0 + 0.3, x1 - 0.3, y0 + 0.3, y1 - 0.3, z, z + 0.32)
    for e0, e1 in ((x0 + 0.3, 10.9), (12.3, x1 - 0.3)):          # 小道は雪かきしてある
        k.cap(e0, e1, y0 + 0.3, y1 - 0.3, z + 0.32, 0.15)
    k.rod("clearD", 11.6, 33.6, z, z + (0.52 if k.snowy else 0.38), 2.5, n=28)
    k.box("clearD", 10.9, 12.3, y0 - 0.08, y1 + 0.08, z, z + 0.365)
    k.rod("wstone", 11.6, 33.6, z + 0.3, z + 0.85, 1.15, n=20)
    k.rod("soil2", 11.6, 33.6, z + 0.5, z + 0.90, 0.95, n=20)
    S.F.foliage(k.P, k.m["leaf0"], 11.6, 33.6, z + 1.15, 0.95, 660, 0.7)
    for i, (x, y) in enumerate(((8.3, 30.4), (14.9, 30.4), (8.3, 36.8), (14.9, 36.8))):
        k.tree(x, y, z + 3.1 + 0.2 * (i % 2), 1.25, 661 + i)
    S.pergola(k, 7.0, 13.0, 40.6, 43.4, z)
    S.stair_head(k, 13.6, 17.0, 43.4, 46.8, z, 2.6, "sand", "-x")
    S.barrel(k, 11.0, 25.6, z, 1.25, 1.9, 0.6)
    # 北の棟: 板のテラスと天窓
    k.box("decking", 28.9, 40.5, 10.9, 17.5, z - 0.05, z + 0.12)
    k.cap(28.9, 40.5, 10.9, 17.5, z + 0.12, 0.12, 0.0)
    for i, r in enumerate(((29.0, 40.4, 16.5, 17.4), (29.0, 29.9, 11.0, 16.3), (39.5, 40.4, 11.0, 16.3))):
        S.planter(k, *r, z + 0.12, 0.5, "wood_l", 670 + i, "flower")
    for i, x in enumerate((32.0, 34.8, 37.6)):
        S.parasol(k, x, 13.7, z + 0.12, 1.3, "ivory", ("wine", "green", "wine")[i])
    for x in (28.6, 35.2):
        S.skylight(k, x, x + 5.2, 6.6, 9.0, z, 4)
    S.stair_head(k, 43.4, 46.8, 13.6, 17.0, z, 2.6, "sand", "-x")
    for x, y in ((43.4, 7.4), (45.4, 7.4), (7.4, 25.4), (7.4, 12.0)):
        S.vent(k, x, y, z)
    S.skylight(k, 8.6, 14.2, 7.2, 9.8, z, 4)
    for r in ((5.3, 6.4, 16.4, 18.6), (5.3, 6.4, 39.6, 41.8), (16.4, 18.6, 5.3, 6.4), (41.4, 43.6, 5.3, 6.4)):      # 外の面に沿う煙突
        S.chimney(k, *r, z, 2.1, "redbrick", 2)


# ---------- 広場と歩道 ----------
def plaza(k):
    """手前の升の広場: 円い噴水・輪の敷石・並木・ベンチ・喫茶の席・売店・広告塔"""
    c, s, t = C, SITE, math.pi / 4
    k.box("clearA", D, s - 0.12, D, s - 0.12, 0, Z0 + 0.03)
    k.convex("clearD", [(x, y, z) for z in (0, Z0 + 0.045) for x, y in ((21.5, 24.5), (24.5, 21.5), (c + 1.5, c - 1.5), (c - 1.5, c + 1.5))], S.QUADS)     # 塔の入口への道
    for mt, dz, r in (("clearC", 0.06, 10.8), ("clearD", 0.08, 9.5), ("clearC", 0.10, 6.7), ("clearA", 0.12, 6.1)):
        k.rod(mt, c, c, 0, Z0 + dz, r, n=48)
    for i in range(16):                                  # 輪の間の放射の筋
        a = math.pi * (i + 0.5) / 8
        w = 0.24
        q = [(c + r * math.cos(a) + e * math.sin(a), c + r * math.sin(a) - e * math.cos(a)) for r, e in ((6.5, -w), (9.7, -w), (9.7, w), (6.5, w))]
        k.poly("clearC", q, 0, Z0 + 0.095)
    # 噴水
    water = "snow" if k.snowy else "water"
    k.rod("stone", c, c, 0, Z0 + 0.26, 4.75, n=36)
    k.rod("wstone", c, c, 0, Z0 + 0.72, 4.15, n=36)
    k.rod(water, c, c, 0.2, Z0 + 0.77, 3.65, n=36)
    k.rod("wstone", c, c, 0.2, Z0 + 1.8, 0.60, 0.42, n=12)
    k.rod("wstone", c, c, Z0 + 1.7, Z0 + 2.10, 0.65, 1.85, n=24)
    k.rod(water, c, c, Z0 + 1.9, Z0 + 2.16, 1.62, n=24)
    k.rod("wstone", c, c, Z0 + 2.0, Z0 + 3.0, 0.32, 0.24, n=10)
    k.rod("wstone", c, c, Z0 + 3.0, Z0 + 3.22, 0.32, 0.85, n=16)
    if k.snowy:
        k.rod("snow", c, c, Z0 + 3.19, Z0 + 3.42, 0.80, 0.45, n=16)
        k.rod("snow", c, c, Z0 + 0.70, Z0 + 0.95, 4.08, 3.7, n=36)
    else:
        k.rod("foam", c, c, Z0 + 3.1, Z0 + 4.3, 0.34, 0.12, n=8)
        for i in range(8):
            a = math.pi * (i + 0.5) / 4
            k.bar("foam", (c + 3.0 * math.cos(a), c + 3.0 * math.sin(a), Z0 + 0.7), (c + 2.0 * math.cos(a), c + 2.0 * math.sin(a), Z0 + 1.80), 0.20)
            k.rod("foam", c + 3.0 * math.cos(a), c + 3.0 * math.sin(a), Z0 + 0.7, Z0 + 0.83, 0.42, n=8)
    for i in (0, 2, 3, 11, 5, 6, 8, 9):                  # 輪に並ぶ木と花（入口への道と、左右の角は空ける）
        a = 2 * math.pi * (i + 0.5) / 12
        x, y = c + 10.1 * math.cos(a), c + 10.1 * math.sin(a) - (1.3 if i == 5 else 0.0)      # 5 番は喫茶の席と同じ理由で奥へ寄せる
        if i in (0, 2, 3, 11):
            S.street_tree(k, x, y, 5.2 + 0.2 * (i % 3), 1.6, 620 + i)
        else:
            S.planter(k, x - 0.9, x + 0.9, y - 0.9, y + 0.9, Z0, 0.55, "wstone", 640 + i, "flower")
    for x, y, ax in ((c - 8.1, c, "y"), (c + 8.1, c, "y"), (c, c - 8.1, "x"), (c, c + 8.1, "x")):
        S.bench(k, x, y, 2.4, ax)
    # 喫茶の席。西の棟の側は、x + y が棟の角（D + E）より 2m ほど小さい所までに置く（配置 1 で、棟の右端から数画素だけはみ出して見えないように）
    for v, u in ((37.0, 36.0), (41.2, 39.9), (45.4, 43.8)):
        S.parasol(k, 24.0, u, Z0 + 0.03, 1.35, "ivory", "wine")
        S.parasol(k, v, 24.0, Z0 + 0.03, 1.35, "ivory", "navy")
    for x, y in ((29.6, 24.6), (24.6, 29.6), (24.8, 50.2), (50.2, 24.8), (50.0, 50.0)):
        S.lamp(k, x, y, 4.4)
    x, y = 30.4, 48.6                                    # 売店（円い小屋根）
    k.rod("frame_g", x, y, 0, Z0 + 2.6, 1.25, n=16)
    k.rod(k.lit("shop_hi", "entrance"), x, y, Z0 + 1.0, Z0 + 2.2, 1.29, n=16)
    for i in range(8):
        a = math.pi * (i + 0.5) / 4
        k.rod("frame_g", x + 1.27 * math.cos(a), y + 1.27 * math.sin(a), Z0 + 0.9, Z0 + 2.3, 0.09, n=6)
    k.rod("ivory", x, y, Z0 + 2.45, Z0 + 2.75, 1.7, n=16)
    k.rod("copper", x, y, Z0 + 2.75, Z0 + 3.8, 1.62, 0.1, 16)
    if k.snowy:
        k.rod("snow", x, y, Z0 + 2.86, Z0 + 3.92, 1.50, 0.12, 16)
    S.poster_column(k, 48.6, 30.4)
    for q in ((44.6, 47.4, 50.4, 51.5), (50.4, 51.5, 44.6, 47.4)):
        S.planter(k, *q, Z0, 0.5, "wstone", int(q[0]) + 650, "flower")


def outside(k):
    """外の 2 つの通りの歩道と、棟の端の前。敷地の縁に淡い縁石の帯を回す"""
    s = SITE
    for r in ((0.12, A, 0.12, s - 0.12), (A, s - 0.12, 0.12, A), (A, D, E, s - 0.12), (E, s - 0.12, A, D)):
        k.box("clearA", *r, 0, Z0 + 0.03)
    for r in ((0.02, 0.62, 0.02, s - 0.02), (s - 0.62, s - 0.02, 0.02, s - 0.02), (0.62, s - 0.62, 0.02, 0.62), (0.62, s - 0.62, s - 0.62, s - 0.02)):
        k.box("clearD", *r, 0, Z0 + 0.05)
    for i, v in enumerate((9.6, 23.4, 37.6)):
        S.street_tree(k, 1.45, v, 4.6, 1.15, 660 + i)
        S.street_tree(k, v + 4.6, 1.45, 4.6, 1.15, 670 + i)
    for v in (16.4, 44.4):
        S.lamp(k, 1.2, v, 4.0)
        S.lamp(k, v, 1.2, 4.0)
