"""再開発の塔（3×3）と長い集合住宅（1×3）の Blender モデル（#1123）が共有する部品: 敷地の置き方・向きの自由な壁・窓・店先・大きな建物の外の面の区切り・屋上・外の物・材質。MIT License。

twin_towers.py・slab_flats.py が読む（bpy が要る）。座標は「ゲームの座標」（x = 画面の右下、y = 画面の左下、z = 上。m）で、敷地の北の角が (0, 0)、
正面が +y（配置 0 = 南向き = 画面の左下）。配置 1 は、できあがった敷地を 90 度回して正面を画面の右下へ向ける。地面の上面は Z0。
箱をまとめる Kit・木・車・舗装・雪は、本社と家具店の部品（parts_hq・parts_furniture）を変えずに読む。材質は手続きだけ（写真は使わない）。
元の案は docs/records/2026-12-24_town-shapes-ideas/parts_shapes.py。
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "city", "headquarters", "blender"))
import bpy  # noqa: E402
import parts_hq as H  # noqa: E402
import parts_furniture as F  # noqa: E402  （parts_hq が置き場を sys.path に足す）
from common import G, light_mat  # noqa: E402
from parts_furniture import QUADS, Z0, bmat, ground  # noqa: E402
from parts_industry import site  # noqa: E402

TILE = 26.4
LAYOUTS = 2                  # 街の建物は配置 0 と 1 だけで足りる（docs/buildings.md の「形の限り」と #1123）
VARIANTS = tuple(f"{d}_{s}{q}" for d in range(LAYOUTS) for s in ("summer", "winter") for q in ("", "_draft"))   # _draft は粗い試し描き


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
    layout, season, *draft = variant.split("_")
    if draft:
        bpy.context.scene.cycles.samples = 10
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
    "lime": (0.660, 0.590, 0.475), "lime_d": (0.470, 0.400, 0.305), "granite": (0.335, 0.165, 0.125),
}


def materials(P, winter, extra=None):
    m = H.materials(P, winter)

    def add(key, color, **kw):
        m[key] = bmat("tt_" + key, color, P, **kw)
    for key, c in WALLS.items():
        add(key, c, rough=0.9, spec=0.14, noise=(2.2, 0.05), noise2=(0.5, 0.035, 0.35, 0.65), streak=(1.3, 0.06, True), grime=(0.14, 0.3, 1.6), bump=(60, 0.15))
    add("copper", (0.170, 0.360, 0.300), rough=0.6, spec=0.3, noise=(1.8, 0.09), streak=(1.2, 0.12, True))
    add("copper_d", (0.085, 0.190, 0.160), rough=0.7, spec=0.2)
    add("kick", (0.075, 0.080, 0.085), rough=0.6, spec=0.3)
    add("alu", (0.50, 0.51, 0.51), rough=0.45, spec=0.4)
    add("frame_d", (0.045, 0.048, 0.050), rough=0.5, spec=0.35)
    add("frame_g", (0.045, 0.110, 0.085), rough=0.5, spec=0.35)
    add("frame_w", (0.180, 0.085, 0.038), rough=0.55, spec=0.3)
    add("shop_lo", (0.165, 0.198, 0.212), rough=0.12, spec=0.5)
    add("shop_hi", (0.340, 0.395, 0.418), rough=0.12, spec=0.5)
    for i, c in enumerate(((0.045, 0.100, 0.105), (0.062, 0.135, 0.138), (0.090, 0.180, 0.180), (0.128, 0.235, 0.230), (0.178, 0.300, 0.292), (0.240, 0.375, 0.362))):
        add(f"t{i}", c, rough=0.10, spec=0.5)
    for i, c in enumerate(((0.62, 0.56, 0.44), (0.55, 0.57, 0.56), (0.66, 0.50, 0.36))):
        add(f"cur{i}", c, rough=0.9, spec=0.1)
    for key, c in (("red", (0.50, 0.055, 0.040)), ("yellow", (0.76, 0.50, 0.06)), ("green", (0.060, 0.200, 0.095)), ("blue", (0.050, 0.150, 0.330)), ("teal", (0.045, 0.250, 0.250)),
                   ("orange", (0.70, 0.250, 0.045)), ("ivory", (0.78, 0.74, 0.64)), ("wine", (0.230, 0.040, 0.050)), ("navy", (0.030, 0.055, 0.115))):
        add(key, c, rough=0.75, spec=0.18, noise=(3, 0.04))
    add("wood_l", (0.46, 0.265, 0.125), rough=0.65, spec=0.25, noise=(2.2, 0.09))
    add("decking", (0.36, 0.215, 0.115), rough=0.75, spec=0.2, noise=(2.2, 0.09))
    add("linen", (0.74, 0.74, 0.70), rough=0.9, spec=0.1)
    add("roof_g", (0.215, 0.245, 0.205), rough=0.9, spec=0.15, noise=(0.9, 0.06), noise2=(0.4, 0.07, 0.42, 0.58), bump=(40, 0.15))
    add("zinc", (0.255, 0.280, 0.300), rough=0.6, spec=0.3, noise=(1.2, 0.05))
    add("water", (0.075, 0.235, 0.270), rough=0.12, spec=0.5, noise=(1.6, 0.14))
    add("foam", (0.62, 0.72, 0.74), rough=0.5, spec=0.3)
    add("soil2", (0.110, 0.075, 0.046), rough=0.96, spec=0.1, noise=(3, 0.15))
    add("concrete_l", (0.47, 0.455, 0.42), rough=0.9, spec=0.15, noise=(3.0, 0.05), noise2=(0.4, 0.05, 0.35, 0.65))
    add("rail_g", (0.36, 0.47, 0.47), rough=0.2, spec=0.5)
    paves = {"A": ((0.400, 0.372, 0.325), 1.65, 0.05, 0.82), "B": ((0.300, 0.268, 0.228), 1.65, 0.05, 0.84), "C": ((0.350, 0.205, 0.145), 0.825, 0.07, 0.86), "D": ((0.520, 0.480, 0.405), 1.1, 0.05, 0.86)}
    for i, (c, w, var, joint) in paves.items():              # pave は冬に雪で埋まる舗装、clear は除雪して雪が斑に残る舗装
        m[f"pave{i}"] = ground(f"tt_pave{i}", c, P, panel=(w, w), var=var, joint=joint)
        m[f"clear{i}"] = ground(f"tt_clear{i}", c, P, panel=(w, w), var=var, joint=joint)
    add("lane", (0.092, 0.094, 0.098), rough=0.95, spec=0.1, noise=(3.0, 0.08), noise2=(0.18, 0.09, 0.35, 0.65))
    if extra:
        extra(m, add)
    if winter:
        white = F.snow_ground_mat(P, "tt_snow_ground")
        for key in ("paveA", "paveB", "paveC", "paveD", "soil2"):
            m[key] = white
        for key, amt in (("decking", 0.92), ("concrete_l", 0.92), ("alu", 0.7), ("copper", 0.75), ("roof_g", 0.92), ("zinc", 0.92), ("water", 0.55), ("foam", 0.8), ("wood_l", 0.9), ("greyw", 0.9), ("bronze", 0.7), *((q, 0.9) for q in WALLS if q not in ("greyw", "bronze"))):
            F.snowy(m[key], P, amt)
        for key in ("clearA", "clearB", "clearC", "clearD"):
            F.snowy(m[key], P, 0.74, scale=0.26, bare=0.72, band=(0.36, 0.62))
        F.snowy(m["lane"], P, 0.88, scale=0.30, bare=0.55, band=(0.36, 0.60))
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


GOODS = ("orange", "yellow", "teal", "wine", "ivory", "green", "wood_l", "red")


# 夜の灯りの板: ガラスの縁から LIT_G（約 1px）内側に置く。窓の桟・階の境は暗いまま残り、大きい 1 枚の板に見えない
LIT_G = 0.20


def pane(W, u0, u1, z0, z1, d, lo="glass_lo", hi="glass_hi", split=0.6, light=None):
    """枠に囲まれたガラス 1 枚。下（split まで）は濃く、上は空の映りで明るい。light: 夜の灯り（縁を残して内側だけ）"""
    zm = z0 + (z1 - z0) * split
    W.box(lo, u0, u1, 0.0, d, z0, zm)
    W.box(hi, u0, u1, 0.0, d, zm, z1)
    if light:
        g = min(LIT_G, (u1 - u0) * 0.22)
        W.box(W.k.lit(lo, light), u0 + g, u1 - g, 0.0, d + 0.012, z0 + 0.17, zm)
        W.box(W.k.lit(hi, light), u0 + g, u1 - g, 0.0, d + 0.012, zm, z1 - 0.17)


def curtains(W, u0, u1, z0, z1, d, seed, rate=42):
    """窓ごとに選ぶカーテン・ブラインド（両側・片側・上だけ・無し）。付けたら True"""
    c, w, h = pick(seed, 5), u1 - u0, z1 - z0
    mt = f"cur{pick(seed, 8) % 3}"
    if c < rate * 0.38:
        for q0, q1 in ((u0, u0 + w * 0.26), (u1 - w * 0.26, u1)):
            W.box(mt, q0 + 0.01, q1 - 0.01, 0.0, d, z0 + 0.01, z1 - 0.01)
    elif c < rate * 0.72:
        W.box(mt, u0 + 0.01, u0 + w * 0.42, 0.0, d, z0 + 0.01, z1 - 0.01)
    elif c < rate:
        W.box(mt, u0 + 0.01, u1 - 0.01, 0.0, d, z0 + h * 0.55, z1 - 0.01)
    return c < rate


def win(W, u, z, w, h, nx=2, frame="sash_w", sill="wstone", lo="glass_lo", hi="glass_hi", light=None, cur=None, fw=0.13, bar=0.12, rate=42):
    """枠付きの窓。nx 枚に桟で割る。cur: カーテンの種（None で無し）。点く窓（light）には掛けない。
    点く窓は 1 枚ずつ灯し、2 枚割りの小さい窓は、桟だけを弱く灯す（暗い桟が残ると、等倍で幅 1px の縦線 2 本に見える。docs/player-color.md の「小さい窓」）"""
    k, a0, a1 = W.k, u - w / 2, u + w / 2
    W.box(frame, a0 - fw, a1 + fw, -0.06, 0.05, z - fw, z + h + fw)
    small = nx == 2 and w < 2.2
    if small or not light:
        pane(W, a0, a1, z, z + h, 0.062, lo, hi, light=light)
    else:
        for i in range(nx):
            pane(W, a0 + w * i / nx, a0 + w * (i + 1) / nx, z, z + h, 0.062, lo, hi, light=light if pick(cur or 0, i, 3) % 4 or i == 0 else None)
    if not light and cur is not None:
        curtains(W, a0, a1, z, z + h, 0.078, cur, rate)
    for i in range(1, nx):
        c = a0 + i * w / nx
        W.box(k.lit(frame, "floor") if light and small else frame, c - bar / 2, c + bar / 2, 0.0, 0.10, z, z + h)
    if sill:
        W.box(sill, a0 - 0.24, a1 + 0.24, -0.02, 0.22, z - fw - 0.17, z - fw)
        W.cap(a0 - 0.24, a1 + 0.24, 0.0, 0.22, z - fw, 0.08, 0.0)


def storefront(W, u0, u1, z0, z1, frame="alu", panes=None, doors=(), kick=0.45, seed=0, light="entrance", transom=0.60, goods=True, door_w=1.9, lo="shop_lo", hi="shop_hi"):
    """店先: 腰・方立で割ったガラス・上の欄間・両開きの戸・ガラスの前の商品の塊（1 枚に大小 2 つ。細かいと等倍で点に見える）。
    夜は、ガラス 1 枚ずつ（方立と欄間の境は暗いまま）を灯し、欄間は一段弱くする"""
    k, L = W.k, u1 - u0
    n = panes or max(1, round(L / 1.9))
    zt = z1 - transom
    W.box("kick", u0, u1, -0.05, 0.10, z0, z0 + kick)
    W.box(frame, u0, u1, -0.05, 0.14, z1 - 0.14, z1)
    W.box(frame, u0, u1, -0.05, 0.12, zt - 0.07, zt + 0.07)
    busy = [(c - door_w / 2 - 0.2, c + door_w / 2 + 0.2) for c in doors]
    for i in range(n):
        a, b = u0 + L * i / n, u0 + L * (i + 1) / n
        r = pick(seed, i)
        door = any(a < q1 and q0 < b for q0, q1 in busy)
        pane(W, a, b, z0 + kick, zt, 0.02, lo, hi, 0.55, None if door else light)
        pane(W, a, b, zt, z1 - 0.02, 0.018, hi, hi, 0.5)
        if goods and not door:
            q = a + (b - a) * (0.60 if r % 2 else 0.40)
            for j, (p0, p1) in enumerate(((a + 0.22, q), (q, b - 0.22))):
                W.box(k.lit(GOODS[(r + 3 * j) % len(GOODS)], "warm_dim" if light else None), p0, p1, 0.0, 0.055 + 0.01 * j, z0 + kick, z0 + kick + (0.95 if j == r % 2 else 0.55))
    for i in range(n + 1):
        c = u0 + L * i / n                                # 両端は 0.02 外へ出し、ガラス・腰の端の面と重ねない
        W.box(frame, max(u0 - 0.02, c - 0.08), min(u1 + 0.02, c + 0.08), -0.045, 0.142, z0 - 0.01, z1 + 0.01)
    for c in doors:
        W.box("ivory" if frame == "frame_d" else frame, c - door_w / 2 - 0.14, c + door_w / 2 + 0.14, -0.05, 0.155, z0, zt + 0.045)
        for s in (-1, 1):
            q = sorted((c + s * 0.08, c + s * (door_w / 2 - 0.02)))
            W.box("frame_d", *q, 0.0, 0.17, z0 + 0.02, zt - 0.12)
            W.box(k.lit(lo, light), q[0] + 0.08, q[1] - 0.08, 0.0, 0.185, z0 + 0.32, z0 + 1.4)
            W.box(k.lit(hi, light), q[0] + 0.08, q[1] - 0.08, 0.0, 0.185, z0 + 1.4, zt - 0.22)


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
    W.cap(u0, u1, 0.0, out, z1, 0.11, 0.0)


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


# ---------- 屋根 ----------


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


def skylight(k, x0, x1, y0, y1, z, n=5, rise=1.25):
    """越屋根形の天窓（棟が x の向き）: 白い立ち上がり・ガラスの 2 面・桟。冬は棟の側に雪が残る"""
    ym, zb, zc = (y0 + y1) / 2, z + 0.42, z + 0.42 + rise
    k.box("fin", x0 - 0.3, x1 + 0.3, y0 - 0.2, y1 + 0.2, z - 0.02, zb)
    for ya, mt in ((y1, "s4"), (y0, "s3")):
        k.convex(mt, [(x, y, h) for x in (x0, x1) for y, h in ((ya, zb - 0.02), (ym, zb - 0.02), (ym, zc))], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (0, 2, 5, 3)])
        for i in range(n + 1):
            c = x0 + (x1 - x0) * i / n
            k.bar("fin", (c, ya, zb + 0.03), (c, ym, zc + 0.03), 0.17)
        if k.snowy:
            q = [(x, ym + (ya - ym) * f, zc + (zb - zc) * f + 0.10) for x, f in ((x0 + 0.15, 0.56), (x1 - 0.15, 0.56), (x1 - 0.15, 0.0), (x0 + 0.15, 0.0))]
            k.convex("snow", q + [(a, b, c + 0.13) for a, b, c in q], QUADS)
    k.box("fin", x0 - 0.1, x1 + 0.1, ym - 0.12, ym + 0.12, zc - 0.05, zc + 0.12)


def vent(k, x, y, z, h=1.2, r=0.34):
    """屋上の換気の筒（亜鉛の板。円い笠）"""
    k.rod("stone_d", x, y, z - 0.05, z + 0.16, r + 0.16, n=12)
    k.rod("zinc", x, y, z + 0.1, z + h, r, n=12)
    k.rod("alu", x, y, z + h, z + h + 0.36, r + 0.26, 0.08, 12)
    k.disc(x, y, z + h + 0.06, r + 0.22, 0.34)


def vent_block(k, x0, x1, y0, y1, z, h=1.7, wall="terra"):
    """台所と風呂の換気の煙突（長い箱。側面に暗い口、上に笠石）"""
    k.box(wall, x0, x1, y0, y1, z - 0.05, z + h)
    k.box("concrete_l", x0 - 0.14, x1 + 0.14, y0 - 0.14, y1 + 0.14, z + h, z + h + 0.2)
    k.cap(x0 - 0.14, x1 + 0.14, y0 - 0.14, y1 + 0.14, z + h + 0.2, 0.16)
    for W in walls(k, (x0, x1, y0, y1)).values():
        n = max(1, round(W.L / 1.0))
        for u in spread(0.1, W.L - 0.1, n):
            W.box("unit_d", u - 0.28, u + 0.28, 0.0, 0.05, z + h - 0.75, z + h - 0.22)


def water_house(k, x0, x1, y0, y1, z, h=1.9, leg=0.7, mt="panel"):
    """角形の給水槽（板を継いだ箱。鉄の台・点検口）"""
    for x in spread(x0, x1, 3):
        k.box("steel", x - 0.12, x + 0.12, y0 + 0.1, y1 - 0.1, z, z + leg)
    k.box(mt, x0, x1, y0, y1, z + leg, z + leg + h)
    for W in walls(k, (x0, x1, y0, y1)).values():
        n = max(2, round(W.L / 1.1))
        for i in range(1, n):
            u = W.L * i / n
            W.box("unit", u - 0.06, u + 0.06, 0.0, 0.06, z + leg + 0.02, z + leg + h - 0.02)
        W.box("unit", 0.02, W.L - 0.02, 0.0, 0.055, z + leg + h * 0.5 - 0.06, z + leg + h * 0.5 + 0.06)
    k.box("unit", x0 - 0.06, x1 + 0.06, y0 - 0.06, y1 + 0.06, z + leg + h, z + leg + h + 0.14)
    k.box("unit", x0 + 0.4, x0 + 1.2, y0 + 0.4, y0 + 1.2, z + leg + h + 0.1, z + leg + h + 0.42)
    k.cap(x0 - 0.06, x1 + 0.06, y0 - 0.06, y1 + 0.06, z + leg + h + 0.14, 0.18)


def drying(k, x0, x1, y0, y1, z, rows=3):
    """屋上の物干し場: 白い柱と竿、幅のある布（冬は竿だけ）"""
    for j in range(rows):
        y = y0 + (y1 - y0) * (j + 0.5) / rows
        for x in (x0, (x0 + x1) / 2, x1):
            k.box("pole", x - 0.09, x + 0.09, y - 0.09, y + 0.09, z, z + 2.0)
        k.box("pole", x0, x1, y - 0.07, y + 0.07, z + 1.88, z + 2.02)
        x, i = x0 + 0.3, 0
        while x < x1 - 1.3 and not k.snowy:
            w = 1.15 + 0.011 * pick(j, i)
            if (i + j) % 5 != 3 and x + w < x1 - 0.15:
                k.box(("linen", "linen", "rail_g", "linen", "rose", "linen")[(i + 2 * j) % 6], x, x + w, y - 0.04, y + 0.04, z + 0.5 + 0.004 * pick(i, j, 1), z + 1.9)
            x += w + 0.22
            i += 1


def pergola(k, x0, x1, y0, y1, z, n=13, h=2.6):
    """つる棚（桟は x の向き）。冬は棚の全体に雪が渡る（桟ごとに載せると、影と交ざって市松に見える）"""
    for x in (x0 + 0.6, x1 - 0.6):
        for y in (y0 + 0.4, y1 - 0.4):
            k.box("wood_l", x - 0.13, x + 0.13, y - 0.13, y + 0.13, z, z + h)
        k.box("wood_l", x - 0.11, x + 0.11, y0, y1, z + h - 0.1, z + h + 0.02)
    for i in range(n):
        y = y0 + 0.15 + (y1 - y0 - 0.3) * i / (n - 1)
        k.box("wood_l", x0, x1, y - 0.12, y + 0.12, z + h, z + h + 0.18)
    k.cap(x0 + 0.05, x1 - 0.05, y0, y1, z + h + 0.16, 0.18, 0.0)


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
    """パラソルとテーブル・椅子。b を渡すと 2 色の縞。冬は、閉じて縛った傘に雪が少し載り、椅子は片付けてある"""
    k.rod("alu", x, y, z, z + 2.5, 0.07, n=6)
    if k.snowy:
        k.rod(b or a, x, y, z + 1.05, z + 1.60, 0.20, 0.30, 8)
        k.rod(b or a, x, y, z + 1.60, z + 2.62, 0.30, 0.07, 8)
        k.rod("snow", x, y, z + 2.05, z + 2.78, 0.25, 0.07, 8)
        k.rod("ivory", x, y, z + 0.68, z + 0.78, 0.55, n=12)
        k.disc(x, y, z + 0.78, 0.55, 0.14)
        return
    n = 8
    for i in range(n):
        t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p = [(x + r * math.cos(t), y + r * math.sin(t)) for t in (t0, t1)]
        k.convex(a if i % 2 == 0 or not b else b, [(x, y, z + 2.72), (*p[0], z + 2.20), (*p[1], z + 2.20), (x, y, z + 2.60), (*p[0], z + 2.02), (*p[1], z + 2.02)],
                 [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    k.rod("ivory", x, y, z + 0.68, z + 0.78, 0.55, n=12)
    for i in range(4 if chairs else 0):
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


def bays(k, x0, n, w, y0, y1, along="x"):
    """駐車の枠の線（夏だけ）"""
    if k.snowy:
        return
    for i in range(n + 1):
        c = x0 + i * w
        k.box("line", *((c - 0.09, c + 0.09, y0, y1) if along == "x" else (y0, y1, c - 0.09, c + 0.09)), 0, Z0 + 0.065)
