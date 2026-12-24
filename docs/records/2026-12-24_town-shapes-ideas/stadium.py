"""案 E: 競技場（4×4 の観光地。#1071）の Blender モデル。芝と赤い走路を客席が囲み、奥の主な客席に三日月形の白い膜の屋根。MIT License。

手前（+y）と両端の客席は低く、奥（−y）へ回るほど高い。手前から中の芝が見える。正面の門と広場は手前、裏は搬入の通路と植え込み。
走路と芝は、敷地（約 106m 四方）に入るように実物の 6 割ほどに縮めた。部品と座標は parts_shapes.py。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_shapes as S  # noqa: E402
from parts_shapes import F, Z0, H, TILE, pick, spread, storefront, walls  # noqa: E402

VARIANTS = S.VARIANTS
CELL, ORIGIN_Y = 1024, 640
TILES = (2 * TILE, 2 * TILE, 4, 4)
SITE = (4, 4)

U = 4 * TILE
CX, CY, SL = 52.8, 45.6, 16.0      # 走路の中心・直線の半分
R0, R1, R2 = 16.6, 22.8, 23.8      # 走路の内・外、客席の前
STEP, RISE = 1.06, 0.66            # 客席の段の奥行き・高さ
LOW, HIGH = 7, 13                  # 段の数（手前・奥）


def ring():
    """走路のまわりの点の並び [(基点 x, 基点 y, 向き x, 向き y)]。手前の直線 → 右の弧 → 奥の直線 → 左の弧（閉じる）"""
    out = []
    ns, na = 12, 26
    for i in range(ns):
        out.append((CX - SL + 2 * SL * i / ns, CY, 0.0, 1.0))
    for i in range(na):
        t = math.pi / 2 - math.pi * i / na
        out.append((CX + SL, CY, math.cos(t), math.sin(t)))
    for i in range(ns):
        out.append((CX + SL - 2 * SL * i / ns, CY, 0.0, -1.0))
    for i in range(na):
        t = -math.pi / 2 - math.pi * i / na
        out.append((CX - SL, CY, math.cos(t), math.sin(t)))
    return out


RING = ring()


def at(i, r):
    x, y, dx, dy = RING[i % len(RING)]
    return x + dx * r, y + dy * r


def rows(i):
    """i 番目の区間の客席の段の数（奥ほど多い）"""
    dy = (RING[i % len(RING)][3] + RING[(i + 1) % len(RING)][3]) / 2
    t = max(0.0, min(1.0, (-dy + 0.15) / 0.95))
    return round(LOW + (HIGH - LOW) * t * t * (3 - 2 * t))


def extra(m, add):
    add("turfA", (0.085, 0.195, 0.042), rough=0.95, spec=0.08, noise=(1.8, 0.10), bump=(14, 0.3))
    add("turfB", (0.122, 0.250, 0.060), rough=0.95, spec=0.08, noise=(1.8, 0.10), bump=(14, 0.3))
    add("track", (0.430, 0.125, 0.078), rough=0.9, spec=0.12, noise=(2.2, 0.06), noise2=(0.2, 0.06, 0.35, 0.65))
    add("mark", (0.74, 0.74, 0.70), rough=0.8, spec=0.15)
    add("seat_a", (0.040, 0.165, 0.330), rough=0.6, spec=0.3)
    add("seat_b", (0.075, 0.250, 0.420), rough=0.6, spec=0.3)
    add("seat_c", (0.72, 0.72, 0.68), rough=0.6, spec=0.3)
    add("membrane", (0.76, 0.77, 0.76), rough=0.7, spec=0.25, noise=(1.5, 0.02))
    add("rib", (0.36, 0.38, 0.39), rough=0.5, spec=0.35)
    add("gold", (0.60, 0.40, 0.09), rough=0.35, spec=0.6)
    add("court", (0.075, 0.225, 0.330), rough=0.9, spec=0.12, noise=(2, 0.05))
    add("court2", (0.105, 0.290, 0.200), rough=0.9, spec=0.12, noise=(2, 0.05))
    add("sandpit", (0.60, 0.49, 0.31), rough=0.95, spec=0.1, noise=(2, 0.08))
    add("lens", (0.72, 0.73, 0.70), rough=0.3, spec=0.5)


def build(variant):
    global TILES
    k, TILES = S.begin("stadium", 4, 4, variant, extra)
    m = k.m
    if k.snowy:
        for key, amt in (("seat_a", 0.75), ("seat_b", 0.75), ("seat_c", 0.85), ("membrane", 0.9), ("rib", 0.8), ("gold", 0.7), ("sandpit", 0.95), ("court", 0.95), ("court2", 0.95), ("mark", 0.9)):
            F.snowy(m[key], k.P, amt)
        for key in ("turfA", "turfB"):                    # 雪の下に、刈り込みの縞が薄く見える
            F.snowy(m[key], k.P, 0.95 if key == "turfA" else 0.88, scale=0.35, bare=0.12)
        F.snowy(m["track"], k.P, 0.80, scale=0.35, bare=0.75, band=(0.42, 0.62))
    k.box("paveB", 0.06, U - 0.06, 0.06, U - 0.06, 0, Z0)
    k.box("clearA", 0.04, U - 0.04, 0.04, U - 0.04, 0, Z0 + 0.02)
    field(k)
    stands(k)
    roof(k)
    gate(k)
    boards(k)
    lights(k)
    plaza(k)
    back(k)
    k.flush()
    return k.P


def band(k, mt, i, r0, r1, z0, z1, j=None):
    """区間 i の、半径 r0〜r1・高さ z0〜z1 の輪の切れ端"""
    j = i + 1 if j is None else j
    k.poly(mt, [at(i, r0), at(j, r0), at(j, r1), at(i, r1)], z0, z1)


# ---------- 芝と走路 ----------
def field(k):
    n = len(RING)
    z = Z0 + 0.10
    for i in range(n):
        band(k, "track", i, R0 - 0.02, R1 + 0.9, 0, z)
        for j in range(6):
            r = R0 + 0.1 + (R1 - R0 - 0.2) * j / 5
            band(k, "mark", i, r - 0.09, r + 0.09, z - 0.05, z + 0.025)
    k.box("track", CX - SL, CX + SL, CY - R0, CY + R0, 0, z - 0.02)
    for s, i0 in ((1, 12), (-1, 50)):                    # 両端の半円
        k.poly("track", [at(i0 + i, R0) for i in range(27)], 0, z - 0.02)
    X, Y = 24.0, 13.4
    m = 12
    for i in range(m):                                   # 刈り込みの縞
        k.box("turfB" if i % 2 else "turfA", CX - X - 1.4 + (2 * X + 2.8) * i / m, CX - X - 1.4 + (2 * X + 2.8) * (i + 1) / m, CY - Y - 1.3, CY + Y + 1.3, 0, z + 0.04)
    w, t = 0.11, z + 0.075

    def line(x0, x1, y0, y1):
        k.box("mark", CX + x0 - w, CX + x1 + w, CY + y0 - w, CY + y1 + w, z, t)
    for y in (-Y, Y):
        line(-X, X, y, y)
    for x in (-X, 0, X):
        line(x, x, -Y + 2 * w, Y - 2 * w)
    for s in (-1, 1):
        for d, h in ((7.6, 7.6), (2.8, 3.6)):
            a, b = sorted((s * X, s * (X - d)))
            for y in (-h, h):
                line(a + 2 * w, b - 2 * w, y, y)
            line(s * (X - d), s * (X - d), -h, h)
        gx = CX + s * X                                  # ゴール
        for y in (-1.9, 1.9):
            k.box("mark", gx - 0.13, gx + 0.13, CY + y - 0.13, CY + y + 0.13, z, z + 2.0)
        k.box("mark", gx - 0.13, gx + 0.13, CY - 2.03, CY + 2.03, z + 2.0, z + 2.26)
        k.box("seat_c", *sorted((gx + s * 0.14, gx + s * 1.3)), CY - 1.8, CY + 1.8, z, z + 0.7)
    for i in range(28):                                  # 中央の円
        a, b = (2 * math.pi * v / 28 for v in (i, i + 1))
        k.poly("mark", [(CX + r * math.cos(v), CY + r * math.sin(v)) for r, v in ((4.0, a), (4.0, b), (4.26, b), (4.26, a))], z, t)
    # 両端の跳躍場: 砂場と青い敷物
    k.box("sandpit", CX + 27.0, CX + 29.6, CY - 6.0, CY + 1.0, 0, z + 0.05)
    k.box("mark", CX + 28.1, CX + 28.5, CY + 1.2, CY + 9.6, 0, z + 0.03)
    k.box("seat_a", CX - 30.0, CX - 27.0, CY - 2.8, CY + 2.8, 0, z + 0.75)
    k.cap(CX - 30.0, CX - 27.0, CY - 2.8, CY + 2.8, z + 0.75)
    # 直線の脇の屋根付きの控えの席（奥）
    for x in (CX - 8.0, CX + 3.0):
        k.box("teal", x, x + 5.0, CY - 16.2, CY - 15.2, z, z + 1.6)
        k.box("mark", x - 0.1, x + 5.1, CY - 16.3, CY - 14.7, z + 1.6, z + 1.8)
        k.cap(x - 0.1, x + 5.1, CY - 16.3, CY - 14.7, z + 1.8)


# ---------- 客席 ----------
def height(i):
    return 1.5 + RISE * rows(i)


def stands(k):
    n = len(RING)
    for i in range(n):
        nr = rows(i)
        ro = R2 + STEP * nr
        band(k, "concrete_l", i, R2 - 0.35, R2, 0, 1.55)
        band(k, "seat_a" if (i // 3) % 2 else "seat_c", i, R2 - 0.42, R2 - 0.34, 0.35, 1.35)          # 前の壁の帯
        aisle = i % 6 == 0
        for j in range(nr):
            r, z = R2 + STEP * j, 1.5 + RISE * j
            band(k, "concrete_l", i, r, r + STEP + 0.02, 0, z)
            if aisle:
                continue
            block = (i // 6 + (j > 6)) % 2
            mt = "seat_c" if j in (3, 9) else ("seat_b" if block else "seat_a")
            band(k, mt, i, r + STEP * 0.34, r + STEP * 0.98, z - 0.02, z + 0.42)
        zt = height(i)
        band(k, "concrete_l", i, ro, ro + 1.5, 0, zt)                                                     # 一番上の通路と外の壁
        band(k, "white", i, ro + 1.2, ro + 1.55, zt - 0.02, zt + 1.0)
        if k.snowy:
            band(k, "snow", i, ro + 0.05, ro + 1.15, zt - 0.02, zt + 0.14)
            band(k, "snow", i, ro + 1.2, ro + 1.55, zt + 0.98, zt + 1.12)
        facade(k, S.Wall(k, at(i, ro + 1.5), at(i + 1, ro + 1.5)), i, zt)
        x, y = at(i, ro + 1.5)
        dx, dy = RING[i][2:]
        top = max(zt, height(i - 1)) + 0.7
        c = S.Wall(k, (x - dy * 0.32 - dx * 0.6, y + dx * 0.32 - dy * 0.6), (x + dy * 0.32 - dx * 0.6, y - dx * 0.32 - dy * 0.6))
        s = 1 if c.n[0] * dx + c.n[1] * dy > 0 else -1
        q = [c.at(0, 0), c.at(0.64, 0), c.at(0.64, s * 2.0), c.at(0, s * 2.0)]
        q2 = [c.at(0, 0), c.at(0.64, 0), c.at(0.64, s * 1.25), c.at(0, s * 1.25)]
        k.poly("white", q, 0, top, q2)                    # 外の柱（下ほど太い）


def facade(k, W, i, zt):
    """外の壁: 1 階は店・切符の窓口・入口、上は横の窓の帯と色の板"""
    L = W.L
    if L < 0.8:
        return
    a, b = 0.42, L - 0.42
    r = pick(i, 77)
    if i % 4 == 1:                                       # 入口
        W.box("frame_d", a, b, 0.0, 0.05, Z0, 3.5)
        W.box(k.lit("shop_hi", "entrance"), a + 0.12, b - 0.12, 0.0, 0.09, Z0 + 0.1, 3.3)
        W.box("frame_d", L / 2 - 0.07, L / 2 + 0.07, 0.0, 0.14, Z0, 3.4)
        W.box("orange", a - 0.1, b + 0.1, 0.0, 1.1, 3.5, 3.85)
        W.cap(a - 0.1, b + 0.1, 0.05, 1.1, 3.85, 0.12, 0.0)
    else:
        W.box("frame_d", a, b, 0.0, 0.05, 0.9, 3.3)
        W.box(k.lit("shop_lo" if r % 2 else "shop_hi", "warm_dim"), a + 0.12, b - 0.12, 0.0, 0.09, 1.0, 3.2)
        W.box("frame_d", L / 2 - 0.06, L / 2 + 0.06, 0.0, 0.12, 0.9, 3.3)
        W.box(("seat_a", "seat_b")[i % 2], a, b, 0.0, 0.10, 3.45, 4.0)
    z = 4.4
    while z + 1.6 < zt:
        W.box("frame_d", a, b, 0.0, 0.05, z, z + 1.15)
        W.box(f"g{1 + pick(i, int(z)) % 3}", a + 0.1, b - 0.1, 0.0, 0.08, z + 0.1, z + 1.05)
        W.box("seat_b" if (i + int(z)) % 3 else "seat_a", a, b, 0.0, 0.09, z + 1.35, z + 1.8)
        z += 2.4


# ---------- 膜の屋根 ----------
def roof(k):
    n = len(RING)
    lo, hi = 12 + 16, 12 + 26 + 12 + 10                  # 奥の側の区間（右の端の少し奥から、左の端の少し奥まで。手前の芝と掲示板に掛けない）
    mid = (lo + hi) / 2

    def edge(i):
        """境 i の所の (内の半径, 外の半径, 内の高さ, 外の高さ)"""
        f = min(1.0, abs(i - mid) / (hi - mid))
        g = math.sqrt(max(0.0, 1 - f ** 2.6))
        nr = R2 + STEP * max(rows(i), rows(i - 1))
        out = nr + 2.6
        return out - 0.6 - (13.4 * g), out, 11.6 + 6.4 * g, 13.2 + 9.4 * g
    for i in range(lo, hi):
        (a0, b0, c0, d0), (a1, b1, c1, d1) = edge(i), edge(i + 1)

        def p(t, v, lift=0.0):
            """区間の中の点（t = 0〜1 は境から境、v = 0〜1 は内から外）。境の間を少し持ち上げて、膜の張りに見せる"""
            P, Q = at(i, a0 + (b0 - a0) * v), at(i + 1, a1 + (b1 - a1) * v)
            z = (c0 + (d0 - c0) * v) * (1 - t) + (c1 + (d1 - c1) * v) * t
            return P[0] * (1 - t) + Q[0] * t, P[1] * (1 - t) + Q[1] * t, z + lift + 0.9 * math.sin(math.pi * v) * 0.6 + 0.36 * (1 - abs(2 * t - 1))
        for t0, t1 in ((0.0, 0.5), (0.5, 1.0)):
            for v in range(4):
                q = [p(t0, v / 4), p(t1, v / 4), p(t1, (v + 1) / 4), p(t0, (v + 1) / 4)]
                k.convex("membrane", q + [(x, y, z - 0.22) for x, y, z in q], S.QUADS)
        for v0 in range(4):                              # 肋
            q0, q1 = p(0.0, v0 / 4, 0.12), p(0.0, (v0 + 1) / 4, 0.12)
            k.bar("rib", q0, q1, 0.34, 0.42)
        for v, w in ((0.0, 0.62), (1.0, 0.5)):           # 内と外の縁の梁
            k.bar("rib" if v else "seat_a", p(0.0, v, -0.12), p(0.5, v, -0.12), w, 0.62)
            k.bar("rib" if v else "seat_a", p(0.5, v, -0.12), p(1.0, v, -0.12), w, 0.62)
        if (i - lo) % 4 == 2:                            # 外の柱と、吊り材
            x, y = at(i, b0 + 0.6)
            dx, dy = RING[i][2:]
            top = (x + dx * 1.0, y + dy * 1.0, d0 + 5.6)
            k.bar("white", (x + dx * 0.2, y + dy * 0.2, 0.0), top, 0.72, 0.72)
            for v in (0.35, 0.85):
                q = p(0.0, v, 0.3)
                k.bar("rib", (top[0], top[1], top[2] - 0.3), q, 0.24, 0.24)


# ---------- 正面の門 ----------
def gate(k):
    """正面の建物: 大きな弓形の入口・両脇の店・丸い印の看板"""
    yb = CY + R2 + STEP * LOW - 0.2
    yf = yb + 6.0
    x0, x1 = CX - 15.0, CX + 15.0
    k.box("white_w", x0, x1, yb, yf, 0, 6.2)
    k.box("white_w", CX - 6.6, CX + 6.6, yb, yf + 1.2, 0, 10.4)
    S.parapet(k, (x0, x1, yb, yf), 6.2, 0.6, "white_w", "white")
    S.parapet(k, (CX - 6.6, CX + 6.6, yb, yf + 1.2), 10.4, 0.6, "white_w", "white")
    ws = walls(k, (x0, x1, yb, yf))
    for u0, u1, sd in ((0.5, 8.2, 1), (21.8, 29.5, 2)):
        storefront(ws["+y"], u0, u1, Z0 + 0.05, 3.4, "frame_d", 4, ((u0 + u1) / 2,), seed=900 + sd)
        S.awning(ws["+y"], u0, u1, 3.65, 1.3, 0.5, "seat_a", "ivory", 1.1)
        for u in spread(u0, u1, 4):
            S.win(ws["+y"], u, 4.2, 1.35, 1.25, 2, 1, "alu", sill=None, light="warm" if int(u) % 3 == 0 else None)
    for side in ("+x", "-x"):
        S.win(ws[side], 3.0, 1.3, 2.6, 1.7, 3, 1, "alu", light="warm_dim")
        S.win(ws[side], 3.0, 4.2, 2.6, 1.25, 3, 1, "alu")
    W = walls(k, (CX - 6.6, CX + 6.6, yb, yf + 1.2))["+y"]
    c = 6.6
    for mt, r, d in (("seat_a", 4.6, 0.20), ("frame_d", 4.1, 0.26), (k.lit("shop_hi", "entrance"), 3.95, 0.30)):
        zc = 2.6
        W.prism(mt, [(c + r, Z0), *((c + r * math.cos(math.pi * j / 16), zc + r * math.sin(math.pi * j / 16)) for j in range(17)), (c - r, Z0)], -0.05, d)
    for u in (-2.6, -1.3, 0.0, 1.3, 2.6):
        W.box("frame_d", c + u - 0.09, c + u + 0.09, 0.0, 0.38, Z0, 2.6 + math.sqrt(max(0, 3.9 ** 2 - u * u)) - 0.05)
    W.box("frame_d", c - 3.9, c + 3.9, 0.0, 0.40, 2.75, 3.0)
    for s in (-1, 1):
        W.box("terra", c + s * 5.6 - 0.55, c + s * 5.6 + 0.55, -0.02, 0.22, 0, 10.0)
    W.box("seat_a", c - 4.6, c + 4.6, 0.0, 0.34, 7.9, 9.9)
    W.box("seat_c", c - 1.8, c + 4.1, 0.2, 0.40, 8.55, 9.25)
    for mt, r, d in (("seat_c", 0.80, 0.42), ("orange", 0.50, 0.46)):
        W.prism(mt, [(c - 3.2 + r * math.cos(math.pi * j / 8), 8.9 + r * math.sin(math.pi * j / 8)) for j in range(16)], 0.2, d)
    k.box("stone_s", CX - 5.4, CX + 5.4, yf + 1.2, yf + 2.6, 0, Z0 + 0.18)
    H.hvac(k, x0 + 2.0, x0 + 5.2, yb + 2.0, yb + 4.0, 6.24, 7.6, 2)
    H.hvac(k, x1 - 5.2, x1 - 2.0, yb + 2.0, yb + 4.0, 6.24, 7.6, 2)


def boards(k):
    """両端の得点の掲示板（芝の側へ向く。どちらの向きの絵でも片方の面が見える）"""
    for s in (-1, 1):
        x = CX + s * (SL + R2 + STEP * rows(12 + 13) + 0.7)
        z = height(12 + 13)
        for y in (-4.6, 4.6):
            k.box("rib", x - 0.3, x + 0.3, CY + y - 0.3, CY + y + 0.3, z - 0.1, z + 3.2)
        k.box("frame_d", x - 0.6, x + 0.6, CY - 6.6, CY + 6.6, z + 2.4, z + 8.2)
        k.box("seat_a", x - 0.7, x + 0.7, CY - 6.8, CY + 6.8, z + 8.2, z + 9.2)
        k.cap(x - 0.7, x + 0.7, CY - 6.8, CY + 6.8, z + 9.2)
        for side in ("+x", "-x"):
            W = walls(k, (x - 0.6, x + 0.6, CY - 6.6, CY + 6.6))[side]
            W.box("navy", 0.4, W.L - 0.4, 0.0, 0.06, z + 2.8, z + 7.8)
            for u, w, zz, h, mt in ((1.2, 3.8, 6.3, 0.9, "ivory"), (8.2, 3.8, 6.3, 0.9, "ivory"), (1.6, 1.1, 3.4, 2.2, "yellow"), (3.2, 1.1, 3.4, 2.2, "yellow"), (8.9, 1.1, 3.4, 2.2, "yellow"), (10.5, 1.1, 3.4, 2.2, "yellow"),
                                  (6.3, 0.6, 3.8, 0.5, "orange"), (6.3, 0.6, 4.8, 0.5, "orange")):
                W.box(mt, u, u + w, 0.0, 0.10, z + zz, z + zz + h)


def lights(k):
    """四隅の照明の塔（灯具は芝の側へ向く）"""
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = CX + sx * 43.6, CY + (33.0 if sy > 0 else -33.0)
            h = 27.0
            k.box("concrete_l", x - 1.0, x + 1.0, y - 1.0, y + 1.0, 0, Z0 + 0.8)
            k.rod("white", x, y, Z0 + 0.8, h, 0.55, 0.34, n=12)
            d = math.hypot(sx * 30, sy * 24)
            nx, ny = -sx * 30 / d, -sy * 24 / d
            W = S.Wall(k, (x + ny * 2.6 + nx * 0.35, y - nx * 2.6 + ny * 0.35), (x - ny * 2.6 + nx * 0.35, y + nx * 2.6 + ny * 0.35))
            W.box("rib", 0, W.L, -0.35, 0.25, h - 0.8, h + 3.2)
            for a in range(4):
                for b in range(3):
                    u, z = W.L * (a + 0.5) / 4, h - 0.8 + 4.0 * (b + 0.5) / 3
                    W.box(k.lit("lens", "lamp_head"), u - 0.45, u + 0.45, 0.2, 0.40, z - 0.45, z + 0.45)
            W.cap(0, W.L, -0.35, 0.25, h + 3.2)


# ---------- 広場 ----------
def plaza(k):
    yf = CY + R2 + STEP * LOW + 7.2
    z = Z0 + 0.05
    k.box("clearD", CX - 6.0, CX + 6.0, yf, U - 0.02, 0, z)
    for i in range(6):
        y = yf + 2.6 + i * 3.6
        if y < U - 2:
            k.box("clearC", CX - 6.0, CX + 6.0, y, y + 0.8, 0, z + 0.02)
    cy = 94.6
    k.rod("clearC", CX, cy, 0, z + 0.04, 7.2, n=48)
    k.rod("clearD", CX, cy, 0, z + 0.06, 6.4, n=48)
    # 金色の優勝杯の像
    k.rod("stone_d", CX, cy, 0, Z0 + 0.5, 3.3, n=32)
    if k.snowy:
        k.rod("snow", CX, cy, 0, Z0 + 0.62, 3.0, n=32)
    else:
        for i in range(14):
            t = 2 * math.pi * i / 14
            k.box("flower" if i % 2 else "flower2", CX + 2.6 * math.cos(t) - 0.4, CX + 2.6 * math.cos(t) + 0.4, cy + 2.6 * math.sin(t) - 0.4, cy + 2.6 * math.sin(t) + 0.4, 0, Z0 + 0.80 + 0.01 * i)
    k.rod("wstone", CX, cy, 0.3, Z0 + 2.4, 1.5, 1.2, n=20)
    prof = ((2.4, 1.0), (2.7, 0.8), (3.0, 0.32), (3.9, 0.28), (4.2, 0.75), (4.9, 1.25), (5.9, 1.5), (6.8, 1.55))
    for (za, ra), (zb, rb) in zip(prof, prof[1:]):
        k.rod("gold", CX, cy, Z0 + za - 0.01, Z0 + zb, ra, rb, n=20)
    k.rod("dark" if not k.snowy else "snow", CX, cy, Z0 + 6.7, Z0 + 6.84, 1.38, n=20)
    for s in (-1, 1):
        q = [(CX + s * a, cy - s * a, Z0 + b) for a, b in ((0.95, 6.5), (1.65, 6.2), (1.65, 5.3), (0.8, 4.9))]
        for a, b in zip(q, q[1:]):
            k.bar("gold", a, b, 0.34)
    # 並木の芝の区画
    n = 0
    for x0, x1 in ((24.5, 34.0), (36.0, 44.6), (61.0, 69.6), (71.6, 81.1)):
        for y0, y1 in ((86.6, 92.6), (96.4, 102.6)):
            k.box("stone", x0, x1, y0, y1, 0, Z0 + 0.20)
            k.box("lawn", x0 + 0.3, x1 - 0.3, y0 + 0.3, y1 - 0.3, 0, Z0 + 0.26)
            k.cap(x0 + 0.3, x1 - 0.3, y0 + 0.3, y1 - 0.3, Z0 + 0.26, 0.14)
            for j in range(3):
                x = x0 + (x1 - x0) * (j + 0.5) / 3
                k.tree(x, (y0 + y1) / 2 + (0.9 if (j + n) % 2 else -0.9), 6.2 + 0.4 * ((j + n) % 3), 1.8, 920 + n * 3 + j)
            H.flowers(k, "flower" if n % 2 else "flower2", x0 + 0.8, x1 - 0.8, y1 - 1.3, y1 - 0.6)
            n += 1
    # 切符と土産の売店
    for i, (x, y) in enumerate(((31.0, 83.6), (74.6, 83.6))):
        k.box("white_w", x - 2.6, x + 2.6, y - 1.5, y + 1.5, 0, 3.0)
        k.box("seat_a", x - 3.1, x + 3.1, y - 2.0, y + 2.2, 3.0, 3.4)
        k.cap(x - 3.1, x + 3.1, y - 2.0, y + 2.2, 3.4)
        for W in walls(k, (x - 2.6, x + 2.6, y - 1.5, y + 1.5)).values():
            W.box("frame_d", 0.3, W.L - 0.3, 0.0, 0.05, 1.05, 2.5)
            W.box(k.lit("shop_hi", "entrance"), 0.42, W.L - 0.42, 0.0, 0.08, 1.15, 2.4)
            W.box("wood_l", 0.2, W.L - 0.2, 0.0, 0.4, 0.95, 1.07)
    for i, x in enumerate((38.6, 42.0, 45.4, 60.2, 63.6, 67.0)):      # 旗（会社の色ではない、決まった色。動かさない）
        k.rod("stone_d", x, 104.4, 0, Z0 + 0.3, 0.4, n=10)
        k.rod("pole", x, 104.4, Z0 + 0.3, 9.4, 0.13, n=8)
        c = ("red", "yellow", "teal", "orange", "ivory", "green")[i]
        for j in range(3):
            w = 0.72
            q = [(x + 0.13 + w * v, 104.4 + (0.0, 0.26, -0.04, 0.22)[v]) for v in (j, j + 1)]
            k.poly(c, [q[0], q[1], (q[1][0], q[1][1] + 0.1), (q[0][0], q[0][1] + 0.1)], 7.5 - 0.08 * j, 9.2 - 0.08 * j)
    for x, y in ((46.0, 88.0), (59.6, 88.0), (46.0, 101.6), (59.6, 101.6), (22.6, 94.6), (83.0, 94.6)):
        S.lamp(k, x, y, 5.0)
    for x, y, ax in ((40.4, 94.5, "x"), (65.2, 94.5, "x"), (29.2, 94.5, "x"), (76.4, 94.5, "x"), (CX - 6.7, 84.4, "y"), (CX + 6.7, 84.4, "y")):
        S.bench(k, x, y, 2.6, ax)
    # 左の角: 小さな球技の場。右の角: 駐車場
    k.box("court2", 2.0, 21.0, 84.0, 103.6, 0, z)
    k.box("court", 4.0, 19.0, 86.2, 101.4, 0, z + 0.03)
    for q in ((4.0, 19.0, 86.2, 86.45), (4.0, 19.0, 101.15, 101.4), (4.0, 4.25, 86.45, 101.15), (18.75, 19.0, 86.45, 101.15), (4.25, 18.75, 93.7, 93.95), (8.8, 9.05, 86.45, 90.4), (14.0, 14.25, 86.45, 90.4), (9.05, 14.0, 90.15, 90.4),
              (8.8, 9.05, 97.2, 101.15), (14.0, 14.25, 97.2, 101.15), (9.05, 14.0, 97.2, 97.45)):
        k.box("mark", *q, 0, z + 0.06)
    for y, s in ((85.6, 1), (102.0, -1)):
        k.box("rib", 11.35, 11.65, y - 0.15, y + 0.15, 0, 3.3)
        k.box("mark", 10.5, 12.5, *sorted((y + s * 0.12, y + s * 0.4)), 2.7, 4.1)
        k.box("orange", 11.1, 11.9, *sorted((y + s * 0.38, y + s * 1.0)), 2.9, 3.05)
    k.box("lane", 84.6, U - 0.02, 82.6, 103.8, 0, z)
    S.bays(k, 85.2, 7, 2.75, 83.2, 88.2)
    S.bays(k, 85.2, 7, 2.75, 97.8, 102.8)
    for i, c in enumerate((1, 0, None, 3, 2, 5, 4)):
        if c is not None:
            k.car(86.6 + i * 2.75, 85.7, (0, 1 if i % 2 else -1), c, i % 3 == 0)
    for i, c in enumerate((None, 2, 1, 3, None, 1, 0)):
        if c is not None:
            k.car(86.6 + i * 2.75, 100.3, (0, 1 if i % 3 else -1), c, i % 3 == 1)
    for i, x in enumerate((88.0, 94.6, 101.2)):
        k.box("stone", x - 2.2, x + 2.2, 92.0, 94.0, 0, Z0 + 0.22)
        k.box("lawn", x - 1.9, x + 1.9, 92.3, 93.7, 0, Z0 + 0.28)
        k.tree(x, 93.0, 5.8, 1.6, 960 + i)


def back(k):
    """裏と四隅: 搬入の通路・木立・植え込み"""
    k.box("lane", 0.02, U - 0.02, 0.02, 5.2, 0, Z0 + 0.05)
    n = 0
    for x0, x1, y0, y1 in ((1.0, 15.0, 6.4, 19.0), (90.6, 104.6, 6.4, 19.0), (1.0, 7.0, 66.0, 80.6), (98.6, 104.6, 66.0, 80.6)):
        k.box("stone", x0, x1, y0, y1, 0, Z0 + 0.18)
        k.box("lawn", x0 + 0.3, x1 - 0.3, y0 + 0.3, y1 - 0.3, 0, Z0 + 0.24)
        k.cap(x0 + 0.3, x1 - 0.3, y0 + 0.3, y1 - 0.3, Z0 + 0.24, 0.14)
        nx, ny = max(1, int((x1 - x0) / 4.4)), max(1, int((y1 - y0) / 4.6))
        for i in range(nx):
            for j in range(ny):
                x, y = x0 + (x1 - x0) * (i + 0.5) / nx + 0.5 * ((i + j) % 2), y0 + (y1 - y0) * (j + 0.5) / ny
                if math.hypot(x - (CX - 43.6 if x < CX else CX + 43.6), y - (CY - 33.0 if y < CY else CY + 33.0)) < 2.4:
                    continue
                k.tree(x, y, 6.0 + 0.5 * ((i * 2 + j) % 3), 1.8, 970 + n)
                n += 1
    for i, (x, c, w) in enumerate(((22.0, 1, True), (30.0, 3, False), (68.0, 2, False), (84.0, 1, True))):
        k.car(x, 2.6, (1 if i % 2 else -1, 0), c, w)
    H.bins(k, 44.0, 6.4, 3)
    k.hedge(20.0, 36.0, 5.8, 6.9, 0.95, 990)
    k.hedge(56.0, 84.0, 5.8, 6.9, 0.95, 991)
