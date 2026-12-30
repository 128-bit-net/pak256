"""食料品店（2x2 タイル。#1606）の案の部品: 野菜と果物の台・屋台・日よけ・売り場の窓・印（りんご・パン・魚・にんじん）・大きなりんご・荷馬車・駐車場。MIT License。

家具店の parts_old_store.py・furniture_store.py・furniture_store_b.py と、鉄鋼・石油の部品を読むだけで、変えない。
座標は「ゲームの座標」（x = 画面の右下、y = 画面の左下、z = 上。m）。敷地の北の角が (0, 0)、地面の上面は Z0。
等倍は 1m が約 5px なので、野菜の箱は 1 箱 1 色・幅 1.2m（6px）にする。文字・商標は入れず、看板は食べ物の形の印だけ。
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "wood_chain", "blender"))
import furniture_store_b as B  # noqa: E402  裏の面の窓・庇・戸
import parts_old_store as Q  # noqa: E402
from parts_old_store import F, N, O, T, S, Z0, Kit, bmat, site  # noqa: E402,F401
from parts import light_inside  # noqa: E402
from parts_industry import split_layout, turn_site, turned_variants  # noqa: E402,F401

TAU = 2 * math.pi
MARK = Z0 + 0.025
KERB, KERB_IN = 0.55, 0.3        # 縁石の幅と、その下へ地面の板を入れる所
# 野菜と果物: 名前 → (粒の材質, 粒の半径)
PRODUCE = {"apple": ("g_red", 0.21), "orange": ("g_orange", 0.21), "lemon": ("g_yellow", 0.19), "cabbage": ("g_pale", 0.29), "lettuce": ("g_green", 0.27),
           "grape": ("g_purple", 0.19), "potato": ("g_tan", 0.20), "carrot": ("g_orange", 0.17), "tomato": ("g_red", 0.18), "bread": ("g_bread", 0.26), "egg": ("g_white", 0.17),
           "rose": ("fl_pink", 0.25), "daisy": ("fl_white", 0.23), "marigold": ("fl_gold", 0.24), "violet": ("fl_violet", 0.25)}
FLOWERS = ("rose", "daisy", "marigold", "violet")
MIX = ("apple", "cabbage", "orange", "lettuce", "lemon", "grape", "tomato", "potato")
FRUIT = ("orange", "apple", "lemon", "grape", "lettuce")
VEG = ("lettuce", "carrot", "cabbage", "tomato", "potato")
BAKED = ("bread", "egg", "bread", "lemon", "bread")


def mats(P, prefix, joinery=(0.16, 0.040, 0.030), hi=None):
    """家具店の古い形の材質に、食べ物の色・日よけの色を足す。joinery = 店の木部の色（家具店の深緑と分ける）"""
    m = Q.mats(P, prefix)

    def add(key, color, **kw):
        m[key] = bmat(f"{prefix}food_{key}", color, P, **kw)      # bmat は同じ名前の材質を使い回すので、Q.mats と名前を分ける
    for key, c in (("g_red", (0.58, 0.030, 0.022)), ("g_orange", (0.82, 0.235, 0.016)), ("g_yellow", (0.84, 0.560, 0.040)), ("g_green", (0.125, 0.330, 0.035)),
                   ("g_pale", (0.400, 0.560, 0.150)), ("g_purple", (0.150, 0.040, 0.150)), ("g_tan", (0.420, 0.270, 0.130)), ("g_bread", (0.600, 0.300, 0.085)),
                   ("g_white", (0.780, 0.740, 0.640)), ("g_blue", (0.070, 0.190, 0.380))):
        add(key, c, rough=0.6, spec=0.25)
    add("joinery", joinery, rough=0.45, spec=0.4, noise=(1.0, 0.05))
    add("joinery_hi", hi or tuple(min(1, 1.7 * v + 0.02) for v in joinery), rough=0.45, spec=0.4, noise=(1.0, 0.05))
    add("aw_red", (0.360, 0.078, 0.055), rough=0.9, spec=0.08)
    add("aw_gold", (0.500, 0.315, 0.110), rough=0.9, spec=0.08)
    add("aw_blue", (0.082, 0.122, 0.172), rough=0.9, spec=0.08)
    add("aw_leaf", (0.135, 0.205, 0.095), rough=0.9, spec=0.08)
    add("aw_canvas", (0.540, 0.460, 0.325), rough=0.95, spec=0.06, noise=(0.9, 0.06))
    add("aw_ecru", (0.420, 0.355, 0.255), rough=0.95, spec=0.06, noise=(0.9, 0.06))
    for key, c in (("fl_pink", (0.560, 0.190, 0.235)), ("fl_gold", (0.660, 0.400, 0.055)), ("fl_violet", (0.255, 0.145, 0.360)), ("fl_white", (0.640, 0.590, 0.500)), ("fl_leaf", (0.075, 0.165, 0.045))):
        add(key, c, rough=0.8, spec=0.12)
    add("wagon", (0.085, 0.150, 0.205), rough=0.55, spec=0.3, noise=(1.0, 0.05))
    add("water", (0.130, 0.235, 0.265), rough=0.15, spec=0.5)
    add("aw_w", (0.640, 0.585, 0.465), rough=0.9, spec=0.08)
    add("buff", (0.560, 0.390, 0.205), rough=0.92, spec=0.12, noise=(2.2, 0.07), noise2=(0.6, 0.05, 0.35, 0.65), bump=(70, 0.25), streak=(1.4, 0.10, True))
    T.worn_brick(m["buff"], P)
    add("sack", (0.500, 0.385, 0.225), rough=0.95, spec=0.08, noise=(2.0, 0.08))
    add("line", (0.60, 0.59, 0.55), rough=0.9, spec=0.12, noise=(2.5, 0.10))
    add("white", (0.700, 0.685, 0.630), rough=0.6, spec=0.3, noise=(1.2, 0.03), streak=(1.0, 0.06, True))
    add("unit", (0.44, 0.455, 0.45), rough=0.55, spec=0.3, noise=(1.5, 0.05))
    add("unit_d", (0.23, 0.245, 0.25), rough=0.6, spec=0.3)
    m["slate_ridge"] = bmat(prefix + "sridge", (0.235, 0.250, 0.270), P, rough=0.6, spec=0.3)
    m["tile_ridge"] = bmat(prefix + "tridge", (0.235, 0.110, 0.075), P, rough=0.8, spec=0.2)
    return m


def shingles(m, P, key, color, course=0.29, **kw):
    m[key] = Q.shingle(bmat("fd_" + key, color, P, rough=0.75, spec=0.2, noise=(1.2, 0.06)), P, course, **kw)


def slates(m, P, key, color):
    """広い屋根のスレート: 段ごとの石の色の違いに、大きな区画のむら・葺き替えた所・雨の筋を重ねる（1 か所が 4px 以上なので、ざらつかない）"""
    shingles(m, P, key, color, var=0.15, moss=0.30)
    w = T.Wear(m[key], P)
    u = w.op("ADD", w.op("MULTIPLY", w.x, 0.12), w.y)                         # 広い斜面はどれも棟が y の向き
    w.mul(w.ramp(w.cell(u, w.z, 3.0, 1.16, 9.0, 0.5), 0.0, 1.0, 0.94, 1.06))
    w.blend(tuple(1.55 * c for c in color), w.ramp(w.cell(u, w.z, 2.2, 0.58, 21.0, 0.5), 0.930, 0.935, 0.0, 0.30))
    w.mul(w.ramp(w.noise(0.45, 0.06, u, w.z, 3, 27.0), 0.40, 0.62, 1.05, 0.88))
    w.done()


def kerb(k, gap=None):
    """敷地の 4 辺の縁石。手前の歩道の縁と同じ高さと幅で、街の歩道とつなぐ。gap = 手前の辺を切る所（車の出入り口の x0, x1）。
    地面の板は縁石の外の面まで出さない（KERB_IN まで。同じ面に重なると、裏の向きで黒い線が出る）"""
    e = KERB
    front = ((0, S),) if gap is None else ((0, gap[0]), (gap[1], S))
    for q in (*((a, b, S - e, S) for a, b in front), (S - e, S, 0, S - e), (0, e, 0, S - e), (e, S - e, 0, e)):
        k.box("concrete", *q, 0, Z0 + 0.08)


def ground(m, P, key, color, panel, lines=(), dust=0.12, blobs=(), **kw):
    m[key] = F.ground("fd_" + key, color, P, panel=panel, var=0.07, joint=0.78, blobs=list(blobs))
    if panel:
        T.worn_paving(m[key], P, panel, var=0.09, crack=0.0, oil=0.2, dust=dust, lines=lines, **kw)


class Variants(tuple):
    """変種の名前: summer・winter と 4 向き。観点 aspects の案も "summer-o_roof1-o_back2_2"（季節-観点と案の番号…_配置）の名前で描ける"""
    def __new__(cls, aspects):
        v = super().__new__(cls, turned_variants(("summer", "winter")))
        v.aspects = aspects
        return v

    def __contains__(self, name):
        season, _, pick = split(name)
        return season in ("summer", "winter") and all(a in self.aspects and n in (0, 1, 2) for a, n in pick.items())


def split(variant):
    """変種の名前を (季節, 配置, {観点: 案の番号}) に分ける。書いていない観点は 0（土台）"""
    head, layout = split_layout(variant)
    season, *opts = head.split("-")
    return season, layout, {o[:-1]: int(o[-1]) if o[-1].isdigit() else -1 for o in opts}


class Put:
    """向き rot の置き方。局所の u = 幅、v = 前へ、z = 上。rot 0 = 前が +y、1 = +x、2 = −y、3 = −x"""

    def __init__(self, k, x, y, rot=0, z=Z0):
        self.k, self.x, self.y, self.rot, self.z = k, x, y, rot, z

    def at(self, u, v, z=0.0):
        a, b = ((u, v), (v, -u), (-u, -v), (-v, u))[self.rot]
        return (self.x + a, self.y + b, self.z + z)

    def box(self, mt, u0, u1, v0, v1, z0, z1):
        a, b = self.at(u0, v0), self.at(u1, v1)
        self.k.box(mt, *sorted((a[0], b[0])), *sorted((a[1], b[1])), self.z + z0, self.z + z1)

    def quad(self, mt, p, faces=F.QUADS):
        self.k.convex(mt, [self.at(*q) for q in p], faces)

    def bar(self, mt, a, b, w, h=None):
        self.k.bar(mt, self.at(*a), self.at(*b), w, h)

    def ball(self, mt, u, v, z, r):
        self.k.lathe(mt, self.at(u, v, z), ((r, 0.0), (0.88 * r, 0.48 * r), (0.52 * r, 0.86 * r), (0.0, r)), n=8)

    def bin(self, kind, u0, u1, v0, v1, z, h=0.32, seed=0, wood="crate_hi"):
        """野菜・果物の浅い木箱（1 箱 1 種類。山盛り）"""
        mt, r = PRODUCE[kind]
        rnd = random.Random(f"{kind}{u0:.2f}{v0:.2f}{z:.2f}{seed}{self.x:.1f}{self.y:.1f}")
        self.box(wood, u0, u1, v0, v1, z, z + h)
        leafy = kind in FLOWERS
        self.box("fl_leaf" if leafy else mt, u0 + 0.09, u1 - 0.09, v0 + 0.09, v1 - 0.09, z + h - 0.05, z + h + (0.16 if leafy else 0.07))
        gap = (2.05 if leafy else 1.75) * r                                       # 花は間を空けて葉を見せる
        nu, nv = max(1, round((u1 - u0 - 0.15) / gap)), max(1, round((v1 - v0 - 0.12) / gap))
        for i in range(nu):
            for j in range(nv):
                q = (i + 0.5) / nu, (j + 0.5) / nv
                up = 0.20 * (1 - abs(2 * q[0] - 1)) * (1 - abs(2 * q[1] - 1)) + rnd.uniform(0, 0.05)
                self.ball(mt, u0 + 0.08 + (u1 - u0 - 0.16) * q[0] + rnd.uniform(-0.03, 0.03), v0 + 0.07 + (v1 - v0 - 0.14) * q[1], z + h + up, r)
                if kind == "carrot" and j == 0:
                    self.ball("g_green", u0 + 0.08 + (u1 - u0 - 0.16) * q[0], v0 + 0.12, z + h + 0.12, 0.2)


# ---------- 台・屋台 ----------
def stand(k, x, y, w, rot=0, kinds=MIX, tiers=3, z=Z0, deep=0.80, z0=0.45, up=0.40, shift=3):
    """店先のひな壇の台。(x, y) = 奥の辺の中心、w = 幅。手前ほど低い tiers 段に、1.2m ごとの箱を並べる"""
    p = Put(k, x, y, rot, z)
    n = max(1, round(w / 1.2))
    for t in range(tiers):
        v0, zt = deep * (tiers - 1 - t), z0 + up * t
        p.box("wood", -w / 2 + 0.05, w / 2 - 0.05, v0 + 0.03, v0 + deep - 0.06, 0, zt)
        for i in range(n):
            u0 = -w / 2 + w * i / n
            p.bin(kinds[(i + t * shift) % len(kinds)], u0 + 0.05, u0 + w / n - 0.05, v0 + 0.02, v0 + deep - 0.02, zt, 0.26)


def stall(k, x, y, w=4.4, rot=0, a="aw_red", kinds=MIX, tiers=2, b="aw_w"):
    """市の屋台: 切妻の布の屋根・4 本の柱・ひな壇の台。(x, y) = 中心。b を a と同じにすると無地の布"""
    p = Put(k, x, y, rot)
    d, ze, zr = 1.75, 2.65, 3.55
    for u in (-w / 2 + 0.15, w / 2 - 0.15):
        for v in (-1.35, 1.35):
            p.box("wood_hi", u - 0.08, u + 0.08, v - 0.08, v + 0.08, 0, ze + 0.15)
    n = 2 * round(w / 1.8) + 1
    for i in range(n):
        u0, u1 = -w / 2 - 0.2 + (w + 0.4) * i / n, -w / 2 - 0.2 + (w + 0.4) * (i + 1) / n
        mt = b if i % 2 else a
        for s in (-1, 1):
            p.quad(mt, [(u, v, h) for u in (u0, u1) for v, h in ((0.0, zr - 0.08), (0.0, zr), (s * d, ze), (s * d, ze - 0.08))])
            p.box(mt, u0, u1, *sorted((s * d, s * (d + 0.07))), ze - 0.42 + (0.09 if i % 2 else 0), ze)
    if "snow" in k.m:                                                         # 雪は棟の側だけ。軒の側に布の色を残す
        for s in (-1, 1):
            c, h = 0.66 * d, zr - 0.66 * (zr - ze)
            p.quad("snow", [(u, v, z) for u in (-w / 2 - 0.12, w / 2 + 0.12) for v, z in ((0.0, zr - 0.02), (0.0, zr + 0.14), (s * c, h + 0.10), (s * c, h - 0.02))])
    q = p.at(0, -0.75)
    stand(k, q[0], q[1], w - 0.7, rot, kinds, tiers, deep=0.85, z0=0.55, up=0.42)


def parasol(k, x, y, r=1.7, z=2.35, h=0.75, a="aw_red", b="aw_w"):
    k.rod("frame", x, y, Z0, Z0 + z + h, 0.07, n=8)
    for i in range(8):
        q = [(x + r * math.cos(TAU * (i + j) / 8), y + r * math.sin(TAU * (i + j) / 8), Z0 + z) for j in (0, 1)]
        k.convex(b if i % 2 else a, [(x, y, Z0 + z + h), *q, (x, y, Z0 + z)], [(0, 1, 2), (1, 2, 3), (0, 1, 3), (0, 2, 3)])


def low_bins(k, x, y, cols, kinds, rot=0, s=1.35, rows=1):
    """地面に置いた大きな木箱（かぼちゃ・芋など）"""
    p = Put(k, x, y, rot)
    for i in range(cols):
        for j in range(rows):
            u, v = (i - (cols - 1) / 2) * (s + 0.12), j * (s + 0.12)
            p.bin(kinds[(i + 2 * j) % len(kinds)], u - s / 2, u + s / 2, v, v + s, 0.08, 0.72, wood="crate")
            p.box("crate_hi", u - s / 2 - 0.03, u + s / 2 + 0.03, v + s - 0.02, v + s + 0.04, 0.55, 0.80)


def barrel(k, x, y, top=None):
    B.barrel(k, x, y)
    if top:
        Put(k, x, y).ball(PRODUCE[top][0], 0, 0, 1.02, 0.36)


def sacks(k, x, y, n=3, seed=1):
    rnd = random.Random(seed)
    for i in range(n):
        s = rnd.uniform(0.95, 1.15)
        k.lathe("sack", (x + 0.8 * (i % 3) + rnd.uniform(-0.1, 0.1), y + 0.75 * (i // 3), Z0), [(s * r, s * z) for r, z in ((0.33, 0), (0.42, 0.22), (0.38, 0.55), (0.15, 0.78), (0.20, 0.92), (0.0, 0.88))], n=12)


def churn(k, x, y, z=Z0):
    k.lathe("coil", (x, y, z), ((0.30, 0), (0.30, 0.62), (0.17, 0.80), (0.17, 0.92), (0.24, 0.94), (0.24, 1.02), (0, 1.04)), n=14)


def crates(k, x, y, seed=1):
    """空き箱と荷の木箱の積み重ね（4 面とも枠がある）"""
    rnd = random.Random(seed)
    N.crate4(k, x, y, 1.7, 1.5, 1.2)
    N.crate4(k, x + 0.1, y - 0.05, 1.4, 1.2, 0.95, Z0 + 1.2)
    N.crate4(k, x + 1.75, y + rnd.uniform(-0.2, 0.2), 1.4, 1.4, 1.0)


def farm_wagon(k, P, m, x, y, rot=0, kinds=("cabbage", "potato", "apple", "carrot"), paint="wagon"):
    """野菜を積んで来た、屋根の無い荷馬車（馬は外してある）。前は rot の向き。荷台・車輪・梶棒は、家具店の箱馬車（Q.furniture_wagon）と同じ大きさ"""
    p = Put(k, x, y, rot)
    p.box("iron", -0.75, 0.75, -2.2, 2.9, 0.50, 0.72)
    p.box("wood", -1.08, 1.08, -2.5, 2.2, 0.72, 0.95)
    for u in (-1.10, 1.02):
        p.box(paint, u, u + 0.08, -2.5, 2.2, 0.92, 1.62)
        p.box("van_hi", u - 0.02, u + 0.10, -2.54, 2.24, 1.60, 1.70)
    for v in (-2.54, 2.14):
        p.box(paint, -1.08, 1.08, v, v + 0.08, 0.92, 1.70)
    n = len(kinds)
    for i, kd in enumerate(kinds):
        v = -2.44 + 4.58 * i / n
        p.bin(kd, -1.0, 1.0, v, v + 4.58 / n - 0.03, 0.95, 0.72)
    p.box("wood", -0.95, 0.95, 2.2, 2.95, 1.25, 1.42)
    p.box(paint, -0.95, 0.95, 2.85, 2.98, 0.75, 1.25)
    for u in (-0.45, 0.45):
        p.bar("wood", (u, 2.9, 0.62), (u, 5.3, 0.10), 0.12)
    for v, r in ((-1.55, 0.62), (1.75, 0.50)):
        for u in (-1.18, 1.18):
            q = p.at(u, v)
            Q.wood_wheel(k, P, m, q[0], q[1], r, "x" if rot % 2 == 0 else "y")


def handcart(k, P, m, x, y, kinds=("orange", "lettuce")):
    F.handcart(k, P, m, x, y, load=False)
    p = Put(k, x, y, 0)
    for i, kd in enumerate(kinds):
        p.bin(kd, -1.2 + 1.2 * i, -0.05 + 1.2 * i, -0.6, 0.6, 1.0, 0.36)


# ---------- 売り場の窓 ----------
GOODS = ("g_red", "g_yellow", "g_white", "g_green", "g_orange", "g_blue", "g_bread", "g_pale", "g_white")


def shelves(k, side, p, a0, a1, d, z0, z1, seed=1, pal=GOODS):
    """窓の奥の、色とりどりの品の並ぶ棚（面 side の壁 p から奥へ d m の所）"""
    rnd = random.Random(seed)
    n = max(2, round((z1 - z0) / 0.85))
    for j in range(n):
        z, e = z0 + (z1 - z0) * j / n, d - 0.45 * (n - 1 - j) / n
        k.wall("wood_hi", side, p, a0 + 0.1, a1 - 0.1, -d - 0.02, -e + 0.32, z, z + 0.09)
        a = a0 + 0.15
        while a < a1 - 0.45:
            w = rnd.uniform(0.55, 1.0)
            k.wall(rnd.choice(pal), side, p, a, min(a1 - 0.12, a + w - 0.06), -d, -e + 0.26, z + 0.09, z + rnd.uniform(0.42, 0.66))
            a += w


def glazed(k, side, p, a0, a1, z0, z1, panes=3, paper="paper0", dep=1.35, frame="frame", seed=1, pal=GOODS):
    """奥行きのある売り場の窓。窓の奥の壁・棚・薄いガラス・枠"""
    k.wall(paper, side, p, a0, a1, -dep - 0.1, -dep, z0, z1)
    for a in (a0, a1 - 0.07):
        k.wall(paper, side, p, a, a + 0.07, -dep, -0.2, z0, z1)
    k.wall("linen", side, p, a0, a1, -dep, -0.05, z0, z0 + 0.08)
    shelves(k, side, p, a0 + 0.1, a1 - 0.1, dep - 0.02, z0 + 0.08, z1 - 0.35, seed, pal)
    g = Kit(k.P, k.m, "fd_window")                                            # ガラスは別の物にして、縁を残して夜に点ける（家具店の陳列窓と同じ）
    g.wall("pane", side, p, a0, a1, -0.12, -0.09, z0 + 0.08, z1)
    before = set(k.P.children)
    g.flush()
    light_inside(k.P, before, side, a0 + 0.12, a1 - 0.2, z0 + 0.25, z1 - 0.3, {k.m["pane"]: "warm_dim"})
    for i in range(1, panes):
        c = a0 + (a1 - a0) * i / panes
        k.wall(frame, side, p, c - 0.06, c + 0.06, -0.14, 0.03, z0, z1)
    for b in ((a0 - 0.2, a0, z0 - 0.2, z1 + 0.2), (a1, a1 + 0.2, z0 - 0.2, z1 + 0.2), (a0, a1, z1, z1 + 0.2), (a0, a1, z0 - 0.2, z0)):
        k.wall(frame, side, p, b[0], b[1], -0.3, 0.12, b[2], b[3])


def shopfront(k, side, p, a0, a1, z0, z1, top, wall, bays, frame="frame", dep=1.35, m0=0.45, base=None, panes=3, seed=1, pal=GOODS):
    """壁の面 side に、bays = [(種類, 幅の比)…] の売り場の窓（"w"）・壁（"s"）・ガラス戸（"d"）を並べる。壁の厚さは dep + 0.1"""
    base = base or wall
    total = sum(w for _, w in bays)
    a = a0
    k.wall(wall, side, p, a0, a1, -dep - 0.1, 0, z1 + 0.18, top)
    for i, (kind, w) in enumerate(bays):
        b = a + (a1 - a0) * w / total
        if kind == "w":
            k.wall(base, side, p, a, b, -dep - 0.1, 0, Z0, z0 - 0.18)
            for q0, q1 in ((a, a + m0 - 0.02), (b - m0 + 0.02, b)):
                k.wall(wall, side, p, q0, q1, -dep - 0.1, 0, z0 - 0.2, z1 + 0.2)
            glazed(k, side, p, a + m0, b - m0, z0, z1, panes, f"paper{(i + seed) % 5}", dep, frame, seed * 10 + i, pal)
        else:
            k.wall(wall, side, p, a, b, -dep - 0.1, 0, Z0, z1 + 0.2)
            if kind == "d":
                doors(k, side, p, (a + b) / 2, b - a - 0.7, z1 - Z0, frame)
        a = b


def doors(k, side, p, a, w, h, frame="frame", z=Z0):
    """店の入口のガラス戸と、上の明かり取り"""
    k.wall(frame, side, p, a - w / 2 - 0.18, a + w / 2 + 0.18, -0.02, 0.14, z, z + h + 0.18)
    n = max(2, round(w / 1.05))
    for i in range(n):
        c0, c1 = a - w / 2 + w * i / n + 0.06, a - w / 2 + w * (i + 1) / n - 0.06
        k.wall("glass_lo", side, p, c0, c1, 0, 0.17, z + 0.22, z + h * 0.7)
        k.wall("glass_hi", side, p, c0, c1, 0, 0.17, z + h * 0.7 + 0.13, z + h)
        k.wall(F.lit(k, "glass_lo", "entrance"), side, p, c0 + 0.12, c1 - 0.12, 0, 0.185, z + 0.34, z + h * 0.7 - 0.1)


def awning(k, side, p, a0, a1, z, out=2.3, drop=0.95, a="aw_red", b="aw_w", stripe=0.95):
    """縞の布の日よけ（4 面のどれにも付く）"""
    n = max(3, round((a1 - a0) / stripe))
    n += 1 - n % 2
    for i in range(n):
        q0, q1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        mt = b if i % 2 else a
        k.convex(mt, [N.out_at(side, p, q, d, h) for q in (q0, q1) for d, h in ((0.0, z - 0.12), (0.0, z), (out, z - drop), (out, z - drop - 0.10))], F.QUADS)
        k.wall(mt, side, p, q0, q1, out - 0.05, out + 0.05, z - drop - (0.32 if i % 2 else 0.42), z - drop - 0.01)
    if "snow" in k.m:                                                         # 雪は壁の側だけ
        e = 0.62
        k.convex("snow", [N.out_at(side, p, q, d, h) for q in (a0 + 0.08, a1 - 0.08) for d, h in ((0.0, z - 0.02), (0.0, z + 0.14), (e * out, z - e * drop + 0.10), (e * out, z - e * drop - 0.02))], F.QUADS)


def arch_light(k, mt, light, side, p, a, z, w, h, d, g=0.22):
    """arch の口（引数は同じ。d は口の前の面）を夜に点ける。縁 g m は残す"""
    arch(k, F.lit(k, mt, light), side, p, a, z + g, w - 2 * g, h - 2 * g, 0, d + 0.01)


def arch(k, mt, side, p, a, z, w, h, d0, d1, n=14):
    """半円の頭の口（w = 幅、h = 頭までの高さ）"""
    r = w / 2
    k.prism(mt, side, p, [(a + r, z), (a - r, z)] + [(a - r * math.cos(math.pi * i / n), z + h - r + r * math.sin(math.pi * i / n)) for i in range(n + 1)], d0, d1)


# ---------- 印 ----------
def circle(a, z, r, n=24, sx=1.0):
    return [(a + sx * r * math.cos(TAU * i / n), z + r * math.sin(TAU * i / n)) for i in range(n)]


def mark(k, name, side, p, a, z, h, d=0.10):
    """食べ物の印。a は中心、z は下端、h は高さ"""
    def poly(mt, pts, e=0.0):
        k.prism(mt, side, p, [(a + u * h, z + v * h) for u, v in pts], 0.0, d + e)
    if name == "apple":
        for s in (-1, 1):
            poly("g_red", circle(0.17 * s, 0.38, 0.36))
        poly("wood", [(-0.05, 0.66), (0.05, 0.66), (0.09, 0.95), (0.0, 0.95)], 0.02)
        poly("g_green", [(0.06, 0.76), (0.20, 0.98), (0.46, 1.0), (0.32, 0.78)], 0.03)
    elif name == "bread":
        poly("g_bread", circle(0.0, 0.42, 0.40, sx=1.75))
        for u in (-0.36, 0.0, 0.36):
            poly("g_white", [(u - 0.12, 0.30), (u - 0.02, 0.30), (u + 0.14, 0.66), (u + 0.04, 0.66)], 0.02)
    elif name == "fish":
        poly("g_blue", circle(-0.12, 0.45, 0.34, sx=1.7))
        poly("g_blue", [(0.34, 0.45), (0.82, 0.12), (0.82, 0.78)])
        poly("g_white", circle(-0.44, 0.53, 0.075, 10), 0.02)
    elif name == "carrot":
        poly("g_orange", [(-0.26, 0.66), (0.0, 0.0), (0.26, 0.66), (0.14, 0.74), (-0.14, 0.74)])
        for u in (-0.24, 0.0, 0.24):
            poly("g_green", [(u * 0.3 - 0.06, 0.70), (u * 0.3 + 0.06, 0.70), (u + 0.09, 1.08), (u - 0.09, 1.08)], 0.02)


def roundel(k, name, side, p, a, z, r, ring="joinery", face="frame", d=0.16):
    """丸い看板（中心 a, z）"""
    k.prism(ring, side, p, circle(a, z, r), 0.0, d)
    k.prism(face, side, p, circle(a, z, r - 0.2), 0.0, d + 0.04)
    q = p + (d + 0.04) * (1 if side[0] == "+" else -1)
    h = r * (1.05 if name in ("bread", "fish") else 1.3)
    mark(k, name, side, q, a, z - h * (0.45 if name in ("bread", "fish") else 0.5), h, 0.06)


def board(k, side, p, a0, a1, z0, z1, names, face="frame", rim="joinery", d=0.14):
    """横長の看板に印を並べる"""
    k.wall(rim, side, p, a0, a1, 0, d, z0, z1)
    k.wall(face, side, p, a0 + 0.18, a1 - 0.18, 0, d + 0.04, z0 + 0.18, z1 - 0.18)
    q = p + (d + 0.04) * (1 if side[0] == "+" else -1)
    for i, nm in enumerate(names):
        h = (z1 - z0) * (0.62 if nm in ("bread", "fish") else 0.66)
        mark(k, nm, side, q, a0 + (a1 - a0) * (i + 0.5) / len(names), z0 + (z1 - z0) * 0.18, h, 0.06)


def big_apple(k, x, y, z, s, mt="g_red"):
    """大きなりんご（どこから見ても同じ形の目印）。s = 直径"""
    k.lathe(mt, (x, y, z), [(s * r, s * q) for r, q in ((0.0, 0.07), (0.14, 0.01), (0.25, 0.02), (0.36, 0.12), (0.45, 0.28), (0.50, 0.46), (0.49, 0.62), (0.42, 0.76), (0.30, 0.84), (0.17, 0.84), (0.07, 0.77), (0.0, 0.74))], n=32)
    k.bar("wood", (x, y, z + 0.72 * s), (x + 0.03 * s, y - 0.03 * s, z + 1.04 * s), 0.09 * s)
    c = (x + 0.02 * s, y, z + 0.90 * s)
    k.convex("g_green", [c, (c[0] + 0.22 * s, c[1] - 0.10 * s, c[2] + 0.20 * s), (c[0] + 0.46 * s, c[1] - 0.24 * s, c[2] + 0.12 * s), (c[0] + 0.26 * s, c[1] - 0.24 * s, c[2] - 0.0 * s), (c[0] + 0.24 * s, c[1] - 0.17 * s, c[2] + 0.02 * s)],
             [(0, 1, 2, 3), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])


# ---------- 通り・駐車場 ----------
def street(k, P, m, trees=(), lamps=(), benches=(), y=50.4, seed=31):
    for i, (x, h, r) in enumerate(trees):
        Q.street_tree(k, P, m, x, y, h, r, seed + i)
    for x in lamps:
        Q.street_lamp(k, x, y + 0.2)
    for x in benches:
        Q.bench(k, x, y)


def pickets(k, x, y0, y1, h=1.15, gap=0.62, mt="frame"):
    """y の向きに続く、白い木の柵"""
    n = round((y1 - y0) / gap)
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        t = 0.16 if i % 5 else 0.24
        k.box(mt, x - 0.06, x + 0.06, y - t / 2, y + t / 2, Z0, Z0 + h + (0 if i % 5 else 0.22))
    for z in (0.35, 0.85):
        k.box(mt, x - 0.09, x - 0.02, y0, y1, Z0 + z - 0.09, Z0 + z + 0.09)


def stalls_y(k, y0, n, w, x0, x1):
    """y の向きに並ぶ駐車の枠"""
    for i in range(n + 1):
        k.box("line", x0, x1, y0 + i * w - 0.12, y0 + i * w + 0.12, Z0 - 0.05, MARK)
    k.box("line", x0 - 0.24, x0, y0 - 0.12, y0 + n * w + 0.12, Z0 - 0.05, MARK)


def trolleys(k, x, y, n=5, rot=0):
    """買い物の手押し車の列と、置き場の囲い"""
    p = Put(k, x, y, rot)
    for i in range(n):
        v = 0.55 * i
        p.box("tubes", -0.34, 0.34, v, v + 0.42, 0.42, 0.95)
        p.box("dark", -0.26, 0.26, v + 0.05, v + 0.37, 0.80, 0.96)
        p.box("g_red", -0.36, 0.36, v - 0.10, v, 0.95, 1.08)
    for u in (-0.62, 0.62):
        p.bar("frame", (u, -0.4, 0.9), (u, 0.55 * n + 0.3, 0.9), 0.1)
        for v in (-0.4, 0.55 * n + 0.3):
            p.box("frame", u - 0.06, u + 0.06, v - 0.06, v + 0.06, 0, 0.95)


def truck(k, P, m, x, y, d=(0, 1), paint="van"):
    """配送の箱車（6.4 × 2.2 × 2.9m）。鼻の無い、前の平らな運転台で、年代が強く出ない形。前は d の向き。荷箱の両側にりんごの印"""
    z = Z0
    F._loft("truckcab", P, m[paint], [(1.32, 1.0, 0.95, z + 0.45, z + 2.32), (2.55, 1.0, 0.93, z + 0.45, z + 2.28), (3.02, 1.0, 0.98, z + 0.45, z + 1.42), (3.14, 0.97, 0.95, z + 0.48, z + 1.30)], x, y, d, 0.07)
    F._loft("truckglass", P, m["carglass"], [(2.60, 0.84, 0.80, z + 1.45, z + 2.22), (3.05, 0.86, 0.86, z + 1.42, z + 1.46)], x, y, d)
    p = Put(k, x, y, {(0, 1): 0, (1, 0): 1, (0, -1): 2, (-1, 0): 3}[d])
    p.box("carlow", -0.8, 0.8, -3.1, 3.0, 0.35, 0.62)
    p.box("vanbox", -1.1, 1.1, -3.2, 1.15, 0.62, 2.9)
    p.box("unit_d", -1.13, 1.13, -3.22, 1.17, 0.62, 0.82)
    for u in (-1, 1):
        p.box("carglass", *sorted((u * 0.90, u * 1.0)), 1.62, 2.45, 1.45, 2.05)
        p.box("carlamp", *sorted((u * 0.55, u * 0.88)), 3.05, 3.17, 0.72, 0.94)
    p.box("carlow", -0.98, 0.98, 3.05, 3.2, 0.42, 0.60)
    a, b = p.at(-1.1, -3.2), p.at(1.1, 1.15)
    k.cap(*sorted((a[0], b[0])), *sorted((a[1], b[1])), z + 2.9, 0.18)
    for v in (-2.0, 2.2):
        for u in (-0.92, 0.92):
            q = p.at(u, v)
            F.wheel(P, m, q[0], q[1], 0.46, 0.28, "x" if d[0] == 0 else "y")


def delivery(k, P, m, x, y, d):
    """印の付いた配送の箱車"""
    truck(k, P, m, x, y, d)
    for side, p, a in (("+x", x + 1.1, y - d[1]), ("-x", x - 1.1, y - d[1])) if d[0] == 0 else (("+y", y + 1.1, x - d[0]), ("-y", y - 1.1, x - d[0])):
        mark(k, "apple", side, p, a, Z0 + 1.15, 1.45, 0.05)


def modern(m, P, van=(0.30, 0.050, 0.036)):
    """1960 年からの形の材質（舗装・車・壁）"""
    m["van"] = bmat("fd_van", van, P, rough=0.4, spec=0.45)
    m["vanbox"] = bmat("fd_vanbox", (0.66, 0.63, 0.55), P, rough=0.5, spec=0.35, noise=(1.0, 0.03))
    ground(m, P, "paving", (0.420, 0.380, 0.315), (1.3, 1.3), dust=0.0)
    m["rooftop"] = F.ground("fd_rooftop", (0.260, 0.255, 0.240), P, panel=(20.0, 2.6), var=0.045, joint=0.80, dirt=(0.15, 0.147, 0.14))


def asphalt(m, P, blobs=()):
    m["asphalt"] = F.ground("fd_asphalt", (0.118, 0.118, 0.122), P, blobs=list(blobs), dirt=(0.178, 0.172, 0.162), noise_=(2.8, 0.10), big=0.08)


def seed_winter(P, m, grounds):
    """雪の変種の材質"""
    T.winter(P, m, grounds)
