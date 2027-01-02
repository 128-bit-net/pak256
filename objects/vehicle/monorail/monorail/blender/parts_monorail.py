"""モノレールの車両の世代 2 以降（emu_1960・emu_1985。2015 年の無人運転と 1985 年の動力車の形は #1808 の区切り 2。#1808）が共有する Blender の部品。MIT License。bpy の中だけで読み込む。

幅・高さ・床・桁の切り欠き・奥側の裾を描かない決まりは 1930 年の車両（同じフォルダの monorail.py）の値と部品を読む。monorail.py はこのファイルを読まない（絵は変わらない）。
座標はモデルの座標（親のローカル。m、拡大前）: x = 前（前の端 0、後ろの端 −L）、y = 右、z = 上。u は車両の真ん中からの距離（前が +）。

- 外殻（Shell）: 高さごとの輪郭（半幅・端の後退・端の丸みの深さ）を縦に張った 1 つの立体。前後対称。窓・会社の色は、張った面の場所ごとに材質で分ける（面を重ねない）。
- 順番: 外殻・裾・灯を置く → gap.trim_ends → 側面の窓・戸・屋根の機器（間隔が乱れないように、縮めた後に置く） → finish。
"""
import bpy

import gap
import litwin
import monorail as MR
import vehicles as V
from common import G, box, mat, pivot, player_paint
from vehicle_parts import hull, mesh, side_y

CELL, ORIGIN_Y, VARIANTS = MR.CELL, MR.ORIGIN_Y, MR.VARIANTS
FLOOR = MR.FLOOR_M
SHW = MR.SIDE + 0.012        # 側面の外の面（1930 年の車両の、会社の色の帯の面と同じ）
XE = MR.XE
TS = (0.0, 0.07, 0.30, 0.54, 0.72, 0.82, 0.90, 0.955, 0.985, 1.0)   # 端の面を横に分ける所（半幅に対する割合）
TRIM = gap.GAP_TRIM_M


def materials():
    m = MR.lit(MR.materials())
    m["glass_hi"] = mat("mono_glass_hi", (0.13, 0.19, 0.25), rough=0.15, spec=0.3)   # 前の窓の上の、空の映る所（貨物の動力車と同じ）
    m["tire"] = mat("mono_tire", (0.018, 0.018, 0.02), rough=0.85)
    return m


def car(direction):
    heading = V.HEADING[direction]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    P = pivot("monorail", (heading[0] * front, heading[1] * front, 0.0), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    return P


class Shell:
    """前後対称の車体。rows = (z, 半幅, 端の後退, 端の丸みの深さ) を下から順に。n は端の丸みの超楕円の指数（大きいほど平らな面に角）。
    sides は、側面を縦に分ける所（端からの距離）。"""

    def __init__(self, length, rows, n, sides=()):
        self.L, self.rows, self.n, self.sides = length, rows, n, tuple(sides)

    def bow(self, t):
        return 1.0 - max(0.0, 1.0 - abs(t) ** self.n) ** (1.0 / self.n)

    def at(self, z):
        """高さ z の (半幅, 後退, 丸み)"""
        for a, b in zip(self.rows, self.rows[1:]):
            if z <= b[0]:
                k = max(0.0, (z - a[0]) / (b[0] - a[0]))
                return tuple(a[i] + (b[i] - a[i]) * k for i in (1, 2, 3))
        return self.rows[-1][1:]

    def depth(self, y, z):
        """端の面の、車両の端からの距離"""
        hw, back, bow = self.at(z)
        return XE + back + bow * self.bow(min(1.0, abs(y) / hw))

    def build(self, P, m, pick):
        """pick(場所, 位置, z) → 材質の名前。場所は "end"（位置 = 半幅に対する割合。左右は符号）・"side"（位置 = 端からの距離）・"top"。"""
        ts = [-t for t in reversed(TS[1:])] + list(TS)
        rings = []
        for z, hw, back, bow in self.rows:
            e = XE + back + bow
            near = [(e + (d - e if d > e else 0.0005 * (i + 1)), hw) for i, d in enumerate(self.sides)]
            ring = [(-(XE + back + bow * self.bow(t)), t * hw, z) for t in ts]                       # 前の端（左 → 右）
            ring += [(-d, y, z) for d, y in near] + [(-self.L + d, y, z) for d, y in reversed(near)]  # 右の側面
            ring += [(-self.L + XE + back + bow * self.bow(t), -t * hw, z) for t in ts]              # 後ろの端（右 → 左）
            ring += [(-self.L + d, -y, z) for d, y in near] + [(-d, -y, z) for d, y in reversed(near)]
            rings.append(ring)
        k, ns = len(ts), len(self.sides)
        ds = [0.0, *self.sides]
        spots = []
        for end in (1, -1):
            spots += [("end", end * (ts[i] + ts[i + 1]) / 2) for i in range(k - 1)]
            half = [("side", (ds[i] + ds[i + 1]) / 2) for i in range(ns)]
            spots += half + [("side", self.L / 2)] + half[::-1]
        cnt = len(rings[0])
        verts = [G(*p) for r in rings for p in r]
        faces = [(a * cnt + i, a * cnt + (i + 1) % cnt, (a + 1) * cnt + (i + 1) % cnt, (a + 1) * cnt + i)
                 for a in range(len(rings) - 1) for i in range(cnt)]
        names = [pick(*spots[i], (self.rows[a][0] + self.rows[a + 1][0]) / 2) for a in range(len(rings) - 1) for i in range(cnt)]
        faces += [tuple(range(cnt)), tuple(range((len(rings) - 1) * cnt, len(rings) * cnt))]
        names += ["skirt", pick("top", 0.0, self.rows[-1][0])]
        o = mesh("body", verts, faces, m["body"], P)
        o.data.materials.clear()
        keys = sorted(set(names))
        for key in keys:
            o.data.materials.append(m[key])
        for p, key in zip(o.data.polygons, names):
            p.material_index = keys.index(key)
        return o

    def panel(self, P, name, sgn, y0, y1, z0, z1, off, m, deep=0.06):
        """端の面（sgn = +1 前、−1 後ろ）に沿う板。面から外へ off。"""
        pts = []
        for z in (z0, z1):
            for y in (y0, (y0 + y1) / 2, y1):
                d = self.depth(y, z)
                for q in (d - off, d + deep):
                    pts.append((-q if sgn > 0 else -self.L + q, y, z))
        return hull(name, pts, m, P)

    def lamp(self, P, name, sgn, outline, off, m):
        """端の面の前に置く、厚みの無い平らな灯り（outline = (y, z) の並び）。真横（sw・ne）からは面が線になり、灯りが見えない（#963）。"""
        d = min(self.depth(y, z) for y, z in outline) - off
        x = -d if sgn > 0 else -self.L + d
        return mesh(name, [G(x, y, z) for y, z in outline], [tuple(range(len(outline)))], m, P)

    def skirt(self, P, m, bottom, flat=0.0):
        """桁の両脇の裾と、桁の上の面・抜きの溝。bottom = (端からの距離, 下端の高さ) の並び（真ん中まで。前後対称）。下の端に影の帯。
        flat = 端の面を平らにする所（半幅に対する割合。桁の切り欠きからここまで。丸い端で、切り欠きの角だけが下へ 1px とがるのを防ぐ）。"""
        hw, back, bow = self.at(FLOOR)
        t0 = MR.NOTCH_HW / hw

        def low(d):
            for (da, za), (db, zb) in zip(bottom, bottom[1:]):
                if d <= db:
                    return za + (zb - za) * max(0.0, d - da) / (db - da)
            return bottom[-1][1]
        half = [(XE + back + bow * self.bow(max(t, flat)), t * hw) for t in (t0, *(t for t in TS if t > t0 + 0.02))]
        half += [(d, hw) for d, _ in bottom if d > half[-1][0] + 0.01]
        st = [(-d, y, low(d)) for d, y in half] + [(-self.L + d, y, low(d)) for d, y in reversed(half)]
        k = len(st)
        for s in (-1, 1):
            if MR.far_side(P, s):   # 桁の奥になる側の裾は描かない（#806）
                continue
            for name, lift0, lift1, mt in (("foot", 0.0, MR.FOOT_H, m["foot"]), ("skirt", MR.FOOT_H, None, m["skirt"])):
                lo = [(x, s * y, z + lift0) for x, y, z in st]
                hi = [(x, s * y, FLOOR if lift1 is None else z + lift1) for x, y, z in st]
                inn = [(x, s * MR.NOTCH_HW, z + lift0) for x, y, z in st]
                verts = [G(*p) for p in lo + hi + inn]
                faces = [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)] + [(2 * k + i, 2 * k + i + 1, i + 1, i) for i in range(1, k - 2)]
                mesh(f"{name}{s}", verts, faces, mt, P)
        d = half[0][0]
        box("skirt_top", -self.L + d, -d, -MR.NOTCH_HW, MR.NOTCH_HW, MR.NOTCH_TOP, FLOOR, m["skirt"], parent=P)
        ho = box("channel", -self.L + d + 0.002, -d - 0.002, -MR.NOTCH_HW, MR.NOTCH_HW, -0.01, MR.NOTCH_TOP, MR.holdout_mat(), parent=P)
        ho.visible_shadow = ho.visible_diffuse = ho.visible_glossy = ho.visible_transmission = False


class Side:
    """縮めた後の、側面と屋根の部品（u = 真ん中からの距離）。"""

    def __init__(self, P, m, length):
        self.P, self.m, self.c = P, m, -length / 2

    def plate(self, name, s, u0, u1, z0, z1, d0, d1, key):
        ya, yb = side_y(s, SHW, d0, d1)
        return box(f"{name}{s}{u0:.2f}", self.c + u0, self.c + u1, ya, yb, z0, z1, self.m[key], parent=self.P)

    def window(self, s, u0, u1, z0, z1, frame=0.08):
        """灯る側窓（frame があれば暗い枠の中）。上の端は元のガラス（MR.WIN_EDGE）。"""
        if frame:
            self.plate("w", s, u0 - frame, u1 + frame, z0 - frame, z1 + frame, -0.03, 0.006, "dark")
        self.plate("wg", s, u0, u1, z0, z1 - MR.WIN_EDGE, -0.022, 0.014, "window")
        self.plate("we", s, u0, u1, z1 - MR.WIN_EDGE, z1, -0.014, 0.014, "glass")

    def skirt_plate(self, name, s, u0, u1, z0, z1, d1, key):
        if not MR.far_side(self.P, s):
            self.plate(name, s, u0, u1, z0, z1, -0.02, d1, key)

    def lid(self, s, u0, u1, z0, z1):
        """裾の点検蓋（暗い縁の中の明るい板）"""
        e = MR.LID_EDGE
        self.skirt_plate("lidf", s, u0, u1, z0, z1, 0.008, "gap")
        self.skirt_plate("lid", s, u0 + e, u1 - e, z0 + e, z1 - e, 0.016, "lid")

    def roof_box(self, name, u0, u1, hw, z0, z1, key, slope=0.1, side=0.06):
        """屋根の低い箱（上がすぼまる）"""
        pts = [(self.c + a, y, z) for z, k, j in ((z0, 0.0, 0.0), (z1, slope, side)) for a in (u0 + k, u1 - k) for y in (-hw + j, hw - j)]
        return hull(name, pts, self.m[key], self.P)

    def roof_plate(self, name, u0, u1, y0, y1, z, key):
        return box(name, self.c + u0, self.c + u1, y0, y1, z - 0.03, z + 0.008, self.m[key], parent=self.P)


def superellipse(eave, rise, n, hw, steps=(0.35, 0.62, 0.82, 0.94, 1.0)):
    """丸い屋根の (z, 半幅)。下から順（肩は含まない）。"""
    return [(eave + rise * k, max(0.25, hw * (1.0 - k ** n) ** (1.0 / n))) for k in steps]


def finish(P, m, extra=None):
    """光る窓を画素の境へそろえ、会社の色の面を段に替える"""
    litwin.align(P, edge=False)
    player_paint(P, dict({m["pc"]: 0, m["door"]: -2}, **(extra or {})))
    bpy.context.view_layer.update()
    return P
