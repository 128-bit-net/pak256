"""変則形の街の建物の案（#1071）の Blender モデルが共有する部品: 敷地の置き方・向きの自由な壁・窓・店先・庇・屋根の段・屋上・外の物・材質。MIT License。

各案のモデル（row_shops.py など）が読む（bpy が要る）。座標は「ゲームの座標」（x = 画面の右下、y = 画面の左下、z = 上。m）で、敷地の北の角が (0, 0)、
正面が +y（配置 0 = 南向き = 画面の左下）。配置 1 は、できあがった敷地を 90 度回して正面を画面の右下へ向ける。地面の上面は Z0。
箱をまとめる Kit・木・車・舗装・雪は、本社と家具店の部品（parts_hq・parts_furniture）を変えずに読む。材質は手続きだけ（写真は使わない）。
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "city", "headquarters", "blender"))
import parts_hq as H  # noqa: E402
import parts_furniture as F  # noqa: E402  （parts_hq が置き場を sys.path に足す）
from common import G, light_mat, mat  # noqa: E402
from parts_furniture import QUADS, Z0, bmat, ground  # noqa: E402
from parts_industry import site  # noqa: E402

TILE = 26.4
VARIANTS = tuple(f"{d}_{s}" for d in range(4) for s in ("summer", "winter"))


class Kit(F.Kit):
    def __init__(self, P, m, name, layout):
        super().__init__(P, m, name)
        self.layout, self.phase, self.snowy = layout, 0, "snow" in m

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


def begin(name, nx, ny, variant, extra=None):
    """敷地 nx × ny タイルの場面を始める。(Kit, TILES) を返す。配置の分だけ、敷地の中心を軸に回す"""
    layout, season = variant.split("_")
    layout = int(layout)
    P = site(name, 0, 0)
    cx, cy = nx * TILE / 2, ny * TILE / 2
    t = math.pi / 2 * layout
    x, y, _ = G(-cx, -cy, 0)
    c, s = round(math.cos(t)), round(math.sin(t))
    P.rotation_euler = (0, 0, t)
    P.location = (c * x - s * y, s * x + c * y, 0)
    m = materials(P, season == "winter", extra)
    tiles = (cx, cy, nx, ny) if layout % 2 == 0 else (cy, cx, ny, nx)
    return Kit(P, m, name, layout), tiles


# ---------- 材質 ----------
WALLS = {   # 壁の色（線形）
    "cream": (0.76, 0.66, 0.46), "white_w": (0.74, 0.72, 0.66), "mint": (0.38, 0.54, 0.47), "bluegrey": (0.33, 0.42, 0.50),
    "redbrick": (0.42, 0.150, 0.092), "rose": (0.60, 0.33, 0.245), "sand": (0.60, 0.455, 0.290), "bronze": (0.115, 0.088, 0.066),
    "panel": (0.60, 0.60, 0.57), "terra": (0.50, 0.205, 0.115), "greyw": (0.40, 0.40, 0.385),
}


def materials(P, winter, extra=None):
    m = H.materials(P, winter)

    def add(key, color, **kw):
        m[key] = bmat("ts_" + key, color, P, **kw)
    for key, c in WALLS.items():
        add(key, c, rough=0.9, spec=0.14, noise=(2.2, 0.05), noise2=(0.5, 0.035, 0.35, 0.65), streak=(1.3, 0.06, True), grime=(0.14, 0.3, 1.6), bump=(60, 0.15))
    for key, c in (("tile_r", (0.330, 0.105, 0.058)), ("tile_g", (0.115, 0.215, 0.180)), ("tile_s", (0.092, 0.098, 0.110))):
        add(key, c, rough=0.68, spec=0.28, noise=(1.8, 0.12), noise2=(0.6, 0.07, 0.35, 0.65))
        add(key + "_d", tuple(v * 0.42 for v in c), rough=0.85, spec=0.1)
    add("copper", (0.170, 0.360, 0.300), rough=0.6, spec=0.3, noise=(1.8, 0.09), streak=(1.2, 0.12, True))
    add("copper_d", (0.085, 0.190, 0.160), rough=0.7, spec=0.2)
    add("kick", (0.075, 0.080, 0.085), rough=0.6, spec=0.3)
    add("alu", (0.50, 0.51, 0.51), rough=0.45, spec=0.4)
    add("frame_d", (0.045, 0.048, 0.050), rough=0.5, spec=0.35)
    add("frame_g", (0.045, 0.110, 0.085), rough=0.5, spec=0.35)
    add("frame_b", (0.055, 0.105, 0.175), rough=0.5, spec=0.35)
    add("frame_w", (0.180, 0.085, 0.038), rough=0.55, spec=0.3)
    add("shop_lo", (0.105, 0.135, 0.155), rough=0.12, spec=0.5)
    add("shop_hi", (0.250, 0.310, 0.350), rough=0.12, spec=0.5)
    for i, c in enumerate(((0.060, 0.092, 0.120), (0.082, 0.122, 0.155), (0.112, 0.165, 0.205), (0.150, 0.215, 0.262), (0.205, 0.285, 0.335), (0.270, 0.355, 0.405))):
        add(f"g{i}", c, rough=0.10, spec=0.5)
    for i, c in enumerate(((0.045, 0.100, 0.105), (0.062, 0.135, 0.138), (0.090, 0.180, 0.180), (0.128, 0.235, 0.230), (0.178, 0.300, 0.292), (0.240, 0.375, 0.362))):
        add(f"t{i}", c, rough=0.10, spec=0.5)
    for i, c in enumerate(((0.62, 0.56, 0.44), (0.55, 0.57, 0.56), (0.66, 0.50, 0.36))):
        add(f"cur{i}", c, rough=0.9, spec=0.1)
    for key, c in (("red", (0.50, 0.055, 0.040)), ("yellow", (0.76, 0.50, 0.06)), ("green", (0.060, 0.200, 0.095)), ("blue", (0.050, 0.150, 0.330)), ("teal", (0.045, 0.250, 0.250)),
                   ("orange", (0.70, 0.250, 0.045)), ("ivory", (0.78, 0.74, 0.64)), ("wine", (0.230, 0.040, 0.050)), ("navy", (0.030, 0.055, 0.115))):
        add(key, c, rough=0.75, spec=0.18, noise=(3, 0.04))
    add("wood_l", (0.46, 0.265, 0.125), rough=0.65, spec=0.25, noise=(2.2, 0.09))
    add("decking", (0.36, 0.215, 0.115), rough=0.75, spec=0.2, noise=(2.2, 0.09))
    add("solar", (0.022, 0.040, 0.090), rough=0.25, spec=0.5)
    add("water", (0.075, 0.235, 0.270), rough=0.12, spec=0.5, noise=(1.6, 0.14))
    add("foam", (0.62, 0.72, 0.74), rough=0.5, spec=0.3)
    add("soil2", (0.110, 0.075, 0.046), rough=0.96, spec=0.1, noise=(3, 0.15))
    add("concrete_l", (0.47, 0.455, 0.42), rough=0.9, spec=0.15, noise=(3.0, 0.05), noise2=(0.4, 0.05, 0.35, 0.65))
    add("rail_g", (0.36, 0.47, 0.47), rough=0.2, spec=0.5)
    add("shade", (0.060, 0.060, 0.062), rough=0.9, spec=0.1)
    paves = {"A": ((0.400, 0.372, 0.325), 1.65, 0.05, 0.82), "B": ((0.300, 0.268, 0.228), 1.65, 0.05, 0.84), "C": ((0.350, 0.205, 0.145), 0.825, 0.07, 0.86), "D": ((0.520, 0.480, 0.405), 1.1, 0.05, 0.86)}
    for i, (c, w, var, joint) in paves.items():              # pave は冬に雪で埋まる舗装、clear は除雪して雪が斑に残る舗装
        m[f"pave{i}"] = ground(f"ts_pave{i}", c, P, panel=(w, w), var=var, joint=joint)
        m[f"clear{i}"] = ground(f"ts_clear{i}", c, P, panel=(w, w), var=var, joint=joint)
    add("lane", (0.092, 0.094, 0.098), rough=0.95, spec=0.1, noise=(3.0, 0.08), noise2=(0.18, 0.09, 0.35, 0.65))
    if extra:
        extra(m, add)
    if winter:
        white = F.snow_ground_mat(P, "ts_snow_ground")
        for key in ("paveA", "paveB", "paveC", "paveD", "soil2"):
            m[key] = white
        for key, amt in (("decking", 0.92), ("concrete_l", 0.92), ("alu", 0.7), ("copper", 0.75), ("solar", 0.8), ("water", 0.55), ("foam", 0.8), ("wood_l", 0.9), ("greyw", 0.9), ("bronze", 0.7), *((q, 0.9) for q in WALLS if q not in ("greyw", "bronze"))):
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


def win(W, u, z, w, h, nx=2, ny=1, frame="sash_w", sill="wstone", lintel=None, lo="glass_lo", hi="glass_hi", light=None, cur=None, arch=0.0, fw=0.13, bar=0.10, d=0.0):
    """枠付きの窓。下 6 割は濃いガラス、上は空の映りで明るい。cur: カーテンの種（None で無し。3 つに 1 つほど掛かる）。light: 夜の灯り。
    arch: 上の弓形の高さ（ガラスの上に足す）。d: 壁の面からの出"""
    k, a0, a1 = W.k, u - w / 2, u + w / 2

    def top(g):
        return [(a1 + g, z + h), *((u + (w / 2 + g) * math.cos(math.pi * i / 8), z + h + (arch + g) * math.sin(math.pi * i / 8)) for i in range(1, 8)), (a0 - g, z + h)]
    W.box(frame, a0 - fw, a1 + fw, d - 0.06, d + 0.05, z - fw, z + h + (0 if arch else fw))
    W.box(lo, a0, a1, d, d + 0.062, z, z + h * 0.6)
    W.box(hi, a0, a1, d, d + 0.062, z + h * 0.6, z + h)
    if arch:
        W.prism(frame, top(fw), d - 0.06, d + 0.05)
        W.prism(hi, top(0), d, d + 0.062)
    c = pick(cur, 5) if cur is not None else 99
    mt = f"cur{pick(cur or 0, 8) % 3}"
    if not light:
        if c < 16:                                       # 両側に寄せたカーテン
            for q0, q1 in ((a0, a0 + w * 0.26), (a1 - w * 0.26, a1)):
                W.box(mt, q0 + 0.01, q1 - 0.01, d, d + 0.078, z + 0.01, z + h - 0.01)
        elif c < 30:                                     # 片側
            W.box(mt, a0 + 0.01, a0 + w * 0.42, d, d + 0.078, z + 0.01, z + h - 0.01)
        elif c < 42:                                     # 上だけのブラインド
            W.box(mt, a0 + 0.01, a1 - 0.01, d, d + 0.078, z + h * 0.55, z + h - 0.01)
    else:
        g = 0.18
        W.box(k.lit(lo, light), a0 + g, a1 - g, d, d + 0.072, z + g, z + h * 0.6)
        W.box(k.lit(hi, light), a0 + g, a1 - g, d, d + 0.072, z + h * 0.6, z + h - g)
    for i in range(1, nx):
        c = a0 + i * w / nx
        W.box(k.lit(frame, "floor") if light else frame, c - bar / 2, c + bar / 2, d, d + 0.10, z, z + h + arch * 0.9 * (1 - abs(2 * i / nx - 1)))
    for i in range(1, ny):
        c = z + i * h / ny
        W.box(frame, a0, a1, d, d + 0.09, c - bar / 2, c + bar / 2)
        if light:                                        # 横の桟も光らせる（残すと、夜に窓が点に割れて見える）
            W.box(k.lit(frame, light), a0 + 0.18, a1 - 0.18, d, d + 0.096, c - bar / 2, c + bar / 2)
    if sill:
        W.box(sill, a0 - 0.24, a1 + 0.24, d - 0.02, d + 0.22, z - fw - 0.17, z - fw)
        W.cap(a0 - 0.24, a1 + 0.24, d, d + 0.22, z - fw, 0.08, 0.0)
    if lintel:
        if arch:
            q = [(a, b) for a, b in top(fw + 0.30)]
            W.prism(lintel, [(q[0][0], z + h), *q[1:-1], (q[-1][0], z + h)], d - 0.05, d + 0.03)
        else:
            W.box(lintel, a0 - 0.24, a1 + 0.24, d - 0.02, d + 0.09, z + h + fw, z + h + fw + 0.30)


def shutters(W, u, z, w, h, mt, sw=0.52):
    """窓の両脇のよろい戸（開いた形）"""
    for q in (u - w / 2 - 0.17 - sw, u + w / 2 + 0.17):
        W.box(mt, q, q + sw, 0.0, 0.10, z - 0.10, z + h + 0.10)
        for i in range(3):
            c = z + h * (i + 0.5) / 3
            W.box("frame_d", q + 0.10, q + sw - 0.10, 0.0, 0.112, c - 0.09, c + 0.09)


def flower_box(W, u, z, w, mt="flower"):
    W.box("frame_w", u - w / 2, u + w / 2, 0.05, 0.42, z - 0.34, z - 0.04)
    if W.k.snowy:
        W.cap(u - w / 2, u + w / 2, 0.05, 0.42, z - 0.04, 0.16, 0.0)
        return
    W.box("leaf1", u - w / 2 + 0.05, u + w / 2 - 0.05, 0.08, 0.46, z - 0.06, z + 0.10)
    n = max(2, round(w / 0.55))
    for i, c in enumerate(spread(u - w / 2, u + w / 2, n)):
        W.box(mt if i % 2 else "flower2", c - 0.17, c + 0.17, 0.10, 0.50, z + 0.02, z + 0.22)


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


def sign(W, u0, u1, z0, z1, base="ivory", band="navy", out=0.22, logo=True):
    """看板の板（字は省く）。明るい地に帯。左に丸い印"""
    W.box(base, u0, u1, 0.0, out, z0, z1)
    h, L = z1 - z0, u1 - u0
    if L > 3 and logo:
        c, zc, r = u0 + h * 0.75, (z0 + z1) / 2, h * 0.34
        W.prism(band, [(c + r * math.cos(2 * math.pi * i / 12), zc + r * math.sin(2 * math.pi * i / 12)) for i in range(12)], out - 0.05, out + 0.03)
        W.box(band, c + h * 0.7, c + h * 0.7 + (L - h * 1.9) * 0.72, out - 0.05, out + 0.03, z0 + h * 0.30, z1 - h * 0.30)
    else:
        W.box(band, u0 + 0.3, u1 - 0.3, out - 0.05, out + 0.03, z0 + h * 0.30, z1 - h * 0.30)
    W.cap(u0, u1, 0.0, out, z1, 0.08, 0.0)


def blade_sign(W, u, z0, z1, out=1.1, base="red", mark="ivory"):
    """壁から突き出す袖看板（両面）。1 つの升に収まる大きさにする"""
    W.box("frame_d", u - 0.06, u + 0.06, 0.0, 0.3, z0 + 0.3, z0 + 0.42)
    W.box("frame_d", u - 0.06, u + 0.06, 0.0, 0.3, z1 - 0.42, z1 - 0.3)
    W.box(base, u - 0.14, u + 0.14, 0.25, 0.25 + out, z0, z1)
    n = max(1, round((z1 - z0) / 0.95))
    for i in range(n):
        c = z0 + (z1 - z0) * (i + 0.5) / n
        W.box(mark, u - 0.17, u + 0.17, 0.25 + out * 0.25, 0.25 + out * 0.75, c - 0.27, c + 0.27)
    W.cap(u - 0.14, u + 0.14, 0.25, 0.25 + out, z1, 0.1, 0.0)


def door(W, u, z, w=1.0, h=2.15, leaf="door", frame="sash_w", canopy=None, step=True, light=None):
    """戸（上に明かり取り）・段・小さな庇"""
    k = W.k
    W.box(frame, u - w / 2 - 0.14, u + w / 2 + 0.14, -0.05, 0.09, z, z + h + 0.55)
    W.box(leaf, u - w / 2, u + w / 2, 0.0, 0.13, z, z + h)
    W.box(k.lit("glass_hi", light), u - w / 2, u + w / 2, 0.0, 0.12, z + h + 0.10, z + h + 0.45)
    W.box(k.lit("glass_hi", light), u - w * 0.28, u + w * 0.28, 0.0, 0.15, z + h * 0.55, z + h * 0.88)
    if step:
        W.box("stone_s", u - w / 2 - 0.35, u + w / 2 + 0.35, 0.0, 0.95, 0.05, max(z, Z0 + 0.12))
    if canopy:
        W.box(canopy, u - w / 2 - 0.55, u + w / 2 + 0.55, 0.0, 1.15, z + h + 0.62, z + h + 0.80)
        W.cap(u - w / 2 - 0.55, u + w / 2 + 0.55, 0.0, 1.15, z + h + 0.80)


def balcony(W, u0, u1, z, out=1.35, front="white", slab="white", h=1.05, t=0.12, glass=False, side=True):
    """張り出すバルコニー: 床の板・腰壁（glass なら曇りガラスの板と手すり）"""
    W.box(slab, u0, u1, -0.02, out, z - 0.20, z)
    zb = z + (0.10 if glass else -0.004)
    W.box(front, u0, u1, out - t, out + 0.02, zb, z + h)
    if side:
        for q in (u0, u1 - t):
            W.box(front, q, q + t, 0.0, out - t, zb, z + h)
    if glass:
        W.box("alu", u0 - 0.02, u1 + 0.02, out - t - 0.03, out + 0.05, z + h, z + h + 0.10)
    W.cap(u0, u1, out - t - 0.02, out + 0.03, z + h + (0.10 if glass else 0), 0.10, 0.0)


def pipe(W, u, z0, z1, mt="pipe"):
    W.box(mt, u - 0.12, u + 0.12, 0.02, 0.25, z0, z1)
    W.box(mt, u - 0.22, u + 0.22, 0.0, 0.33, z1 - 0.45, z1)


# ---------- 屋根 ----------
def lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def courses(k, mt, e0, e1, r1, r0, pitch=0.62, lip=0.15):
    """瓦の斜面。軒の線 e0→e1、棟の線 r0→r1（e0 の上が r0）。段を形で作り、段の下端を暗くする（art-style の course4）。冬は段ごとに雪の塊"""
    from mathutils import Vector
    E0, E1, R0, R1 = (Vector(p) for p in (e0, e1, r0, r1))
    N = (E1 - E0).cross(R0 - E0) if (E1 - E0).length > 0.01 else (R1 - R0).cross(R0 - E0)
    N = N.normalized()
    if N.z < 0:
        N = -N
    n = max(1, round((R0 - E0).length / pitch))

    def slab(m, a, b, ha, hb, base=-0.06, ends=0.0):
        q = [E0.lerp(R0, a), E1.lerp(R1, a), E1.lerp(R1, b), E0.lerp(R0, b)]
        side = (E1 - E0).normalized() if (E1 - E0).length > 0.01 else (R1 - R0).normalized()
        q = [q[0] + side * ends, q[1] - side * ends, q[2] - side * ends, q[3] + side * ends]
        k.convex(m, [tuple(p + N * base) for p in q] + [tuple(p + N * h) for p, h in zip(q, (ha, ha, hb, hb))], QUADS)
    for i in range(n):
        a, s = i / n, 1 / n
        slab(mt + "_d", a, a + s * 0.20, lip, lip * 0.86)
        slab(mt, a + s * 0.20, a + s, lip * 0.86, 0.03)
        if k.snowy:
            slab("snow", a + (0.10 if i == 0 else 0.03) * s, a + s, lip + 0.10, 0.12, 0.0, 0.05)


def gable_x(k, mt, x0, x1, y0, y1, ze, zr, over=0.45, end=0.3, ridge="trim", pitch=0.62):
    """棟が x の向きの切妻屋根（前後へ流れる）"""
    ym = (y0 + y1) / 2
    s = (zr - ze) / (ym - y0)
    for y, o in ((y1, over), (y0, -over)):
        courses(k, mt, (x0 - end, y + o, ze - s * over), (x1 + end, y + o, ze - s * over), (x1 + end, ym, zr), (x0 - end, ym, zr), pitch)
        d = 0.12 if o > 0 else -0.12
        k.box("white", x0 - end, x1 + end, *sorted((y + o, y + o + d)), ze - s * over - 0.22, ze - s * over + 0.06)
    k.box(ridge, x0 - end - 0.02, x1 + end + 0.02, ym - 0.22, ym + 0.22, zr - 0.05, zr + 0.24)
    k.cap(x0 - end, x1 + end, ym - 0.25, ym + 0.25, zr + 0.24, 0.12, 0.0)


def gable_y(k, mt, x0, x1, y0, y1, ze, zr, over=0.45, end=0.3, ridge="trim", pitch=0.62):
    """棟が y の向きの切妻屋根（左右へ流れる）"""
    xm = (x0 + x1) / 2
    s = (zr - ze) / (xm - x0)
    for x, o in ((x1, over), (x0, -over)):
        courses(k, mt, (x + o, y0 - end, ze - s * over), (x + o, y1 + end, ze - s * over), (xm, y1 + end, zr), (xm, y0 - end, zr), pitch)
    k.box(ridge, xm - 0.22, xm + 0.22, y0 - end - 0.02, y1 + end + 0.02, zr - 0.05, zr + 0.24)
    k.cap(xm - 0.25, xm + 0.25, y0 - end, y1 + end, zr + 0.24, 0.12, 0.0)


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


def dormer(k, W, u, z, w=1.7, h=1.75, back=2.6, tile="tile_s", wall="white", light=None, rise=0.8, cur=None):
    """屋根窓（壁 W の面から奥へ back m）: 白い箱・窓・切妻の小屋根"""
    W.box(wall, u - w / 2, u + w / 2, -back, 0.0, z, z + h)
    win(W, u, z + 0.35, w - 0.72, h - 0.62, 2, 1, sill=None, light=light, cur=cur, fw=0.10)
    for s in (-1, 1):
        e = u + s * (w / 2 + 0.22)
        v = [(*W.at(q, d), zz) for d in (0.28, -back - rise) for q, zz in ((e, z + h - 0.10), (e, z + h + 0.08), (u, z + h + rise + 0.10), (u, z + h + rise - 0.10))]
        k.convex(tile, v, QUADS)
        if k.snowy:
            v = [(*W.at(q, d), zz) for d in (0.25, -back - rise) for q, zz in ((e, z + h + 0.06), (e, z + h + 0.20), (u, z + h + rise + 0.24), (u, z + h + rise + 0.06))]
            k.convex("snow", v, QUADS)
    W.prism(wall, [(u - w / 2, z + h - 0.02), (u + w / 2, z + h - 0.02), (u, z + h + rise - 0.04)], -0.5, 0.0)


# ---------- 屋上の物 ----------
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


def tank(k, x, y, z, r=1.15, h=1.9, leg=0.7, mt="panel"):
    """高架水槽（円筒・台）"""
    for a in range(4):
        c, s = math.cos(math.pi / 4 + a * math.pi / 2), math.sin(math.pi / 4 + a * math.pi / 2)
        k.box("steel", x + c * r * 0.75 - 0.1, x + c * r * 0.75 + 0.1, y + s * r * 0.75 - 0.1, y + s * r * 0.75 + 0.1, z, z + leg)
    k.rod(mt, x, y, z + leg, z + leg + h, r, n=20)
    k.rod("unit", x, y, z + leg + h, z + leg + h + 0.32, r + 0.08, 0.3, n=20)
    k.disc(x, y, z + leg + h + 0.06, r + 0.04, 0.40)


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


def planter(k, x0, x1, y0, y1, z=Z0, h=0.55, box="concrete_l", seed=0, bloom=None, t=0.16):
    """立ち上がりのある植え込み。bloom: 花の色の材質"""
    k.box(box, x0, x1, y0, y1, z - 0.15, z + h)
    k.box("soil2", x0 + t, x1 - t, y0 + t, y1 - t, z + h - 0.1, z + h + 0.03)
    lx, ly = x1 - x0 - 2 * t, y1 - y0 - 2 * t
    n = max(1, round(max(lx, ly) / 0.85))
    for i in range(n):
        f = (i + 0.5) / n
        x, y = (x0 + t + lx * f, (y0 + y1) / 2) if lx >= ly else ((x0 + x1) / 2, y0 + t + ly * f)
        r = min(lx, ly) / 2
        q = pick(seed, i)
        F.foliage(k.P, k.m[f"leaf{q % 2}"], x, y, z + h + 0.18, r * (0.9 + 0.002 * q), seed * 13 + i, 0.62)
        if bloom and not k.snowy and q % 3:
            for s in (-1, 1):
                k.box(bloom if q % 2 else "flower2", x + s * r * 0.35 - 0.15, x + s * r * 0.35 + 0.15, y - s * r * 0.3 - 0.15, y - s * r * 0.3 + 0.15, z + h + 0.20, z + h + 0.66 + 0.003 * q + 0.011 * s)


# ---------- 外の物 ----------
def parasol(k, x, y, z=Z0, r=1.45, a="ivory", b=None, chairs=True):
    """パラソルとテーブル・椅子。b を渡すと 2 色の縞"""
    k.rod("alu", x, y, z, z + 2.5, 0.07, n=6)
    n = 8
    for i in range(n):
        t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p = [(x + r * math.cos(t), y + r * math.sin(t)) for t in (t0, t1)]
        k.convex(a if i % 2 == 0 or not b else b, [(x, y, z + 2.72), (*p[0], z + 2.20), (*p[1], z + 2.20), (x, y, z + 2.60), (*p[0], z + 2.02), (*p[1], z + 2.02)],
                 [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    k.disc(x, y, z + 2.32, r * 0.7, 0.42)
    k.rod("ivory", x, y, z + 0.68, z + 0.78, 0.55, n=12)
    if chairs:
        for i in range(4):
            t = math.pi / 4 + i * math.pi / 2
            cx, cy = x + 1.0 * math.cos(t), y + 1.0 * math.sin(t)
            k.box("wood_l", cx - 0.24, cx + 0.24, cy - 0.24, cy + 0.24, z, z + 0.48)


def bench(k, x, y, w=2.0, axis="x"):
    r = (x - w / 2, x + w / 2, y - 0.28, y + 0.28) if axis == "x" else (x - 0.28, x + 0.28, y - w / 2, y + w / 2)
    k.box("wood_l", *r, Z0 + 0.38, Z0 + 0.52)
    k.box("stone_d", *H.grow(r, -0.12), Z0 - 0.02, Z0 + 0.38)


def lamp(k, x, y, h=4.4):
    H.lamp(k, x, y, h)


def street_tree(k, x, y, h=5.6, r=1.75, seed=1, grate="kick"):
    """街路樹（土の升と、暗い縁の格子）"""
    k.box(grate, x - 0.75, x + 0.75, y - 0.75, y + 0.75, 0.0, Z0 + 0.05)
    k.box("soil2", x - 0.60, x + 0.60, y - 0.60, y + 0.60, 0.0, Z0 + 0.07)
    k.tree(x, y, h, r, seed)


def crates(k, x0, x1, y0, y1, seed=0):
    """店の前に並べた商品の台（果物・花など。2 列の箱）"""
    n = max(2, round((x1 - x0) / 0.8))
    for j in range(2):
        a, b = y0 + (y1 - y0) * j / 2, y0 + (y1 - y0) * (j + 1) / 2
        zt = Z0 + 0.75 - 0.25 * j
        k.box("wood_l", x0, x1, a, b, Z0, zt)
        for i in range(n):
            p, q = x0 + (x1 - x0) * i / n + 0.07, x0 + (x1 - x0) * (i + 1) / n - 0.07
            k.box(("orange", "green", "yellow", "red", "leaf1", "flower2")[pick(seed, i, j) % 6], p, q, a + 0.07, b - 0.07, zt - 0.1, zt + 0.16)


def bays(k, x0, n, w, y0, y1, along="x"):
    """駐車の枠の線（夏だけ）"""
    if k.snowy:
        return
    for i in range(n + 1):
        c = x0 + i * w
        k.box("line", *((c - 0.09, c + 0.09, y0, y1) if along == "x" else (y0, y1, c - 0.09, c + 0.09)), 0, Z0 + 0.065)


def disc_poly(cx, cy, r, n=24, a0=0.0):
    return [(cx + r * math.cos(a0 + 2 * math.pi * i / n), cy + r * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


def rnd(seed):
    return random.Random(seed)
