"""港の荷役クレーン（門形の台の上で旋回する腕のクレーン。#1393）。MIT License。bpy の中だけで読み込む。

荷さばき場（parts_yard.py）と岸壁（../../ports/blender/quay_crane.py）が使う。長さはメートル。
部品はクレーンの座標 (u, v, z) で書く: u = 腕の向く方角、v = 横（いつも画面の手前の側が +。運転室を見える側に置く）、z = 床からの高さ。
腕の先まで升の中心から ±REACH に収め、隣の升へ出さない（出すと前後の描き順が崩れる）。会社の色は使わない。
腕が奥を向く向きは絵が 256px のセルの上へ出るので、上の段（名前に _up の付く変種。view）も描く。手前を向く向きは下の段に収める。
車の通り道は v の向き（岸に沿う）に抜ける。筋交いは、通り道をふさがない側の面だけに入れる。
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", "blender"), os.path.join(HERE, "..", "..", "..", "..", "tools", "blender")]
import bmesh  # noqa: E402
import bpy  # noqa: E402
import parts_snow as SN  # noqa: E402
from common import G, glow_point, light_mat, mat  # noqa: E402

FACES = ((0, -1), (-1, 0), (0, 1), (1, 0))     # 向き 0〜3（停留所が北・西・南・東）に腕が向く方角（ゲームの座標）
REACH = 11.7

FOOT, HEAD = 4.1, 2.7                 # 足の中心の位置（下・上）
PAD = 0.75                            # 足元の台の半分の大きさ
PAD_H, LEG_H, DECK = 0.5, 9.55, 10.6  # 台の上・足の上・門の床の面。床の影が升の右の角の手前に収まる高さ（影の長さは高さの 1.19 倍）
ROOT = (2.0, DECK + 1.55)             # 腕の根元の (u, z)
TIP_BACK, TIP_FRONT = (10.9, 31.8), (8.4, 33.0)      # 腕の先。手前を向く向きは画面で低く見えるので、腕を立てる
PEAK = (-0.5, DECK + 8.5)             # 腕を吊る櫓の頂
UP = "_up"                            # 上の段（セルの真上の 256px）を描く変種の名前の印。雪の印（_snow）の前に付ける


def materials():
    steel = dict(rough=0.75, spec=0.25)
    glass = mat("cr_glass", (0.10, 0.135, 0.165), rough=0.2, spec=0.4)
    return dict(
        base=mat("cr_base", (0.46, 0.45, 0.42), rough=0.9, spec=0.2),
        portal=mat("cr_portal", (0.115, 0.145, 0.160), noise=(0.7, 0.12), **steel),        # 門: 青みの暗い灰
        portal2=mat("cr_portal2", (0.185, 0.220, 0.235), noise=(0.7, 0.10), **steel),      # 門の床・縁
        boom=mat("cr_boom", (0.445, 0.132, 0.068), noise=(0.6, 0.12), **steel),            # 腕と櫓: さび止めの赤
        lace=mat("cr_lace", (0.300, 0.085, 0.048), **steel),                               # 腕の斜めの材（弦より暗く）
        wall=mat("cr_wall", (0.545, 0.480, 0.345), rough=0.85, spec=0.15, noise=(0.9, 0.07)),
        batten=mat("cr_batten", (0.430, 0.375, 0.265), rough=0.85, spec=0.15),
        frame=mat("cr_frame", (0.66, 0.62, 0.52), rough=0.8, spec=0.15),
        roof=mat("cr_roof", (0.120, 0.125, 0.135), rough=0.8, spec=0.2, noise=(0.8, 0.10)),
        step=mat("cr_step", (0.36, 0.38, 0.38), **steel),
        weight=mat("cr_weight", (0.135, 0.135, 0.135), rough=0.9, spec=0.15, noise=(0.8, 0.10)),
        rail=mat("cr_rail", (0.50, 0.365, 0.085), rough=0.7),
        dark=mat("cr_dark", (0.035, 0.037, 0.042), rough=0.7, spec=0.3),
        rope=mat("cr_rope", (0.055, 0.055, 0.060), rough=0.8, spec=0.2),
        glass=light_mat(glass, "window"),                                                  # 岸壁の絵は front を持たないので、不透明の灯り
        lamp=light_mat(mat("cr_lamp", (0.095, 0.095, 0.10), rough=0.6), "worklamp"),       # 昼は暗い灰、夜は暖色
    )


def with_upper(variants):
    """変種の並びに、上の段の変種（r0_up・r0_up_snow など）を足す。"""
    return tuple(variants) + tuple(v[:-len("_snow")] + UP + "_snow" if v.endswith("_snow") else v + UP for v in variants if v != "icon")


def view(variant, cell, origin_y):
    """上の段の変種ならカメラを 1 セル分上へ向け、印を外した変種の名前を返す。"""
    up = UP in variant
    bpy.context.scene.camera.data.shift_y = (origin_y + (cell if up else 0) - cell / 2) / cell
    return variant.replace(UP, "")


def single_sun():
    """split_sun の後始末（光は変種の間で消えない）。"""
    for o in [o for o in bpy.data.objects if o.name.startswith("cr_sun")]:
        bpy.data.objects.remove(o)
    bpy.data.objects["sun"].light_linking.receiver_collection = None
    for c in [c for c in bpy.data.collections if c.name.startswith("cr_")]:
        bpy.data.collections.remove(c)


def split_sun(ground, hidden):
    """地面だけを照らす、同じ太陽をもう 1 つ置き、地面には hidden の物の影を落とさない。
    小屋と腕の影は升の右の辺を越え、辺で切れて見えるため。クレーンの上の影は元の太陽のまま。"""
    def linked(name, objects, state):
        c = bpy.data.collections.new(name)
        for o in objects:
            c.objects.link(o)
        for q in c.collection_objects:
            q.light_linking.link_state = state
        return c

    sun = bpy.data.objects["sun"]
    low = sun.copy()
    low.name = "cr_sun"
    bpy.context.scene.collection.objects.link(low)
    sun.light_linking.receiver_collection = linked("cr_ground_off", ground, "EXCLUDE")
    low.light_linking.receiver_collection = linked("cr_ground_on", ground, "INCLUDE")
    low.light_linking.blocker_collection = linked("cr_hidden", hidden, "EXCLUDE")


class Rig:
    """クレーンの座標で形をため、材質ごとに 1 つの物にする。"""

    def __init__(self, P, z, face, k=1.0):
        self.P, self.z, self.k, self.M = P, z, k, materials()
        self.f = face
        side = (-face[1], face[0])
        self.s = side if sum(side) > 0 else (-side[0], -side[1])
        self.parts = {}
        self.group = ""                                    # 今ためている部品の組（影を分ける。flush）
        single_sun()

    def xy(self, u, v):
        return self.k * (u * self.f[0] + v * self.s[0]), self.k * (u * self.f[1] + v * self.s[1])

    def add(self, m, verts, faces):
        vs, fs = self.parts.setdefault((self.group, m), ([], []))
        n = len(vs)
        vs += [G(*self.xy(u, v), self.z + self.k * z) for u, v, z in verts]
        fs += [tuple(n + i for i in f) for f in faces]

    def prism(self, m, a, b):
        """同じ数の点の輪 a と b をつなぐ立体。"""
        n = len(a)
        self.add(m, [*a, *b], [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])

    def box(self, m, u0, u1, v0, v1, z0, z1):
        self.prism(m, *[[(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)] for z in (z0, z1)])

    def beam(self, m, p, q, w, h=None, lift=0.0):
        """p から q への角材。w = 横の太さ、h = 縦の太さ。lift だけ、材の上の面の向きへずらす。"""
        h = h or w
        d = [b - a for a, b in zip(p, q)]
        n = math.sqrt(sum(c * c for c in d))
        d = [c / n for c in d]
        flat = math.hypot(d[0], d[1])
        side = (d[1] / flat, -d[0] / flat, 0.0) if flat > 1e-6 else (1.0, 0.0, 0.0)
        up = (side[1] * d[2] - side[2] * d[1], side[2] * d[0] - side[0] * d[2], side[0] * d[1] - side[1] * d[0])
        if up[2] < 0:
            up = tuple(-c for c in up)
        ring = lambda o: [tuple(o[i] + side[i] * a * w / 2 + up[i] * (b * h / 2 + lift) for i in range(3)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.prism(m, ring(p), ring(q))

    def drum(self, m, axis, u, v, z, r, half, n=24):
        """円柱。軸は z か v。"""
        turn = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        if axis == "z":
            self.prism(m, *[[(u + a, v + b, z + e) for a, b in turn] for e in (-half, half)])
        else:
            self.prism(m, *[[(u + a, v + e, z + b) for a, b in turn] for e in (-half, half)])

    def flush(self):
        """物を作って置き、{組: [物]} を返す。"""
        out = {}
        for (group, m), (vs, fs) in self.parts.items():
            me = bpy.data.meshes.new("cr_" + m)
            me.from_pydata(vs, [], fs)
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(me)
            bm.free()
            me.materials.append(SN.material(self.P) if m == "snow" else self.M[m])
            o = bpy.data.objects.new("cr_" + m, me)
            bpy.context.scene.collection.objects.link(o)
            o.parent = self.P
            out.setdefault(group, []).append(o)
        return out


def leg_at(z):
    return FOOT + (HEAD - FOOT) * (z - PAD_H) / (LEG_H - PAD_H)


def portal(r, winter):
    """門形の台。足 4 本・足元の台・両側の面の筋交い・通り道の上の方づえ・床と手すり。"""
    for a in (-1, 1):
        for b in (-1, 1):
            u, v = a * FOOT, b * FOOT
            r.box("base", u - PAD, u + PAD, v - PAD, v + PAD, 0.0, PAD_H)
            r.beam("portal", (u, v, PAD_H - 0.05), (a * HEAD, b * HEAD, LEG_H + 0.1), 0.80)
            c, e = leg_at(LEG_H - 2.1), 1.2                       # 通り道の上の方づえ
            r.beam("portal", (a * c, b * c, LEG_H - 2.1), (a * e, b * HEAD, LEG_H + 0.1), 0.38)
        lo, hi = leg_at(2.2), leg_at(LEG_H)                # 筋交い（腕の向きの前後の面）
        r.beam("portal", (a * lo, -lo, 2.2), (a * lo, lo, 2.2), 0.42)
        for b in (-1, 1):
            r.beam("portal", (a * lo, b * lo, 2.2), (a * hi, -b * hi, LEG_H), 0.34)
    r.box("portal", -2.5, 2.5, -2.5, 2.5, LEG_H + 0.05, DECK - 0.3)        # 床の中に隠れた芯。地面に落とす床の影は、これで小さくする
    r.group = "top"                                        # 地面に影を落とさない組
    r.box("portal", -3.1, 3.1, -3.1, 3.1, LEG_H, DECK - 0.22)
    r.box("portal2", -3.4, 3.4, -3.4, 3.4, DECK - 0.22, DECK)
    if winter:
        r.box("snow", -3.2, 3.2, -3.2, 3.2, DECK - 0.05, DECK + 0.12)
        for a in (-1, 1):
            for b in (-1, 1):
                r.box("snow", a * FOOT - PAD + 0.1, a * FOOT + PAD - 0.1, b * FOOT - PAD + 0.1, b * FOOT + PAD - 0.1, PAD_H - 0.05, PAD_H + 0.12)
    e, t = 3.27, 0.12                                      # 手すり
    for a in (-1, 1):
        r.box("rail", -e - t, e + t, a * e - t, a * e + t, DECK + 0.86, DECK + 1.08)
        r.box("rail", a * e - t, a * e + t, -e, e, DECK + 0.86, DECK + 1.08)
        for q in (-e, -e / 3, e / 3, e):
            r.box("rail", q - t, q + t, a * e - t, a * e + t, DECK, DECK + 0.9)
            r.box("rail", a * e - t, a * e + t, q - t, q + t, DECK, DECK + 0.9)
    r.group = ""
    # はしご（手前の面、腕と反対の側の足に沿う）
    at = lambda u, z: (u, leg_at(z) + 0.52, z)
    for u in (-2.35, -1.55):
        r.beam("step", at(u, 0.0), at(u, DECK + 0.9), 0.17)
    for i in range(int((DECK - 0.4) / 0.66) + 1):
        r.beam("step", at(-2.35, 0.55 + 0.66 * i), at(-1.55, 0.55 + 0.66 * i), 0.17)
    for a in (-1, 1):                                      # 門の床の下の作業灯（手前の面と、腕の向きの前後の面）
        r.box("lamp", a * 1.7 - 0.32, a * 1.7 + 0.32, 3.05, 3.42, LEG_H + 0.05, LEG_H + 0.50)
        r.box("lamp", a * 3.24 - 0.18, a * 3.24 + 0.18, 1.3, 1.94, LEG_H + 0.05, LEG_H + 0.50)


def window(r, face, at, a0, a1, z0, z1):
    """窓。face = "v"（手前の横の面）か "u"（前後の面。at の符号で外の向き）。枠とガラス。"""
    for m, g, out in (("frame", 0.16, 0.05), ("glass", 0.0, 0.09)):
        o = math.copysign(out, at)
        p, q = sorted((at - o, at + o))
        if face == "v":
            r.box(m, a0 - g, a1 + g, p, q, z0 - g, z1 + g)
        else:
            r.box(m, p, q, a0 - g, a1 + g, z0 - g, z1 + g)


def gable(r, m, u0, u1, half, z, rise, thick):
    """棟が u の向きの切妻の屋根。"""
    ring = lambda u: [(u, -half, z), (u, 0.0, z + rise), (u, half, z), (u, half, z + thick), (u, 0.0, z + rise + thick), (u, -half, z + thick)]
    a, b = ring(u0), ring(u1)
    for idx in ((0, 1, 4, 5), (1, 2, 3, 4)):
        r.prism(m, [a[i] for i in idx], [b[i] for i in idx])


def house(r, winter):
    """旋回する小屋・手前へ張り出した運転室・後ろのつり合いの重り。"""
    r.drum("portal", "z", 0, 0, DECK + 0.25, 1.75, 0.27)
    r.box("portal2", -4.9, 2.4, -1.45, 1.45, DECK + 0.5, DECK + 0.85)       # 旋回する床
    z0, z1 = DECK + 0.85, DECK + 3.75
    u0, u1, w = -3.2, 1.35, 1.65
    r.box("wall", u0, u1, -w, w, z0 - 0.1, z1)
    r.prism("wall", *[[(u, -w, z1 - 0.02), (u, w, z1 - 0.02), (u, 0, z1 + 0.88)] for u in (u0, u1)])
    n = 7                                                                   # 板壁の目板
    for i in range(n + 1):
        u = u0 + 0.1 + (u1 - u0 - 0.2) * i / n
        r.box("batten", u - 0.1, u + 0.1, w - 0.02, w + 0.05, z0, z1)
    for v in (-1.55, -0.52, 0.52, 1.55):
        for s, u in ((-1, u0), (1, u1)):
            r.box("batten", min(u, u + s * 0.05), max(u, u + s * 0.05), v - 0.1, v + 0.1, z0, z1)
    gable(r, "roof", u0 - 0.35, u1 + 0.3, w + 0.35, z1 - 0.12, 1.02, 0.24)
    window(r, "v", w, -2.65, -1.75, z0 + 1.25, z0 + 2.2)
    window(r, "v", w, -1.05, -0.15, z0 + 1.25, z0 + 2.2)
    window(r, "u", u0, -0.55, 0.55, z0 + 1.75, z0 + 2.55)
    # 運転室
    c0, c1, v0, v1, t = 0.35, 2.45, 1.3, 2.75, DECK + 3.3
    r.box("portal2", c0 - 0.1, c1 + 0.1, v0, v1 + 0.1, z0 - 0.25, z0)
    r.box("wall", c0, c1, v0, v1, z0, t)
    r.box("roof", c0 - 0.2, c1 + 0.3, v0 - 0.1, v1 + 0.22, t, t + 0.24)
    window(r, "v", v1, c0 + 0.3, c1 - 0.3, z0 + 1.0, t - 0.3)
    window(r, "u", c1, v0 + 0.3, v1 - 0.25, z0 + 1.0, t - 0.3)
    # 重り（2 段の鋳鉄の塊）と煙突
    r.box("weight", -5.0, -3.45, -1.5, 1.5, DECK + 0.45, DECK + 1.75)
    r.box("weight", -4.75, -3.45, -1.3, 1.3, DECK + 1.75, DECK + 2.35)
    r.box("dark", -5.04, -3.45, -1.54, 1.54, DECK + 1.0, DECK + 1.16)
    r.drum("dark", "z", -2.55, -0.75, DECK + 4.85, 0.26, 0.85, 14)
    if winter:
        gable(r, "snow", u0 - 0.2, u1 + 0.15, w + 0.16, z1 + 0.10, 0.93, 0.19)
        r.box("snow", c0 - 0.08, c1 + 0.18, v0 + 0.3, v1 + 0.1, t + 0.18, t + 0.40)
        r.box("snow", -4.66, -3.6, -1.2, 1.2, DECK + 2.3, DECK + 2.52)


def boom(r, winter, tip, panels=8):
    """トラスの腕（弦 4 本）・腕を吊る櫓と鋼索・先の滑車・フック。"""
    (bu, bz), (tu, tz) = ROOT, tip
    n = math.hypot(tu - bu, tz - bz)
    d, up = ((tu - bu) / n, (tz - bz) / n), (-(tz - bz) / n, (tu - bu) / n)

    def at(f, side, top):
        """腕に沿った割合 f の、弦の中心。根元と先を細く、下から 1/3 を太くする。"""
        k = f / 0.32 if f < 0.32 else (1 - f) / 0.68
        depth, half = 0.26 + 0.86 * k, (0.95 + 0.05 * f / 0.32 if f < 0.32 else 0.40 + 0.60 * k)
        e = top * depth
        return bu + d[0] * n * f + up[0] * e, side * half, bz + d[1] * n * f + up[1] * e

    fs = [i / panels for i in range(panels + 1)]
    for a, b in zip(fs, fs[1:]):
        for s in (-1, 1):
            for t in (-1, 1):
                r.beam("boom", at(a, s, t), at(b, s, t), 0.42)
            if winter:
                r.beam("snow", at(a, s, 1), at(b, s, 1), 0.48, 0.20, lift=0.20)
    for i, (a, b) in enumerate(zip(fs, fs[1:])):
        q = 1 if i % 2 else -1
        for s in (-1, 1):
            r.beam("lace", at(a, s, q), at(b, s, -q), 0.30)
        r.beam("lace", at(b, -1, 1), at(b, 1, 1), 0.31)
        r.beam("lace", at(a, -q, 1), at(b, q, 1), 0.27)
    r.drum("dark", "v", bu, 0, bz, 0.42, 1.15, 16)                          # 根元の軸
    # 櫓
    pu, pz = PEAK
    for s in (-1, 1):
        top = (pu, s * 0.45, pz)
        r.beam("boom", (1.15, s * 1.15, DECK + 3.35), top, 0.38)
        r.beam("boom", (-3.0, s * 1.15, DECK + 3.35), top, 0.38)
        r.beam("rope", (pu, s * 0.42, pz), (tu - d[0] * 0.5, s * 0.36, tz - d[1] * 0.5 + 0.3), 0.19)
    r.beam("boom", (pu, -0.65, pz), (pu, 0.65, pz), 0.42)
    # 先の滑車・鋼索・フック
    su, sz = tu + 0.05, tz + 0.05
    r.drum("dark", "v", su, 0, sz, 0.52, 0.22, 18)
    r.box("lamp", su - 0.75, su - 0.30, -0.24, 0.24, sz - 1.02, sz - 0.62)
    hu, hz = su + 0.40, 9.6
    r.box("rope", hu - 0.11, hu + 0.11, -0.11, 0.11, hz, sz)
    r.box("rail", hu - 0.30, hu + 0.30, -0.30, 0.30, hz - 0.85, hz + 0.05)
    r.box("dark", hu - 0.31, hu + 0.31, -0.31, 0.31, hz - 0.52, hz - 0.30)
    r.box("dark", hu - 0.12, hu + 0.12, -0.12, 0.12, hz - 1.25, hz - 0.8)
    r.beam("dark", (hu - 0.34, 0, hz - 1.35), (hu + 0.16, 0, hz - 1.35), 0.24)
    r.beam("dark", (hu - 0.34, 0, hz - 1.45), (hu - 0.34, 0, hz - 1.0), 0.22)
    if winter:
        r.box("snow", pu - 0.18, pu + 0.18, -0.62, 0.62, pz + 0.18, pz + 0.34)


def crane(P, winter, z, face):
    """P の下に、床の高さ z へクレーンを建てる。face は腕の向く方角（FACES の値）。"""
    ground = [o for o in bpy.data.objects if o.type == "MESH"]
    r = Rig(P, z, face)
    portal(r, winter)
    r.group = "top"
    house(r, winter)
    boom(r, winter, TIP_FRONT if sum(face) > 0 else TIP_BACK)
    far = max(abs(c) for vs, _ in r.parts.values() for q in vs for c in q[:2])
    if far > REACH:
        raise ValueError(f"クレーンが升の中心から {REACH}m を超える: {far:.2f}")
    split_sun(ground, r.flush()["top"])
    for u in (-2.2, 0.0, 2.2):                             # 作業灯の下の淡い光。目印 1 つの円は半径 3m なので並べる
        for v in (-2.2, 0.0, 2.2):
            glow_point(*r.xy(u, v), z, parent=P)


def feet(face):
    """足元の台の四角 [(x0, x1, y0, y1), ...]。門は正方形なので、どの向きでも同じ。"""
    return [(a * FOOT - PAD, a * FOOT + PAD, b * FOOT - PAD, b * FOOT + PAD) for a in (-1, 1) for b in (-1, 1)]


def chunky(P, z, face, k=1.0):
    """道具の絵の簡略化した形。部材を太くし、腕は 1 枚のトラスにする。"""
    r = Rig(P, z, face, k)
    for a in (-1, 1):
        for b in (-1, 1):
            r.beam("portal2", (a * 4.6, b * 4.6, 0.0), (a * 3.2, b * 3.2, 6.6), 1.35)
    r.box("portal2", -4.1, 4.1, -4.1, 4.1, 6.4, 7.7)
    r.drum("dark", "z", 0, 0, 7.9, 2.3, 0.4)
    r.box("wall", -3.4, 2.2, -2.5, 2.5, 8.2, 12.2)
    gable(r, "roof", -3.9, 2.7, 3.1, 11.9, 1.7, 0.6)
    r.prism("wall", *[[(u, -2.5, 12.1), (u, 2.5, 12.1), (u, 0, 13.4)] for u in (-3.4, 2.2)])
    r.box("glass", -1.6, 1.0, 2.4, 2.65, 9.6, 11.3)
    r.box("weight", -5.9, -3.4, -2.3, 2.3, 8.0, 10.9)
    root, tip = (2.6, 9.2), (10.2, 21.5)
    n = math.hypot(tip[0] - root[0], tip[1] - root[1])
    up = (-(tip[1] - root[1]) / n, (tip[0] - root[0]) / n)
    at = lambda f, t: (root[0] + (tip[0] - root[0]) * f + up[0] * t * (1.55 - 1.0 * f), 0.0, root[1] + (tip[1] - root[1]) * f + up[1] * t * (1.55 - 1.0 * f))
    for t in (-1, 1):
        r.beam("boom", at(0, t), at(1, t), 0.95)
    for i in range(5):
        q = 1 if i % 2 else -1
        r.beam("boom", at(i / 5, q), at((i + 1) / 5, -q), 0.62)
    r.beam("boom", (-1.0, 0, 12.5), (-1.0, 0, 17.2), 0.95)
    r.beam("dark", (-1.0, 0, 17.0), at(0.97, 1), 0.42)
    r.drum("dark", "v", tip[0], 0, tip[1], 1.0, 0.6)
    r.box("dark", 10.6, 11.05, -0.22, 0.22, 7.2, 21.3)
    r.box("rail", 9.95, 11.7, -0.85, 0.85, 5.2, 7.4)
    r.flush()


def icon(s):
    """荷さばき場の道具の絵。s は parts_yard の場面（床の高さは yard_layout.PAVE_Z）。"""
    import yard_layout
    chunky(s.P, yard_layout.PAVE_Z, FACES[0])
