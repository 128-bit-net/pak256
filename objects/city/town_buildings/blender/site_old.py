"""古い農家（farmhouse）と納屋（barn）の敷地: 踏み固めた土の庭・道まで伸びる小道・菜園・丸太の柵。MIT License。#1488。

ground.py が読む（bpy が要る）。街の敷地の部品（parts_ground.Site）に、土の庭の材質と部品を足して使う。
どの向きでも建物の手前・奥が正しく重なるよう、高さのある物（薪・井戸・荷車・木など）はモデルの側に置き、ここには低い物と柵だけを置く。
"""
import math
import random

from mathutils import Vector

import barn as barn_model
import farmhouse as farm_model
import parts_old as O

from parts import bmat, snow_mat
from parts_corner import poly
from parts_ground import EDGE, F, H as HALF, Site
from parts_roof_planes import beam

# 土・葉・草の色。畑の地面の飾り（objects/scenery/decor/palette.py）と同じ値（隣に並べて置くため）。向こうを変えたらここも直す
EARTH_DARK, EARTH, EARTH_LIGHT = (82, 70, 55), (109, 94, 73), (142, 125, 100)
LEAF, LEAF_COOL, GRASS = (96, 134, 60), (108, 146, 88), (93, 124, 60)


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def blob(x0, x1, y0, y1, seed, wob=0.45, r=2.0, grow=0.0, jag=0.0):
    """角の丸い、縁のゆがんだ矩形の点の並び（土の庭）。grow: 外へ広げる幅。jag: 細かいちぎれの幅"""
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    pts = []
    for cx, cy, a in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(7):
            t = math.radians(a + 15 * i)
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    full = []
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        n = max(1, int(math.hypot(bx - ax, by - ay) / (0.4 if jag else 0.8)))
        full += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n)]
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    out = []
    for i, (x, y) in enumerate(full):
        u = 6.283 * i / len(full)
        w = wob * (0.45 * math.sin(5 * u + ph[0]) + 0.35 * math.sin(9 * u + ph[1]) + 0.3 * math.sin(17 * u + ph[2])) - wob * 0.5 + grow + jag * rnd.uniform(-1, 0.6)
        d = math.hypot(x - mx, y - my)
        out.append((max(-EDGE, min(EDGE, x + (x - mx) / d * w)), max(-EDGE, min(EDGE, y + (y - my) / d * w))))
    return out


class Yard(Site):
    """土の庭のある敷地。ground.py の作った Site に、材質と部品を足す（同じ親・同じ材質の表を使う）"""

    def __init__(self, s, picks):
        self.__dict__ = s.__dict__
        P, self.pick = self.P, picks
        self.o = O.base_mats(P)
        new = picks["edge"] > 0   # 畑とそろえた土の色
        self.m["dirt"] = bmat("y_dirt", O.albedo(mix(EARTH, EARTH_LIGHT, 0.12)) if new else (0.275, 0.208, 0.135), P, rough=0.97, spec=0.06,
                              noise=(1.6, 0.16), noise2=(0.45, 0.10, 0.4, 0.6), bump=(14, 0.5))
        self.m["path"] = bmat("y_path", O.albedo(mix(EARTH, EARTH_LIGHT, 0.72)) if new else (0.355, 0.278, 0.185), P, rough=0.97, spec=0.06, noise=(1.3, 0.10), bump=(14, 0.35))
        self.m["rut"] = bmat("y_rut", O.albedo(mix(EARTH_DARK, EARTH, 0.55)) if new else (0.205, 0.150, 0.094), P, rough=0.97, spec=0.06, noise=(1.8, 0.14), bump=(14, 0.5))
        self.m["rail"] = bmat("y_rail", (0.27, 0.215, 0.155), P, rough=0.92, spec=0.1, noise=(4, 0.15))
        self.m["bed"] = bmat("y_bed", O.albedo(EARTH_DARK), P, rough=0.97, spec=0.06, noise=(2.5, 0.14), bump=(16, 0.5)) if new else self.m["soil"]
        self.m["ridge"] = bmat("y_ridge", O.albedo(EARTH), P, rough=0.97, spec=0.06, noise=(2.5, 0.14), bump=(16, 0.5)) if new else self.m["soil"]
        self.m["crop0"] = bmat("y_crop0", O.albedo(LEAF), P, rough=0.9, spec=0.1, noise=(1.6, 0.15), bump=(5, 0.5)) if new else self.m["leaf0"]
        self.m["crop1"] = bmat("y_crop1", O.albedo(LEAF_COOL), P, rough=0.9, spec=0.1, noise=(1.6, 0.15), bump=(5, 0.5)) if new else self.m["leaf1"]
        self.m["turf"] = bmat("y_turf", O.albedo(GRASS), P, rough=0.95, spec=0.05, noise=(2.2, 0.16), bump=(12, 0.6))
        self.m["verge"] = bmat("y_verge", O.albedo(mix(EARTH, GRASS, 0.55)), P, rough=0.97, spec=0.05, noise=(1.8, 0.22), bump=(12, 0.6))
        if self.winter:
            P["snow"] = snow_mat(P, "y_snow")
            F.snowy(self.m["dirt"], P, 0.93, scale=0.45, bare=0.75, band=(0.40, 0.56))
            F.snowy(self.m["path"], P, 0.80, scale=0.5, bare=0.95, band=(0.46, 0.60))
            F.snowy(self.m["rut"], P, 0.70, scale=0.5, bare=0.95, band=(0.46, 0.60))
            for x in (self.m["rail"], self.m["turf"], self.m["verge"], self.o["bark"], self.o["hay"], self.o["beam"], self.o["tub"], *self.o["slab"]):
                F.snowy(x, P, 0.92, bare=0.15)
            if new:
                for k in ("bed", "ridge"):
                    F.snowy(self.m[k], P, 0.95, scale=0.8, bare=0.25)
                for k in ("crop0", "crop1"):
                    F.snowy(self.m[k], P, 0.95, 0.05, 0.55, scale=1.0, bare=0.30, band=(0.36, 0.56))

    def patch(self, mt, x, y, r, z, rnd):
        """小さな、いびつな丸い面（ちぎれた土・庭に入り込む草）"""
        n, ph = 11, rnd.uniform(0, 6.28)
        q = [r * rnd.uniform(0.6, 1.1) for _ in range(n)]
        poly("y_" + mt, [(max(-EDGE, min(EDGE, x + q[i] * math.cos(ph + 6.283 * i / n))), max(-EDGE, min(EDGE, y + q[i] * math.sin(ph + 6.283 * i / n))))
                         for i in range(n)], 0.0, z, self.m[mt], self.P)

    def yard(self, x0, x1, y0, y1, seed, wob=0.45, r=2.0, tufts=30):
        """土の庭。edge 0: 見本。1: 草と土の混ざった帯で縁取る。2: 縁を細かくちぎり、外に土の切れはし・内に草を散らす"""
        edge, rnd = self.pick["edge"], random.Random(seed)
        rim = blob(x0, x1, y0, y1, seed, wob, r)
        if edge == 1:
            poly("y_verge", blob(x0, x1, y0, y1, seed, wob, r, grow=0.55, jag=0.35), 0.0, 0.03, self.m["verge"], self.P)
            rim = blob(x0, x1, y0, y1, seed, wob, r, grow=-0.25, jag=0.25)
        elif edge == 2:
            rim = blob(x0, x1, y0, y1, seed, wob, r, jag=0.6)
        poly("y_dirt", rim, 0.0, 0.05, self.m["dirt"], self.P)
        if edge:
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            for i in range(tufts):
                x, y = rim[int(len(rim) * (i + rnd.random() * 0.8) / tufts)]
                d = math.hypot(x - mx, y - my)
                ux, uy = (x - mx) / d, (y - my) / d
                if edge == 2 and i % 3:
                    q = rnd.uniform(0.35, 1.3)
                    self.patch("dirt", x + ux * q, y + uy * q, rnd.uniform(0.2, 0.5), 0.045, rnd)
                    q = -rnd.uniform(0.4, 1.2)
                    self.patch("turf", x + ux * q, y + uy * q, rnd.uniform(0.2, 0.45), 0.065, rnd)
                else:
                    x, y = x - ux * 0.1, y - uy * 0.1
                    if max(abs(x), abs(y)) < EDGE - 0.4:
                        F.foliage(self.P, self.m["turf"], x, y, 0.06, rnd.uniform(0.28, 0.45), seed * 50 + i, 0.5)

    def road(self, x0, x1, y0, z=0.075, seed=3):
        """入口から道の側の升の辺までの小道。path 0: 見本。1: 道に出る所をラッパ形に広げ、轍の間に草。2: 2 本の轍の跡だけ（間は草の帯）"""
        rnd, n, kind = random.Random(seed), 9 if not self.pick["path"] else 14, self.pick["path"]
        c, g = (x0 + x1) / 2, (x1 - x0) * 0.26
        ys = [y0 + (HALF - y0) * i / n for i in range(n + 1)]

        def flare(y):
            t = max(0.0, (y - HALF + 3.2) / 3.2)
            return (1.7 if kind == 1 else 1.0) * t * t

        def band(mt, a, b, z, j=0.18):
            le = [(a(y) + rnd.uniform(-j, j), y) for y in ys]
            ri = [(b(y) + rnd.uniform(-j, j), y) for y in ys]
            poly("y_" + mt, le + ri[::-1], 0.0, z, self.m[mt], self.P)
        if not kind:
            band("path", lambda y: x0, lambda y: x1, z)
            for s in (-1, 1):
                self.box("rut", c + s * g - 0.17, c + s * g + 0.17, y0 + 0.5, HALF, z + 0.012)
            return
        if self.pick["edge"] == 1:
            band("verge", lambda y: x0 - 0.45 - flare(y), lambda y: x1 + 0.45 + flare(y), 0.032, 0.25)
        if kind == 1:
            band("path", lambda y: x0 - flare(y), lambda y: x1 + flare(y), z)
            for s in (-1, 1):
                band("rut", lambda y: c + s * (g + 0.5 * flare(y)) - 0.2, lambda y: c + s * (g + 0.5 * flare(y)) + 0.2, z + 0.012, 0.06)
            grass = [(y, 0.30) for y in ys[2:-3]]
        else:
            band("path", lambda y: x0 - 0.1 - flare(y), lambda y: c - 0.42 + max(0, y - 11.6) * 0.4, z)
            band("path", lambda y: c + 0.42 - max(0, y - 11.6) * 0.4, lambda y: x1 + 0.1 + flare(y), z)
            for s in (-1, 1):
                band("rut", lambda y: c + s * (g + 0.12) - 0.2, lambda y: c + s * (g + 0.12) + 0.2, z + 0.012, 0.06)
            grass = [(y, 0.36) for y in ys[1:-2]]
        for y, r in grass:
            if kind == 2 or rnd.random() < 0.8:
                F.foliage(self.P, self.m["turf"], c + rnd.uniform(-0.12, 0.12), y, 0.06, r * rnd.uniform(0.8, 1.2), int(y * 100), 0.5)
        for x in (x0 - 0.55, x1 + 0.55):   # 門柱（どの向きでも入口の側が分かる目印）
            self.box("rail", x - 0.2, x + 0.2, 10.0, 10.4, 1.55)
            if self.pick["snow"] == 2:
                O.cap(self.P, x - 0.23, x + 0.23, 9.97, 10.43, 1.55, 0.2)

    def fence(self, p0, p1, h=1.05, step=2.0):
        """丸太の柵（柱と横木 2 本）"""
        a, b = Vector((*p0, 0)), Vector((*p1, 0))
        n = max(1, round((b - a).length / step))
        thick = self.winter and self.pick["snow"] == 2
        for i in range(n + 1):
            q = a.lerp(b, i / n)
            self.box("rail", q.x - 0.12, q.x + 0.12, q.y - 0.12, q.y + 0.12, h + 0.12)
            if thick:
                O.cap(self.P, q.x - 0.15, q.x + 0.15, q.y - 0.15, q.y + 0.15, h + 0.12, 0.16)
        for z in (h * 0.45, h * 0.92):
            beam("rail", (a.x, a.y, z), (b.x, b.y, z), 0.13, 0.17, self.m["rail"], self.P)
        if thick:
            beam("snow_rail", (a.x, a.y, h * 0.92 + 0.13), (b.x, b.y, h * 0.92 + 0.13), 0.17, 0.12, self.P["snow"], self.P)

    def rows(self, x0, x1, y0, y1, nx, seed=1):
        """菜園: 盛った畝（y の向き）と株。土と葉の色は畑の飾りと同じ"""
        rnd = random.Random(seed)
        poly("y_bed", blob(x0, x1, y0, y1, seed, 0.2, 0.6, jag=0.25 if self.pick["edge"] else 0.0), 0.0, 0.07, self.m["bed"], self.P)
        w = (x1 - x0) / nx
        for i in range(nx):
            c = x0 + w * (i + 0.5)
            self.box("ridge", c - w * 0.27, c + w * 0.27, y0 + 0.4, y1 - 0.4, 0.2, bevel=0.06)
            for j in range(int((y1 - y0 - 0.8) / 0.85)):
                if rnd.random() < 0.88:
                    self.n += 1
                    F.foliage(self.P, self.m[f"crop{i % 2}"], c, y0 + 0.8 + 0.85 * j, 0.23, 0.33, 40 + self.n, 0.92)

    def tufts(self, pts):
        for x, y, r in pts:
            self.bush(x, y, r, r * 1.0)


def farmhouse(s):
    """古い農家: 土の庭と小道、前の右に菜園、左の角に柵"""
    y = Yard(s, farm_model.PICKS)
    y.yard(-8.8 - (1.4 if y.pick["props"] else 0), 9.2, -7.2 - (0.9 if y.pick["back"] else 0), 9.6, 4)
    y.road(-2.7, 0.9, 3.6, seed=5)
    y.rows(3.6, 10.6, 6.2, 11.9, 5, 2)
    y.fence((-11.4, -8.0), (-11.4, 11.6))
    y.fence((-11.4, 11.6), (-4.6, 11.6))
    y.tufts(((-10.6, 9.8, 0.6), (-10.7, 5.0, 0.5), (-9.6, 10.6, 0.45), (9.9, 1.6, 0.55), (10.6, 2.6, 0.7), (9.8, -4.0, 0.5)))


def barn(s):
    """納屋: 荷車の回る広い土の庭と小道、右の奥の角に柵"""
    y = Yard(s, barn_model.PICKS)
    xm = barn_model.XM
    y.yard(-9.2 - (0.8 if y.pick["props"] else 0), 9.4, -7.8 - (0.9 if y.pick["back"] else 0), 10.0, 9)
    y.road(xm - 2.1, xm + 2.1, 4.0, seed=8)
    y.fence((8.4, 11.6), (11.6, 11.6))
    y.fence((11.6, 11.6), (11.6, -8.0))
    y.tufts(((-10.6, 8.8, 0.6), (-9.6, 10.0, 0.5), (10.6, 9.6, 0.6), (10.4, 1.8, 0.5), (10.7, -4.0, 0.65), (-11.1, 3.0, 0.5)))
