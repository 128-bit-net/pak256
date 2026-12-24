"""2x2 升の大きな市内建築物（#1052）の Blender モデルが共有する部品: 敷地・壁の面・窓の格子・飾り窓・屋根・屋上と地上の物・夜の灯り・雪。MIT License。

同じフォルダの建物のモデル（department_store_*.py・office_tower_*.py）が読む（bpy が要る）。座標は敷地の北の角が原点（x = 画面の右下、y = 画面の左下、z = 上。m）。
敷地は 52.8m 四方で、正面が +y（配置 0 = 南向き）。ほかの向きは、本社と同じ parts_hq.place で敷地ごと回して作る。
夜の灯りは材質の写し（parts_hq.lit_glass）で付ける。冬は、上を向く面に雪を混ぜ（parts_furniture.snowy）、平らな屋根と庭に雪を載せる。
"""
import math
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "city", "headquarters", "blender"))
sys.path.insert(0, os.path.join(ROOT, "objects", "city", "town_buildings", "blender"))
import parts_hq as H  # noqa: E402
import parts_furniture as F  # noqa: E402
from common import mat  # noqa: E402
from parts import bmat  # noqa: E402
from parts_industry import site  # noqa: E402

S, Z0 = 52.8, F.Z0
QUADS = F.QUADS
FRAME, ORIGIN_Y, TILES = 768, 448, (S / 2, S / 2, 2, 2)
# _draft は粗い試し描き（形を見るだけ）。シートには使わない
VARIANTS = tuple(f"{d}_{s}{q}" for d in range(4) for s in ("summer", "winter") for q in ("", "_draft"))
LIT_A, LIT_Z, LIT_D = 0.18, 0.17, 0.012   # 光る面を窓の縁から引く量（横・縦。約 1px）と、ガラスから前へ出す量（m）


def start(name, variant):
    """敷地の親・材質・Kit を作って、Kit を返す。材質を足すときは k.add"""
    layout, season, *draft = variant.split("_")
    if draft:
        bpy.context.scene.cycles.samples = 12
    winter = season == "winter"
    P = site(name, 0, 0)
    H.place(P, S / 2, int(layout))
    m = H.materials(P, winter)
    k = H.Kit(P, m, name, int(layout))

    def add(key, color, snow=0.92, lo=0.62, hi=0.86, bare=0.25, **kw):
        """snow: 冬に、上を向く面（法線の z が lo〜hi で 0 → 1）に混ぜる雪の量。bare: 雪の薄い斑の量（0 で一様）"""
        m[key] = bmat("lb_" + key, color, P, **kw)
        if winter and snow:
            F.snowy(m[key], P, snow, lo, hi, bare=bare)
    k.add = add
    add("kerb", (0.50, 0.48, 0.43), rough=0.85, noise=(2.5, 0.05))
    add("rooft", (0.150, 0.147, 0.138), rough=0.88, noise=(0.8, 0.09), noise2=(0.35, 0.12, 0.44, 0.56), bump=(40, 0.15))
    add("mech", (0.50, 0.50, 0.475), rough=0.7, noise=(2, 0.06))
    add("alu", (0.50, 0.52, 0.54), rough=0.5, metal=0.2)
    add("steelw", (0.66, 0.67, 0.66), rough=0.5)
    add("orange", (0.62, 0.24, 0.06), rough=0.6)
    add("teal", (0.05, 0.25, 0.25), rough=0.6)
    add("canvas", (0.74, 0.66, 0.48), rough=0.7, spec=0.2)
    add("copper", (0.17, 0.36, 0.29), rough=0.7, noise=(1.4, 0.08), streak=(1.0, 0.10, True), snow=0.88, lo=0.36, hi=0.62)
    add("water", (0.12, 0.25, 0.30), rough=0.15, spec=0.5)
    if winter:
        m["rooft"] = m["soil"]                           # 雪の地面と同じ材質
    # ガラス: 窓ごとに選ぶ 4 色（粗さを上げて、映り込みの点を抑える）
    for i, c in enumerate(((0.050, 0.075, 0.098), (0.070, 0.105, 0.135), (0.095, 0.140, 0.175), (0.125, 0.180, 0.220))):
        m[f"g{i}"] = mat(f"lb_g{i}", c, rough=0.15, spec=0.4)
    m["gshade"] = mat("lb_gshade", (0.42, 0.42, 0.39), rough=0.8)
    m["shopin"] = mat("lb_shopin", (0.30, 0.245, 0.16), rough=0.8)
    for i, c in enumerate(((0.36, 0.10, 0.07), (0.10, 0.19, 0.30), (0.48, 0.38, 0.14), (0.40, 0.36, 0.32), (0.12, 0.25, 0.14))):
        m[f"goods{i}"] = mat(f"lb_goods{i}", c, rough=0.8)
    return k


def lit(k, mt, name):
    """材質 mt に夜の灯り name（tools/lights.py。None なら付けない）の印を付けた材質の名前"""
    return H.lit_glass(k, mt, name) if name else mt


# ---------- 面 ----------
class Line:
    """平らな壁。上から見た端 p0 → p1、外向きの法線は n。a は p0 から測った長さ、d は壁から外への深さ"""

    def __init__(self, k, p0, p1, n, ext=None):
        """ext: 両端で、出の分だけ横へ延ばすか（省くと y の面だけ、両端とも。丸い角や面取りにつながる端は False にする）"""
        self.k, self.p0, self.n = k, p0, n
        # 直角の出隅では、y の面の箱を、出（d1）の分だけ横へ延ばす（x の面はその裏に収まる）。面ごとに上端を少しずらし、出隅で同じ平面を重ねない
        self.ext = (n[0] == 0,) * 2 if ext is None else ext
        self.dz = {(0, 1): 0.0, (1, 0): -0.012, (0, -1): -0.006, (-1, 0): -0.018}.get(tuple(n), -0.024)
        self.L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        self.u = ((p1[0] - p0[0]) / self.L, (p1[1] - p0[1]) / self.L)

    def pt(self, a, d, z):
        return (self.p0[0] + self.u[0] * a + self.n[0] * d, self.p0[1] + self.u[1] * a + self.n[1] * d, z)

    def box(self, mt, a0, a1, d0, d1, z0, z1):
        e = 0.015
        if a0 <= 0.001:
            a0 = min(-(d1 - e), e) if self.ext[0] and d1 > e else e
        if a1 >= self.L - 0.001:
            a1 = self.L + max(d1 - e, -e) if self.ext[1] and d1 > e else self.L - e
        z0, z1 = z0 + self.dz, z1 + self.dz
        self.k.convex(mt, [self.pt(a, d, z) for z in (z0, z1) for a, d in ((a0, d0), (a1, d0), (a1, d1), (a0, d1))], QUADS)

    def prism(self, mt, pts, d0, d1):
        """壁の面の上の凸の多角形 pts（a, z）の板"""
        n = len(pts)
        self.k.convex(mt, [self.pt(a, d, z) for d in (d0, d1) for a, z in pts],
                      [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])

    def cap(self, a0, a1, d0, d1, z, t=0.14):
        """庇などの平らな上面の雪"""
        x, y = zip(self.pt(a0, d0, 0)[:2], self.pt(a1, d1, 0)[:2])
        self.k.cap(min(x), max(x), min(y), max(y), z, t, 0.05)


class Arc:
    """円筒の壁（丸い角）。角度 t0 → t1（x から y へ。ラジアン）。a は半径 R の所の弧の長さ、d は壁から外への深さ"""

    def __init__(self, k, cx, cy, R, t0, t1):
        self.k, self.cx, self.cy, self.R, self.t0 = k, cx, cy, R, t0
        self.L = R * (t1 - t0)

    def pt(self, a, d, z):
        t = self.t0 + a / self.R
        return (self.cx + (self.R + d) * math.cos(t), self.cy + (self.R + d) * math.sin(t), z)

    def box(self, mt, a0, a1, d0, d1, z0, z1):
        n = max(1, math.ceil((a1 - a0) / self.R / math.radians(5)))
        for i in range(n):
            b0, b1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            self.k.convex(mt, [self.pt(a, d, z) for z in (z0, z1) for a, d in ((b0, d0), (b1, d0), (b1, d1), (b0, d1))], QUADS)


def rect_faces(k, r):
    x0, x1, y0, y1 = r
    return {"+y": Line(k, (x0, y1), (x1, y1), (0, 1)), "+x": Line(k, (x1, y0), (x1, y1), (1, 0)),
            "-y": Line(k, (x0, y0), (x1, y0), (0, -1)), "-x": Line(k, (x0, y0), (x0, y1), (-1, 0))}


def poly(k, mt, pts, z0, z1):
    """上から見た凸の多角形の柱"""
    n = len(pts)
    k.convex(mt, [(x, y, z) for z in (z0, z1) for x, y in pts],
             [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])


# ---------- 外壁 ----------
def grid(k, f, z0, nfl, fh, nb, pier, span, T=0.35, seed=1, shade=0.12, a0=None, a1=None, end=None, mull=None, sill=0.0,
         pal=(0, 1, 2, 3), head=None, light=None, doors=(), endmt=None, keep_shade=False):
    """窓の格子。階 nfl（高さ fh）× 柱間 nb。ガラスは壁の面から T 引っ込む。
    pier = (幅, 出, 材質): 柱型。span = (高さ, 出, 材質): 階ごとの下の腰壁。end: 両端の柱型の幅。mull = (幅, 出, 材質): 柱間の真ん中の縦桟。
    endmt: 両端の柱型の材質（省くと pier と同じ）。
    shade: ブラインドを下ろす割合（続いた 2〜3 間の塊）。head = (高さ, 材質): 一番上の帯。
    doors: 1 階の、入口にする柱間（腰壁を置かない）。light: 夜に点く窓 {(階, 柱間): 灯りの名前}。点く窓にはブラインドを下ろさない（明るい面に灯りを重ねると、昼の縮小で色が寄る。#962）。
    keep_shade: ブラインドの下りた窓は、light にあっても点けずにブラインドを残す（昼の絵を変えずに灯りを足すとき）"""
    rnd = random.Random(seed)
    light = light or {}
    a0, a1 = 0.0 if a0 is None else a0, f.L if a1 is None else a1
    end = pier[0] if end is None else end
    zt = z0 + nfl * fh
    bw = (a1 - a0) / nb
    for fl in range(nfl):
        z = z0 + fl * fh
        run, dark = 0, rnd.randrange(3)
        for i in range(nb):
            b0, b1 = a0 + i * bw, a0 + (i + 1) * bw
            if run == 0 and rnd.random() < shade / 2.6:
                run = rnd.choice((2, 3, 3))
                cover = rnd.choice((0.4, 0.6))
            g = pal[min(len(pal) - 1, max(0, dark + rnd.choice((-1, 0, 0, 1, 1))))]
            zs, ze = z + span[0], z + fh
            f.box(f"g{g}", b0, b1, -T - 0.05, -T, zs - 0.05, ze + 0.02)
            name = None if keep_shade and run else light.get((fl, i))
            if run:
                if not name:
                    f.box("gshade", b0, b1, -T, -T + 0.03, ze - (ze - zs) * cover, ze)
                run -= 1
            c = (b0 + b1) / 2
            if name:
                w0, w1 = b0 + (end if i == 0 else pier[0] / 2) + LIT_A, b1 - (end if i == nb - 1 else pier[0] / 2) - LIT_A
                for q0, q1 in ((w0, c - mull[0] / 2 - 0.04), (c + mull[0] / 2 + 0.04, w1)) if mull else ((w0, w1),):
                    f.box(lit(k, f"g{g}", name), q0, q1, -T - 0.01, -T + LIT_D, zs + LIT_Z, ze - LIT_Z)
            if mull:
                f.box(mull[2], c - mull[0] / 2, c + mull[0] / 2, -T, mull[1], zs, ze)
        for i in range(nb) if doors and fl == 0 else ():
            if i not in doors:
                f.box(span[2], a0 + i * bw, a0 + (i + 1) * bw, -T - 0.1, span[1], z, z + span[0])
        if not (doors and fl == 0):
            f.box(span[2], a0, a1, -T - 0.1, span[1], z, z + span[0])
        if sill:
            f.box("steelw", a0, a1, 0, span[1] + sill, z + span[0] - 0.18, z + span[0] + 0.02)
    for i in range(nb + 1):
        w = end if i in (0, nb) else pier[0]
        c = a0 + i * bw
        c0, c1 = (c, c + w) if i == 0 else (c - w, c) if i == nb else (c - w / 2, c + w / 2)
        wall = endmt if endmt and i in (0, nb) else pier[2]
        f.box(wall, c0, c1, -T - 0.1, pier[1] + (0.04 if wall is endmt else 0), z0, zt)
    if head:
        f.box(head[1], a0, a1, -T - 0.1, pier[1] + 0.05, zt, zt + head[0])


def night(floors, nb, seed, rate=0.55, skip=()):
    """1 つの面で夜に点く窓 {(階, 柱間): 灯りの名前}。階の rate ほどに、続いた 1〜3 間を 1 か所。skip は点けない柱間"""
    rnd = random.Random(seed)
    out = {}
    for fl in range(floors):
        n, i, on = rnd.choice((1, 2, 2, 3)), rnd.randrange(nb), rnd.random() < rate
        for j in range(i, min(nb, i + n)) if on else ():
            if j not in skip:
                out[(fl, j)] = rnd.choice(("warm_dim", "warm"))
    return out


def awning(k, f, mt, b0, b1, out, za):
    """斜めの布の庇（下端の高さ za、出 out）と、前の垂れ"""
    q = [(b0, 0.0, za + 0.75), (b1, 0.0, za + 0.75), (b1, out, za), (b0, out, za)]
    k.convex(mt, [f.pt(*v) for v in q] + [f.pt(a, d, z + 0.16) for a, d, z in q], QUADS)
    f.box(mt, b0, b1, out - 0.12, out + 0.02, za - 0.32, za + 0.05)


def shops(k, f, z0, h, nb, pier, seed=1, a0=None, a1=None, awnings=None, T=0.9, light="warm_dim", doors=()):
    """1 階の飾り窓: 引っ込んだ明るい店内・色の塊の品物・上の明かり取り・柱。awnings = (材質の並び, 出, 下端の高さ)。
    doors: 入口にする柱間（真ちゅうの枠のガラスの戸と段。布の庇は付けない）。夜は、飾り窓の中（店内と品物）が light で灯る"""
    rnd = random.Random(seed)
    a0, a1 = 0.0 if a0 is None else a0, f.L if a1 is None else a1
    bw = (a1 - a0) / nb
    zg = z0 + 0.65
    zh = z0 + min(3.0, h * 0.62)
    for i in range(nb):
        b0, b1 = a0 + i * bw + pier[0] / 2, a0 + (i + 1) * bw - pier[0] / 2
        if i in doors:
            glass_doors(k, f, (b0 + b1) / 2, b1 - b0, z0, zh - z0, -0.5, max(2, round((b1 - b0) / 1.5)))
            f.box("g3", b0, b1, -0.7, -0.5, zh + 0.25, z0 + h)
            e0, e1 = (pier[0] / 2 if j in doors else 0.2 for j in (i - 1, i + 1))   # 隣も入口なら、段をつなぐ
            f.box("stone_s", b0 - e0, b1 + e1, -0.8, 0.9, 0, z0 + 0.02)
            continue
        f.box("shopin", b0, b1, -T - 0.2, -T, zg, zh)
        f.box(lit(k, "shopin", light), b0 + LIT_A, b1 - LIT_A, -T - 0.01, -T + LIT_D, zg + 0.05, zh - LIT_Z)
        f.box(pier[2], b0, b1, -T, 0.02, z0 - 0.3, zg)
        x = b0 + 0.25
        while x < b1 - 0.6:
            w = rnd.uniform(0.6, 1.0)
            f.box(lit(k, f"goods{rnd.randrange(5)}", light), x, min(b1 - LIT_A, x + w), -T, -T + 0.35, zg, zg + rnd.uniform(0.9, 1.7))
            x += w + rnd.uniform(0.25, 0.6)
        f.box("sash_w", b0, b1, -0.35, -0.2, zh, zh + 0.22)
        f.box("g2", b0, b1, -0.45, -0.3, zh + 0.22, z0 + h)
        if awnings:
            awning(k, f, awnings[0][i % len(awnings[0])], b0, b1, *awnings[1:])
    for i in range(nb + 1):
        w = pier[0] / 2 if i in (0, nb) else pier[0]
        c = a0 + i * bw
        c0 = c if i == 0 else c - w if i == nb else c - w / 2
        f.box(pier[2], c0, c0 + w, -T - 0.2, pier[1], 0, z0 + h)


def glass_doors(k, f, a, w, z0, h, d, n, frame="brass", light="warm"):
    """ガラスの両開きの戸の並び（幅 w を n 枚に割る。d は壁からの深さ）。夜はガラスが灯る"""
    f.box("dark", a - w / 2, a + w / 2, d - 0.2, d - 0.05, z0, z0 + h)
    bw = w / n
    for i in range(n):
        c = a - w / 2 + (i + 0.5) * bw
        f.box("g2", c - bw / 2, c + bw / 2, d - 0.06, d, z0, z0 + h)
        f.box(lit(k, "g2", light), c - bw / 2 + 0.26, c + bw / 2 - 0.26, d - 0.01, d + LIT_D, z0 + 0.25, z0 + h - 0.2)
    for i in range(n + 1):
        c = a - w / 2 + i * bw
        f.box(frame, c - 0.1, c + 0.1, d - 0.05, d + 0.12, z0, z0 + h)
    f.box(frame, a - w / 2 - 0.1, a + w / 2 + 0.1, d - 0.05, d + 0.14, z0 + h, z0 + h + 0.25)


def canopy(k, f, mt, band, a, w, out, z, t=0.6):
    """入口の上の平らな庇（中心 a・幅 w・出 out・下端の高さ z・厚さ t）と、縁の細い帯 band"""
    f.box(mt, a - w / 2, a + w / 2, -0.4, out, z, z + t)
    f.box(band, a - w / 2 - 0.1, a + w / 2 + 0.1, -0.4, out + 0.1, z + t * 0.3, z + t * 0.7)


def core(k, mt, r, z0, z1, d=0.4):
    k.box(mt, r[0] + d, r[1] - d, r[2] + d, r[3] - d, z0, z1)


def ring(k, mt, r, z0, z1, out, t):
    """矩形の縁の 4 枚の壁（外へ out、厚さ t）"""
    x0, x1, y0, y1 = r[0] - out, r[1] + out, r[2] - out, r[3] + out
    k.box(mt, x0, x1, y0, y0 + t, z0, z1)
    k.box(mt, x0, x1, y1 - t, y1, z0, z1)
    k.box(mt, x0, x0 + t, y0 + t, y1 - t, z0, z1)
    k.box(mt, x1 - t, x1, y0 + t, y1 - t, z0, z1)


def roof(k, r, z, h=0.9, wall="wstone", t=0.5, out=0.0):
    """平らな屋根（上面 z）と胸壁（高さ h）"""
    k.box("rooft", r[0] + 0.1, r[1] - 0.1, r[2] + 0.1, r[3] - 0.1, z - 0.4, z)
    ring(k, wall, r, z - 0.5, z + h - 0.2, out, t)
    ring(k, wall, r, z + h - 0.2, z + h, out + 0.12, t + 0.2)


def frust(k, mt, r, z0, z1, inset):
    k.frustum(mt, r, z0, H.grow(r, -inset), z1)


# ---------- 屋上・地上の物 ----------
def lawn(k, x0, x1, y0, y1, z):
    k.box("kerb", x0, x1, y0, y1, z, z + 0.35)
    k.box("lawn", x0 + 0.35, x1 - 0.35, y0 + 0.35, y1 - 0.35, z + 0.3, z + 0.42)


def bush(k, x, y, z, r, h, seed):
    F.foliage(k.P, k.m[f"leaf{seed % 2}"], x, y, z + h * 0.42, r, seed, h / r * 0.55)


def tree(k, x, y, h, r, seed, z=0.0):
    rnd = random.Random(seed)
    k.rod("trunk", x, y, z, z + h - r * 0.9, 0.24, 0.17, 8)
    F.foliage(k.P, k.m[f"leaf{seed % 2}"], x, y, z + h - r * 0.85, r * 0.92, seed)
    for i in range(3):
        a = 2.1 * i + rnd.random()
        F.foliage(k.P, k.m[f"leaf{(seed + i) % 2}"], x + 0.5 * r * math.cos(a), y + 0.5 * r * math.sin(a),
                  z + h - r * (1.0 + 0.4 * rnd.random()), r * 0.6, seed * 7 + i)


def street_trees(k, spots, seed=10, h=6.2, r=1.9):
    """縁石で囲んだ土に植えた街路樹"""
    for i, (x, y) in enumerate(spots):
        k.box("kerb", x - 1.0, x + 1.0, y - 1.0, y + 1.0, 0, Z0 + 0.12)
        k.box("soil", x - 0.75, x + 0.75, y - 0.75, y + 0.75, 0, Z0 + 0.16)
        tree(k, x, y, h + 0.4 * (i % 3), r, seed + i)


def planter(k, x0, x1, y0, y1, z=Z0, h=0.4, hh=0.9, seed=3):
    """縁石の植え込み（丸い株の列）"""
    k.box("kerb", x0, x1, y0, y1, z - 0.1, z + h)
    x0, x1, y0, y1 = x0 + 0.3, x1 - 0.3, y0 + 0.3, y1 - 0.3
    k.box("soil", x0, x1, y0, y1, z + h - 0.1, z + h + 0.03)
    lx, ly = x1 - x0, y1 - y0
    n = max(1, round(max(lx, ly) / (min(lx, ly) * 0.8)))
    for i in range(n):
        t = (i + 0.5) / n
        x, y = (x0 + lx * t, (y0 + y1) / 2) if lx > ly else ((x0 + x1) / 2, y0 + ly * t)
        bush(k, x, y, z + h - 0.1, min(lx, ly) / 2 * 1.08, hh, seed * 11 + i)


def carousel(k, x, y, z, r):
    """回転木馬: 台・色の馬・縞のとんがり屋根"""
    k.rod("red", x, y, z, z + 0.4, r, n=24)
    k.rod("canvas", x, y, z + 0.4, z + 2.7, 0.8, n=12)
    for i in range(8):
        px, py = x + (r - 0.8) * math.cos(math.pi * i / 4), y + (r - 0.8) * math.sin(math.pi * i / 4)
        k.box(("white", "yellow", "blue", "orange")[i % 4], px - 0.45, px + 0.45, py - 0.3, py + 0.3, z + 0.8, z + 1.7)
    for i in range(12):
        p = [(x + (r + 0.3) * math.cos(math.pi * j / 6), y + (r + 0.3) * math.sin(math.pi * j / 6)) for j in (i, i + 1)]
        k.convex(("red", "canvas")[i % 2], [(*p[0], z + 2.7), (*p[1], z + 2.7), (x, y, z + 2.7), (*p[0], z + 3.1), (*p[1], z + 3.1), (x, y, z + 4.7)],
                 [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    k.rod("yellow", x, y, z + 4.55, z + 5.1, 0.28, n=8)


def parasol(k, x, y, z, c):
    k.rod("steelw", x, y, z, z + 2.3, 0.12, n=8)
    k.rod(c, x, y, z + 1.95, z + 2.65, 1.45, 0.1, 8)
    k.rod("white", x, y, z + 0.65, z + 0.8, 0.8, n=12)


def ground(k):
    """敷地の全面の舗装と縁石。冬は雪が積もる（通る所は walkway で除雪する）"""
    k.box("paving", *H.clip(S), 0, Z0)
    ring(k, "kerb", (0.05, S - 0.05, 0.05, S - 0.05), 0, Z0 + 0.083, 0, 0.4)


def walkway(k, x0, x1, y0, y1, mt="porch", h=0.04):
    """人の通る舗装。冬も除雪してある。道へ出る所は、敷地の端まで伸ばす"""
    k.box(mt, x0, x1, y0, y1, 0, Z0 + h)


def streetside(k, sides, seed=100):
    """道沿いの植え込みとベンチ。sides = {面: (植え込みの範囲の並び, ベンチの位置の並び)}"""
    for j, (s, (beds, benches)) in enumerate(sides.items()):
        near = s[0] == "-"
        p0, p1 = (0.5, 2.1) if near else (S - 2.1, S - 0.5)
        for i, (a, b) in enumerate(beds):
            planter(k, *((a, b, p0, p1) if s[1] == "y" else (p0, p1, a, b)), Z0, 0.3, 0.75, seed + 20 * j + i)
        c = (p0 + p1) / 2
        for a in benches:
            for mt, e, d, z0, z1 in (("wood", 1.0, 0.3, 0.4, 0.58), ("iron", 0.8, 0.2, 0.0, 0.4)):
                k.box(mt, *((a - e, a + e, c - d, c + d) if s[1] == "y" else (c - d, c + d, a - e, a + e)), Z0 + z0, Z0 + z1)


def cooling(k, x, y, z, r=1.7, h=2.4):
    """屋上の冷却塔"""
    k.rod("mech", x, y, z, z + h, r, n=20)
    k.rod("alu", x, y, z + h, z + h + 0.2, r + 0.1, n=20)
    k.rod("dark", x, y, z + h + 0.1, z + h + 0.24, r * 0.72, n=20)


def penthouse(k, r, z, h, wall="mech", cap="wstone", door=True):
    """屋上の塔屋。4 面に戸"""
    k.box(wall, *r, z - 0.1, z + h)
    k.box(cap, *H.grow(r, 0.2), z + h, z + h + 0.3)
    k.box("rooft", *H.grow(r, -0.25), z + h + 0.28, z + h + 0.34)
    if door:
        for s in H.SIDES:
            p, a0, a1 = H.face(r, s)
            c = (a0 + a1) / 2
            k.wall("glass_lo", s, p, c - 0.9, c + 0.9, -0.05, 0.06, z, z + min(2.2, h - 0.5))
