"""1900〜1949 年の停留所と岸壁の上屋（#1476。「木とれんが」）の、Blender のモデルが共有する部品。MIT License。bpy の中だけで読み込む。

座標は升の中心からのメートル。a = 道・岸に沿う向き、c = それに直交する向きで、どちらも大きい側がカメラの側（見える面は +a の妻と +c の長い面）。
屋根・壁・荷・標識・灯と、それに積もる雪を持つ。占める範囲と寸法は今の物（bus_stop・tram_stop・truck_stop・quay）に合わせる。
棟は鉛の灰にする（れんが色の棟は、等倍で赤い点の列に見え、赤い会社の色とも混ざる）。
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "city", "town_buildings", "blender")]
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import parts_snow as SN  # noqa: E402
from common import G, box, cyl, ico, light_mat, mat, player_mat  # noqa: E402
from parts import bmat  # noqa: E402
from parts_facade import boards, bricks  # noqa: E402

SUN = Vector((-0.542, -0.542, 0.643))      # 太陽の側（common.setup の光。Blender の座標）
UNDER = (0.20, 0.20, 0.20)                 # 会社の色の面の下の灰


def pc(step, sub=False):
    step = max(0, min(7, int(round(step))))
    return player_mat(mat(f"pc{'s' if sub else ''}{step}", UNDER, rough=0.6, spec=0.3), step, sub)


def lit(n):
    """面の向き n（Blender の座標）の会社の色の段（小数）。右下の面 4・左下の面 5・上の面 6 になる。"""
    return 4 + 1.7 * max(0.0, n.dot(SUN)) / 0.643


def ring_faces(n):
    return [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]


class Kit:
    def __init__(self, axis, P, seed=1, snow=False):
        self.axis, self.P, self.rnd, self.snow = axis, P, random.Random(seed), snow
        self.M = materials(P)

    # ---- 形 ----
    def xy(self, a, c):
        return (c, a) if self.axis == "NS" else (a, c)

    def g(self, p):
        return G(*self.xy(p[0], p[1]), p[2])

    def m(self, m):
        return self.M[m] if isinstance(m, str) else m

    def B(self, a0, a1, c0, c1, z0, z1, m, bevel=0.0, name="b"):
        (x0, y0), (x1, y1) = self.xy(a0, c0), self.xy(a1, c1)
        return box(name, x0, x1, y0, y1, z0, z1, self.m(m), bevel=bevel, parent=self.P)

    def cyl(self, a, c, z0, z1, r, m, verts=14, name="cyl"):
        x, y = self.xy(a, c)
        return cyl(name, x, y, (z0 + z1) / 2, r, z1 - z0, "z", self.m(m), verts=verts, parent=self.P)

    def disc(self, a, c, z, r, w, along, m, name="disc"):
        """軸が along（"a" か "c"）の円板。"""
        x, y = self.xy(a, c)
        ax = "y" if (along == "a") == (self.axis == "NS") else "x"
        return cyl(name, x, y, z, r, w, ax, self.m(m), verts=28, parent=self.P)

    def ball(self, a, c, z, r, m):
        o = ico("ball", r, 2)
        o.location = self.g((a, c, z))
        o.data.materials.append(self.m(m))
        o.parent = self.P

    def solid(self, name, pts, faces, m, paint=None):
        """多面体。paint = (色2 か, 段のずらし) なら、面の向きごとの会社の色で塗る。"""
        me = bpy.data.meshes.new(name)
        me.from_pydata([self.g(p) for p in pts], [], faces)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        o.parent = self.P
        if paint is None:
            me.materials.append(self.m(m))
        else:
            self.paint(o, *paint)
        return o

    def paint(self, o, sub=False, d=0.0):
        me, slots = o.data, {}
        me.materials.clear()
        for p in me.polygons:
            k = max(0, min(7, round(lit(p.normal) + d)))
            if k not in slots:
                me.materials.append(pc(k, sub))
                slots[k] = len(me.materials) - 1
            p.material_index = slots[k]
        return o

    def PB(self, a0, a1, c0, c1, z0, z1, sub=False, d=0.0, name="pcbox"):
        """会社の色の箱。"""
        return self.paint(self.B(a0, a1, c0, c1, z0, z1, "under", name=name), sub, d)

    def along(self, prof, a0, a1, m, name="prof", paint=None):
        """断面 [(c, z)] を a の向きに伸ばす。"""
        return self.solid(name, [(a, c, z) for a in (a0, a1) for c, z in prof], ring_faces(len(prof)), m, paint)

    def across(self, prof, c0, c1, m, name="prof", paint=None):
        """断面 [(a, z)] を c の向きに伸ばす。"""
        return self.solid(name, [(a, c, z) for c in (c0, c1) for a, z in prof], ring_faces(len(prof)), m, paint)

    def beam(self, p0, p1, w, h, m, paint=None, name="beam"):
        """2 点を結ぶ角材。w = 横の幅、h = 縦の幅。"""
        p, q = Vector(p0), Vector(p1)
        d = (q - p).normalized()
        side = d.cross(Vector((0, 0, 1)))
        side = (side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))) * w / 2
        up = side.cross(d).normalized() * h / 2
        pts = [tuple(e + s * side + t * up) for e in (p, q) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        return self.solid(name, pts, ring_faces(4), m, paint)

    def sheet(self, name, quads):
        """[(4 点, 材質)] を 1 つの物にする。"""
        me = bpy.data.meshes.new(name)
        me.from_pydata([self.g(p) for q, _ in quads for p in q], [], [tuple(range(4 * i, 4 * i + 4)) for i in range(len(quads))])
        slots = {}
        for p, (_, m) in zip(me.polygons, quads):
            if m.name not in slots:
                me.materials.append(m)
                slots[m.name] = len(me.materials) - 1
            p.material_index = slots[m.name]
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        o.parent = self.P

    # ---- 雪（夏の変種では何も置かない） ----
    def cap(self, a0, a1, c0, c1, z, k=1.0, inset=0.05):
        """小さい物の上の雪（角を丸めた薄い箱）。"""
        if self.snow:
            self.B(a0 + inset, a1 - inset, c0 + inset, c1 - inset, z - 0.02, z + SN.AMOUNT["cap"] * k, SN.material(self.P), bevel=0.05, name="snowcap")

    def roof_snow(self, a0, a1, c0, c1, ze, zr, courses, lift=0.07, th=0.20):
        """切妻の屋根の雪。棟をまたぐ 1 枚の面で、葺いた段が浅く読める。縁の会社の色は残す（a0〜c1 は雪の範囲、ze・zr は軒と棟の高さ）。"""
        if not self.snow:
            return
        mid, half = (c0 + c1) / 2, (c1 - c0) / 2
        step = half / max(6, round(half / 0.11))                 # 棟が格子の線に乗る
        SN.sheet(self.P, (c0, c1), (a0, a1), lambda c, a: (*self.xy(a, c), zr + lift - (zr - ze) * abs(c - mid) / half), th,
                 edge=0.24, sway=0.10, ribs=(half / courses, mid, half / courses * 0.26, 0.06), step=step, name="snowroof")

    def slope_snow(self, a0, a1, prof, th=0.10):
        """細い斜めの物（笠石・小屋根）の上の雪。prof は上の面の断面 [(c, z)]（左の端・棟・右の端）。"""
        if self.snow:
            (l, zl), (m, zm), (r_, zr) = prof
            self.along([(l, zl - 0.02), (l, zl + th), (m, zm + th), (r_, zr + th), (r_, zr - 0.02), (m, zm - 0.02)], a0, a1, SN.material(self.P), "snowslope")

    # ---- 屋根 ----
    def plane(self, ce, ze, cr, zr):
        """軒 (ce, ze) → 棟 (cr, zr) の斜面。(長さ, (a, s, n) → 点, 段) を返す。"""
        ln = math.hypot(cr - ce, zr - ze)
        uc, uz = (cr - ce) / ln, (zr - ze) / ln
        nc, nz = (-uz, uc) if uc > 0 else (uz, -uc)
        nb = Vector(self.g((0, nc, nz)))
        return ln, (lambda a, s, n: (a, ce + uc * s + nc * n, ze + uz * s + nz * n)), lit(nb)

    def slates(self, a0, a1, ce, ze, cr, zr, pitch=0.6, col=1.0, tones=None):
        """板・スレートを段に葺いた斜面。tones は灰の材質の並び（淡い方へ 3 つと段の影）。None なら会社の色1 の暗い段（日なたの斜面は 2、日陰は 1、1 枚ずつ 1 段まで変え、重なりの影が 0。塗ったスレートに見せる）。"""
        ln, at, base = self.plane(ce, ze, cr, zr)
        base = 2 if base > 5 else 1
        n = max(2, round(ln / pitch))
        quads = []
        for i in range(n):
            s0, s1 = ln * i / n, ln * (i + 1) / n + 0.02
            sm = s0 + 0.17
            a = a0 - self.rnd.random() * col
            while a < a1 - 1e-6:
                b = a + col * self.rnd.uniform(0.8, 1.25)
                l, r = max(a, a0), min(b, a1)
                a = b
                if r - l < 0.02:
                    continue
                k = self.rnd.choices((-1, 0, 1), (0.24, 0.54, 0.22))[0]
                if tones:
                    m, dark = self.m(tones[k + 1]), self.m(tones[3])
                else:
                    m, dark = pc(min(2, base + (k if self.rnd.random() < 0.6 else 0))), pc(0)
                quads += [((at(l, s0, 0), at(r, s0, 0), at(r, s0, 0.10), at(l, s0, 0.10)), dark),
                          ((at(l, s0, 0.10), at(r, s0, 0.10), at(r, sm, 0.085), at(l, sm, 0.085)), dark),
                          ((at(l, sm, 0.085), at(r, sm, 0.085), at(r, s1, 0.01), at(l, s1, 0.01)), m)]
        self.sheet("slates", quads)

    def gable_under(self, a0, a1, c0, c1, ze, zr, th=0.10):
        """切妻の屋根の下の板。"""
        mid = (c0 + c1) / 2
        self.along([(c0, ze - th), (mid, zr - th), (c1, ze - th), (c1, ze), (mid, zr), (c0, ze)], a0, a1, "soffit", "roofdeck")

    def barge(self, a, c0, c1, ze, zr, h=0.36, th=0.14, m=None, paint=None):
        """妻の破風板。a は板の外の面。"""
        mid, top = (c0 + c1) / 2, 0.12
        for e in (c0, c1):
            self.along([(e, ze + top - h), (e, ze + top), (mid, zr + top), (mid, zr + top - h)], a - th, a, m, "barge", paint)

    # ---- 壁に付ける物 ----
    def on(self, face, p, u0, u1, d0, d1, z0, z1, m, name="on"):
        """長い面（face "c"。面の位置 c = p）か妻（"a"。a = p）に付ける箱。d は面から外への距離。"""
        r = (u0, u1, p + d0, p + d1) if face == "c" else (p + d0, p + d1, u0, u1)
        return self.B(*r, z0, z1, m, name=name)

    def window(self, face, p, u, z, w, h, n=2, lit=False):
        """枠・縦の桟・敷居のある窓。lit の窓は下の段が夜に点く。"""
        f = 0.17
        self.on(face, p, u - w / 2, u + w / 2, -0.05, 0.02, z, z + h * 0.55, light_mat(self.M["glass"], "window") if lit else "glass", "glass")
        self.on(face, p, u - w / 2, u + w / 2, -0.05, 0.02, z + h * 0.55, z + h, "glass_hi", "glass")
        for q in (u - w / 2 - f, u + w / 2):
            self.on(face, p, q, q + f, -0.04, 0.08, z, z + h, "cream", "frame")
        self.on(face, p, u - w / 2 - f, u + w / 2 + f, -0.04, 0.08, z + h, z + h + f, "cream", "head")
        self.on(face, p, u - w / 2 - f - 0.05, u + w / 2 + f + 0.05, -0.04, 0.15, z - 0.17, z, "stone", "sill")
        for i in range(1, n):
            q = u - w / 2 + w * i / n
            self.on(face, p, q - 0.06, q + 0.06, -0.04, 0.05, z, z + h, "cream", "bar")

    def plank_door(self, face, p, u, z, w, h, rail=True, leafs=1):
        """板の引き戸（横桟と筋かい）。rail なら上に吊り車の鉄の棒。"""
        lw = w / leafs
        for i in range(leafs):
            l, r = u - w / 2 + i * lw + 0.04, u - w / 2 + (i + 1) * lw - 0.04
            self.on(face, p, l, r, -0.02, 0.10, z, z + h, "door", "leaf")
            for zz in (z + 0.12, z + h - 0.38):
                self.on(face, p, l + 0.01, r - 0.01, 0.09, 0.17, zz, zz + 0.26, "brace", "ledge")
            za, zb = (z + 0.38, z + h - 0.38) if i % 2 == 0 else (z + h - 0.38, z + 0.38)
            q = [(u_, p + 0.12, zz) if face == "c" else (p + 0.12, u_, zz) for u_, zz in ((l + 0.05, za), (r - 0.05, zb))]
            self.beam(q[0], q[1], 0.08, 0.24, "brace")
        if rail:
            self.on(face, p, u - w / 2 - 0.3, u + w / 2 + 0.3, 0.0, 0.2, z + h, z + h + 0.16, "iron", "rail")

    # ---- 荷 ----
    def crate(self, a, c, z, w=1.4, d=1.1, h=1.0, tone=0):
        a0, a1, c0, c1 = a - w / 2, a + w / 2, c - d / 2, c + d / 2
        body = ("crate", "crate2")[tone % 2]
        self.B(a0 + 0.05, a1 - 0.05, c0 + 0.05, c1 - 0.05, z, z + h - 0.05, body, name="crate")
        t = 0.2
        for l, r in ((a0, a0 + t), (a1 - t, a1)):
            self.B(l, r, c0, c1, z, z + h, "batten", name="batten")
        self.B(a0 + t, a1 - t, c0, c1, z + h - t, z + h - 0.01, "batten", name="batten")
        self.B(a0 + t + 0.05, a1 - t - 0.05, c0 + 0.2, c1 - 0.2, z + h - 0.02, z + h + 0.01, body, name="lid")
        self.cap(a0, a1, c0, c1, z + h, inset=0.10)

    def barrel(self, a, c, z, r=0.42, h=1.05):
        self.cyl(a, c, z, z + h, r, "barrel", 18, "barrel")
        for q in (0.12, 0.72):
            self.cyl(a, c, z + h * q, z + h * q + 0.14, r + 0.03, "hoop", 18, "hoop")
        self.cyl(a, c, z + h, z + h + 0.01, r - 0.09, "lid", 18, "lid")
        if self.snow:
            self.cyl(a, c, z + h, z + h + 0.14, r - 0.06, SN.material(self.P), 18, "snowcap")

    def sacks(self, a, c, z, na=3, nz=2, w=0.95, d=1.1):
        for k in range(nz):
            for i in range(na - k):
                x = a + (i - (na - k - 1) / 2) * w
                self.B(x - w / 2 + 0.02, x + w / 2 - 0.02, c - d / 2 + 0.1 * k, c + d / 2 - 0.1 * k, z + 0.42 * k, z + 0.42 * k + 0.46,
                       ("sack", "sack2")[(i + k) % 2], bevel=0.17, name="sack")
                if self.snow and (k == nz - 1 or i in (0, na - k - 1)):      # 一番上の段と、段の両端
                    self.B(x - w / 2 + 0.10, x + w / 2 - 0.10, c - d / 2 + 0.1 * k + 0.12, c + d / 2 - 0.1 * k - 0.12, z + 0.42 * k + 0.38, z + 0.42 * k + 0.56,
                           SN.material(self.P), bevel=0.08, name="snowcap")

    def bench(self, a, c, z, half):
        self.B(a - half, a + half, c - 0.27, c + 0.27, z + 0.42, z + 0.54, "bench", name="seat")
        self.B(a - half, a + half, c - 0.36, c - 0.27, z + 0.66, z + 1.06, "bench", name="backrest")
        for q in (-half + 0.2, half - 0.2):
            self.B(a + q - 0.07, a + q + 0.07, c - 0.3, c + 0.22, z, z + 0.42, "iron", name="leg")

    # ---- 標識 ----
    def sign(self, a, c, z, color, h=3.2):
        """標識: 木の柱の頭の、暗い鉄のランタン（太い枠・笠・底）。道の先（+a）と道（+c）の面の中ほどの小さい窓だけに色を塗り、夜に灯す（stop_sheet.sign_colors）。
        枠を白くしたり窓を広げたりすると、昼に建物より先に目に入る。"""
        face = light_mat(self.M[color], "lamp")
        self.B(a - 0.11, a + 0.11, c - 0.11, c + 0.11, z, z + h, "timber", name="signpost")
        self.B(a - 0.2, a + 0.2, c - 0.2, c + 0.2, z, z + 0.3, "timber", name="signfoot")
        z0, z1, w = z + h - 1.25, z + h - 0.02, 0.42
        self.B(a - w, a + w, c - w, c + w, z0, z1, "iron", name="signbox")
        self.B(a - w - 0.06, a + w + 0.06, c - w - 0.06, c + w + 0.06, z0 - 0.06, z0 + 0.12, "iron", name="signbase")
        self.B(a - w - 0.08, a + w + 0.08, c - w - 0.08, c + w + 0.08, z1 - 0.12, z1 + 0.04, "iron", name="signcap")
        self.across([(a - 0.30, z1 + 0.03), (a, z1 + 0.28), (a + 0.30, z1 + 0.03)], c - 0.30, c + 0.30, "iron", "signtop")
        v0, v1, u = z0 + 0.25, z1 - 0.26, 0.22
        self.B(a, a + w + 0.02, c - u, c + u, v0, v1, face, name="signface")
        self.B(a - u, a + u, c, c + w + 0.02, v0, v1, face, name="signface")

    # ---- 灯（光る所は light_mat の "lamp"。今の物の灯と同じ種類） ----
    def eave_lamp(self, a, c, z):
        """軒の下に下げた角形のランタン。z は吊る高さ。"""
        self.B(a - 0.04, a + 0.04, c - 0.04, c + 0.04, z - 0.16, z, "iron", name="lamprod")
        self.B(a - 0.22, a + 0.22, c - 0.15, c + 0.15, z - 0.26, z - 0.14, "iron", name="lampcap")
        self.B(a - 0.17, a + 0.17, c - 0.11, c + 0.11, z - 0.60, z - 0.26, light_mat(self.M["lampglass"], "lamp"), name="lampglass")

    def door_lamp(self, a, p, z):
        """戸の上の灯: 鉄の笠と、その下の明るい面。p は壁の面。"""
        self.on("c", p, a - 0.34, a + 0.34, -0.02, 0.36, z + 0.24, z + 0.34, "iron", "lampcap")
        self.on("c", p, a - 0.26, a + 0.26, -0.02, 0.28, z, z + 0.24, light_mat(self.M["lamp"], "lamp"), "lampglass")

    def lantern(self, a, c, z, h=3.5):
        """港の柱の灯（鋳鉄の柱とガラスの箱）。"""
        self.B(a - 0.24, a + 0.24, c - 0.24, c + 0.24, z, z + 0.4, "green", bevel=0.04, name="lampfoot")
        self.cyl(a, c, z, z + h, 0.12, "green", name="lamppost")
        self.B(a - 0.42, a + 0.42, c - 0.07, c + 0.07, z + h - 0.45, z + h - 0.33, "green", name="lamparm")
        self.B(a - 0.25, a + 0.25, c - 0.25, c + 0.25, z + h, z + h + 0.55, light_mat(self.M["lamp"], "lamp"), name="lampglass")
        self.B(a - 0.33, a + 0.33, c - 0.33, c + 0.33, z + h + 0.55, z + h + 0.68, "green", name="lampcap")
        self.ball(a, c, z + h + 0.76, 0.13, "green")


def materials(P):
    def b(name, color, **kw):
        return bmat("o_" + name, color, P, **{**dict(rough=0.85, spec=0.2), **kw})
    return dict(
        under=mat("o_under", UNDER, rough=0.6),
        brick=bricks(b("brick", (0.33, 0.100, 0.060), noise=(1.3, 0.12), grime=(0.22, 0.0, 1.4)), P, 0.9, 0.42, 0.16, 1.5),
        pier=bricks(b("pier", (0.39, 0.125, 0.075), noise=(1.3, 0.10)), P, 0.9, 0.42, 0.12, 1.4),
        # 荷役所の積み降ろし場の側面。長く続くので暗くし、1 枚ずつの差と大きなむらを強くする
        dockbrick=bricks(b("dockbrick", (0.200, 0.080, 0.056), noise=(0.9, 0.20), noise2=(0.35, 0.16, 0.42, 0.58), grime=(0.30, 0.0, 0.8)), P, 0.9, 0.42, 0.26, 1.35),
        stone=b("stone", (0.60, 0.55, 0.44), noise=(1.6, 0.08), streak=(0.9, 0.14, True)),
        plinth=b("plinth", (0.27, 0.255, 0.23), noise=(1.6, 0.10)),
        board=boards(b("board", (0.40, 0.235, 0.115), noise=(1.2, 0.12), streak=(1.8, 0.18, True), grime=(0.2, 0.2, 1.4)), P, 0.62, 0.62, True, 0.28),
        board_in=boards(b("board_in", (0.34, 0.215, 0.12), noise=(1.2, 0.08)), P, 0.62, 0.70, True, 0.28),
        cream=b("cream", (0.70, 0.64, 0.49), noise=(2.0, 0.04)),
        creamboard=boards(b("creamboard", (0.68, 0.61, 0.45), noise=(1.6, 0.05)), P, 0.66, 0.66, True, 0.26),
        timber=b("timber", (0.23, 0.135, 0.07), noise=(2.0, 0.12)),
        door=boards(b("door", (0.085, 0.19, 0.14), noise=(2.0, 0.10), streak=(1.8, 0.15, True)), P, 0.55, 0.66, True, 0.28),
        brace=b("brace", (0.17, 0.32, 0.24)),
        iron=b("iron", (0.05, 0.055, 0.055), rough=0.5),
        green=b("green", (0.055, 0.155, 0.105), rough=0.45, spec=0.4),
        dark=b("dark", (0.018, 0.017, 0.016)),
        glass=b("glass", (0.05, 0.075, 0.095), rough=0.12, spec=0.5),
        glass_hi=b("glass_hi", (0.15, 0.20, 0.245), rough=0.12, spec=0.5),
        soffit=b("soffit", (0.36, 0.30, 0.21)),
        floor=boards(b("floor", (0.30, 0.215, 0.135), noise=(1.4, 0.12)), P, 0.7, 0.72, True, 0.22),
        slate0=b("slate0", (0.082, 0.080, 0.088), noise=(2.4, 0.10)),
        slate1=b("slate1", (0.112, 0.108, 0.114), noise=(2.4, 0.10)),
        slate2=b("slate2", (0.150, 0.138, 0.134), noise=(2.4, 0.10)),
        slate_d=b("slate_d", (0.036, 0.034, 0.038)),
        ridge=b("ridge", (0.165, 0.160, 0.165), noise=(2.0, 0.08)),
        lead=b("lead", (0.25, 0.26, 0.265), noise=(1.6, 0.08)),
        bench=b("bench", (0.45, 0.25, 0.10), noise=(2.0, 0.08)),
        crate=b("crate", (0.40, 0.25, 0.125), noise=(2.4, 0.12)),
        crate2=b("crate2", (0.31, 0.185, 0.09), noise=(2.4, 0.12)),
        batten=b("batten", (0.53, 0.36, 0.20), noise=(2.4, 0.08)),
        barrel=b("barrel", (0.36, 0.19, 0.085), noise=(2.4, 0.12)),
        hoop=b("hoop", (0.075, 0.07, 0.065)),
        lid=b("lid", (0.46, 0.29, 0.15), noise=(2.4, 0.10)),
        sack=b("sack", (0.56, 0.47, 0.31), noise=(2.0, 0.10)),
        sack2=b("sack2", (0.48, 0.39, 0.25), noise=(2.0, 0.10)),
        paper=b("paper", (0.74, 0.70, 0.58), rough=0.9),
        red=b("red", (0.68, 0.022, 0.016), rough=0.4),
        sgreen=b("sgreen", (0.012, 0.42, 0.10), rough=0.4),
        yellow=b("yellow", (0.80, 0.52, 0.02), rough=0.5),
        lamp=b("lamp", (0.85, 0.76, 0.48), rough=0.3),
        lampglass=b("lampglass", (0.70, 0.70, 0.69), rough=0.4),
    )


SLATES = ("slate0", "slate1", "slate2", "slate_d")


def hut_roof(k, a0, a1, c0, c1, ze, zr, porch=None, finial=0.52):
    """停留所の屋根: 暗いスレートの急な切妻。軒の鼻隠しと破風板が会社の色1。porch = (a の中心, 半幅, 棟の高さ) の小さい妻を手前に付ける。"""
    mid = (c0 + c1) / 2
    k.gable_under(a0 + 0.1, a1 - 0.1, c0 + 0.06, c1 - 0.06, ze, zr)
    for e in (c0, c1):
        k.slates(a0 + 0.06, a1 - 0.10, e, ze, mid, zr, pitch=0.52, col=0.95, tones=SLATES)
    k.barge(a1, c0, c1, ze, zr, h=0.40, paint=(False, 0.0))
    k.barge(a0 + 0.14, c0, c1, ze, zr, h=0.40, paint=(False, 0.0))
    spans = [(a0, a1)] if not porch else [(a0, porch[0] - porch[1]), (porch[0] + porch[1], a1)]
    for l, r in spans:
        k.PB(max(l, a0 + 0.02), min(r, a1 - 0.02), c1 - 0.10, c1 + 0.02, ze - 0.26, ze + 0.09, name="fascia")
    k.along([(mid - 0.17, zr + 0.02), (mid, zr + 0.22), (mid + 0.17, zr + 0.02)], a0 + 0.02, a1 - 0.02, "ridge", "ridge")
    for a in (a0 + 0.07, a1 - 0.07):
        k.B(a - 0.09, a + 0.09, mid - 0.09, mid + 0.09, zr, zr + finial, "cream", name="finial")
    k.roof_snow(a0 + 0.10, a1 - 0.10, c0 + 0.03, c1 - 0.03, ze, zr, 3)
    if porch:
        front_gable(k, *porch, c1, mid, ze, zr)


def shaded_snow(P, k=0.76):
    """雪の材質の色に k を掛けた物。"""
    m = SN.material(P).copy()
    m.name = "o_snow_shaded"
    N, L = m.node_tree.nodes, m.node_tree.links
    base = next(n for n in N if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    src = base.links[0].from_socket
    mx = N.new("ShaderNodeVectorMath")
    mx.operation = "SCALE"
    mx.inputs["Scale"].default_value = k
    L.new(src, mx.inputs[0])
    L.new(mx.outputs[0], base)
    return m


def front_gable(k, a, hw, zp, c1, mid, ze, zr):
    """手前の小さい妻（入口の上）。棟は、大きい屋根の同じ高さの所まで入る。"""
    f = c1 + 0.02
    ln = math.hypot(hw, zp - ze)
    ux, uz = hw / ln, (zp - ze) / ln
    n = 3

    def back(s):
        return c1 - (uz * s) / (zr - ze) * (c1 - mid) - 0.06

    for sgn in (-1, 1):
        quads = []

        def at(s, c, h):
            return (a + sgn * (hw - ux * s + uz * h), c, ze + uz * s + ux * h)
        for i in range(n):
            s0, s1 = ln * i / n, ln * (i + 1) / n
            c = f
            while c > back(s1) + 1e-6:
                q = max(c - k.rnd.uniform(0.6, 0.95), back(s1))
                t = SLATES[k.rnd.choices((0, 1, 2), (0.25, 0.5, 0.25))[0]]
                quads.append(((at(s0 + 0.13, c, 0.13), at(s0 + 0.13, q, 0.13), at(s1, q, 0.09), at(s1, c, 0.09)), k.M[t]))
                quads.append(((at(s0, c, 0.15), at(s0, q, 0.15), at(s0 + 0.13, q, 0.13), at(s0 + 0.13, c, 0.13)), k.M["slate_d"]))
                c = q
        k.sheet("porchslates", quads)
        k.across([(a + sgn * hw, ze - 0.22), (a + sgn * hw, ze + 0.18), (a, zp + 0.18), (a, zp - 0.24)], f - 0.10, f + 0.03, None, "porchbarge", (False, 0.0))
    k.across([(a - hw + 0.1, ze), (a + hw - 0.1, ze), (a, zp - 0.05)], f - 0.24, f - 0.12, "creamboard", "tympanum")
    k.B(a - hw + 0.05, a + hw - 0.05, f - 0.2, f - 0.06, ze - 0.24, ze - 0.02, "timber", name="lintel")
    k.B(a - 0.09, a + 0.09, f - 0.12, f + 0.04, zp + 0.05, zp + 0.5, "cream", name="finial")
    k.B(a - 0.1, a + 0.1, back(ln) - 0.1, f - 0.1, zp + 0.08, zp + 0.2, "ridge", name="porchridge")
    if k.snow:
        o = SN.sheet(k.P, (a - hw + 0.05, a + hw - 0.05), (mid, f - 0.06), lambda u, c: (*k.xy(u, c), zp + 0.13 - (zp - ze) * abs(u - a) / hw), 0.17,
                 (True, True, False, True), edge=0.24, sway=0.10, step=hw / 20, name="snowporch")
        if k.axis == "NS":                                # 大きい屋根が日陰の向き。日の当たる片面だけが真っ白にとがって見えるので、雪を暗くしてなじませる
            o.data.materials[0] = shaded_snow(k.P)


def hut_walls(k, a0, a1, c0, c1, z, zt, zr, open_a, dado=0.85, windows=True):
    """待合の小屋: れんがの腰と板張りの壁。手前の open_a = (左, 右) の間が開く。"""
    t, mid = 0.14, (c0 + c1) / 2
    k.B(a0, a1, c0, c1, z, z + 0.06, "floor", name="hutfloor")
    k.B(a0, a1, c0, c0 + t, z, zt, "board_in", name="hutback")
    for e0, e1 in ((a0, a0 + t), (a1 - t, a1)):
        k.B(e0 + 0.02, e1 - 0.02, c0 + t, c1 - 0.02, z + dado, zt, "board", name="hutend")
        k.B(e0 - 0.05, e1 + 0.05, c0, c1 + 0.03, z, z + dado, "brick", name="hutdado")
        k.B(e0 - 0.08, e1 + 0.08, c0, c1 + 0.06, z + dado, z + dado + 0.12, "stone", name="hutcap")
        k.along([(c0 + 0.02, zt), (c1 - 0.02, zt), (mid, zr - 0.12)], e0 + 0.02, e1 - 0.02, "board", "hutgable")
    for l, r in ((a0 + t, open_a[0]), (open_a[1], a1 - t)):
        if r - l < 0.3:
            continue
        k.B(l, r, c1 - t, c1 - 0.02, z + dado, zt, "board", name="hutfront")
        k.B(l, r, c1 - t - 0.03, c1 + 0.03, z, z + dado, "brick", name="hutdado")
        k.B(l, r, c1 - t - 0.05, c1 + 0.07, z + dado, z + dado + 0.11, "stone", name="hutcap")
        if windows and r - l > 1.6:
            k.window("c", c1 - 0.02, (l + r) / 2, z + dado + 0.28, min(1.7, r - l - 0.8), zt - z - dado - 0.72, n=3)
    if windows:
        k.window("a", a1 - 0.02, mid, z + dado + 0.28, 1.0, zt - z - dado - 0.72)
    for a in (a0 + 0.1, open_a[0], open_a[1], a1 - 0.1):
        k.B(a - 0.12, a + 0.12, c1 - 0.16, c1 + 0.07, z, zt + 0.02, "timber", name="hutpost")
    k.B(a0, a1, c1 - 0.12, c1 + 0.05, zt - 0.18, zt, "timber", name="hutplate")
    for a, s in ((open_a[0], 1), (open_a[1], -1)):       # 方杖
        k.beam((a + s * 0.08, c1 - 0.03, zt - 0.85), (a + s * 0.80, c1 - 0.03, zt - 0.10), 0.13, 0.16, "timber", name="knee")


def open_shelter(k, a0, a1, c0, c1, z):
    """手前の側の、壁の無い待合（木の柱と方杖・スレートの切妻）。カメラに背を向け、道の側（-c）が開く。

    屋根は画面で手前の車線の足元に掛かる所が今の手前の待合より内側へ出ない高さにする（軒 2.6m・棟 3.6m。tools/test_stations.py の NEAR_ROOF_C）。"""
    ze, zr = z + 2.42, z + 3.42
    top, front, back = ze - 0.02, c0 + 0.45, c1 - 0.50
    p0, p1, mid = a0 + 0.60, a1 - 0.60, (a0 + a1) / 2
    long = a1 - a0 > 8
    cols = (p0, mid - 1.55, mid + 1.55, p1) if long else (p0, p1)
    for c in (front, back):
        for a in cols:
            k.B(a - 0.12, a + 0.12, c - 0.12, c + 0.12, z, top, "timber", name="post")
            k.B(a - 0.20, a + 0.20, c - 0.20, c + 0.20, z, z + 0.24, "stone", bevel=0.03, name="postfoot")
        k.B(p0 - 0.30, p1 + 0.30, c - 0.09, c + 0.09, top - 0.20, top - 0.01, "timber", name="plate")
        for i, a in enumerate(cols):                      # 方杖
            for s in (-1, 1):
                if p0 - 0.1 < a + s * 0.7 < p1 + 0.1:
                    k.beam((a + s * 0.08, c, top - 0.80), (a + s * 0.68, c, top - 0.16), 0.12, 0.16, "timber", name="knee")
    for a in (p0, p1):
        k.B(a - 0.08, a + 0.08, front, back, top - 0.36, top - 0.18, "timber", name="tie")
    m = (c0 + c1) / 2
    k.along([(c0 + 0.25, ze + 0.02), (c1 - 0.25, ze + 0.02), (m, zr - 0.10)], a1 - 0.32, a1 - 0.18, "creamboard", "endgable")
    hut_roof(k, a0, a1, c0, c1, ze, zr, finial=0.36)
    seat_c = back - 0.62
    for a in ((p0 + cols[1]) / 2, (cols[2] + p1) / 2) if long else (mid,):
        near_bench(k, a, seat_c, z, 1.05 if long else 1.6)
    if long:
        notice(k, mid, back, z)
    return ze


def near_bench(k, a, c, z, half):
    """道を向いた木のベンチ。背もたれの板 2 枚がカメラの側に来る。"""
    k.B(a - half, a + half, c - 0.30, c + 0.22, z + 0.42, z + 0.53, "bench", name="seat")
    for z0, z1 in ((0.62, 0.82), (0.92, 1.14)):
        k.B(a - half, a + half, c + 0.25, c + 0.35, z + z0, z + z1, "bench", name="slat")
    for q in (-half + 0.22, half - 0.22):
        k.B(a + q - 0.07, a + q + 0.07, c - 0.24, c + 0.24, z, z + 0.42, "iron", name="leg")
        k.B(a + q - 0.06, a + q + 0.06, c + 0.19, c + 0.26, z + 0.42, z + 1.10, "iron", name="arm")


def notice(k, a, c, z, half=1.0):
    """柱の間の掲示の板。カメラの側に、紙を 3 枚貼る（字は無い）。"""
    z0, z1 = z + 0.62, z + 1.92
    k.B(a - half, a + half, c - 0.07, c + 0.07, z0, z1, "timber", name="noticeboard")
    for q in (-half + 0.12, half - 0.12):
        k.B(a + q - 0.07, a + q + 0.07, c - 0.09, c + 0.05, z, z0 + 0.1, "timber", name="noticeleg")
    for u0, u1, v0, v1, m in ((-0.86, -0.32, 0.14, 1.14, "paper"), (-0.22, 0.30, 0.14, 1.14, "door"), (0.40, 0.86, 0.14, 1.14, "paper")):
        k.B(a + u0, a + u1, c + 0.06, c + 0.09, z0 + v0, z0 + v1, m, name="bill")
    k.B(a - 0.76, a - 0.42, c + 0.08, c + 0.11, z0 + 0.74, z0 + 1.02, "brace", name="billhead")
    k.B(a + 0.48, a + 0.78, c + 0.08, c + 0.11, z0 + 0.36, z0 + 0.86, "iron", name="billtext")


def timetable(k, a, c0, c1, z, head):
    """時刻表の板（木の枠と、色の見出し）。"""
    for c in (c0, c1):
        k.B(a - 0.07, a + 0.07, c - 0.07, c + 0.07, z, z + 1.95, "timber", name="ttpost")
    k.B(a - 0.06, a + 0.06, c0 + 0.02, c1 - 0.02, z + 0.75, z + 1.93, "timber", name="ttframe")
    k.B(a - 0.02, a + 0.09, c0 + 0.10, c1 - 0.10, z + 0.85, z + 1.85, "paper", name="ttface")
    k.B(a, a + 0.11, c0 + 0.12, c1 - 0.12, z + 1.56, z + 1.83, head, name="tthead")
    k.B(a, a + 0.11, c0 + 0.27, c1 - 0.27, z + 1.10, z + 1.27, "iron", name="tttext")
    k.cap(a - 0.10, a + 0.10, c0 - 0.07, c1 + 0.07, z + 1.95, 0.7, 0.0)
