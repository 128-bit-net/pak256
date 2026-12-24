"""街の観光地（objects/city/attraction/）の Blender モデルが共有する部品: 敷地の置き方・向きの自由な壁・庇・店先・外の物・材質。MIT License。

stadium.py が読む（bpy が要る）。座標は「ゲームの座標」（x = 画面の右下、y = 画面の左下、z = 上。m）で、敷地の北の角が (0, 0)。地面の上面は Z0。
案の部品（docs/records/2026-12-24_town-shapes-ideas/parts_shapes.py。#1071）から、使う物だけを写した。
箱をまとめる Kit・木・車・舗装・雪は、本社と家具店の部品（parts_hq・parts_furniture）を変えずに読む。材質は手続きだけ（写真は使わない）。
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "city", "headquarters", "blender"))
import parts_hq as H  # noqa: E402
import parts_furniture as F  # noqa: E402  （parts_hq が置き場を sys.path に足す）
from common import G, light_mat  # noqa: E402
from parts_furniture import QUADS, Z0, bmat, ground  # noqa: E402
from parts_industry import site  # noqa: E402

TILE = 26.4


class Kit(F.Kit):
    def __init__(self, P, m, name, layout):
        super().__init__(P, m, name)
        self.layout, self.snowy = layout, "snow" in m

    def lit(self, key, name):
        """材質 key に、夜の灯り name（tools/lights.py）の印を付けた材質の名前"""
        if not name:
            return key
        new = f"{key}_{name}"
        if new not in self.m:
            self.m[new] = light_mat(self.m[key], name)
        return new

    def poly(self, mt, pts, z0, z1, top=None):
        """上から見た凸の多角形 pts を z0〜z1 に立てる（top を渡すと、上の面はその形）"""
        n, top = len(pts), top or pts
        self.convex(mt, [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in top],
                    [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])

    def tree(self, x, y, h, r, seed):
        F.tree(self, self.P, self.m, x, y, h, r, seed)

    def hedge(self, x0, x1, y0, y1, h, seed):
        F.hedge(self.P, self.m, x0, x1, y0, y1, h, seed)

    def car(self, x, y, d, c, wagon=False):
        F.car(self.P, self.m, x, y, d, f"car{c}", wagon=wagon)


def begin(name, n, turn, winter, extra=None):
    """敷地 n × n タイルの場面を始めて Kit を返す。turn（0・1）× 90 度、敷地の中心を軸に回す（1 で +y の面が画面の右下を向く）"""
    P = site(name, 0, 0)
    c = n * TILE / 2
    t = math.pi / 2 * turn
    x, y, _ = G(-c, -c, 0)
    co, s = round(math.cos(t)), round(math.sin(t))
    P.rotation_euler = (0, 0, t)
    P.location = (co * x - s * y, s * x + co * y, 0)
    return Kit(P, materials(P, winter, extra), name, turn)


# ---------- 材質 ----------
def materials(P, winter, extra=None):
    m = H.materials(P, winter)

    def add(key, color, **kw):
        m[key] = bmat("at_" + key, color, P, **kw)
    add("white_w", (0.74, 0.72, 0.66), rough=0.9, spec=0.14, noise=(2.2, 0.05), noise2=(0.5, 0.035, 0.35, 0.65), streak=(1.3, 0.06, True), grime=(0.14, 0.3, 1.6), bump=(60, 0.15))
    add("kick", (0.075, 0.080, 0.085), rough=0.6, spec=0.3)
    add("alu", (0.50, 0.51, 0.51), rough=0.45, spec=0.4)
    add("frame_d", (0.045, 0.048, 0.050), rough=0.5, spec=0.35)
    add("shop_lo", (0.105, 0.135, 0.155), rough=0.12, spec=0.5)
    add("shop_hi", (0.250, 0.310, 0.350), rough=0.12, spec=0.5)
    for i, c in enumerate(((0.082, 0.122, 0.155), (0.112, 0.165, 0.205), (0.150, 0.215, 0.262))):
        add(f"g{i}", c, rough=0.10, spec=0.5)
    for key, c in (("red", (0.50, 0.055, 0.040)), ("yellow", (0.76, 0.50, 0.06)), ("green", (0.060, 0.200, 0.095)), ("teal", (0.045, 0.250, 0.250)),
                   ("orange", (0.70, 0.250, 0.045)), ("ivory", (0.78, 0.74, 0.64)), ("wine", (0.230, 0.040, 0.050)), ("navy", (0.030, 0.055, 0.115))):
        add(key, c, rough=0.75, spec=0.18, noise=(3, 0.04))
    add("wood_l", (0.46, 0.265, 0.125), rough=0.65, spec=0.25, noise=(2.2, 0.09))
    add("solar", (0.022, 0.040, 0.090), rough=0.25, spec=0.5)
    add("soil2", (0.110, 0.075, 0.046), rough=0.96, spec=0.1, noise=(3, 0.15))
    add("concrete_l", (0.47, 0.455, 0.42), rough=0.9, spec=0.15, noise=(3.0, 0.05), noise2=(0.4, 0.05, 0.35, 0.65))
    # 舗装（除雪して、雪が斑に残る）: A 敷地・B 競技場のまわりの明るい輪・C 赤茶の帯・D 門の前の道
    for i, (c, w, var, joint) in {"A": ((0.345, 0.318, 0.275), 1.65, 0.05, 0.84), "B": ((0.500, 0.468, 0.405), 1.1, 0.04, 0.88), "C": ((0.350, 0.205, 0.145), 0.825, 0.06, 0.88), "D": ((0.455, 0.420, 0.355), 1.1, 0.05, 0.87)}.items():
        m[f"clear{i}"] = ground(f"at_clear{i}", c, P, panel=(w, w), var=var, joint=joint)
    add("lane", (0.092, 0.094, 0.098), rough=0.95, spec=0.1, noise=(3.0, 0.08), noise2=(0.18, 0.09, 0.35, 0.65))
    if extra:
        extra(m, add)
    if winter:
        m["soil2"] = F.snow_ground_mat(P, "at_snow_ground")
        for key, amt in (("concrete_l", 0.92), ("alu", 0.7), ("solar", 0.8), ("wood_l", 0.9), ("white_w", 0.9)):
            F.snowy(m[key], P, amt)
        for key in ("clearA", "clearB", "clearC", "clearD", "lane"):
            F.snowy(m[key], P, 0.62, scale=0.45, bare=1.0, band=(0.50, 0.66))
    return m


# ---------- 壁 ----------
class Wall:
    """外から見て左の下の角 a から右の下の角 b までの壁（上から見た 2 点）。u = 左からの距離、d = 壁から外への深さ。
    軸に平行でない壁（隅切り・丸い塔・曲がった面）にも、同じ部品を付けられる"""

    def __init__(self, k, a, b):
        self.k, self.a = k, a
        self.L = math.hypot(b[0] - a[0], b[1] - a[1])
        self.t = ((b[0] - a[0]) / self.L, (b[1] - a[1]) / self.L)
        self.n = (-self.t[1], self.t[0])

    def at(self, u, d=0.0):
        return self.a[0] + self.t[0] * u + self.n[0] * d, self.a[1] + self.t[1] * u + self.n[1] * d

    def sub(self, u0, u1, d=0.0):
        return Wall(self.k, self.at(u0, d), self.at(u1, d))

    def box(self, mt, u0, u1, d0, d1, z0, z1):
        d0 = -0.03 if d0 == 0.0 else d0                  # 壁の面にちょうど重ねず、壁の中へ少し入れる
        self.k.poly(mt, [self.at(u0, d0), self.at(u1, d0), self.at(u1, d1), self.at(u0, d1)], z0, z1)

    def prism(self, mt, pts, d0, d1):
        """壁の上の凸の多角形 (u, z) を、深さ d0〜d1 の板にする"""
        n = len(pts)
        v = [(*self.at(u, d), z) for d in (d0, d1) for u, z in pts]
        self.k.convex(mt, v, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])

    def cap(self, u0, u1, d0, d1, z, t=0.14, e=0.03):
        """平らな上面の雪（冬だけ）"""
        if self.k.snowy:
            g = e + 0.09
            self.k.poly("snow", [self.at(u0 + e, d0 + e), self.at(u1 - e, d0 + e), self.at(u1 - e, d1 - e), self.at(u0 + e, d1 - e)], z - 0.03, z + t,
                        [self.at(u0 + g, d0 + g), self.at(u1 - g, d0 + g), self.at(u1 - g, d1 - g), self.at(u0 + g, d1 - g)])


def walls(k, r):
    """矩形 (x0, x1, y0, y1) の 4 つの壁 {面: Wall}。u は外から見て左から"""
    x0, x1, y0, y1 = r
    return {"+y": Wall(k, (x0, y1), (x1, y1)), "+x": Wall(k, (x1, y1), (x1, y0)), "-y": Wall(k, (x1, y0), (x0, y0)), "-x": Wall(k, (x0, y0), (x0, y1))}


def spread(a, b, n):
    return [a + (b - a) * (i + 0.5) / n for i in range(n)]


def pick(*v):
    """整数の組から、決まった散らばりの値（0〜99）"""
    h = 17
    for i in v:
        h = (h * 1103515245 + int(i) * 12345 + 6789) & 0x7FFFFFFF
        h ^= h >> 11
    return h % 100


def awning(W, u0, u1, z, out=1.35, drop=0.62, a="red", b="ivory", stripe=1.0, valance=0.26):
    """布の庇（縞ごとに材質を替える。a = b なら無地）。布の斜面は雪が滑るので、冬も夏と同じ"""
    n = max(1, round((u1 - u0) / stripe))
    n += 1 - n % 2
    for i in range(n):
        q0, q1 = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        mt = a if i % 2 == 0 else b
        v = [(*W.at(q, d), h) for q in (q0, q1) for d, h in ((0.0, z), (0.0, z - 0.12), (out, z - drop - 0.10), (out, z - drop))]
        W.k.convex(mt, v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        W.box(mt, q0, q1, out - 0.05, out + 0.03, z - drop - valance - (0.07 if i % 2 == 0 else 0.0), z - drop - 0.02)
    for q in (u0 + 0.02, u1 - 0.02):                     # 端の三角の袖
        W.k.convex(a, [(*W.at(q + e, d), h) for e in (-0.03, 0.03) for d, h in ((0.0, z - 0.05), (out, z - drop - 0.05), (out, z - drop - valance), (0.0, z - drop - valance))], QUADS)


GOODS = ("orange", "yellow", "teal", "wine", "ivory", "green", "wood_l", "red")


def storefront(W, u0, u1, z0, z1, frame="alu", panes=None, doors=(), kick=0.45, seed=0, light="entrance", transom=0.55, goods=True, door_w=1.9, lo="shop_lo", hi="shop_hi"):
    """店先: 腰・方立で割ったガラス・上の欄間・両開きの戸・ガラスの前の商品の塊。1 階は夜に全部点ける"""
    k, L = W.k, u1 - u0
    n = panes or max(1, round(L / 1.9))
    zt = z1 - transom
    W.box("kick", u0, u1, -0.05, 0.10, z0, z0 + kick)
    W.box(k.lit(lo, light), u0, u1, -0.05, 0.02, z0 + kick, z0 + kick + (zt - z0 - kick) * 0.55)
    W.box(k.lit(hi, light), u0, u1, -0.05, 0.02, z0 + kick + (zt - z0 - kick) * 0.55, z1 - 0.02)
    W.box(frame, u0, u1, -0.05, 0.12, zt - 0.06, zt + 0.06)
    W.box(frame, u0, u1, -0.05, 0.14, z1 - 0.12, z1)
    for i in range(n + 1):
        c = u0 + L * i / n
        W.box(frame, max(u0, c - 0.07), min(u1, c + 0.07), -0.05, 0.13, z0, z1 - 0.01)
    busy = [(c - door_w / 2 - 0.2, c + door_w / 2 + 0.2) for c in doors]
    if goods:
        for i in range(n):
            a, b = u0 + L * i / n + 0.16, u0 + L * (i + 1) / n - 0.16
            if any(a < q1 and q0 < b for q0, q1 in busy):
                continue
            r = pick(seed, i)
            for j in range(2):
                w = (b - a) * (0.30 + 0.14 * ((r + j) % 2))
                q = a if j == 0 else b - w
                W.box(GOODS[(r + 3 * j) % len(GOODS)], q, q + w, 0.0, 0.05, z0 + kick, z0 + kick + 0.45 + 0.18 * ((r // 7 + j) % 3))
    for c in doors:
        W.box(frame, c - door_w / 2 - 0.12, c + door_w / 2 + 0.12, -0.05, 0.15, z0, zt + 0.045)
        for s in (-1, 1):
            q = sorted((c + s * 0.07, c + s * (door_w / 2 - 0.02)))
            W.box(k.lit("shop_lo", light), *q, 0.0, 0.17, z0 + 0.28, z0 + 1.5)
            W.box(k.lit("shop_hi", light), *q, 0.0, 0.17, z0 + 1.5, zt - 0.14)


def parapet(k, r, z, h, wall, coping="coping", t=0.32, out=0.0, cap=0.12, co=0.10, deck="deck"):
    """平らな屋根の縁（4 枚の壁と笠木。角は重ねない）と、防水の面"""
    x0, x1, y0, y1 = r[0] - out, r[1] + out, r[2] - out, r[3] + out
    if deck:
        k.box(deck, x0 + t - 0.02, x1 - t + 0.02, y0 + t - 0.02, y1 - t + 0.02, z - 0.30, z + 0.04)
        k.cap(x0 + t, x1 - t, y0 + t, y1 - t, z + 0.04, 0.20, 0.0)
    for q in ((x0, x1, y1 - t, y1), (x0, x1, y0, y0 + t), (x0, x0 + t, y0 + t, y1 - t), (x1 - t, x1, y0 + t, y1 - t)):
        k.box(wall, *q, z - 0.004, z + h)
    for q in ((x0 - co, x1 + co, y1 - t - 0.04, y1 + co), (x0 - co, x1 + co, y0 - co, y0 + t + 0.04), (x0 - co, x0 + t + 0.04, y0 + t + 0.04, y1 - t - 0.04), (x1 - t - 0.04, x1 + co, y0 + t + 0.04, y1 - t - 0.04)):
        k.box(coping, *q, z + h, z + h + cap)
        k.cap(*q, z + h + cap, 0.13, 0.0)


def stair_head(k, x0, x1, y0, y1, z, h=2.6, wall="greyw", door_side="+y"):
    k.box(wall, x0, x1, y0, y1, z, z + h)
    k.box("coping", x0 - 0.14, x1 + 0.14, y0 - 0.14, y1 + 0.14, z + h, z + h + 0.18)
    k.cap(x0 - 0.14, x1 + 0.14, y0 - 0.14, y1 + 0.14, z + h + 0.18, 0.18, 0.0)
    ws = walls(k, (x0, x1, y0, y1))
    for side, W in ws.items():
        if side == door_side:
            W.box("unit_d", W.L / 2 - 0.5, W.L / 2 + 0.5, 0.0, 0.06, z + 0.1, z + 2.1)
        else:
            W.box("unit_d", W.L * 0.28, W.L * 0.72, 0.0, 0.05, z + h - 1.0, z + h - 0.45)


def solar(k, x0, x1, y0, y1, z, nx, ny):
    """屋上の太陽光の板（正面の側へ傾く）"""
    for j in range(ny):
        a, b = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 0.72) / ny
        for i in range(nx):
            p, q = x0 + (x1 - x0) * i / nx + 0.06, x0 + (x1 - x0) * (i + 1) / nx - 0.06
            for mt, e, dz in (("alu", 0.0, 0.0), ("solar", 0.10, 0.03)):
                k.convex(mt, [(p + e, a + e, z + 0.98 + dz), (q - e, a + e, z + 0.98 + dz), (q - e, b - e, z + 0.36 + dz), (p + e, b - e, z + 0.36 + dz),
                              (p + e, a + e, z + 1.05 + dz), (q - e, a + e, z + 1.05 + dz), (q - e, b - e, z + 0.43 + dz), (p + e, b - e, z + 0.43 + dz)], QUADS)
        k.box("steel", x0 + 0.2, x1 - 0.2, a + 0.15, a + 0.27, z, z + 1.0)


def bench(k, x, y, w=2.0, axis="x"):
    r = (x - w / 2, x + w / 2, y - 0.28, y + 0.28) if axis == "x" else (x - 0.28, x + 0.28, y - w / 2, y + w / 2)
    k.box("wood_l", *r, Z0 + 0.38, Z0 + 0.52)
    k.box("stone_d", *H.grow(r, -0.12), Z0 - 0.02, Z0 + 0.38)


def bays(k, x0, n, w, y0, y1, along="x"):
    """駐車の枠の線（夏だけ）"""
    if k.snowy:
        return
    for i in range(n + 1):
        c = x0 + i * w
        k.box("line", *((c - 0.09, c + 0.09, y0, y1) if along == "x" else (y0, y1, c - 0.09, c + 0.09)), 0, Z0 + 0.065)
