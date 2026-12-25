"""競技場（4×4 の観光地。#1113・#1093）の Blender モデル。芝と赤い走路を 2 段の客席が囲み、奥の客席に白い膜の屋根が掛かる。MIT License。

向き（配置 0〜3）ごとに形を変え、どの向きでも芝と走路が見えるようにする。座標は「手前が +y、奥が −y」にそろえてあり、
配置 0・2 はそのまま（手前の長い辺が画面の左下）、配置 1・3 は 90 度回す（右下）。高い客席・屋根・得点板はいつも画面の奥、低い客席と門はいつも手前。
- 広場の向き（配置 0・1）: 手前に並木の広場・優勝杯の像・球技の場・駐車場
- 街路の向き（配置 2・3）: 手前に並木の歩道とバスの乗り場、奥に駐車場と木立
走路と芝は、敷地（105.6m 四方）に入るように実物の 6 割ほどに縮めた。部品と座標は parts_attraction.py。案は docs/records/2026-12-24_town-shapes-ideas.md の E。
変種は `<配置>_<季節>`。夜の灯りは、灯りの印の付いた材質（common.light_mat）から run.py が `<変種>_light.png` に書く。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_attraction as S  # noqa: E402
from parts_attraction import F, H, Z0, TILE, pick, spread, storefront, walls  # noqa: E402

VARIANTS = tuple(f"{d}_{s}" for d in range(4) for s in ("summer", "winter"))
N = 4                                      # 敷地の一辺（タイル）
CELL, ORIGIN_Y = 1024, 640
TILES = (N * TILE / 2, N * TILE / 2, N, N)

U = N * TILE
CX, SL = U / 2, 16.0                       # 走路の中心の x・直線の半分
R0, R1, R2 = 16.6, 22.8, 23.8              # 走路の内・外、客席の前
STEP, Z1, RL = 1.06, 1.30, 0.56            # 客席の段の奥行き・1 段目の高さ・下の段の上がり
LOWER, NEAR, FAR = 6, 7, 13                # 下の客席の段の数・手前と奥の全部の段の数
GAP = 0.35                                 # 上下の客席の境の壁の厚さ
NS, NA = 12, 36                            # 走路のまわりを割る数（直線・半円）
NU = 2 * (NS + NA)
MID, HALF, BAYS = NS + NA + NS / 2, 21.5, 14   # 屋根の真ん中・半分の長さ（区間の数）・張り間の数


# ---------- 走路のまわりの座標 ----------
class Bowl:
    """走路のまわりの位置 u（0〜NU。手前の直線 → 右の半円 → 奥の直線 → 左の半円）と、走路の中心の線からの距離 r で場所を決める"""

    def __init__(self, cy, end):
        self.cy, self.end = cy, end            # end: 画面の奥に来る端（+x が 1、−x が −1）

    def faces(self, u):
        """位置 u の客席の座る面が、画面のこちらを向くか"""
        _, _, dx, dy = self.ray(u)
        return dy - self.end * dx < 0.15

    def ray(self, u):
        """(基点 x, 基点 y, 外への向き x, y)"""
        u %= NU
        if u < NS:
            return CX - SL + 2 * SL * u / NS, self.cy, 0.0, 1.0
        if u < NS + NA:
            t = math.pi / 2 - math.pi * (u - NS) / NA
            return CX + SL, self.cy, math.cos(t), math.sin(t)
        if u < 2 * NS + NA:
            return CX + SL - 2 * SL * (u - NS - NA) / NS, self.cy, 0.0, -1.0
        t = -math.pi / 2 - math.pi * (u - 2 * NS - NA) / NA
        return CX - SL, self.cy, math.cos(t), math.sin(t)

    def at(self, u, r):
        x, y, dx, dy = self.ray(u)
        return x + dx * r, y + dy * r

    def du(self, u, r, w):
        """位置 u・距離 r の所の、長さ w m に当たる u の幅"""
        u %= NU
        straight = u < NS or NS + NA <= u < 2 * NS + NA
        return w * NS / (2 * SL) if straight else w * NA / (math.pi * r)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def far(b, u):
    """奥らしさ（手前 0 → 奥 1）"""
    return smooth((0.10 - b.ray(u)[3]) / 0.95)


def rin(b, u):
    """客席の一番上の縁の距離"""
    return R2 + GAP + STEP * (NEAR + (FAR - NEAR) * far(b, u))


def split(b, u):
    """上下の客席の境の、壁の高さ（ガラスの部屋が入る）"""
    return 2.6 * smooth((far(b, u) - 0.10) / 0.75)


def slope_z(b, u, r):
    """上の客席の面の高さ"""
    return Z1 + RL * LOWER + split(b, u) + (RL + 0.20 * far(b, u)) * ((r - R2 - GAP) / STEP - LOWER)


def rim_z(b, u):
    return slope_z(b, u, rin(b, u))


def row(b, u, j):
    """段 j の (前の縁の距離, 高さ)"""
    if j < LOWER:
        return R2 + STEP * j, Z1 + RL * j
    r = R2 + GAP + STEP * j
    return r, slope_z(b, u, r)


def wedge(k, b, mt, u0, u1, a, c, zb=0.0):
    """区間 u0〜u1 の輪の切れ端。a・c は両端の (内の距離, 外の距離, 内の高さ, 外の高さ)。底は zb"""
    q = [b.at(u0, a[0]), b.at(u1, c[0]), b.at(u1, c[1]), b.at(u0, a[1])]
    k.convex(mt, [(x, y, zb) for x, y in q] + [(*q[0], a[2]), (*q[1], c[2]), (*q[2], c[3]), (*q[3], a[3])], S.QUADS)


def band(k, b, mt, u0, u1, r0, r1, z0, z1):
    wedge(k, b, mt, u0, u1, (r0, r1, z1, z1), (r0, r1, z1, z1), z0)


def surface(k, mt, grid, name="skin"):
    """点の格子（行 × 列）を、なめらかな 1 枚の面にする"""
    v = [S.G(*p) for line in grid for p in line]
    n = len(grid[0])
    f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(grid) - 1) for j in range(n - 1)]
    o = F.mesh_obj(f"{name}_{mt}", v, f, k.m[mt], k.P)
    for p in o.data.polygons:
        p.use_smooth = True


def tube(k, mt, pts, r, r1=None, n=8):
    """点の並びを通る、なめらかな丸い管（端の太さは r → r1）"""
    from mathutils import Vector
    q = [Vector(p) for p in pts]
    r1 = r if r1 is None else r1
    grid = []
    for i, p in enumerate(q):
        d = (q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)]).normalized()
        side = d.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
        up = side.cross(d).normalized()
        w = r + (r1 - r) * i / (len(q) - 1)
        grid.append([tuple(p + (side * math.cos(t) + up * math.sin(t)) * w) for t in (2 * math.pi * j / n for j in range(n + 1))])
    surface(k, mt, grid, "tube")


# ---------- 材質 ----------
def extra(m, add):
    for i, c in enumerate(((0.070, 0.172, 0.036), (0.084, 0.196, 0.043), (0.104, 0.226, 0.052), (0.122, 0.252, 0.060))):   # 刈り込みの市松
        add(f"turf{i}", c, rough=0.95, spec=0.08, noise=(1.8, 0.05), bump=(14, 0.3))
    add("track", (0.455, 0.125, 0.074), rough=0.9, spec=0.12, noise=(2.2, 0.05), noise2=(0.2, 0.05, 0.35, 0.65))
    add("track_d", (0.330, 0.092, 0.060), rough=0.9, spec=0.12, noise=(2.2, 0.05), noise2=(0.2, 0.05, 0.35, 0.65))
    add("mark", (0.76, 0.76, 0.72), rough=0.8, spec=0.15)
    add("seat_a", (0.032, 0.128, 0.290), rough=0.6, spec=0.3)
    add("seat_b", (0.060, 0.225, 0.420), rough=0.6, spec=0.3)
    add("seat_c", (0.70, 0.71, 0.69), rough=0.6, spec=0.3)
    add("seat_d", (0.190, 0.420, 0.580), rough=0.6, spec=0.3)
    add("stair", (0.56, 0.55, 0.51), rough=0.9, spec=0.12)
    add("clad", (0.62, 0.63, 0.61), rough=0.7, spec=0.25, noise=(1.5, 0.03))
    add("membrane", (0.80, 0.81, 0.79), rough=0.75, spec=0.2, noise=(0.5, 0.02))
    add("lining", (0.42, 0.45, 0.47), rough=0.9, spec=0.1)
    add("rib", (0.36, 0.38, 0.39), rough=0.5, spec=0.35)
    add("gold", (0.62, 0.41, 0.09), rough=0.35, spec=0.6)
    add("court", (0.075, 0.225, 0.330), rough=0.9, spec=0.12, noise=(2, 0.05))
    add("court2", (0.105, 0.290, 0.200), rough=0.9, spec=0.12, noise=(2, 0.05))
    add("sandpit", (0.60, 0.49, 0.31), rough=0.95, spec=0.1, noise=(2, 0.08))
    add("lens", (0.60, 0.61, 0.59), rough=0.3, spec=0.5)
    add("portal", (0.062, 0.068, 0.074), rough=0.9, spec=0.1)
    add("digit", (0.58, 0.42, 0.13), rough=0.6, spec=0.2)


def snow_mats(k):
    """冬: 上を向く面に雪を混ぜる。芝は除雪して緑のまま（縁に少し残す）、走路は半分ほど出す"""
    m = k.m
    for key, amt in (("seat_a", 0.85), ("seat_b", 0.85), ("seat_c", 0.9), ("seat_d", 0.85), ("stair", 0.8), ("clad", 0.8), ("membrane", 0.95), ("rib", 0.8), ("gold", 0.7),
                     ("sandpit", 0.95), ("court", 0.95), ("court2", 0.95)):
        F.snowy(m[key], k.P, amt)
    for i in range(4):                                   # 芝は霜の白みだけ
        F.snowy(m[f"turf{i}"], k.P, 0.16, scale=0.5, bare=0.8)
    for key in ("track", "track_d"):
        F.snowy(m[key], k.P, 0.70, scale=0.30, bare=0.95, band=(0.46, 0.66))


def build(variant):
    layout, season = variant.split("_")
    layout = int(layout)
    k = S.begin("stadium", N, layout % 2, season == "winter", extra)
    street = layout >= 2
    end = 1 if layout % 2 else -1          # 画面の奥に来る端（+x か −x）
    b = Bowl(55.2 if street else 46.0, end)
    if k.snowy:
        snow_mats(k)
    k.box("clearA", 0.0, U, 0.0, U, 0, Z0)
    ring_path(k, b)
    field(k, b)
    stands(k, b)
    roof(k, b)
    gate(k, b, 5.6 if street else 8.0)
    board(k, b, end)
    towers(k, b, end, street)
    (street_side if street else plaza)(k, b, end)
    k.flush()
    return k.P


def ring_path(k, b):
    """競技場のまわりの明るい輪の舗装と、赤茶の縁取り。敷地の端で切る"""
    for i in range(NU):
        ends = []
        for u in (i, i + 1):
            x, y, dx, dy = b.ray(u)
            m = min(((U - 0.02 if d > 0 else 0.02) - c) / d for c, d in ((x, dx), (y, dy)) if abs(d) > 1e-6)
            r = rin(b, u) + 1.2
            ends.append((r, min(r + 4.5, m), min(r + 5.3, m)))
        (a0, a1, a2), (c0, c1, c2) = ends
        wedge(k, b, "clearB", i, i + 1, (a0, a1, Z0 + 0.03, Z0 + 0.03), (c0, c1, Z0 + 0.03, Z0 + 0.03))
        if min(a2 - a1, c2 - c1) > 0.05:
            wedge(k, b, "clearC", i, i + 1, (a1, a2, Z0 + 0.04, Z0 + 0.04), (c1, c2, Z0 + 0.04, Z0 + 0.04))


# ---------- 芝と走路 ----------
def field(k, b):
    z, cy = Z0 + 0.10, b.cy
    for i in range(NU):
        band(k, b, "track", i, i + 1, R0 - 0.02, R1, 0, z)
        band(k, b, "track_d", i, i + 1, R1, R2 + 0.1, 0, z - 0.01)
        for j in range(6):
            r = R0 + 0.12 + (R1 - R0 - 0.24) * j / 5
            band(k, b, "mark", i, i + 1, r - 0.10, r + 0.10, z - 0.05, z + 0.025)
    k.box("track_d", CX - SL, CX + SL, cy - R0, cy + R0, 0, z - 0.02)
    for u0 in (NS, 2 * NS + NA):                         # 両端の半円
        k.poly("track_d", [b.at(u0 + i, R0) if i < NA else b.at(u0 + NA - 1e-6, R0) for i in range(NA + 1)], 0, z - 0.02)
    k.box("mark", CX + 13.6, CX + 14.0, cy + R0 + 0.3, cy + R1 - 0.3, 0, z + 0.03)                       # 決勝線と、出発の線
    for j in range(5):
        r = R0 + 0.12 + (R1 - R0 - 0.24) * (j + 0.5) / 5
        k.box("mark", CX - 14.4 + 2.0 * j, CX - 14.1 + 2.0 * j, cy - r - 0.5, cy - r + 0.5, 0, z + 0.03)
    X, Y = 24.0, 13.4
    ex, ey, nx, ny = X + 1.4, Y + 1.3, 12, 4
    for i in range(nx):                                  # 刈り込みの市松（縦の縞を強く、横の縞を弱く）
        for j in range(ny):
            k.box(k.lit(f"turf{2 * (i % 2) + j % 2}", "floor"), CX - ex + 2 * ex * i / nx, CX - ex + 2 * ex * (i + 1) / nx, cy - ey + 2 * ey * j / ny, cy - ey + 2 * ey * (j + 1) / ny, 0, z + 0.04)
    if k.snowy:                                          # 除けた雪を、芝の外に低く寄せてある
        for i in range(17):
            for s in (-1, 1):
                x = CX - 24.0 + 3.0 * i
                w, h = 1.75 + 0.006 * pick(i, s), 0.28 + 0.003 * pick(i, s + 5)
                y = cy + s * (ey + 0.75)
                k.frustum("snow", (x - w, x + w, y - 0.52, y + 0.52), 0, (x - w * 0.8, x + w * 0.8, y - 0.2, y + 0.2), z + h)
    w, t = 0.12, z + 0.075
    white = k.lit("mark", "floor")

    def line(x0, x1, y0, y1):
        k.box(white, CX + x0 - w, CX + x1 + w, cy + y0 - w, cy + y1 + w, z, t)
    for y in (-Y, Y):
        line(-X, X, y, y)
    for x in (-X, 0, X):
        line(x, x, -Y + 2 * w, Y - 2 * w)
    for s in (-1, 1):
        for d, h in ((7.6, 7.6), (2.8, 3.6)):
            p, q = sorted((s * X, s * (X - d)))
            for y in (-h, h):
                line(p + 2 * w, q - 2 * w, y, y)
            line(s * (X - d), s * (X - d), -h, h)
        gx = CX + s * X                                  # ゴール
        for y in (-1.9, 1.9):
            k.box("mark", gx - 0.13, gx + 0.13, cy + y - 0.13, cy + y + 0.13, z, z + 2.0)
        k.box("mark", gx - 0.13, gx + 0.13, cy - 2.03, cy + 2.03, z + 2.0, z + 2.26)
        back = gx + s * 1.5                              # 網は面を張らず、後ろの下の棒と支えの枠だけにする（面にすると白い箱に見える）
        k.box("alu", back - 0.09, back + 0.09, cy - 1.99, cy + 1.99, z, z + 0.18)
        for y in (-1.9, 1.9):
            k.box("alu", *sorted((gx + s * 0.13, back - s * 0.09)), cy + y - 0.08, cy + y + 0.08, z, z + 0.14)
            tube(k, "alu", [(gx + s * 0.1, cy + y, z + 2.1), (back, cy + y, z + 0.15)], 0.08, n=6)
    for i in range(32):                                  # 中央の円
        p, q = (2 * math.pi * v / 32 for v in (i, i + 1))
        k.poly(white, [(CX + r * math.cos(v), cy + r * math.sin(v)) for r, v in ((4.0, p), (4.0, q), (4.26, q), (4.26, p))], z, t + 0.004)
    # 両端の跳躍と投てきの場: 砂場と助走路、青い敷物、投てきの囲い
    k.box("sandpit", CX + 28.6, CX + 31.4, cy - 9.5, cy - 3.5, 0, z + 0.05)
    k.box("track", CX + 29.4, CX + 30.6, cy - 3.3, cy + 9.6, 0, z + 0.02)
    k.box("mark", CX + 29.4, CX + 30.6, cy - 2.9, cy - 2.5, 0, z + 0.045)
    k.box("seat_b", CX - 31.6, CX - 28.8, cy - 2.6, cy + 2.6, 0, z + 0.75)
    k.cap(CX - 31.6, CX - 28.8, cy - 2.6, cy + 2.6, z + 0.75)
    k.rod("clearB", CX - 30.0, cy + 8.0, 0, z + 0.03, 1.5, n=24)
    # 直線の脇の、屋根付きの控えの席（奥）
    for x in (CX - 9.0, CX + 3.4):
        k.box("teal", x, x + 5.6, cy - 16.4, cy - 15.4, z, z + 1.6)
        k.box("mark", x - 0.1, x + 5.7, cy - 16.5, cy - 14.9, z + 1.6, z + 1.8)
        k.cap(x - 0.1, x + 5.7, cy - 16.5, cy - 14.9, z + 1.8)


# ---------- 客席 ----------
def seat_colour(i, j):
    if j in (0, LOWER):
        return "seat_c"
    if j < LOWER:
        return "seat_b" if (i // 6) % 2 else "seat_a"
    return "seat_a" if (i // 6) % 2 else "seat_b"                    # 上の客席は、通路で分かれた塊ごとに濃淡を替える


def tread(k, b, i, j):
    """区間 i の段 j（床と座席）。上の縁（rin）で切る"""
    u0, u1 = float(i), float(i + 1)
    ra, rc = row(b, u0, j)[0], row(b, u1, j)[0]
    if j >= NEAR:                                        # 上の縁と交わる所を探す
        ins = [rin(b, u) - ra for u in (u0, u1)]
        if max(ins) < 0.12:
            return
        if min(ins) < 0.12:
            lo, hi = (u0, u1) if ins[0] < ins[1] else (u1, u0)
            for _ in range(20):
                c = (lo + hi) / 2
                lo, hi = (c, hi) if rin(b, c) - ra < 0.12 else (lo, c)
            u0, u1 = (hi, u1) if ins[0] < ins[1] else (u0, hi)
    if u1 - u0 < 0.04:
        return
    out = [min(ra + STEP, rin(b, u)) if j >= LOWER else ra + STEP for u in (u0, u1)]
    z = [row(b, u, j)[1] for u in (u0, u1)]
    wedge(k, b, "concrete_l", u0, u1, (ra, out[0] + 0.02, z[0], z[0]), (rc, out[1] + 0.02, z[1], z[1]))
    a0, a1 = u0, u1                                      # 6 区間ごとに、幅 1.4m の階段の通路
    w = b.du(i + 0.5, ra, 0.7)
    seen = b.faces(i + 0.5)                      # 裏から見える手前の客席は、通路で切らない（切ると縁が点の並びに見える）
    if i % 6 == 0 and u0 == i and seen:
        a0 = u0 + w
        wedge(k, b, "stair", u0, a0, (ra + 0.5, out[0], z[0] + 0.26, z[0] + 0.26), (ra + 0.5, out[0], z[0] + 0.26, z[0] + 0.26), z[0] - 0.1)
    if i % 6 == 5 and u1 == i + 1 and seen:
        a1 = u1 - w
        wedge(k, b, "stair", a1, u1, (ra + 0.5, out[1], z[1] + 0.26, z[1] + 0.26), (ra + 0.5, out[1], z[1] + 0.26, z[1] + 0.26), z[1] - 0.1)
    if min(out) - ra < 0.6 or a1 - a0 < 0.05:
        return
    f = [min(ra + STEP * 0.98, o - 0.02) for o in out]
    wedge(k, b, seat_colour(i, j), a0, a1, (ra + STEP * 0.36, f[0], z[0] + 0.44, z[0] + 0.44), (rc + STEP * 0.36, f[1], z[1] + 0.44, z[1] + 0.44), min(z) - 0.02)


ADS = ("navy", "ivory", "teal", "navy", "orange", "ivory", "green", "navy")


def stands(k, b):
    for i in range(NU):
        band(k, b, "concrete_l", i, i + 1, R2 - 0.35, R2 + 0.02, 0, Z1 + 0.06)
        band(k, b, ADS[(i // 2) % len(ADS)], i + 0.02, i + 0.98, R2 - 0.42, R2 - 0.33, 0.35, Z1 - 0.10)    # 前の壁の広告の板（字は無い）
        for j in range(FAR):
            tread(k, b, i, j)
        u = (float(i), float(i + 1))
        ze = Z1 + RL * LOWER
        s = [split(b, v) for v in u]
        rb = R2 + STEP * LOWER
        wedge(k, b, "concrete_l", *u, (rb, rb + GAP + 0.02, ze + s[0] + 0.02, ze + s[0] + 0.02), (rb, rb + GAP + 0.02, ze + s[1] + 0.02, ze + s[1] + 0.02))
        if min(s) > 0.25:                                # 上下の客席の境: ガラスの部屋の帯と、その上の青い帯
            t = [ze + v - 0.62 * v / 2.6 for v in s]
            wedge(k, b, "seat_a", *u, (rb - 0.34, rb + 0.02, ze + s[0] + 0.10, ze + s[0] + 0.10), (rb - 0.34, rb + 0.02, ze + s[1] + 0.10, ze + s[1] + 0.10), min(t))
            if min(s) > 1.0:
                wedge(k, b, k.lit("shop_lo", "warm"), *u, (rb - 0.10, rb + 0.02, t[0] - 0.02, t[0] - 0.02), (rb - 0.10, rb + 0.02, t[1] - 0.02, t[1] - 0.02), ze + 0.35)
                for v in (0.0, 0.5):
                    w = b.du(i + v, rb, 0.07)
                    h = Z1 + RL * LOWER + split(b, i + v) * 0.78
                    band(k, b, "white", i + v - w, i + v + w, rb - 0.16, rb, ze + 0.30, h)
        ri = [rin(b, v) for v in u]
        zr = [rim_z(b, v) for v in u]
        wedge(k, b, "concrete_l", *u, (ri[0], ri[0] + 1.5, zr[0], zr[0]), (ri[1], ri[1] + 1.5, zr[1], zr[1]))
        wedge(k, b, "white", *u, (ri[0] + 1.12, ri[0] + 1.68, zr[0] + 0.85, zr[0] + 0.85), (ri[1] + 1.12, ri[1] + 1.68, zr[1] + 0.85, zr[1] + 0.85), min(zr) - 0.65)    # 縁の白い帯
        if k.snowy:
            wedge(k, b, "snow", *u, (ri[0] + 0.05, ri[0] + 1.08, zr[0] + 0.14, zr[0] + 0.14), (ri[1] + 0.05, ri[1] + 1.08, zr[1] + 0.14, zr[1] + 0.14), min(zr) - 0.05)
            wedge(k, b, "snow", *u, (ri[0] + 1.17, ri[0] + 1.63, zr[0] + 0.97, zr[0] + 0.97), (ri[1] + 1.17, ri[1] + 1.63, zr[1] + 0.97, zr[1] + 0.97), min(zr) + 0.7)
        facade(k, S.Wall(k, b.at(i, ri[0] + 1.5), b.at(i + 1 - 1e-9, ri[1] + 1.5)), i, min(zr) - 0.65)
        if i % 2 == 0:
            fin(k, b, i, ri[0] + 1.5, zr[0] + 0.45)
        if i % 6 == 3 and far(b, i) > 0.02 and b.faces(i):
            vomitory(k, b, i)


def spoke(b, u, r, w):
    """位置 u の、外へ向く線の上の座標 (外への距離, 横の距離) → (x, y)"""
    x, y, dx, dy = b.ray(u)
    return lambda p, q: (x + dx * (r + p) - dy * q * w, y + dy * (r + p) + dx * q * w)


def fin(k, b, u, r, z):
    """外の柱（下ほど外へ張り出す、白い板）"""
    p = spoke(b, u, r, 0.27)
    k.poly("white", [p(-0.3, -1), p(-0.3, 1), p(2.1, 1), p(2.1, -1)], 0, z, [p(-0.3, -1), p(-0.3, 1), p(0.55, 1), p(0.55, -1)])


def vomitory(k, b, u):
    """客席の中の出入口（白い枠の中が暗い口。夜は中が薄く灯る）"""
    j = 2
    r, z = row(b, u, j)
    p = spoke(b, u, r, 1.0)
    d = STEP * 2.9

    def slab(mt, p0, p1, q0, q1, z0, z1):
        k.poly(mt, [p(p0, q0), p(p0, q1), p(p1, q1), p(p1, q0)], z0, z1)
    slab("concrete_l", -0.10, d, -1.30, 1.30, 0, z + 1.80)
    slab("stair", -0.16, 0.10, -1.36, 1.36, z + 1.62, z + 1.92)
    slab(k.lit("portal", "warm_dim"), -0.16, 0.0, -1.02, 1.02, z + 0.02, z + 1.60)
    if k.snowy:
        slab("snow", 0.12, d - 0.1, -1.2, 1.2, z + 1.75, z + 1.93)


def facade(k, W, i, zt):
    """外の壁: 1 階は店・切符の窓口・入口、上は横の窓の帯と明るい板"""
    L = W.L
    p, q = (0.34, L - 0.10) if i % 2 == 0 else (0.10, L - 0.34)      # 柱のある側を空ける
    r = pick(i, 77)
    if i % 8 in (2, 3):                                  # 入口（2 区間の幅）
        W.box("frame_d", p, q, 0.0, 0.05, Z0, 3.3)
        W.box(k.lit("shop_hi", "entrance"), p + 0.10, q - 0.10, 0.0, 0.09, Z0 + 0.1, 3.1)
        W.box("frame_d", L / 2 - 0.07, L / 2 + 0.07, 0.0, 0.14, Z0, 3.2)
        W.box("orange", 0.0, L, 0.0, 1.3, 3.3, 3.62)
        W.cap(0.0, L, 0.05, 1.3, 3.62, 0.12, 0.0)
    else:
        W.box("frame_d", p, q, 0.0, 0.05, 0.75, 3.2)
        W.box(k.lit("shop_lo" if r % 2 else "shop_hi", "warm_dim"), p + 0.10, q - 0.10, 0.0, 0.09, 0.85, 3.1)
        W.box("frame_d", L / 2 - 0.06, L / 2 + 0.06, 0.0, 0.12, 0.75, 3.2)
    z = 3.75
    W.box("seat_b", 0.0, L, 0.0, 0.10, z, min(z + 0.6, zt - 0.02))
    z = 4.75
    while z + 1.5 < zt:
        W.box("frame_d", p, q, 0.0, 0.05, z, z + 1.25)
        W.box(f"g{pick(i, int(z)) % 3}", p + 0.1, q - 0.1, 0.0, 0.08, z + 0.1, z + 1.15)
        W.box("clad", 0.0, L, 0.0, 0.14, z + 1.35, min(z + 2.3, zt - 0.02))
        z += 2.5


# ---------- 膜の屋根 ----------
def roof(k, b):
    """奥の客席に掛かる三日月形の白い膜。肋の間で膜がたるみ、前の縁は弓形。前の縁に照明の列"""
    def edge(u):
        """(前の距離, 後ろの距離, 前の高さ, 後ろの高さ, 0〜1 の張り出し)"""
        f = min(1.0, abs(u - MID) / HALF)
        g = max(0.0, 1 - f * f) ** 0.60
        out = rin(b, u) + 1.5 + 0.9
        return out - 1.6 - 12.8 * g, out, 9.2 + 11.0 * g, 10.4 + 13.2 * g, g

    def p(u, v, sag=0.0, lift=0.0):
        """位置 u・前 0〜後ろ 1 の v の、膜の点。sag: 肋からの離れ（0〜1）"""
        r0, r1, z0, z1, g = edge(u)
        r0 += 1.5 * sag * g
        x, y = b.at(u, r0 + (r1 - r0) * v)
        return x, y, z0 + (z1 - z0) * v + (1.5 * g + 0.15) * math.sin(math.pi * v) * (1 - 0.35 * v) - 1.05 * math.sqrt(g) * sag * (0.55 + 0.45 * math.sin(math.pi * v)) + lift
    w = 2 * HALF / BAYS
    ns, nv = 8, 10
    for i in range(BAYS):
        a = MID - HALF + w * i
        us = [(a + w * s / ns, math.sin(math.pi * s / ns)) for s in range(ns + 1)]
        surface(k, "membrane", [[p(u, v / nv, q) for v in range(nv + 1)] for u, q in us], "roof")
        surface(k, "lining", [[p(u, v / nv, q, -0.28) for v in range(nv + 1)] for u, q in us], "roof")
        tube(k, "white", [p(u, 0.0, q, -0.12) for u, q in us], 0.24)
        tube(k, "white", [p(u, 1.0, q, -0.12) for u, q in us], 0.26)
    for i in range(BAYS + 1):
        u = MID - HALF + w * i
        g = edge(u)[4]
        if g > 0.05:
            tube(k, "rib", [p(u, v / nv, 0.0, 0.05) for v in range(nv + 1)], 0.21)
        if i % 2 and g > 0.05:                           # 外の柱と吊り材
            r1, z1 = edge(u)[1], edge(u)[3]
            q = spoke(b, u, r1, 1.0)
            top = (*q(1.5, 0), z1 + 2.2 + 4.0 * g)
            tube(k, "white", [(*q(0.5, 0), 0.0), (*q(0.9, 0), z1 * 0.6), top], 0.46, 0.26, 10)
            for v in (0.04, 0.50):
                tube(k, "rib", [(top[0], top[1], top[2] - 0.3), p(u, v, 0.0, 0.2)], 0.12, n=6)
    # 前の縁の照明: 暗い桁に、灯具を並べる
    for i in range(2, BAYS - 2):
        for h in range(2):
            u0, u1 = (MID - HALF + w * (i + 0.5 * h), MID - HALF + w * (i + 0.5 * h + 0.5))
            A, B = p(u0, 0.0, 0.0, -0.85), p(u1, 0.0, 0.0, -0.85)
            k.bar("frame_d", A, B, 0.34, 0.75)
            W = S.Wall(k, B[:2], A[:2])                  # 芝の側へ向く面
            for c in range(3):
                t = (c + 0.5) / 3
                z = B[2] + (A[2] - B[2]) * t
                W.box(k.lit("lens", "lamp_head"), W.L * t - 0.40, W.L * t + 0.40, 0.1, 0.30, z - 0.27, z + 0.27)


# ---------- 門 ----------
def gate(k, b, wing):
    """手前の門: 弓形の白い屋根を掛けた入口の間と、両脇の店（幅 wing）"""
    yb = b.cy + rin(b, NS / 2) + 1.3
    yf = yb + 4.6
    R, zs, rise = 5.2, 3.3, 0.84
    x0, x1 = CX - R - wing, CX + R + wing
    k.box("white_w", x0, x1, yb, yf, 0, 4.7)
    S.parapet(k, (x0, x1, yb, yf), 4.7, 0.5, "white_w", "white")
    ws = walls(k, (x0, x1, yb, yf))
    for u0, u1, sd in ((0.4, wing - 0.5, 1), (wing + 2 * R + 0.5, 2 * wing + 2 * R - 0.4, 2)):
        storefront(ws["+y"], u0, u1, Z0 + 0.05, 3.3, "frame_d", max(3, round(wing / 2)), ((u0 + u1) / 2,), seed=900 + sd)
        S.awning(ws["+y"], u0, u1, 3.75, 1.4, 0.5, "seat_b", "ivory", 1.0)
    for side in ("+x", "-x"):
        W = ws[side]
        W.box("frame_d", 0.8, 3.8, 0.0, 0.05, 1.1, 3.2)
        W.box(k.lit("shop_lo", "warm_dim"), 0.95, 3.65, 0.0, 0.09, 1.25, 3.05)
        W.box("frame_d", 2.22, 2.38, 0.0, 0.12, 1.1, 3.2)
    for x in (x0 + wing * 0.5, x1 - wing * 0.5):
        H.hvac(k, x - 1.5, x + 1.5, yb + 1.5, yb + 3.3, 4.74, 5.9, 2)
    # 弓形の屋根（白い膜の屋根と同じ言葉）
    ya, yo = yb - 0.6, yf + 1.5
    n = 20

    def arc(r, t):
        return CX + r * math.cos(t), zs + r * rise * math.sin(t)
    k.box("white_w", CX - R + 0.1, CX + R - 0.1, yb, yf - 0.02, 0, zs + 0.1)
    ang = [math.pi * i / n for i in range(n + 1)]
    ys = [ya + (yo - ya) * i / 6 for i in range(7)]
    surface(k, "membrane", [[(arc(R, t)[0], y, arc(R, t)[1]) for t in ang] for y in ys], "vault")
    surface(k, "lining", [[(arc(R - 0.25, t)[0], y, arc(R - 0.25, t)[1]) for t in ang] for y in ys], "vault")
    for y in ys[1:-1]:
        tube(k, "rib", [(arc(R + 0.03, t)[0], y, arc(R + 0.03, t)[1]) for t in ang], 0.11, n=6)
    for t0, t1 in zip(ang, ang[1:]):                     # 前の縁の太い輪
        q = [arc(r, t) for r, t in ((R - 0.55, t0), (R - 0.55, t1), (R + 0.16, t1), (R + 0.16, t0))]
        k.convex("seat_b", [(x, y, z) for y in (yo - 0.3, yo + 0.12) for x, z in q], S.QUADS)
    for s in (-1, 1):
        x = CX + s * (R - 0.2)
        k.box("white", x - 0.36, x + 0.36, yo - 0.32, yo + 0.10, 0, zs)
    W = S.Wall(k, (CX - R, yf), (CX + R, yf))
    for mt, r, d in (("frame_d", R - 0.35, 0.13), (k.lit("shop_hi", "entrance"), R - 0.55, 0.17)):
        W.prism(mt, [(R + r, Z0), *((R + r * math.cos(t), zs + r * rise * math.sin(t)) for t in ang), (R - r, Z0)], -0.05, d)
    for u in (-3.3, -2.0, -0.7, 0.7, 2.0, 3.3):
        W.box("frame_d", R + u - 0.08, R + u + 0.08, 0.0, 0.26, Z0, zs + rise * math.sqrt((R - 0.55) ** 2 - u * u) - 0.05)
    W.box("frame_d", 0.8, 2 * R - 0.8, 0.0, 0.29, 2.75, 2.95)
    W.box("seat_a", 1.3, 2 * R - 1.3, 0.0, 0.62, 3.55, 4.75)                                              # 看板の帯（字は無い。丸い印だけ）
    W.box("seat_c", R - 1.3, R + 3.0, 0.4, 0.68, 3.90, 4.40)
    for mt, r, d in (("seat_c", 0.50, 0.70), ("orange", 0.30, 0.74)):
        W.prism(mt, [(R - 2.5 + r * math.cos(math.pi * j / 8), 4.15 + r * math.sin(math.pi * j / 8)) for j in range(16)], 0.4, d)
    k.box("stone_s", CX - 4.8, CX + 4.8, yf, yo + 1.2, 0, Z0 + 0.16)


# ---------- 得点板・照明の塔 ----------
def board(k, b, end):
    """得点の掲示板。画面の奥に来る端に 1 つだけ立て、芝へ向ける（手前の端に立てると、走路と芝を隠す）"""
    u = 25.5 if end > 0 else 2 * MID - 25.5
    u %= NU
    r, z = rin(b, u) + 0.6, rim_z(b, u)
    q = spoke(b, u, r, 1.0)
    for s in (-5.2, 0.0, 5.2):
        k.poly("rib", [q(-0.3, s - 0.3), q(-0.3, s + 0.3), q(0.3, s + 0.3), q(0.3, s - 0.3)], z - 0.2, z + 3.0)

    def slab(mt, p0, p1, q0, q1, z0, z1):
        k.poly(mt, [q(p0, q0), q(p0, q1), q(p1, q1), q(p1, q0)], z + z0, z + z1)
    slab("clad", -0.2, 0.6, -7.6, 7.6, 2.0, 9.2)
    slab("seat_b", -0.5, 0.75, -7.9, 7.9, 9.2, 10.0)
    slab("navy", -0.42, -0.1, -7.2, 7.2, 2.4, 8.9)
    if k.snowy:
        slab("snow", -0.45, 0.7, -7.8, 7.8, 9.95, 10.2)
    sg = -1 if end > 0 else 1
    face = [(u0 * sg, w * sg, zz, h, mt) for u0, w, zz, h, mt in (
        (-6.4, 4.6, 7.4, 0.8, "seat_c"), (1.8, 4.6, 7.4, 0.8, "seat_c"),
        (-5.9, 1.4, 4.0, 2.7, "digit"), (-3.7, 1.4, 4.0, 2.7, "digit"), (2.3, 1.4, 4.0, 2.7, "digit"), (4.5, 1.4, 4.0, 2.7, "digit"),
        (-0.4, 0.8, 4.5, 0.6, "orange"), (-0.4, 0.8, 5.7, 0.6, "orange"), (-6.4, 12.8, 2.8, 0.5, "seat_d"))]
    for u0, w, zz, h, mt in face:
        slab(k.lit(mt, "warm") if mt == "digit" else mt, -0.52, -0.2, *sorted((u0, u0 + w)), zz, zz + h)


def towers(k, b, end, street):
    """四隅の照明の塔（灯具は芝へ向く）。手前の隅の塔は、敷地の角へ寄せて低くし、芝に重ねない"""
    for sx in (-1, 1):
        for sy in (-1, 1):
            near = sx == -end and sy > 0
            if near:
                x, y, h = CX + sx * 49.6, U - 3.0, 20.0
            else:
                x, y, h = CX + sx * 45.6, b.cy + (34.0 if sy > 0 else -36.0), 26.0
            k.box("concrete_l", x - 1.0, x + 1.0, y - 1.0, y + 1.0, 0, Z0 + 0.8)
            tube(k, "white", [(x, y, Z0 + 0.6), (x, y, h / 2), (x, y, h)], 0.55, 0.32, 12)
            d = math.hypot(CX - x, b.cy - y)
            nx, ny = (CX - x) / d, (b.cy - y) / d        # 芝への向き
            W = S.Wall(k, (x + ny * 2.6 + nx * 0.35, y - nx * 2.6 + ny * 0.35), (x - ny * 2.6 + nx * 0.35, y + nx * 2.6 + ny * 0.35))
            if W.n[0] * nx + W.n[1] * ny < 0:
                W = S.Wall(k, W.at(W.L), W.at(0))
            W.box("rib", 0, W.L, -0.30, 0.15, h - 0.8, h + 3.2)
            for t in (0.6, W.L / 2, W.L - 0.6):          # 裏の桟
                W.box("white", t - 0.13, t + 0.13, -0.50, -0.28, h - 0.6, h + 3.0)
            for i in range(4):
                for j in range(3):
                    u, z = W.L * (i + 0.5) / 4, h - 0.8 + 4.0 * (j + 0.5) / 3
                    W.box(k.lit("lens", "lamp_head"), u - 0.47, u + 0.47, 0.1, 0.32, z - 0.47, z + 0.47)
            W.cap(0, W.L, -0.30, 0.15, h + 3.2)


# ---------- 外の物 ----------
def bed(k, x0, x1, y0, y1, seed, trees, h=6.0, r=1.8, bloom=True):
    """縁石のある芝の区画と、木の列（trees = (x の数, y の数)）"""
    k.box("stone", x0, x1, y0, y1, 0, Z0 + 0.20)
    k.box("lawn", x0 + 0.3, x1 - 0.3, y0 + 0.3, y1 - 0.3, 0, Z0 + 0.26)
    k.cap(x0 + 0.3, x1 - 0.3, y0 + 0.3, y1 - 0.3, Z0 + 0.26, 0.14)
    nx, ny = trees
    for i in range(nx):
        for j in range(ny):
            q = 0.35 * (((i + j + seed) % 2) * 2 - 1) if ny == 1 else 0.0
            k.tree(x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny + q, h + 0.4 * ((i * 2 + j + seed) % 3), r, 900 + seed * 7 + i * 3 + j)
    if bloom:
        H.flowers(k, "flower" if seed % 2 else "flower2", x0 + 0.8, x1 - 0.8, y1 - 1.25, y1 - 0.55)


def parasol(k, x, y, a="ivory", c=None, r=1.55):
    """パラソルとテーブル・椅子。雪の日は、傘を閉じて椅子をしまう"""
    k.rod("alu", x, y, Z0, Z0 + 2.7, 0.08, n=6)
    k.rod("stone_d", x, y, Z0 - 0.02, Z0 + 0.18, 0.42, n=12)
    if k.snowy:
        k.rod(a, x, y, Z0 + 0.95, Z0 + 2.15, 0.20, 0.36, 8)
        k.rod(a, x, y, Z0 + 2.15, Z0 + 2.85, 0.36, 0.08, 8)
        k.rod("snow", x, y, Z0 + 2.45, Z0 + 2.98, 0.27, 0.06, 8)
        return
    n = 8
    for i in range(n):
        t = [2 * math.pi * (i + e) / n for e in (0, 1)]
        q = [(x + r * math.cos(v), y + r * math.sin(v)) for v in t]
        k.convex(c if c and i % 2 else a, [(x, y, Z0 + 2.80), (*q[0], Z0 + 2.24), (*q[1], Z0 + 2.24), (x, y, Z0 + 2.66), (*q[0], Z0 + 2.04), (*q[1], Z0 + 2.04)],
                 [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    k.rod("ivory", x, y, Z0 + 0.68, Z0 + 0.78, 0.55, n=12)
    for i in range(4):
        t = math.pi / 4 + i * math.pi / 2
        cx, cy = x + 1.05 * math.cos(t), y + 1.05 * math.sin(t)
        k.box("wood_l", cx - 0.25, cx + 0.25, cy - 0.25, cy + 0.25, Z0, Z0 + 0.5)


def kiosk(k, x, y):
    """切符と土産の売店"""
    k.box("white_w", x - 2.4, x + 2.4, y - 1.4, y + 1.4, 0, 2.9)
    k.box("seat_b", x - 2.9, x + 2.9, y - 1.9, y + 2.1, 2.9, 3.25)
    k.cap(x - 2.9, x + 2.9, y - 1.9, y + 2.1, 3.25)
    for W in walls(k, (x - 2.4, x + 2.4, y - 1.4, y + 1.4)).values():
        W.box("frame_d", 0.3, W.L - 0.3, 0.0, 0.05, 1.05, 2.5)
        W.box(k.lit("shop_hi", "entrance"), 0.42, W.L - 0.42, 0.0, 0.08, 1.15, 2.4)
        W.box("wood_l", 0.2, W.L - 0.2, 0.0, 0.4, 0.95, 1.07)


def flags(k, xs, y):
    """旗の列（会社の色ではない、決まった色。動かさない）"""
    for i, x in enumerate(xs):
        k.rod("stone_d", x, y, 0, Z0 + 0.3, 0.4, n=10)
        k.rod("pole", x, y, Z0 + 0.3, 9.4, 0.14, n=8)
        c = ("red", "yellow", "teal", "orange", "ivory", "green")[i % 6]
        for j in range(3):
            q = [(x + 0.13 + 0.74 * v, y + (0.0, 0.26, -0.04, 0.22)[v]) for v in (j, j + 1)]
            k.poly(c, [q[0], q[1], (q[1][0], q[1][1] + 0.1), (q[0][0], q[0][1] + 0.1)], 7.5 - 0.08 * j, 9.2 - 0.08 * j)


def cup(k, x, y):
    """金色の優勝杯の像と、丸い花壇"""
    k.rod("clearC", x, y, 0, Z0 + 0.09, 6.6, n=48)
    k.rod("clearB", x, y, 0, Z0 + 0.11, 5.7, n=48)
    k.rod("stone_d", x, y, 0, Z0 + 0.5, 3.3, n=32)
    if k.snowy:
        k.rod("snow", x, y, 0, Z0 + 0.62, 3.0, n=32)
    else:
        k.rod("lawn", x, y, 0, Z0 + 0.56, 3.0, n=32)
        for i in range(14):
            t = 2 * math.pi * i / 14
            px, py = x + 2.4 * math.cos(t), y + 2.4 * math.sin(t)
            k.box("flower" if i % 2 else "flower2", px - 0.42, px + 0.42, py - 0.42, py + 0.42, 0, Z0 + 0.80 + 0.01 * i)
    k.rod("wstone", x, y, 0.3, Z0 + 2.4, 1.5, 1.2, n=20)
    prof = ((2.4, 1.0), (2.7, 0.8), (3.0, 0.32), (3.9, 0.28), (4.2, 0.75), (4.9, 1.25), (5.9, 1.5), (6.8, 1.55))
    for (za, ra), (zb, rb) in zip(prof, prof[1:]):
        k.rod("gold", x, y, Z0 + za - 0.01, Z0 + zb, ra, rb, n=20)
    k.rod("snow" if k.snowy else "brass", x, y, Z0 + 6.7, Z0 + 6.84, 1.36, n=20)
    for s in (-1, 1):
        tube(k, "gold", [(x + s * a, y - s * a, Z0 + c) for a, c in ((0.95, 6.5), (1.50, 6.35), (1.72, 5.8), (1.45, 5.2), (0.8, 4.9))], 0.17)


def coach(k, x, y, d, body="ivory", stripe="teal"):
    """大型のバス（10.4 × 2.5 × 3.2m）。x の向きに止まる。d: 前の向き（±1）"""
    L, w = 5.2, 1.25

    def bx(mt, u0, u1, v, z0, z1):
        k.box(mt, *sorted((x + d * u0, x + d * u1)), y - v, y + v, Z0 + z0, Z0 + z1)
    bx("carlow", -L + 0.1, L - 0.1, w - 0.05, 0.28, 0.62)
    bx(body, -L, L, w, 0.60, 1.55)
    bx(stripe, -L - 0.01, L + 0.01, w + 0.02, 1.02, 1.34)
    bx("carglass", -L + 0.10, L - 0.02, w - 0.04, 1.55, 2.62)
    for i in range(6):
        c = -L + 0.35 + i * (2 * L - 1.3) / 5
        bx(body, c - 0.11, c + 0.11, w - 0.01, 1.54, 2.63)
    bx(body, -L, L - 0.05, w, 2.60, 3.02)
    bx("unit", -2.6, 1.4, w - 0.42, 3.0, 3.24)
    k.cap(*sorted((x - d * L, x + d * (L - 0.05))), y - w, y + w, Z0 + 3.02, 0.12)
    for s in (-1, 1):
        k.box("carlamp", *sorted((x + d * (L - 0.05), x + d * (L + 0.05))), y + s * 0.95 - 0.2, y + s * 0.95 + 0.2, Z0 + 0.72, Z0 + 0.95)
        k.box("cartail", *sorted((x - d * (L - 0.05), x - d * (L + 0.05))), y + s * 0.95 - 0.2, y + s * 0.95 + 0.2, Z0 + 0.72, Z0 + 0.95)
    for u in (-3.1, 3.3):
        for s in (-1, 1):
            F.wheel(k.P, k.m, x + d * u, y + s * 1.10, 0.48, 0.30, "y")


def parking(k, x0, y0, n, y1, seed):
    """駐車場: 2 列の枠と車（間は車路）。x0〜 に幅 2.75m の枠を n。車の抜けは種で選ぶ"""
    z = Z0 + 0.05
    k.box("lane", x0 - 0.6, x0 + n * 2.75 + 0.6, y0, y1, 0, z)
    S.bays(k, x0, n, 2.75, y0 + 0.4, y0 + 5.4)
    S.bays(k, x0, n, 2.75, y1 - 5.4, y1 - 0.4)
    for r, y in enumerate((y0 + 2.9, y1 - 2.9)):
        for i in range(n):
            q = pick(seed, r, i)
            if q < 72:
                k.car(x0 + (i + 0.5) * 2.75, y, (0, 1 if q % 3 else -1), q % 6, q % 4 == 0)


def court(k, x0, y0):
    """小さな球技の場（19 × 19.6m）"""
    z = Z0 + 0.05
    k.box("court2", x0, x0 + 19.0, y0, y0 + 19.6, 0, z)
    k.box("court", x0 + 2, x0 + 17, y0 + 2.2, y0 + 17.4, 0, z + 0.03)
    for q in ((2.0, 17.0, 2.2, 2.45), (2.0, 17.0, 17.15, 17.4), (2.0, 2.25, 2.45, 17.15), (16.75, 17.0, 2.45, 17.15), (2.25, 16.75, 9.7, 9.95), (6.8, 7.05, 2.45, 6.4), (12.0, 12.25, 2.45, 6.4), (7.05, 12.0, 6.15, 6.4),
              (6.8, 7.05, 13.2, 17.15), (12.0, 12.25, 13.2, 17.15), (7.05, 12.0, 13.2, 13.45)):
        k.box("mark", x0 + q[0], x0 + q[1], y0 + q[2], y0 + q[3], 0, z + 0.06)
    for y, s in ((y0 + 1.6, 1), (y0 + 18.0, -1)):
        x = x0 + 9.5
        k.box("rib", x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0, 3.3)
        k.box("mark", x - 1.0, x + 1.0, *sorted((y + s * 0.12, y + s * 0.4)), 2.7, 4.1)
        k.box("orange", x - 0.4, x + 0.4, *sorted((y + s * 0.38, y + s * 1.0)), 2.9, 3.05)


def grove(k, x0, x1, y0, y1, seed, keep):
    """木立の区画。keep = (x, y): 照明の塔の足元は空ける"""
    k.box("stone", x0, x1, y0, y1, 0, Z0 + 0.18)
    k.box("lawn", x0 + 0.3, x1 - 0.3, y0 + 0.3, y1 - 0.3, 0, Z0 + 0.24)
    k.cap(x0 + 0.3, x1 - 0.3, y0 + 0.3, y1 - 0.3, Z0 + 0.24, 0.14)
    nx, ny = max(1, int((x1 - x0) / 4.4)), max(1, int((y1 - y0) / 4.6))
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + (x1 - x0) * (i + 0.5) / nx + 0.5 * ((i + j) % 2), y0 + (y1 - y0) * (j + 0.5) / ny
            if math.hypot(x - keep[0], y - keep[1]) > 2.6:
                k.tree(x, y, 6.0 + 0.5 * ((i * 2 + j) % 3), 1.8, seed + i * 5 + j)


# ---------- 広場の向き（配置 0・1） ----------
def plaza(k, b, end):
    z = Z0 + 0.05
    yf = b.cy + rin(b, NS / 2) + 7.4
    k.box("clearD", CX - 6.0, CX + 6.0, yf, U - 0.02, 0, z + 0.01)
    for i in range(6):
        y = yf + 1.2 + i * 3.4
        k.box("clearC", CX - 6.0, CX + 6.0, y, y + 0.8, 0, z + 0.02)
    cup(k, CX, 95.6)
    for n, (x0, x1, y0, y1) in enumerate(((24.6, 34.0, 87.4, 92.8), (24.6, 34.0, 96.6, 102.6), (36.0, 45.0, 87.4, 92.8), (36.0, 45.0, 96.6, 102.6),
                                          (60.6, 69.6, 87.4, 92.8), (60.6, 69.6, 96.6, 102.6), (71.6, 81.0, 87.4, 92.8), (71.6, 81.0, 96.6, 102.6))):
        bed(k, x0, x1, y0, y1, n, (3 if x1 - x0 > 9.2 else 2, 1), 6.0, 1.75)
    kiosk(k, 30.6, 83.6)
    kiosk(k, 75.0, 83.6)
    for i, (x, y) in enumerate(((19.8, 82.0), (23.2, 80.2), (24.4, 84.0), (81.4, 84.0), (81.0, 79.8), (84.6, 80.6))):
        parasol(k, x, y, ("ivory", "orange", "teal")[i % 3], ("orange", "ivory", "ivory")[i % 3])
    flags(k, (38.6, 42.0, 45.4, 59.4, 62.8, 66.2), 104.3)
    for x, y in ((46.2, 88.0), (59.4, 88.0), (46.2, 101.6), (59.4, 101.6), (22.8, 94.7), (82.8, 94.7)):
        H.lamp(k, x, y, 5.0, glow=True)
    for x, y, ax in ((40.5, 94.7, "x"), (65.1, 94.7, "x"), (29.3, 94.7, "x"), (76.3, 94.7, "x")):
        S.bench(k, x, y, 2.6, ax)
    court(k, 2.0 if end < 0 else 5.2, 83.4)
    parking(k, 85.2 if end > 0 else 83.6, 83.4, 7 if end > 0 else 6, 103.4, 31)
    # 奥と四隅
    k.box("lane", 0.02, U - 0.02, 0.02, 5.0, 0, z)
    grove(k, 1.0, 14.0, 6.4, 18.4, 970, (CX - 45.6, b.cy - 36.0))
    grove(k, U - 14.0, U - 1.0, 6.4, 18.4, 1010, (CX + 45.6, b.cy - 36.0))
    grove(k, 1.0, 6.6, 66.0, 77.0, 1050, (CX - 45.6, b.cy + 34.0))
    grove(k, U - 6.6, U - 1.0, 66.0, 77.0, 1060, (CX + 45.6, b.cy + 34.0))
    for i, (x, c, w) in enumerate(((7.0, 1, True), (20.0, 3, False), (86.0, 2, False), (98.0, 1, True))):
        k.car(x, 2.5, (1 if i % 2 else -1, 0), c, w)


# ---------- 街路の向き（配置 2・3） ----------
def street_side(k, b, end):
    z = Z0 + 0.05
    yf = b.cy + rin(b, NS / 2) + 7.4
    k.box("clearD", CX - 6.0, CX + 6.0, yf, 100.2, 0, z + 0.01)
    k.box("clearC", 0.02, U - 0.02, 99.4, 100.2, 0, z + 0.02)
    bay = (9.0, U - 0.02) if end > 0 else (0.02, U - 9.0)        # バスの乗り場。手前の角は、照明の塔の立つ植え込み
    k.box("lane", *bay, 100.2, U - 0.02, 0, z)
    if not k.snowy:
        for i in range(16):
            x = bay[0] + (bay[1] - bay[0]) * (i + 0.5) / 16
            k.box("line", x - 1.2, x + 1.2, 105.0, 105.2, 0, z + 0.015)
    cx = CX - end * 49.6
    corner = (0.6, 8.0) if end > 0 else (U - 8.0, U - 0.6)
    k.box("stone", *corner, 100.4, 105.2, 0, Z0 + 0.20)
    k.box("lawn", corner[0] + 0.3, corner[1] - 0.3, 100.7, 104.9, 0, Z0 + 0.26)
    k.cap(corner[0] + 0.3, corner[1] - 0.3, 100.7, 104.9, Z0 + 0.26, 0.14)
    k.hedge(*(sorted((cx + end * 1.6, cx + end * 4.6))), 101.6, 103.4, 1.0, 1200)
    for i, (x, c, s) in enumerate(((22.0, "ivory", "teal"), (36.0, "ivory", "orange"), (76.0, "seat_c", "seat_b"))):
        coach(k, x, 102.2, 1, c, s)
    for x, c in ((52.0, 2), (63.0, 0), (90.0, 3)):
        k.car(x, 102.6, (1, 0), c, c == 3)
    n = 0
    for x0, x1 in ((3.0, 12.0), (14.6, 23.6), (26.2, 35.2), (70.4, 79.4), (82.0, 91.0), (93.6, 102.6)):
        inner = 23.6 <= x1 <= 82.0
        bed(k, x0, x1, 95.0 if inner else 93.4, 98.6, 20 + n, (2, 1), 5.4, 1.6)
        n += 1
    for x in (13.3, 24.9, 36.6, 45.0, 60.6, 69.0, 80.7, 92.3):
        H.lamp(k, x, 98.0, 5.0, glow=True)
    kiosk(k, 40.0, 95.6)
    for i, x in enumerate((64.0, 67.4)):
        parasol(k, x, 96.0 + 0.6 * i, ("orange", "ivory")[i], ("ivory", "teal")[i])
    flags(k, (43.6, 46.0, 57.4, 59.8), 98.9)
    for x in (30.7, 74.9, 19.1, 86.5):
        S.bench(k, x, 99.0, 2.6)
    # バスの乗り場の屋根
    for x in (29.0, 69.0):
        for q in (x - 3.4, x + 3.4):
            k.box("alu", q - 0.10, q + 0.10, 99.55, 99.75, 0, 2.9)
        k.box("white", x - 4.0, x + 4.0, 98.9, 100.6, 2.9, 3.12)
        k.cap(x - 4.0, x + 4.0, 98.9, 100.6, 3.12)
    # 奥: 画面で見える側の角に駐車場、反対の角に木立
    k.box("lane", 0.02, U - 0.02, 0.02, 5.0, 0, z)
    px = U - 1.6 - 9 * 2.75 if end < 0 else 1.6
    parking(k, px, 5.0, 9, 21.6, 47)
    a = (1.0, 22.0) if end < 0 else (U - 22.0, U - 1.0)
    grove(k, *a, 6.4, 16.0, 970, (CX + end * 45.6, b.cy - 36.0))
    for s, seed in ((-1, 1050), (1, 1060)):
        x = CX + s * 49.0
        grove(k, x - 2.8, x + 2.8, 76.0, 86.6, seed, (CX + s * 45.6, b.cy + 34.0))
        grove(k, x - 2.8, x + 2.8, 24.0 if s == -end else 18.0, 36.0, seed + 40, (CX + s * 45.6, b.cy - 36.0))
