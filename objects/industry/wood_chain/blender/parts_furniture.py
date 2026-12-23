"""家具工場・家具店の Blender モデル（#887。#868 の案の部品を本番に移した物）が共有する部品: まとめて 1 つのメッシュにする箱・家具・看板の印・板の束・車・木・地面・雪。MIT License。

furniture_factory.py・furniture_store.py が読む（bpy が要る）。座標は「ゲームの座標」（x = 東 = 画面の右下、y = 南 = 画面の左下、z = 上。m）で、
敷地の北の角が (0, 0)。地面の上面は Z0。材質は手続きだけ（写真・質感の画像は使わない）。
Batch・roof_snow・snowy は炭鉱（coal_chain/blender/coal_mine.py）の同じ名前の部品を元にした。
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "blender"))
from parts_industry import G, bmat, light_mat, mat, site, snow_ground_mat, snow_mat  # noqa: E402,F401
from parts_industrial import plate, roof_sheet  # noqa: E402
from parts import SNOW_COLOR, _range, mesh_obj, slope  # noqa: E402

S = 52.8      # 敷地の一辺（2 タイル）
Z0 = 0.2      # 地面の高さ
QUADS = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


class Batch:
    """凸の小さな部品を 1 つのメッシュにまとめる。面は部品の中心から外へ向ける。"""

    def __init__(self):
        self.v, self.f = [], []

    def convex(self, pts, faces):
        base = len(self.v)
        q = [Vector(G(*p)) for p in pts]
        c = sum(q, Vector()) / len(q)
        self.v += [tuple(p) for p in q]
        for f in faces:
            n = (q[f[1]] - q[f[0]]).cross(q[f[2]] - q[f[1]])
            fc = sum((q[i] for i in f), Vector()) / len(f)
            f = f if n.dot(fc - c) > 0 else tuple(reversed(f))
            self.f.append(tuple(base + i for i in f))


class Kit:
    """材質の名前ごとに Batch を持ち、flush で材質 1 つにつき 1 つの物を作る（小さな部品が多いので、物の数を減らして速くする）。"""

    def __init__(self, P, m, name):
        self.P, self.m, self.name, self.b = P, m, name, {}

    def convex(self, mt, pts, faces):
        self.b.setdefault(mt, Batch()).convex(pts, faces)

    def box(self, mt, x0, x1, y0, y1, z0, z1):
        self.frustum(mt, (x0, x1, y0, y1), z0, (x0, x1, y0, y1), z1)

    def frustum(self, mt, a, z0, b, z1):
        """下の矩形 a（z0）と上の矩形 b（z1）を結ぶ四角い台"""
        self.convex(mt, [(a[0], a[2], z0), (a[1], a[2], z0), (a[1], a[3], z0), (a[0], a[3], z0),
                         (b[0], b[2], z1), (b[1], b[2], z1), (b[1], b[3], z1), (b[0], b[3], z1)], QUADS)

    def bar(self, mt, a, b, w, h=None):
        """a と b（断面の中心）を結ぶ角材。w は水平の幅、h はそれに直交する厚さ"""
        h = h or w
        A, B = Vector(a), Vector(b)
        d = (B - A).normalized()
        side = d.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > 1e-4 else Vector((0, 1, 0))
        up = side.cross(d).normalized()
        s, u = side * w / 2, up * h / 2
        self.convex(mt, [A - s - u, A + s - u, A + s + u, A - s + u, B - s - u, B + s - u, B + s + u, B - s + u], QUADS)

    def wall(self, mt, side, p, a0, a1, d0, d1, z0, z1):
        """壁の面 side（位置 p）に付ける箱。面に沿った a、壁から外への深さ d（parts.wbox と同じ並び）"""
        s = 1 if side[0] == "+" else -1
        d = sorted((p + s * d0, p + s * d1))
        if side[1] == "y":
            self.box(mt, a0, a1, d[0], d[1], z0, z1)
        else:
            self.box(mt, d[0], d[1], a0, a1, z0, z1)

    def prism(self, mt, side, p, pts, d0, d1):
        """壁の面 side の上の凸の多角形 pts（面に沿った a, z）を、壁から d0〜d1 m の板にする"""
        s = 1 if side[0] == "+" else -1
        out = [(a, p + s * d, z) if side[1] == "y" else (p + s * d, a, z) for d in (d0, d1) for a, z in pts]
        n = len(pts)
        self.convex(mt, out, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])

    def rod(self, mt, x, y, z0, z1, r0, r1=None, n=16):
        """縦の円柱（上下で半径を変えられる）"""
        r1 = r0 if r1 is None else r1
        pts = [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z) for r, z in ((r0, z0), (r1, z1)) for i in range(n)]
        self.convex(mt, pts, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])

    # ---- 雪（冬の変種だけ m["snow"] がある。夏は何も置かない） ----
    def cap(self, x0, x1, y0, y1, z, t=0.14, e=0.04):
        """平らな上面 z に載った雪。縁から e m 引き、上の縁を丸めた形に細くする（底は 0.03m 下の物に沈める）"""
        if "snow" in self.m:
            g = e + min(0.09, (x1 - x0) * 0.18, (y1 - y0) * 0.18)
            self.frustum("snow", (x0 + e, x1 - e, y0 + e, y1 - e), z - 0.03, (x0 + g, x1 - g, y0 + g, y1 - g), z + t)

    def disc(self, x, y, z, r, t=0.12):
        """丸い上面 z に載った雪"""
        if "snow" in self.m:
            self.rod("snow", x, y, z - 0.03, z + t, r - 0.03, r - 0.12, n=20)

    def sheet(self, axis, a0, a1, bE, zE, bR, zR, base, ridge=False, s0=0.0, name="snow_roof"):
        """斜面の屋根の雪（炭鉱・発電所と同じ、板と浅い波）。引数は plate と同じ。base は屋根の一番高い所（波の山）までの厚さ。
        ridge: 切妻の棟で、反対の斜面の雪と合わさる所まで延ばす"""
        if "snow" not in self.m:
            return
        top = base + 0.04
        _, ub, uz, nb, nz = slope(bE, zE, bR, zR)
        ext = top * abs(nb) / nz if ridge else 0.0
        d = 0.015 if ridge and bE < bR else 0.0          # 棟で合わさる 2 枚の、端の面をそろえない（同じ平面で重ねない）
        a0, a1, bR, zR = a0 + d, a1 - d, bR + ub * ext, zR + uz * ext
        bE, zE = bE + ub * s0, zE + uz * s0
        plate(name, axis, a0, a1, bE, zE, bR, zR, base - 0.10, top, self.m["snow"], self.P)
        roof_sheet(name + "_w", axis, a0 + 0.01, a1 - 0.01, bE, zE, bR, zR, top + 0.014, 0.8, 0.03, self.m["snow"], self.P)

    def flush(self):
        for mt, b in self.b.items():
            mesh_obj(f"{self.name}_{mt}", b.v, b.f, self.m[mt], self.P)
        self.b = {}


# ---------- 窓・戸 ----------
def window(k, side, p, a, z, w, h, nx, ny, frame="sash", lo="glass_lo", hi="glass_hi", sill="coping", fw=0.13, bar=0.1, lintel=None):
    """枠付きの窓。ガラスは下 60% を濃く、上を空の映りで明るく。lintel: 上の石（まぐさ）"""
    k.wall(lo, side, p, a - w / 2, a + w / 2, -0.1, 0.012, z, z + h * 0.6)
    k.wall(hi, side, p, a - w / 2, a + w / 2, -0.1, 0.012, z + h * 0.6, z + h)
    for s in (-1, 1):
        k.wall(frame, side, p, a + s * (w / 2 + fw / 2) - fw / 2, a + s * (w / 2 + fw / 2) + fw / 2, -0.04, 0.09, z - fw, z + h + fw)
    k.wall(frame, side, p, a - w / 2, a + w / 2, -0.04, 0.085, z - fw, z)
    k.wall(frame, side, p, a - w / 2, a + w / 2, -0.04, 0.085, z + h, z + h + fw)
    for i in range(1, nx):
        c = a - w / 2 + i * w / nx
        k.wall(frame, side, p, c - bar / 2, c + bar / 2, -0.04, 0.065, z, z + h)
    for i in range(1, ny):
        c = z + i * h / ny
        k.wall(frame, side, p, a - w / 2, a + w / 2, -0.04, 0.055, c - bar / 2, c + bar / 2)
    if sill:
        k.wall(sill, side, p, a - w / 2 - 0.22, a + w / 2 + 0.22, -0.02, 0.18, z - fw - 0.16, z - fw + 0.01)
    if lintel:
        k.wall(lintel, side, p, a - w / 2 - 0.22, a + w / 2 + 0.22, -0.02, 0.07, z + h + fw - 0.01, z + h + fw + 0.3)


def lit(k, key, name):
    """材質 key に灯り name（tools/lights.py）の印を付けた材質を k.m に作って、その名前を返す"""
    new = f"{key}_{name}"
    if new not in k.m:
        k.m[new] = light_mat(k.m[key], name)
    return new


def light_window(k, side, p, a, z, w, h, ny, name, frame="sash", lo="glass_lo", hi="glass_hi", g=0.18, nx=1):
    """window の窓（引数は同じ）を夜に点ける。縁 g m は元のガラスのまま。横の桟も光らせる（残すと、斜めの細い線が点線に見える）。
    nx: 縦の桟も弱く光らせる（桟が画素の境に掛かって、窓に黒い点が散るとき）"""
    a0, a1, zm = a - w / 2 + g, a + w / 2 - g, z + h * 0.6
    k.wall(lit(k, lo, name), side, p, a0, a1, 0.0, 0.014, z + g, zm)
    k.wall(lit(k, hi, name), side, p, a0, a1, 0.0, 0.014, zm, z + h - g)
    for i in range(1, ny):
        c = z + i * h / ny
        k.wall(lit(k, frame, name), side, p, a0 + 0.04, a1 + 0.04, 0.04, 0.057, c - 0.05, c + 0.05)
    for i in range(1, nx):
        c = a - w / 2 + i * w / nx
        k.wall(lit(k, frame, "floor"), side, p, c - 0.05, c + 0.05, 0.04, 0.067, z + g, z + h - g)


def plank_door(k, side, p, a, z, w, h, leaf="door", frame="sash", glass=None):
    """両開きの板戸（框・筋かいなし。目板 1 本ずつと、上の明かり取り）"""
    k.wall(frame, side, p, a - w / 2 - 0.16, a + w / 2 + 0.16, -0.05, 0.09, z, z + h + 0.18)
    for s in (-1, 1):
        lo, hi = sorted((a + s * 0.04, a + s * (w / 2)))
        k.wall(leaf, side, p, lo, hi, 0.0, 0.13, z + 0.03, z + h)
        k.wall(frame, side, p, lo + 0.12, hi - 0.12, 0.0, 0.17, z + h * 0.45, z + h * 0.45 + 0.14)
        if glass:
            k.wall(glass, side, p, lo + 0.16, hi - 0.16, 0.0, 0.15, z + h * 0.66, z + h * 0.9)


def shutter(k, side, p, a, z, w, h, slat="shutter", slat2="shutter2", rail="steel"):
    """巻き上げ戸。横の板を 2 色で交互に（0.5m ごと。約 3px の段）"""
    n = max(2, round(h / 0.5))
    for i in range(n):
        k.wall(slat if i % 2 else slat2, side, p, a - w / 2, a + w / 2, -0.05, 0.03 + 0.03 * (i % 2), z + h * i / n, z + h * (i + 1) / n)
    for s in (-1, 1):
        k.wall(rail, side, p, a + s * (w / 2 + 0.1) - 0.1, a + s * (w / 2 + 0.1) + 0.1, -0.03, 0.13, z, z + h)
    k.wall(rail, side, p, a - w / 2 - 0.25, a + w / 2 + 0.25, -0.03, 0.4, z + h, z + h + 0.5)


# ---------- 家具 ----------
def placer(k, x, y, z, rot, s):
    """家具の置き方。局所の座標（幅 = u、奥行き = v。前は v の + の側）を、90° 単位の向き rot と倍率 s で置く box の関数を返す。
    rot 0 = 前が +y、1 = 前が +x、2 = −y、3 = −x"""
    def put(mt, u0, u1, v0, v1, z0, z1):
        c = {0: ((u0, v0), (u1, v1)), 1: ((v0, -u0), (v1, -u1)), 2: ((-u0, -v0), (-u1, -v1)), 3: ((-v0, u0), (-v1, u1))}[rot]
        xs, ys = sorted((c[0][0], c[1][0])), sorted((c[0][1], c[1][1]))
        k.box(mt, x + s * xs[0], x + s * xs[1], y + s * ys[0], y + s * ys[1], z + s * z0, z + s * z1)
    return put


def chair(k, x, y, z=Z0, rot=0, s=1.35, wood="wood", seat="fabric"):
    b = placer(k, x, y, z, rot, s)
    for u in (-0.25, 0.15):
        b(wood, u, u + 0.1, 0.15, 0.25, 0, 0.42)
        b(wood, u, u + 0.1, -0.27, -0.17, 0, 0.98)
    b(seat, -0.27, 0.27, -0.165, 0.27, 0.42, 0.53)
    b(wood, -0.145, 0.145, -0.26, -0.18, 0.62, 0.95)


def table(k, x, y, z=Z0, rot=0, s=1.25, wood="wood", top="wood_hi", w=1.7, d=0.95):
    b = placer(k, x, y, z, rot, s)
    for u in (-1, 1):
        for v in (-1, 1):
            b(wood, u * (w / 2 - 0.13) - 0.06, u * (w / 2 - 0.13) + 0.06, v * (d / 2 - 0.13) - 0.06, v * (d / 2 - 0.13) + 0.06, 0, 0.66)
    b(top, -w / 2, w / 2, -d / 2, d / 2, 0.66, 0.77)


def wardrobe(k, x, y, z=Z0, rot=0, s=1.15, wood="wood", front="wood_hi", w=1.3, h=1.95):
    b = placer(k, x, y, z, rot, s)
    b(wood, -w / 2, w / 2, -0.32, 0.30, 0.0, h)
    b(wood, -w / 2 - 0.06, w / 2 + 0.06, -0.33, 0.37, h, h + 0.1)
    for u in (-1, 1):
        lo, hi = sorted((u * 0.045, u * (w / 2 - 0.07)))
        b(front, lo, hi, 0.2, 0.335, 0.16, h - 0.08)


def drawers(k, x, y, z=Z0, rot=0, s=1.2, wood="wood", front="wood_hi", w=1.1, h=0.95, n=3):
    b = placer(k, x, y, z, rot, s)
    b(wood, -w / 2, w / 2, -0.28, 0.26, 0, h)
    for i in range(n):
        b(front, -w / 2 + 0.07, w / 2 - 0.07, 0.2, 0.3, 0.1 + (h - 0.12) * i / n, 0.02 + (h - 0.12) * (i + 1) / n)


def sofa(k, x, y, z=Z0, rot=0, s=1.2, body="fabric", cush="fabric_hi", w=2.1):
    b = placer(k, x, y, z, rot, s)
    b(body, -w / 2 + 0.2, w / 2 - 0.2, -0.24, 0.40, 0.08, 0.36)
    b(body, -w / 2, w / 2, -0.46, -0.245, 0.08, 0.90)
    for u in (-w / 2 + 0.03, w / 2 - 0.15):
        b("wood", u, u + 0.12, 0.26, 0.38, 0, 0.081)
        b("wood", u, u + 0.12, -0.42, -0.30, 0, 0.081)
    for u in (-1, 1):
        lo, hi = sorted((u * (w / 2 - 0.2), u * w / 2))
        b(body, lo, hi, -0.244, 0.43, 0.08, 0.64)
        lo, hi = sorted((u * 0.03, u * (w / 2 - 0.23)))
        b(cush, lo, hi, -0.22, 0.44, 0.36, 0.52)
        b(cush, lo, hi, -0.25, -0.12, 0.54, 0.84)


def bed(k, x, y, z=Z0, rot=0, s=1.15, wood="wood", sheet="linen", cover="fabric", w=1.6):
    b = placer(k, x, y, z, rot, s)
    b(wood, -w / 2 - 0.06, w / 2 + 0.06, -1.12, -1.0, 0, 1.0)
    b(wood, -w / 2, w / 2, -0.995, 1.0, 0.1, 0.32)
    b(sheet, -w / 2 + 0.05, w / 2 - 0.05, -0.98, 0.97, 0.32, 0.52)
    b(cover, -w / 2 - 0.02, w / 2 + 0.02, -0.35, 1.02, 0.25, 0.585)
    for u in (-0.4, 0.4):
        b(sheet, u - 0.3, u + 0.3, -0.92, -0.55, 0.52, 0.66)


def crate(k, x, y, w, d, h, z=Z0, slat="crate", frame="crate_hi", snow=True):
    """木枠の荷。snow=False は、ひさしの下（冬も雪を載せない）。面の板は少し暗く、縁の枠（0.2m）を明るく外へ出す"""
    x0, x1, y0, y1, z1 = x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + h
    k.box(slat, x0, x1, y0, y1, z + 0.12, z1)
    t, e = 0.2, 0.05
    k.box(frame, x0 + 0.1, x0 + 0.3, y0, y1, z, z + 0.12)
    k.box(frame, x1 - 0.3, x1 - 0.1, y0, y1, z, z + 0.12)
    for (a0, a1, side, p) in ((x0, x1, "+y", y1), (y0, y1, "+x", x1)):
        k.wall(frame, side, p, a0, a1, 0, e, z + 0.12, z + 0.12 + t)
        k.wall(frame, side, p, a0, a1, 0, e, z1 - t, z1)
        for a in (a0, a1 - t) if a1 - a0 < 2 else (a0, (a0 + a1 - t) / 2, a1 - t):
            k.wall(frame, side, p, a, a + t, 0, e - 0.01, z + 0.12 + t, z1 - t)
    if snow:
        k.cap(x0, x1 + e, y0, y1 + e, z1, 0.16)


# ---------- 看板の印（家具の形）----------
ICONS = {   # 幅 1 × 高さ 1 の枠の中の矩形 (a0, a1, z0, z1)。線は 0.14 以上（等倍で 1.5〜2px）
    "chair": ((0.22, 0.98, 0.36, 0.54),),   # 背と脚は CHAIR_POLYS（傾ける。まっすぐだと文字の h に見える）
    "sofa": ((0.0, 0.17, 0.14, 0.62), (0.83, 1.0, 0.14, 0.62), (0.17, 0.83, 0.14, 0.42), (0.17, 0.475, 0.48, 0.88), (0.525, 0.83, 0.48, 0.88),
             (0.06, 0.16, 0.0, 0.14), (0.84, 0.94, 0.0, 0.14)),
    "table": ((0.0, 1.0, 0.62, 0.80), (0.08, 0.24, 0.0, 0.62), (0.76, 0.92, 0.0, 0.62)),
    "bed": ((0.0, 0.13, 0.0, 0.95), (0.13, 1.0, 0.18, 0.42), (0.87, 1.0, 0.0, 0.18), (0.19, 0.42, 0.42, 0.62), (0.47, 1.0, 0.42, 0.56)),
    "wardrobe": ((0.12, 0.47, 0.10, 1.0), (0.53, 0.88, 0.10, 1.0), (0.12, 0.26, 0.0, 0.10), (0.74, 0.88, 0.0, 0.10)),
    "lamp": ((0.43, 0.57, 0.10, 0.55), (0.24, 0.76, 0.0, 0.10)),
}


CHAIR_POLYS = (((0.0, 1.0), (0.17, 1.0), (0.42, 0.45), (0.22, 0.45)), ((0.22, 0.36), (0.38, 0.36), (0.28, 0.0), (0.13, 0.0)),
               ((0.80, 0.36), (0.95, 0.36), (1.04, 0.0), (0.90, 0.0)))


def icon(k, mt, name, side, p, a, z, w, h, d0=0.0, d1=0.06):
    """看板の印 name を、面 side の上に置く。a は中心、z は下端。+x の面は画面の左が a の大きい側なので、左右を返す（椅子の向きがそろう）"""
    f = (lambda u: a - w / 2 + u * w) if side[1] == "y" else (lambda u: a + w / 2 - u * w)
    for a0, a1, z0, z1 in ICONS[name]:
        lo, hi = sorted((f(a0), f(a1)))
        k.wall(mt, side, p, lo, hi, d0, d1, z + z0 * h, z + z1 * h)
    if name == "chair":
        for q in CHAIR_POLYS:
            k.prism(mt, side, p, [(f(u), z + v * h) for u, v in q], d0, d1 - 0.004)
    if name == "lamp":
        k.prism(mt, side, p, [(f(0.12), z + 0.55 * h), (f(0.88), z + 0.55 * h), (f(0.68), z + h), (f(0.32), z + h)], d0, d1 - 0.004)


# ---------- 板 ----------
def lumber(k, x0, x1, y0, y1, tiers, seed, strips=4, th=0.9, boards=3, strap=True):
    """桟積みの板の束。tiers 段、段ごとに桟 0.2m と板 boards 枚。小口（+x の端）と側面に板の段が見えるように、板ごとに色と端をずらす"""
    rnd = random.Random(seed)
    bh = (th - 0.2) / boards
    w = (y1 - y0) / strips
    for t in range(tiers):
        z = Z0 + t * th
        for f in (0.12, 0.5, 0.88):
            c = x0 + (x1 - x0) * f
            k.box("sticker", c - 0.14, c + 0.14, y0 + 0.05, y1 - 0.05, z, z + 0.2)
        for j in range(boards):
            for i in range(strips):
                q = rnd.randrange(3)
                e0, e1 = rnd.uniform(0, 0.12), rnd.uniform(0, 0.16)
                k.box(f"board{q}", x0 + e0, x1 - e1, y0 + w * i + 0.012, y0 + w * (i + 1) - 0.012, z + 0.2 + bh * j, z + 0.2 + bh * (j + 1) - 0.03)
        if strap:
            for f in (0.3, 0.7):
                c = x0 + (x1 - x0) * f
                k.box("strap", c - 0.09, c + 0.09, y0 - 0.02, y1 + 0.02, z + 0.21, z + th - 0.005)
    k.cap(x0 + 0.06, x1 - 0.08, y0 - 0.02, y1 + 0.02, Z0 + tiers * th - 0.01, 0.18)


# ---------- 車 ----------
def wheel(P, m, x, y, r, w, axis, tyre="tyre", hub="hub"):
    from common import cyl
    o = cyl("wheel", x, y, Z0 + r, r, w, axis, m[tyre], verts=20, parent=P)
    h = cyl("hubcap", x, y, Z0 + r, r * 0.52, w + 0.04, axis, m[hub], verts=16, parent=P)
    i = {"x": 0, "y": 1}[axis]
    for ob in (o, h):
        for poly in ob.data.polygons:
            poly.use_smooth = abs(poly.normal[i]) < 0.5


def _loft(name, P, m, secs, x, y, d, bevel=0.0):
    """前後の断面（v, 半幅の下, 半幅の上, z の下, z の上）をつないだ車体。前は d の向き"""
    vs, fs = [], []
    for v, wb, wt, zb, zt in secs:
        for u, z in ((-wb, zb), (wb, zb), (wt, zt), (-wt, zt)):
            vs.append(G(*((x + u, y + d[1] * v, z) if d[0] == 0 else (x + d[0] * v, y + u, z))))
    for i in range(len(secs) - 1):
        a, b = 4 * i, 4 * i + 4
        for j in range(4):
            fs.append((a + j, a + (j + 1) % 4, b + (j + 1) % 4, b + j))
    n = 4 * (len(secs) - 1)
    fs += [(3, 2, 1, 0), (n, n + 1, n + 2, n + 3)]
    o = mesh_obj(name, vs, fs, m, P)
    from parts import _make_consistent
    _make_consistent(o)
    if bevel:
        md = o.modifiers.new("b", "BEVEL")
        md.width, md.segments, md.limit_method = bevel, 2, "ANGLE"
    return o


def car(P, m, x, y, d=(0, 1), paint="car0", wagon=False, roof_load=None):
    """乗用車（4.4 × 1.8 × 1.45m。どの年代にも寄せない丸めた箱形）。前は d の向き。下の車体・窓の帯・屋根・車輪・灯り"""
    z = Z0
    _loft("carbody", P, m[paint], [(-2.2, 0.80, 0.76, z + 0.36, z + 0.84), (-2.05, 0.88, 0.84, z + 0.28, z + 0.94), (-0.9, 0.90, 0.86, z + 0.26, z + 0.97),
                                   (0.9, 0.90, 0.86, z + 0.26, z + 0.95), (2.0, 0.88, 0.80, z + 0.28, z + 0.84), (2.2, 0.80, 0.72, z + 0.36, z + 0.72)], x, y, d, 0.05)
    r = -2.0 if wagon else -1.55
    _loft("carglass", P, m["carglass"], [(r, 0.80, 0.79, z + 0.9, z + 0.93), (r + (0.25 if wagon else 0.55), 0.80, 0.68, z + 0.9, z + 1.38),
                                         (0.35, 0.80, 0.68, z + 0.9, z + 1.38), (1.05, 0.80, 0.79, z + 0.9, z + 0.93)], x, y, d)
    _loft("carroof", P, m[paint], [(r + (0.16 if wagon else 0.42), 0.70, 0.64, z + 1.36, z + 1.43), (0.0, 0.72, 0.68, z + 1.36, z + 1.48), (0.44, 0.70, 0.64, z + 1.36, z + 1.42)], x, y, d, 0.02)
    k = Kit(P, m, "cardet")

    def b(mt, u0, u1, v0, v1, z0, z1):
        if d[0] == 0:
            ys = sorted((y + d[1] * v0, y + d[1] * v1))
            k.box(mt, x + u0, x + u1, ys[0], ys[1], z0, z1)
        else:
            xs = sorted((x + d[0] * v0, x + d[0] * v1))
            k.box(mt, xs[0], xs[1], y + u0, y + u1, z0, z1)
    for s in (-1, 1):      # 窓の柱と、前後の灯り（発光させない）
        lo, hi = sorted((s * 0.64, s * 0.80))
        b(paint, lo, hi, -0.62, -0.46, z + 0.9, z + 1.3)
        lo, hi = sorted((s * 0.46, s * 0.74))
        b("carlamp", lo, hi, 2.1, 2.235, z + 0.52, z + 0.70)
        b("cartail", lo, hi, -2.235, -2.1, z + 0.58, z + 0.76)
    b("carlow", -0.80, 0.80, 2.1, 2.27, z + 0.34, z + 0.48)
    b("carlow", -0.80, 0.80, -2.27, -2.1, z + 0.34, z + 0.48)
    if roof_load:          # 屋根に載せて持ち帰る荷
        b(roof_load, -0.55, 0.55, -0.95, 0.5, z + 1.5, z + 1.78)
        ys = sorted((y - d[1] * 0.95, y + d[1] * 0.5)) if d[0] == 0 else (y - 0.55, y + 0.55)
        xs = (x - 0.55, x + 0.55) if d[0] == 0 else sorted((x - d[0] * 0.95, x + d[0] * 0.5))
        k.cap(*xs, *ys, z + 1.78, 0.12, 0.02)
    k.flush()
    for v in (-1.35, 1.38):
        for s in (-1, 1):
            u = s * 0.80
            wheel(P, m, *((x + u, y + d[1] * v) if d[0] == 0 else (x + d[0] * v, y + u)), 0.36, 0.24, "x" if d[0] == 0 else "y")


def van(P, m, x, y, d=(1, 0), paint="van", box="vanbox", mark="cream", icon_name="chair", open_rear=False):
    """配送の箱車（6.4 × 2.2 × 2.9m）。前は d の向き。荷箱の側面に家具の印"""
    z = Z0
    _loft("vancab", P, m[paint], [(1.25, 0.98, 0.94, z + 0.45, z + 2.15), (2.35, 0.98, 0.90, z + 0.45, z + 2.1), (2.75, 0.98, 0.93, z + 0.45, z + 1.32), (3.2, 0.94, 0.88, z + 0.45, z + 1.12)], x, y, d, 0.06)
    k = Kit(P, m, "vandet")

    def b(mt, u0, u1, v0, v1, z0, z1):
        if d[0] == 0:
            ys = sorted((y + d[1] * v0, y + d[1] * v1))
            k.box(mt, x + u0, x + u1, ys[0], ys[1], z0, z1)
        else:
            xs = sorted((x + d[0] * v0, x + d[0] * v1))
            k.box(mt, xs[0], xs[1], y + u0, y + u1, z0, z1)
    b("carlow", -0.8, 0.8, -3.1, 3.0, z + 0.35, z + 0.62)
    b(box, -1.1, 1.1, -3.2, 1.15, z + 0.62, z + 2.9)
    b(paint, -1.13, 1.13, -3.18, 1.13, z + 0.62, z + 0.95)
    if d[0] == 0:
        ys = sorted((y - d[1] * 3.2, y + d[1] * 1.15))
        k.cap(x - 1.1, x + 1.1, ys[0], ys[1], z + 2.9, 0.18)
    else:
        xs = sorted((x - d[0] * 3.2, x + d[0] * 1.15))
        k.cap(xs[0], xs[1], y - 1.1, y + 1.1, z + 2.9, 0.18)
    for s in (-1, 1):
        lo, hi = sorted((s * 0.9, s * 0.985))
        b("carglass", lo, hi, 1.5, 2.25, z + 1.3, z + 1.95)
        lo, hi = sorted((s * 0.5, s * 0.85))
        b("carlamp", lo, hi, 3.1, 3.235, z + 0.72, z + 0.95)
    if d[0] == 0:
        pts = [(x - 0.86, y + d[1] * 2.37, z + 2.02), (x + 0.86, y + d[1] * 2.37, z + 2.02), (x + 0.88, y + d[1] * 2.75, z + 1.36), (x - 0.88, y + d[1] * 2.75, z + 1.36)]
        off = (0, d[1] * 0.05, 0.03)
    else:
        pts = [(x + d[0] * 2.37, y - 0.86, z + 2.02), (x + d[0] * 2.37, y + 0.86, z + 2.02), (x + d[0] * 2.75, y + 0.88, z + 1.36), (x + d[0] * 2.75, y - 0.88, z + 1.36)]
        off = (d[0] * 0.05, 0, 0.03)
    k.convex("carglass", [tuple(p[i] - 0.5 * off[i] for i in range(3)) for p in pts] + [tuple(p[i] + off[i] for i in range(3)) for p in pts], QUADS)
    if icon_name:
        side, p, a = ("+x", x + 1.1, y - d[1] * 1.0) if d[0] == 0 else ("+y", y + 1.1, x - d[0] * 1.0)
        icon(k, paint, icon_name, side, p, a, z + 1.2, 1.35, 1.35, 0.0, 0.04)
    k.flush()
    for v in (-2.0, 2.2):
        for s in (-1, 1):
            u = s * 0.92
            wheel(P, m, *((x + u, y + d[1] * v) if d[0] == 0 else (x + d[0] * v, y + u)), 0.45, 0.28, "x" if d[0] == 0 else "y")


def handcart(k, P, m, x, y, load=True):
    """2 輪の荷車（長さは x の向き。荷台 2.6 × 1.4m、梶棒は +x）。どの年代の工場にも合う"""
    zt = Z0 + 0.85
    k.box("wood", x - 1.3, x + 1.3, y - 0.7, y + 0.7, zt, zt + 0.16)
    for s in (-1, 1):
        k.bar("wood", (x + 1.2, y + s * 0.5, zt + 0.02), (x + 2.6, y + s * 0.42, zt - 0.25), 0.13)
        k.box("wood", x - 1.3, x + 1.3, y + s * 0.7 - 0.06, y + s * 0.7 + 0.06, zt + 0.16, zt + 0.4)
        k.cap(x - 1.3, x + 1.3, y + s * 0.7 - 0.06, y + s * 0.7 + 0.06, zt + 0.40, 0.08, 0.0)
    k.box("wood", x + 1.9, x + 2.02, y - 0.1, y + 0.1, Z0, zt - 0.2)
    if load:
        for u in (-0.75, 0.1, 0.9):
            chair(k, x + u, y, zt + 0.16, 0, 1.3)
            k.cap(x + u - 0.35, x + u + 0.35, y - 0.20, y + 0.35, zt + 0.16 + 1.3 * 0.53, 0.09, 0.02)
    k.bar("steel", (x - 0.2, y - 0.84, Z0 + 0.62), (x - 0.2, y + 0.84, Z0 + 0.62), 0.14)
    k.box("wood", x - 0.32, x - 0.08, y - 0.5, y + 0.5, Z0 + 0.6, zt + 0.01)
    for s in (-1, 1):
        wheel(P, m, x - 0.2, y + s * 0.88, 0.62, 0.14, "y", "post", "wood_hi")


# ---------- 木・植え込み ----------
def foliage(P, m, x, y, z, r, seed, squash=0.85):
    """葉の塊。球をノイズで凸凹にする"""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1.0)
    o = bpy.context.active_object
    o.name = "leaf"
    for v in o.data.vertices:
        n = noise.noise(v.co * 1.9 + Vector((seed * 3.7, 0, 0))) * 0.42 + noise.noise(v.co * 4.5 + Vector((0, seed * 2.1, 0))) * 0.24
        v.co *= 1.0 + n
    o.scale = (r, r, r * squash)
    o.location = G(x, y, z)
    for poly in o.data.polygons:
        poly.use_smooth = True
    o.data.materials.append(m)
    o.parent = P


def tree(k, P, m, x, y, h, r, seed):
    rnd = random.Random(seed)
    k.rod("trunk", x, y, Z0, h - r * 0.9, 0.22, 0.15, 8)
    foliage(P, m[f"leaf{seed % 2}"], x, y, h - r * 0.85, r * 0.92, seed)
    for i in range(3):
        a = 2.1 * i + rnd.random()
        foliage(P, m[f"leaf{(seed + i) % 2}"], x + 0.5 * r * math.cos(a), y + 0.5 * r * math.sin(a), h - r * (1.0 + 0.4 * rnd.random()), r * 0.6, seed * 7 + i)


def hedge(P, m, x0, x1, y0, y1, h, seed):
    """刈り込んだ植え込みの列（丸い株を並べる）"""
    rnd = random.Random(seed)
    lx, ly = x1 - x0, y1 - y0
    n = max(1, round(max(lx, ly) / (min(lx, ly) * 0.8)))
    r = min(lx, ly) / 2
    for i in range(n):
        t = (i + 0.5) / n
        x, y = (x0 + lx * t, (y0 + y1) / 2) if lx > ly else ((x0 + x1) / 2, y0 + ly * t)
        foliage(P, m[f"leaf{i % 2}"], x, y, Z0 + h * 0.45, r * rnd.uniform(0.95, 1.12), seed * 11 + i, h / r * 0.55)


# ---------- 地面 ----------
def ground(name, color, P, panel=None, blobs=(), dirt=(0.09, 0.085, 0.078), var=0.05, joint=0.82, noise_=(2.4, 0.06), big=0.07):
    """舗装の材質。panel=(幅, 奥行き): 目地のある打ち継ぎの板（板ごとに明るさを ±var）。
    blobs: (x, y, rx, ry, 量) の楕円に汚れの色を混ぜる（縁はノイズで崩す）"""
    m = bmat(name, color, P, rough=0.95, spec=0.12, noise=noise_, noise2=(0.16, big, 0.34, 0.66), bump=(24, 0.18))
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    lk = next(q for q in L if q.to_socket == b.inputs["Base Color"])
    cur = lk.from_socket
    L.remove(lk)
    tc = N.new("ShaderNodeTexCoord")
    tc.object = P
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])

    def op(kind, a, c=None):
        n = N.new("ShaderNodeMath")
        n.operation = kind
        for i, v in enumerate((a, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]
    if panel:
        br = N.new("ShaderNodeTexBrick")
        br.offset = 0.0
        br.inputs["Scale"].default_value = 1.0
        br.inputs["Mortar Size"].default_value = 0.055
        br.inputs["Mortar Smooth"].default_value = 0.3
        br.inputs["Brick Width"].default_value = panel[0]
        br.inputs["Row Height"].default_value = panel[1]
        for key, v in (("Color1", 1 - var), ("Color2", 1 + var), ("Mortar", joint)):
            br.inputs[key].default_value = (v, v, v, 1)
        L.new(tc.outputs["Object"], br.inputs["Vector"])
        mx = N.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        L.new(cur, mx.inputs["A"])
        L.new(br.outputs["Color"], mx.inputs["B"])
        cur = mx.outputs["Result"]
    if blobs:
        total = None
        for x, y, rx, ry, amt in blobs:
            dx = op("DIVIDE", op("SUBTRACT", sep.outputs["X"], x), rx)
            dy = op("DIVIDE", op("ADD", sep.outputs["Y"], y), ry)          # Blender の y は符号が逆
            r = op("SQRT", op("ADD", op("MULTIPLY", dx, dx), op("MULTIPLY", dy, dy)))
            f = _range(N, L, r, 0.35, 1.0, amt, 0.0)
            total = f if total is None else op("MAXIMUM", total, f)
        nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 0.5
        nz.inputs["Detail"].default_value = 5
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        mx = N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        L.new(op("MULTIPLY", total, _range(N, L, nz.outputs["Fac"], 0.35, 0.65, 0.35, 1.0)), mx.inputs["Factor"])
        L.new(cur, mx.inputs["A"])
        mx.inputs["B"].default_value = (*dirt, 1)
        cur = mx.outputs["Result"]
    L.new(cur, b.inputs["Base Color"])
    return m


# ---------- 材質（家具工場と家具店で共有する色） ----------
def lit_paper(m, k=0.30):
    """陳列窓の奥の壁を、室内の明かりの分だけ少し持ち上げる（自分の色で弱く光らせる。ひさしの影で奥が黒い穴に見えないように）"""
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    lk = next(q for q in m.node_tree.links if q.to_socket == b.inputs["Base Color"])
    m.node_tree.links.new(lk.from_socket, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = k


def snowy(m, P, amt, lo=0.62, hi=0.86, scale=0.8, bare=0.25, band=(0.35, 0.60)):
    """冬: 材質 m の、上を向く面に雪を混ぜる（法線の z が lo〜hi で 0 → amt）。葉・車体・細い縁のように、雪の板を載せられない物に使う（炭鉱と同じ）。
    bare: 雪の薄い斑の量（0 で一様）。band: 斑の境（ノイズの値）"""
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    lk = next(q for q in L if q.to_socket == b.inputs["Base Color"])
    src = lk.from_socket
    L.remove(lk)
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Normal"], sep.inputs[0])
    tc = N.new("ShaderNodeTexCoord")
    tc.object = P
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 4
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    f = N.new("ShaderNodeMath")
    f.operation = "MULTIPLY"
    L.new(_range(N, L, sep.outputs["Z"], lo, hi, 0.0, amt), f.inputs[0])
    L.new(_range(N, L, nz.outputs["Fac"], *band, 1.0 - bare, 1.0), f.inputs[1])
    mx = N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    L.new(f.outputs[0], mx.inputs["Factor"])
    L.new(src, mx.inputs["A"])
    mx.inputs["B"].default_value = (*SNOW_COLOR, 1)
    L.new(mx.outputs["Result"], b.inputs["Base Color"])


def winter(P, m, ground, snowed=()):
    """冬の材質: m["snow"]（Kit の cap・disc・sheet が使う。屋根の雪）を足し、ground の名前の地面を雪の地面（製材所・炭鉱と同じ色）に替え、
    上を向く面に雪を混ぜる。snowed は、物ごとに足す (材質の名前, 量)"""
    m["snow"] = snow_mat(P, "fn_snow", drift=True)
    white = snow_ground_mat(P, "fn_snow_ground")
    for key in ("soil", *ground):
        m[key] = white
    for key, amt in (("coping", 0.92), ("concrete", 0.92), ("trim", 0.85), *snowed):
        snowy(m[key], P, amt)
    for i in range(2):                                   # 葉: 塊の上の側に積もり、下は緑が残る
        snowy(m[f"leaf{i}"], P, 0.92, 0.25, 0.70, scale=1.4, bare=0.55, band=(0.36, 0.56))


def common_mats(P):
    m = {}

    def add(key, color, **kw):
        m[key] = bmat("ff_" + key, color, P, **kw)
    add("brick", (0.40, 0.150, 0.095), rough=0.92, spec=0.12, noise=(2.2, 0.08), noise2=(0.6, 0.05, 0.35, 0.65), bump=(70, 0.25), streak=(1.4, 0.10, True), grime=(0.22, 0.3, 1.8))
    add("brick_hi", (0.47, 0.205, 0.135), rough=0.92, spec=0.12, noise=(2.2, 0.06))
    add("concrete", (0.33, 0.32, 0.30), rough=0.93, spec=0.15, noise=(4.0, 0.07), noise2=(0.5, 0.05, 0.35, 0.65), bump=(50, 0.2))
    add("coping", (0.46, 0.44, 0.40), rough=0.82, spec=0.2, noise=(3, 0.05))
    add("steel", (0.185, 0.205, 0.215), rough=0.55, metal=0.2, spec=0.35, noise=(2.0, 0.05))
    add("trim", (0.32, 0.33, 0.335), rough=0.5, spec=0.4)
    add("sash", (0.17, 0.21, 0.20), rough=0.45, metal=0.3)
    add("sash_w", (0.62, 0.60, 0.55), rough=0.6, spec=0.3)
    add("glass_lo", (0.060, 0.090, 0.118), rough=0.08, spec=0.5)
    add("glass_hi", (0.175, 0.235, 0.290), rough=0.08, spec=0.5)
    add("sky", (0.31, 0.43, 0.49), rough=0.3, spec=0.4, noise=(1.1, 0.10))
    add("shutter", (0.150, 0.180, 0.185), rough=0.5, spec=0.4, noise=(3, 0.05))
    add("shutter2", (0.105, 0.130, 0.135), rough=0.5, spec=0.4, noise=(3, 0.05))
    add("door", (0.085, 0.155, 0.135), rough=0.5, spec=0.35, noise=(4, 0.06))
    add("roof", (0.135, 0.148, 0.165), rough=0.58, spec=0.36, noise=(0.9, 0.08), noise2=(0.25, 0.06, 0.35, 0.65))
    add("wood", (0.250, 0.115, 0.048), rough=0.6, spec=0.3, noise=(2.2, 0.08))
    add("wood_hi", (0.47, 0.250, 0.105), rough=0.55, spec=0.3, noise=(2.2, 0.07))
    add("fabric", (0.075, 0.180, 0.175), rough=0.9, spec=0.12)
    add("fabric_hi", (0.125, 0.265, 0.255), rough=0.9, spec=0.12)
    add("fabric2", (0.42, 0.120, 0.080), rough=0.9, spec=0.12)
    add("fabric2_hi", (0.54, 0.190, 0.120), rough=0.9, spec=0.12)
    add("linen", (0.70, 0.67, 0.60), rough=0.9, spec=0.12)
    add("cream", (0.74, 0.66, 0.48), rough=0.7, spec=0.2)
    add("crate", (0.40, 0.255, 0.125), rough=0.85, spec=0.15, noise=(2.0, 0.09))
    add("crate_hi", (0.58, 0.385, 0.195), rough=0.85, spec=0.15, noise=(2.0, 0.07))
    for i, c in enumerate(((0.70, 0.46, 0.20), (0.60, 0.37, 0.15), (0.78, 0.54, 0.26))):
        add(f"board{i}", c, rough=0.82, spec=0.16, noise=(1.8, 0.06))
    add("sticker", (0.20, 0.12, 0.055), rough=0.9, spec=0.1)
    add("strap", (0.12, 0.17, 0.16), rough=0.6, spec=0.26)
    add("post", (0.245, 0.150, 0.080), rough=0.85, spec=0.16, noise=(2.2, 0.07))
    add("trunk", (0.150, 0.100, 0.062), rough=0.95, spec=0.1)
    for i, c in enumerate(((0.070, 0.135, 0.038), (0.098, 0.172, 0.050))):
        add(f"leaf{i}", c, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6))
    add("soil", (0.105, 0.080, 0.052), rough=0.96, spec=0.1, noise=(3, 0.15))
    add("tyre", (0.030, 0.030, 0.032), rough=0.85, spec=0.2)
    add("hub", (0.36, 0.36, 0.35), rough=0.45, spec=0.4)
    add("carglass", (0.050, 0.075, 0.095), rough=0.1, spec=0.5)
    add("carlow", (0.14, 0.145, 0.15), rough=0.5, spec=0.4)
    add("carlamp", (0.60, 0.58, 0.52), rough=0.3, spec=0.5)
    add("cartail", (0.30, 0.030, 0.025), rough=0.4, spec=0.4)
    for i, c in enumerate(((0.36, 0.050, 0.042), (0.62, 0.61, 0.57), (0.060, 0.120, 0.230), (0.085, 0.095, 0.105), (0.30, 0.330, 0.270), (0.50, 0.360, 0.150))):
        add(f"car{i}", c, rough=0.35, spec=0.5)
    m["dark"] = mat("ff_dark", (0.018, 0.018, 0.020), rough=0.8)
    return m

def pane_mat(name="ff_pane", color=(0.42, 0.55, 0.62), alpha=0.06):
    """陳列窓のガラス。奥の家具が見えるように、薄い空の色をかけるだけの半透明の板"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = 0.2
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader")
    mx.inputs[0].default_value = alpha
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(b.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs["Surface"])
    return m


def giant_chair(k, x, y, z, s, wood="wood_hi", seat="fabric2"):
    """広場に立つ大きな椅子の飾り（前が +y）。脚・背・座が等倍で読めるように太くする"""
    b = placer(k, x, y, z, 0, s)
    for u in (-0.30, 0.18):
        b(wood, u, u + 0.12, 0.16, 0.28, 0, 0.42)
        b(wood, u, u + 0.12, -0.30, -0.18, 0, 1.12)
    b(wood, -0.33, 0.33, -0.32, 0.31, 0.42, 0.50)
    b(seat, -0.28, 0.28, -0.17, 0.28, 0.50, 0.59)
    for z0, z1 in ((0.68, 0.80), (0.92, 1.08)):
        b(wood, -0.18, 0.18, -0.28, -0.20, z0, z1)
    k.cap(x - 0.28 * s, x + 0.28 * s, y - 0.17 * s, y + 0.28 * s, z + 0.59 * s, 0.24, 0.05)       # 座面・背の横木・柱の頭
    for z1, t in ((0.80, 0.12), (1.08, 0.16)):
        k.cap(x - 0.18 * s, x + 0.18 * s, y - 0.28 * s, y - 0.20 * s, z + z1 * s, t, 0.0)
    for u in (-0.30, 0.18):
        k.cap(x + u * s, x + (u + 0.12) * s, y - 0.30 * s, y - 0.18 * s, z + 1.12 * s, 0.20, 0.0)
