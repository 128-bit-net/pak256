"""古い農家（farmhouse）と納屋（barn）の共有の部品: あせた板・石積み・古い瓦と波板・薪・桶・灯り。MIT License。#1488。

モデル（farmhouse.py・barn.py）と敷地（site_old.py）が読む（bpy が要る）。
座標は「ゲームの座標」（x = 東 = 画面の右下、y = 南 = 画面の左下、z = 上。m）。正面は +y。
- 古さは、板・石・瓦を 1 枚ずつ分けて色を少しずつ変えて出す（板の幅 0.7m ほど = 約 3px。これより細いと、等倍で縞のちらつきになる）。
- 描き方の案は、モデルの先頭の表 PICKS で選ぶ（0 = 見本、1 = 案 A、2 = 案 B）。比べる台本は、モデルを読む前に OVERRIDE を書き換える。
"""
import random

import bpy
from mathutils import Vector

from common import G, box, cyl, light_mat
from parts import _make_consistent, bmat, flat_shade_caps, mesh_obj
from parts_ground import F
from parts_roof_planes import _clip, beam, deck, ridge_snow, snow_layer, snow_of

OVERRIDE = {}   # {モデルの名前: {観点: 案}}


def picks(name, **kw):
    """モデルの PICKS の表。OVERRIDE にあれば上書きする"""
    return {**kw, **OVERRIDE.get(name, {})}


def albedo(rgb):
    """平らな日なたで描いた色が rgb（0〜255）になる材質の色（日なたの地面の明るさは、材質の約 0.92 倍）"""
    return tuple(((c / 255 + 0.055) / 1.055) ** 2.4 / 0.92 for c in rgb)


# ---------- 材質 ----------
def shades(name, color, P, ks, **kw):
    """同じ材料の、明るさ違いの材質の並び。ks の各値は倍率か、(r, g, b) の倍率"""
    out = []
    for i, k in enumerate(ks):
        k = k if isinstance(k, tuple) else (k, k, k)
        out.append(bmat(f"{name}{i}", tuple(c * q for c, q in zip(color, k)), P, **kw))
    return out


def wood(name, color, P, spread=0.2, k=1.0):
    """あせた板。板ごとに明るさを変え、1 枚だけ灰色に寄せる。下ほど雨の跳ね返りで暗い。k: 全体の明るさ"""
    color = tuple(c * k for c in color)
    ks = (1.0, 1 + spread * 0.6, 1 - spread * 0.7, 1 + spread, (0.92, 1.0, 1.12), 1 - spread)
    return shades(name, color, P, ks, rough=0.92, spec=0.12, noise=(3.0, 0.10), streak=(2.2, 0.16), grime=(0.28, 0.3, 1.5))


def stone(name, color, P):
    ks = (1.0, 1.18, 0.82, (1.10, 1.04, 0.92), (0.90, 0.94, 0.98), 1.3)
    return shades(name, color, P, ks, rough=0.95, spec=0.12, noise=(5.0, 0.12), bump=(20, 0.4), grime=(0.2, 0.0, 0.8))


def base_mats(P, gap=1.0):
    """農家と納屋に共通の材質。gap: 板の間の溝の明るさ"""
    return {
        "gap": bmat("o_gap", tuple(c * gap for c in (0.035, 0.026, 0.019)), P, rough=0.95, spec=0.05),
        "void": bmat("o_void", (0.022, 0.018, 0.015), P, rough=1.0, spec=0.0),
        "mortar": bmat("o_mortar", (0.135, 0.120, 0.098), P, rough=0.98, spec=0.05),
        "beam": bmat("o_beam", (0.125, 0.082, 0.050), P, rough=0.9, spec=0.12, noise=(3, 0.12)),
        "trim": bmat("o_trim", (0.36, 0.30, 0.22), P, rough=0.9, spec=0.12, noise=(4, 0.10)),
        "glass": bmat("o_glass", (0.040, 0.055, 0.068), P, rough=0.1, spec=0.5),
        "glass_hi": bmat("o_glass_hi", (0.115, 0.145, 0.17), P, rough=0.1, spec=0.5),
        "iron": bmat("o_iron", (0.055, 0.05, 0.048), P, rough=0.6, spec=0.3),
        "bark": bmat("o_bark", (0.115, 0.078, 0.048), P, rough=0.95, noise=(6, 0.2)),
        "ends": shades("o_ends", (0.44, 0.305, 0.165), P, (1.0, 0.82, 1.15), rough=0.9, spec=0.1),
        "hay": bmat("o_hay", (0.50, 0.365, 0.135), P, rough=0.95, spec=0.05, noise=(5, 0.25), bump=(12, 0.9)),
        "tub": bmat("o_tub", (0.21, 0.135, 0.075), P, rough=0.85, noise=(4, 0.12)),
        "lamp": bmat("o_lamp", (0.34, 0.30, 0.20), P, rough=0.4),
        "slab": stone("o_slab", (0.27, 0.25, 0.215), P),
    }


def whiten(P, *names):
    """冬: 名前が names で始まる材質の、上を向く面に雪を混ぜる（薪・手すり・石段など、雪の板を載せない物）"""
    for m in {s.material for o in P.children if o.type == "MESH" for s in o.material_slots if s.material}:
        if m.name.startswith(names):
            F.snowy(m, P, 0.92, bare=0.15)


def cap(P, x0, x1, y0, y1, z, h=0.17, bevel=0.07):
    """冬: 平らな上面に載る、厚い雪のかたまり（夏は何もしない）"""
    if snow_of(P):
        box("snow_cap", x0, x1, y0, y1, z - 0.02, z + h, snow_of(P), bevel=bevel, parent=P)


# ---------- まとめて作る箱 ----------
class Kit:
    """箱・多角形の柱を貯めて、1 つのメッシュにする（板・石を 1 枚ずつ作っても物の数が増えない）"""

    def __init__(self, P, name):
        self.P, self.name, self.v, self.f, self.i, self.mats = P, name, [], [], [], []

    def prism(self, m, a, b):
        """向かい合う 2 つの多角形 a・b（同じ点の数）をつないだ柱"""
        if m not in self.mats:
            self.mats.append(m)
        n, q = len(a), len(self.v)
        self.v += [G(*p) for p in (*a, *b)]
        fs = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
        self.f += [tuple(q + j for j in t) for t in fs]
        self.i += [self.mats.index(m)] * len(fs)

    def box(self, m, x0, x1, y0, y1, z0, z1):
        self.prism(m, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])

    def face(self, m, side, p, pts, d0, d1):
        """壁の面 side の上の多角形 pts = [(a, z)] を、壁の外 d0〜d1 の厚みで"""
        s = 1 if side[0] == "+" else -1
        at = (lambda a, z, d: (a, p + s * d, z)) if side[1] == "y" else (lambda a, z, d: (p + s * d, a, z))
        self.prism(m, [at(a, z, d0) for a, z in pts], [at(a, z, d1) for a, z in pts])

    def wall(self, m, side, p, a0, a1, d0, d1, z0, z1):
        self.face(m, side, p, [(a0, z0), (a1, z0), (a1, z1), (a0, z1)], d0, d1)

    def done(self):
        o = mesh_obj(self.name, self.v, self.f, self.mats[0], self.P)
        for m in self.mats[1:]:
            o.data.materials.append(m)
        for pl, i in zip(o.data.polygons, self.i):
            pl.material_index = i
        _make_consistent(o)
        return o


# ---------- 壁 ----------
def flat(z):
    return lambda a: z


def gable_top(c, half, H, k):
    return lambda a: H + max(0.0, half - abs(a - c)) * k


def boards_v(k, side, p, a0, a1, z0, top, mats, seed, pitch=0.72, gap=0.12, mid=None):
    """縦板。top(a) = 上端の高さ。mid: 板の継ぎ目を合わせる位置（妻の頂点）"""
    rnd = random.Random(seed)
    for lo, hi in ((a0, mid), (mid, a1)) if mid is not None else ((a0, a1),):
        n = max(1, round((hi - lo) / pitch))
        for i in range(n):
            b0, b1 = lo + (hi - lo) * i / n + gap / 2, lo + (hi - lo) * (i + 1) / n - gap / 2
            z = z0 + rnd.choice((0, 0, 0.05, 0.1))
            k.face(rnd.choice(mats), side, p, [(b0, z), (b1, z), (b1, top(b1)), (b0, top(b0))], 0.0, 0.05 + 0.03 * rnd.random())


def boards_h(k, side, p, a0, a1, z0, z1, mats, seed, pitch=0.5, gap=0.1, span=None):
    """横板。span(z) = その高さの (a の小さい端, 大きい端)（妻の三角）。板は所々で継ぐ"""
    rnd = random.Random(seed)
    n = max(1, round((z1 - z0) / pitch))
    for i in range(n):
        lo, hi = z0 + (z1 - z0) * i / n + gap, z0 + (z1 - z0) * (i + 1) / n
        (b0, b1), (t0, t1) = (span(lo), span(hi)) if span else ((a0, a1), (a0, a1))
        cuts = [0.0] + sorted(rnd.uniform(0.2, 0.8) for _ in range(rnd.choice((0, 1, 1)))) + [1.0]
        for u, w in zip(cuts, cuts[1:]):
            k.face(rnd.choice(mats), side, p, [(b0 + (b1 - b0) * u, lo), (b0 + (b1 - b0) * w, lo), (t0 + (t1 - t0) * w, hi), (t0 + (t1 - t0) * u, hi)],
                   0.0, 0.05 + 0.03 * rnd.random())


def stones(k, side, p, a0, a1, z0, z1, mats, seed, row=0.52, gap=0.1, ln=(0.75, 1.35)):
    """石積み。段ごとに長さの違う石を並べる"""
    rnd = random.Random(seed)
    n = max(1, round((z1 - z0) / row))
    for i in range(n):
        lo, hi = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n - gap
        a = a0
        while a < a1 - 0.01:
            b = a + rnd.uniform(*ln) * (0.6 if a == a0 and i % 2 else 1.0)
            if a1 - b < 0.5:
                b = a1
            k.wall(rnd.choice(mats), side, p, a, b - (gap if b < a1 else 0), 0.0, 0.05 + 0.06 * rnd.random(), lo, hi)
            a = b


def window(k, m, side, p, a, z, w=1.0, h=1.2, shut=None, d=0.09, lit=None, box_=None):
    """木枠の古い窓（十字の桟）。shut: 開いた板戸の材質の並び。lit: 夜の灯りの名前。box_: 窓台の花箱の材質（箱・葉・花）"""
    fw = 0.15
    k.wall(m["trim"], side, p, a - w / 2 - fw, a + w / 2 + fw, 0.0, d + 0.05, z - fw, z + h + fw)
    k.wall(m["glass"], side, p, a - w / 2, a + w / 2, 0.0, d + 0.06, z, z + h * 0.55)
    k.wall(m["glass_hi"], side, p, a - w / 2, a + w / 2, 0.0, d + 0.06, z + h * 0.55, z + h)
    bar = m["trim"]
    if lit:   # ガラスの内側だけを光らせる。桟も弱く光らせる（消すと、等倍で 1px の点に割れる）
        for lo, hi, g in ((z + 0.08, z + h * 0.55, "glass"), (z + h * 0.55, z + h - 0.12, "glass_hi")):
            k.wall(light_mat(m[g], lit), side, p, a - w / 2 + 0.1, a + w / 2 - 0.1, 0.0, d + 0.065, lo, hi)
        bar = light_mat(bar, "floor")
    k.wall(bar, side, p, a - 0.06, a + 0.06, 0.0, d + 0.09, z + (0.08 if lit else 0), z + h - (0.12 if lit else 0))
    k.wall(bar, side, p, a - w / 2 + (0.1 if lit else 0), a + w / 2 - (0.1 if lit else 0), 0.0, d + 0.085, z + h * 0.52, z + h * 0.52 + 0.11)
    k.wall(m["trim"], side, p, a - w / 2 - fw - 0.1, a + w / 2 + fw + 0.1, 0.0, d + 0.17, z - fw - 0.1, z - fw)
    if box_:
        k.wall(box_[0], side, p, a - w / 2 - 0.1, a + w / 2 + 0.1, 0.0, d + 0.42, z - 0.42, z - 0.14)
        n = 5
        for i in range(n):
            q = a - w / 2 + w * (i + 0.5) / n
            k.wall(box_[1 + i % 2], side, p, q - w / n / 2, q + w / n / 2, d + 0.08, d + 0.4, z - 0.14, z + (0.12 if i % 2 else 0.06))
    if shut:
        for s in (-1, 1):
            lo, hi = sorted((a + s * (w / 2 + fw + 0.03), a + s * (w / 2 + fw + 0.03 + w * 0.55)))
            k.wall(shut[0], side, p, lo, hi, 0.0, d + 0.06, z - 0.12, z + h + 0.12)
            for q in (0.16, 0.76):
                k.wall(shut[1], side, p, lo, hi, 0.0, d + 0.1, z + h * q, z + h * q + 0.13)


def plank_leaf(k, m, side, p, a0, a1, z0, z1, mats, seed, d=0.12):
    """板戸 1 枚（縦板と、上下 2 本の横桟）"""
    k.wall(m["gap"], side, p, a0, a1, 0.0, d, z0, z1)
    boards_v(k, side, p + (d if side[0] == "+" else -d), a0, a1, z0, flat(z1), mats, seed, pitch=0.55, gap=0.09)
    for z in (z0 + (z1 - z0) * 0.16, z0 + (z1 - z0) * 0.74):
        k.wall(m["beam"], side, p, a0 + 0.05, a1 - 0.05, 0.0, d + 0.13, z, z + 0.2)


def sliding(k, m, side, p, a0, a1, z1, mats, seed, open_=0.45, z0=0.12, d=0.14):
    """土間の引き戸。間口 a0〜a1 の a の小さい側 open_ の割合が開いて、中の暗がりが見える。上に戸の溝の横木"""
    c = a0 + (a1 - a0) * open_
    k.wall(m["beam"], side, p, a0 - 0.28, a0, 0.0, d + 0.12, 0.0, z1)
    k.wall(m["beam"], side, p, a1, a1 + 0.28, 0.0, d + 0.12, 0.0, z1)
    k.wall(m["void"], side, p, a0, c, 0.0, d, z0, z1)
    plank_leaf(k, m, side, p, c, a1, z0, z1, mats, seed, d)
    k.wall(m["beam"], side, p, a0 - 0.45, a1 + 0.45, 0.0, d + 0.24, z1, z1 + 0.32)


def lantern(k, m, side, p, a, z, lit="warm_bright"):
    """壁の腕木に吊った灯り。笠と、光る箱"""
    k.wall(m["beam"], side, p, a - 0.09, a + 0.09, 0.0, 0.62, z + 0.62, z + 0.78)
    k.wall(m["iron"], side, p, a - 0.3, a + 0.3, 0.12, 0.72, z + 0.48, z + 0.62)
    k.wall(light_mat(m["lamp"], lit) if lit else m["lamp"], side, p, a - 0.22, a + 0.22, 0.2, 0.64, z, z + 0.48)


def ladder(k, m, side, p, a0, a1, z, h=0.55, d=0.12):
    """壁に横に掛けたはしご"""
    for q in (z, z + h - 0.13):
        k.wall(m, side, p, a0, a1, d, d + 0.12, q, q + 0.13)
    n = round((a1 - a0) / 0.75)
    for i in range(n):
        a = a0 + (a1 - a0) * (i + 0.5) / n
        k.wall(m, side, p, a - 0.07, a + 0.07, d, d + 0.08, z, z + h)


# ---------- 屋根 ----------
def cut_t(q, lo, hi):
    """多角形 q（(t, s) の並び）を、軒に沿う向き t の lo〜hi で切る"""
    return [(t, s) for s, t in _clip([(s, t) for t, s in q], lo, hi)] if q else []


def patch_roof(name, pts, mats, butt, P, seed, pitch=0.5, col=0.95, lip=0.14, strip=0.1, seam=None, snow_pitch=0.5, choose=None):
    """古い屋根の面。段（pitch）と列（col）で割った 1 枚ずつに、mats から色を選ぶ。段の下端は lip 浮かせ、strip を暗く（parts_roof_planes.tiled と同じ作り）。
    pts は軒の 2 点から始まる平面の凸多角形。seam = (材質, 幅, 高さ): 列の境の縦の筋（金属板の継ぎ目）。
    choose(段, 段の数, 列, rnd) = その 1 枚の材質（省くと mats からくじ）"""
    rnd = random.Random(seed)
    pl = deck(name + "_deck", pts, butt, P)
    whole = [pl.ts(p) for p in pts]
    ln, tw = max(s for _, s in whole), max(t for t, _ in whole)
    n, nc = max(1, int(ln / pitch + 0.02)), max(1, round(tw / col))
    k = Kit(P, name)

    def plate(m, q, h):
        k.prism(m, [tuple(pl.at(t, s, 0.03)) for t, s in q], [tuple(pl.at(t, s, 0.045 + h(s))) for t, s in q])
    for i in range(n):
        s0, s1 = i * pitch, ln if i == n - 1 else (i + 1) * pitch
        cut = s0 + min(strip, (s1 - s0) / 2)
        row = _clip(whole, s0, s1)
        off = 0.0 if seam or i % 2 == 0 else 0.5
        for j in range(-1, nc + 1):
            q = cut_t(row, tw * (j + off) / nc, tw * (j + 1 + off) / nc)
            if not q:
                continue
            up = 0.02 * rnd.random()

            def h(s):
                return lip + up + (0.012 - lip) * (s - s0) / (s1 - s0)
            m = choose(i, n, j, rnd) if choose else rnd.choice(mats)
            for lo, hi, mm in ((s0, cut, butt), (cut, s1, m)):
                c = _clip(q, lo, hi)
                if c:
                    plate(mm, c, h)
    if seam:
        for j in range(1, nc):
            q = cut_t(whole, tw * j / nc - seam[1] / 2, tw * j / nc + seam[1] / 2)
            if q:
                plate(seam[0], q, lambda s: lip + seam[2])
    k.done()
    if snow_of(P):
        snow_layer(name, pts, P, base=0.10, depth=0.27, pitch=snow_pitch)
    return pl


def gable(name, axis, c, half, a0, a1, H, k, ov, eave, mats, butt, ridge, trim, P, seed, **kw):
    """切妻の屋根。axis = 棟の向き、c = 棟の位置、half = 壁までの半分の幅、a0〜a1 = 壁の両端、ov = 妻の側の出。棟の高さを返す"""
    zr, ze, r = H + half * k, H - eave * k, half + eave

    def pt(a, d, z):
        return (a, c + d, z) if axis == "x" else (c + d, a, z)
    e0, e1 = a0 - ov, a1 + ov
    for sg in (-1, 1):
        patch_roof(f"{name}{sg}", [pt(e0, sg * r, ze), pt(e1, sg * r, ze), pt(e1, 0, zr), pt(e0, 0, zr)], mats, butt, P, seed + sg, **kw)
        beam(name + "_fascia", pt(e0, sg * (r - 0.03), ze - 0.10), pt(e1, sg * (r - 0.03), ze - 0.10), 0.12, 0.22, trim, P)
        for e, s in ((e0, -1), (e1, 1)):
            q = e + (0.03 + 0.006 * sg) * s
            beam(name + "_verge", pt(q, sg * (r + 0.02), ze - 0.05), pt(q, 0, zr - 0.03), 0.12, 0.34, trim, P)
    beam(name + "_ridge", pt(e0 + 0.02, 0, zr + 0.14), pt(e1 - 0.02, 0, zr + 0.14), 0.5, 0.24, ridge, P)
    ridge_snow(pt(e0, 0, zr), pt(e1, 0, zr), P, 0.34)
    return zr


def shed(name, pts, mats, butt, trim, P, seed, **kw):
    """差し掛けの片流れの屋根。pts = 軒の 2 点、壁の側の 2 点"""
    patch_roof(name, pts, mats, butt, P, seed, **kw)
    a, b, c, d = (Vector(p) for p in pts)
    lo = Vector((0, 0, -0.1))
    beam(name + "_fascia", a + lo, b + lo, 0.12, 0.22, trim, P)
    for p, q, s in ((a, d, -1), (b, c, 1)):
        o = (b - a).normalized() * 0.03 * s + Vector((0, 0, -0.05))
        beam(name + "_verge", p + o, q + o, 0.12, 0.28, trim, P)


# ---------- 置いた物 ----------
def logs(P, m, x0, x1, y0, y1, z0, rows, seed, r=0.17, axis="y", face=1, thick=False):
    """薪の山。小口が axis の face（+1・-1）の側を向く。上の段ほど短い。thick: 冬は上に厚い雪"""
    rnd = random.Random(seed)
    lo, hi, c, ln = (x0, x1, (y0 + y1) / 2, y1 - y0) if axis == "y" else (y0, y1, (x0 + x1) / 2, x1 - x0)
    out = []
    for j in range(rows):
        n = int((hi - lo) / (2 * r)) - j
        for i in range(n):
            a = lo + r * (1 + j) + 2 * r * i
            z, off = z0 + r + j * r * 1.76, rnd.uniform(-0.06, 0.06)
            rr = r * rnd.uniform(0.86, 1.0)
            e = face * (0.5 * ln + 0.01)
            for mt, q, ll, rad in ((m["bark"], c + off, ln, rr), (rnd.choice(m["ends"]), c + off + e, 0.04, rr * 0.86)):
                out.append(cyl("log", *((a, q) if axis == "y" else (q, a)), z, rad, ll, axis, mt, verts=10, parent=P))
    for o in out:
        for f in o.data.polygons:
            f.use_smooth = False
    if thick:
        q = r * (rows - 0.4)
        a, b, z = lo + q, hi - q, z0 + 2 * r + (rows - 1) * r * 1.76 - 0.05
        cap(P, *((a, b, y0 - 0.02, y1 + 0.02) if axis == "y" else (x0 - 0.02, x1 + 0.02, a, b)), z, 0.2)


def barrel(P, m, x, y, r=0.42, h=1.0, z=0.0, body="tub", thick=False):
    """桶・樽: 胴と、上下のたが、縁の中の暗がり。thick: 冬は上に厚い雪"""
    objs = [cyl("tub", x, y, z + h / 2, r, h, "z", m[body], verts=16, parent=P)]
    for q in (0.2, 0.74):
        objs.append(cyl("hoop", x, y, z + h * q, r + 0.03, 0.12, "z", m["iron"], verts=16, parent=P))
    objs.append(cyl("tubin", x, y, z + h, r * 0.78, 0.03, "z", m["void"], verts=16, parent=P))
    if thick and snow_of(P):
        objs.append(cyl("tubsnow", x, y, z + h + 0.06, r * 0.98, 0.18, "z", snow_of(P), verts=16, parent=P))
    flat_shade_caps(objs)


def heap(P, m, x, y, r, h, seed, z=0.0):
    """干し草の山（z に置く。底は平ら。地面の下へ出すと黒い点になる）"""
    F.foliage(P, m, x, y, z + h * 0.36, r, seed, h / r * 0.62)
    o = bpy.context.active_object
    for v in o.data.vertices:
        v.co.z = max(v.co.z, -h * 0.35 / o.scale.z)
