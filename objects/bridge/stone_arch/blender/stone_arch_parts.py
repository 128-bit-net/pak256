"""石のアーチの道路橋（#1512）のモデル。MIT License。

tools/blender/run.py が読む。流すのは render_stone_arch.py。変種は `<部分>_<向き>_<層>_<季節>`。
- 部分: flat（中間の升。向き ns・ew）、ramp1・ramp2・start1・start2（橋の端。向き n・s・e・w = 橋の続く側）、pier（橋脚 1 段ぶん。向き ns・ew）
- 層: back（床・側壁・奥の高欄。車の前に描く）・front（手前の高欄だけ。車の後に描く）。季節: summer・snow
座標は (u = 道を横切る、+ が画面の手前, v = 道に沿う, z)。m。flat・start は床の上の面が z = 0、ramp・pier は地面が z = 0。

- 径間は 1 升に 1 つ。アーチの起点は床から 4.85m 下で、高さ 1 段（5.39m）の橋でも、いちばん短い 1 升の橋でも形が閉じる。
- 橋脚は升の手前の辺（v = +HALF）の真上に立つ（dat は pillar_distance=1・pillar_asymmetric=1。本体は橋脚を、下を通る船や列車の後に描く）。
  奥の橋台の側には橋脚が無いので、橋台の角の控え壁（half_nose）を橋脚の半分の形にして、升の辺で 1 本に合わせる。
- back には手前の高欄を置かない。置くと、高欄の下になる面が真っ黒に描かれ、front との境に黒い点が出る。
- flat の升の辺の切り口は、日の当たった色で光る面でふさぐ（隣の升の影だけの形に接して黒くなり、継ぎ目に混ざるのを避ける）。
- 中間の升の絵は 1 つしか無いので、石ごとの明暗の差は小さくする（大きいと、同じ斑が 1 升ごとに並んで見える）。
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import common as C

CELL, ORIGIN_Y = 512, 256
STEP = 32 / (C.PXM * math.sqrt(3) / 2)      # 高さ 1 段 = 5.39m
HALF = C.TILE_M / 2
ENDS = tuple(f"{p}_{d}" for p in ("ramp1", "ramp2", "start1", "start2") for d in "nsew")
SEASONS = ("summer", "snow")
VARIANTS = tuple(f"{p}_{la}_{s}" for s in SEASONS
                 for p, la in [(p, la) for p in ("flat_ns", "flat_ew") + ENDS for la in ("back", "front")] + [("pier_ns", "back"), ("pier_ew", "back")])

ROAD = 8.75                                  # 車道の半幅（石畳の道の 9.0m の、縁石の内側）
WALL0, WALL1 = 9.2, 9.8                      # 高欄の壁の内と外
FACE = 9.75                                  # 側壁の面
SEAM = .05                                   # back と front の境の、床からの高さ
PIER_V, NOSE_V, NOSE = 1.45, .65, 1.15       # 橋脚の半幅、水切りの先の半幅、水切りの出
SPRING, CROWN, RING = -4.85, -1.05, .82      # アーチの起点と頂の高さ、輪石の厚み
REST, CAP = 1.12, .28                        # 橋脚の上の高欄の台の高さと、その笠石の厚み
STONE, PALE, SNOW = (.36, .30, .215), (.50, .435, .335), (.80, .83, .90)
VARY = (.87, 1.10)                           # 石ごとの明暗（暗い石・明るい石）


def node(N, L, op, a, b=0.0):
    n = N.new("ShaderNodeMath")
    n.operation = op
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L.new(v, n.inputs[i])
    return n.outputs[0]


def blend(N, L, fac, a, b):
    m = N.new("ShaderNodeMix")
    m.data_type = "RGBA"
    L.new(fac, m.inputs["Factor"])
    for key, v in (("A", a), ("B", b)):
        if isinstance(v, tuple):
            m.inputs[key].default_value = (*v, 1)
        else:
            L.new(v, m.inputs[key])
    return m.outputs["Result"]


def of(f, v):
    """v の関数か数を、数にする。"""
    return f(v) if callable(f) else f


class Kit:
    def __init__(self, ns, layer, snow, cut):
        self.ns, self.layer, self.snow, self.cut = ns, layer, snow, cut
        self.shift, self.tag = 0, "back"
        self.slope = self.level = 0.0        # 床の面 = level + slope * v
        self.ground = lambda v: -99.0
        self.ends = (-HALF, HALF)            # 高欄・帯石・縁石の端

    def surf(self, v):
        return self.level + self.slope * v

    # ---- 材質 ----
    def _axes(self, N, L):
        s = N.new("ShaderNodeSeparateXYZ")
        L.new(N.new("ShaderNodeNewGeometry").outputs["Position"], s.inputs[0])
        neg = node(N, L, "MULTIPLY", s.outputs["Y"], -1.0)
        return (s.outputs["X"], neg, s.outputs["Z"]) if self.ns else (neg, s.outputs["X"], s.outputs["Z"])

    def _noise(self, N, L, u, v, z, scale):
        """道に沿う向きに 1 升で一周するノイズ。"""
        a, r = node(N, L, "MULTIPLY", v, 2 * math.pi / C.TILE_M), C.TILE_M / (2 * math.pi)
        at = N.new("ShaderNodeCombineXYZ")
        L.new(node(N, L, "MULTIPLY", node(N, L, "COSINE", a), r), at.inputs[0])
        L.new(node(N, L, "MULTIPLY", node(N, L, "SINE", a), r), at.inputs[1])
        L.new(u, at.inputs[2])
        n = N.new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D"
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, 2
        L.new(at.outputs[0], n.inputs["Vector"])
        L.new(z, n.inputs["W"])
        return n.outputs["Fac"]

    def _finish(self, m, dust=True):
        """雪（上を向く面）と、裏の面を写さない仕上げ。"""
        nt, N, L, b = C.principled(m)
        geo = N.new("ShaderNodeNewGeometry")
        if self.snow and dust:
            f = N.new("ShaderNodeSeparateXYZ")
            L.new(geo.outputs["Normal"], f.inputs[0])
            r = N.new("ShaderNodeMapRange")
            r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = .5, .75
            L.new(f.outputs["Z"], r.inputs["Value"])
            src = b.inputs["Base Color"].links[0].from_socket
            L.new(blend(N, L, r.outputs[0], src, SNOW), b.inputs["Base Color"])
        out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
        mix, clear = N.new("ShaderNodeMixShader"), N.new("ShaderNodeBsdfTransparent")
        cam = N.new("ShaderNodeLightPath").outputs["Is Camera Ray"]
        L.new(node(N, L, "MULTIPLY", geo.outputs["Backfacing"], cam), mix.inputs[0])
        L.new(b.outputs[0], mix.inputs[1])
        L.new(clear.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs["Surface"])
        return m

    def masonry(self, name="wall", row=STEP / 6, along_deck=False, dust=True):
        """切石積み。段は高さ 1 段で 6 つ（橋脚を積んでも目地がつながる）。along_deck は、目地が坂の床に沿う（高欄）。"""
        if name in bpy.data.materials:
            return bpy.data.materials[name]

        def base(N, L, tc, sep):
            u, v, z = self._axes(N, L)
            course = z
            if along_deck:
                deck = node(N, L, "ADD", node(N, L, "MULTIPLY", v, self.slope), self.level - .05)
                course = node(N, L, "SUBTRACT", z, deck)
            nrm = N.new("ShaderNodeSeparateXYZ")
            L.new(N.new("ShaderNodeNewGeometry").outputs["True Normal"], nrm.inputs[0])
            side = node(N, L, "GREATER_THAN", node(N, L, "ABSOLUTE", nrm.outputs["X" if self.ns else "Y"]), .6)
            along = node(N, L, "ADD", node(N, L, "MULTIPLY", v, side), node(N, L, "MULTIPLY", u, node(N, L, "SUBTRACT", 1.0, side)))
            at = N.new("ShaderNodeCombineXYZ")
            L.new(along, at.inputs[0])
            L.new(course, at.inputs[1])
            br = N.new("ShaderNodeTexBrick")
            br.offset, br.offset_frequency = .5, 2
            for key, val in (("Scale", 1.0), ("Mortar Size", .07), ("Mortar Smooth", .3), ("Bias", 0.0),
                             ("Brick Width", C.TILE_M / 18), ("Row Height", row)):
                br.inputs[key].default_value = val
            for key, f in (("Color1", VARY[0]), ("Color2", VARY[1]), ("Mortar", .52)):
                br.inputs[key].default_value = (*(c * f for c in STONE), 1)
            L.new(at.outputs[0], br.inputs["Vector"])
            up = node(N, L, "GREATER_THAN", nrm.outputs["Z"], .6)
            col = blend(N, L, up, br.outputs["Color"], tuple(c * 1.05 for c in STONE))
            tone = node(N, L, "ADD", node(N, L, "MULTIPLY", self._noise(N, L, u, v, z, .9), .16), .92)
            return C.mul(N, L, col, C.scalar_to_color(N, L, tone))
        return self._finish(C.mat(name, STONE, rough=.9, spec=.15, base_node=base), dust)

    def bare(self):
        """控え壁の石。上の面は高欄の台の下に隠れるので、雪を載せない（載せると境に白い点が出る）。"""
        return self.masonry("bare", dust=False)

    def rail(self):
        """高欄の壁の石。1 段で、横の目地は見えない高さに来る。"""
        return self.masonry("rail", 1.35, True)

    def plain(self, name, color, amount=.16, dust=True):
        """むらの小さい一色（笠石・輪石）。"""
        if name in bpy.data.materials:
            return bpy.data.materials[name]

        def base(N, L, tc, sep):
            u, v, z = self._axes(N, L)
            tone = node(N, L, "ADD", node(N, L, "MULTIPLY", self._noise(N, L, u, v, z, .9), amount * 2), 1 - amount)
            rgb = N.new("ShaderNodeRGB")
            rgb.outputs[0].default_value = (*color, 1)
            return C.mul(N, L, rgb.outputs[0], C.scalar_to_color(N, L, tone))
        return self._finish(C.mat(name, color, rough=.85, spec=.2, base_node=base), dust)

    def cope(self):
        return self.plain("cope", PALE)

    def cobble(self):
        """石畳の面。ここには灰色だけを描き、render_stone_arch.py が石畳の道の画素を敷く（"ground" はその目印）。"""
        m = bpy.data.materials.get("cobble")
        if not m:
            m = self.plain("cobble", (.3, .3, .3), 0.0, dust=False)
            m["ground"] = 1
        return m

    def cap(self, m):
        """切り口の材質: m の色を、日の当たった明るさで光らせる（床は床の上の面、ほかは縦の面の明るさ）。"""
        name = m.name + "_cap"
        if name in bpy.data.materials:
            return bpy.data.materials[name]
        c = m.copy()
        c.name = name
        nt, N, L, b = C.principled(c)
        glow = N.new("ShaderNodeEmission")
        glow.inputs["Strength"].default_value = 1.0 if m.name in ("cobble", "kerb") else .65 if self.ns else .42
        L.new(b.inputs["Base Color"].links[0].from_socket, glow.inputs["Color"])
        L.new(glow.outputs[0], next(n for n in N if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
        return c

    # ---- 形 ----
    def _place(self, bm, m, open_ends=False):
        if self.layer == "back" and self.tag == "front":            # 手前の高欄は back に置かない（先頭の説明）
            bm.free()
            return
        for p in bm.verts:
            u, v, z = p.co
            v += self.shift * C.TILE_M
            p.co = Vector(C.G(u, v, z) if self.ns else C.G(v, u, z))
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bm.calc_volume(signed=True) < 0:  # 細長い形では、上の計算が裏返しにそろえることがある
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        if self.cut:                         # 升の辺で切り、切り口を別の材質にする（隣の升の影だけの形は切り口の面を張らない）
            axis = Vector((0, 1, 0)) if self.ns else Vector((1, 0, 0))
            mid = self.shift * C.TILE_M * (-1 if self.ns else 1)
            for s in (1, -1):
                cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5,
                                             plane_co=axis * (mid + HALF * s), plane_no=axis * s, clear_outer=True)
                edges = [e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge) and len(e.link_faces) == 1]
                if edges and not self.shift:
                    bmesh.ops.holes_fill(bm, edges=edges)
            bm.normal_update()
            caps = [f for f in bm.faces if abs(f.normal.dot(axis)) > .99 and abs(f.calc_center_median().dot(axis) - mid) > HALF - 1e-3]
            if self.shift:
                bmesh.ops.delete(bm, geom=caps, context="FACES")
            else:
                for f in caps:
                    f.material_index = 1
                    if f.normal.dot(axis) * f.calc_center_median().dot(axis) < 0:
                        f.normal_flip()
        if open_ends:
            bm.normal_update()
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > .9], context="FACES")
        if not bm.faces:
            bm.free()
            return
        o = C._add_mesh("part", bm, Matrix.Identity(4))
        o.data.materials.append(m)
        if self.cut:
            o.data.materials.append(self.cap(m))
        o.visible_camera = not self.shift and self.tag == self.layer

    def _loft(self, a, b, m, triangulate=False, open_ends=False):
        """同じ数の点の輪 2 つを結んだ立体。"""
        bm = bmesh.new()
        a, b = ([bm.verts.new(p) for p in ring] for ring in (a, b))
        ends = [bm.faces.new(a), bm.faces.new(b)]
        for i in range(len(a)):
            j = (i + 1) % len(a)
            bm.faces.new((a[i], a[j], b[j], b[i]))
        if triangulate:
            bm.normal_update()               # 向きの無いまま割ると、へこんだ形（アーチの下）まで面でふさぐ
            bmesh.ops.triangulate(bm, faces=ends)
        self._place(bm, m, open_ends)

    def prism(self, ring, u0, u1, m):
        """(v, z) の多角形を u0〜u1 に押し出す。"""
        self._loft([(u0, v, z) for v, z in ring], [(u1, v, z) for v, z in ring], m, triangulate=True)

    def column(self, ring, bottom, top, m, open_ends=False):
        """(u, v) の多角形を立てる。bottom・top は v の関数か数。"""
        self._loft([(u, v, of(bottom, v)) for u, v in ring], [(u, v, of(top, v)) for u, v in ring], m, open_ends=open_ends)

    def strip(self, u0, u1, v0, v1, lo, hi, m):
        """床の面から lo〜hi の高さの帯（坂では坂に沿う。地面より下には出さない）。"""
        s, g = self.surf, self.ground
        a, b = max(s(v0) + lo, g(v0)), max(s(v1) + lo, g(v1))
        self.prism([(v0, a), (v1, b), (v1, max(s(v1) + hi, b + .005)), (v0, max(s(v0) + hi, a + .005))], u0, u1, m)


def sides(k):
    """奥（back）と手前（front）の側の符号。手前の高欄は front の層。"""
    for s in (-1, 1):
        k.tag = "front" if s > 0 else "back"
        yield s
    k.tag = "back"


def span(s, a, b):
    return (s * a, s * b) if s > 0 else (s * b, s * a)


def nose(s, v, grow=0.0, inner=None):
    """水切り（橋脚の端）の平面の形。"""
    a, b, inner = PIER_V + grow, NOSE_V + grow * .6, inner or WALL0 - .1 - grow
    return [(s * inner, v - a), (s * (FACE + .05 + grow), v - a), (s * (FACE + NOSE + grow), v - b),
            (s * (FACE + NOSE + grow), v + b), (s * (FACE + .05 + grow), v + a), (s * inner, v + a)]


def half_nose(s, sign, grow=0.0, inner=None):
    """橋台の角の控え壁の平面の形 = 橋脚の水切りの、升の内側の半分。"""
    a, b, inner = HALF - PIER_V - grow, HALF - NOSE_V - grow * .6, inner or WALL0 - .1 - grow
    return [(s * inner, sign * a), (s * (FACE + .05 + grow), sign * a), (s * (FACE + NOSE + grow), sign * b),
            (s * (FACE + NOSE + grow), sign * HALF), (s * inner, sign * HALF)]


def road(k):
    """石畳の床と縁石。"""
    bottom = -SEAM                                                # 下の躯体の上まで（切り口で面が重なると黒くなる）
    k.strip(-ROAD, ROAD, -HALF, HALF, bottom, 0, k.cobble())
    kerb = k.plain("kerb", tuple(c * .8 for c in PALE))
    for s in (-1, 1):
        k.strip(*span(s, ROAD, FACE), *k.ends, bottom, .1, kerb)


def parapet(k):
    """石の低い高欄と笠石。"""
    for s in sides(k):
        k.strip(*span(s, WALL0, WALL1), *k.ends, SEAM, .95, k.rail())
        k.strip(*span(s, WALL0 - .14, WALL1 + .16), *k.ends, .95, 1.17, k.cope())


def cornice(k):
    """床の高さの帯石。"""
    for s in (-1, 1):
        k.strip(*span(s, FACE - .3, FACE + .26), *k.ends, -.26, SEAM + .01, k.cope())


def arch(k):
    """石のアーチの升。"""
    wall = k.masonry()
    half, rise = HALF - PIER_V, CROWN - SPRING
    r = (half * half + rise * rise) / (2 * rise)
    cz, a0 = CROWN - r, math.asin(half / r)
    arc = [(r * math.sin(t), cz + r * math.cos(t)) for t in (a0 * (i / 24 * 2 - 1) for i in range(25))]
    low = -STEP + .02
    k.prism([(-HALF, -SEAM), (-HALF, low), (-half, low)] + arc + [(half, low), (HALF, low), (HALF, -SEAM)], -FACE, FACE, wall)
    count = 23
    tones = [k.plain(f"ring{i}", tuple(c * f for c in PALE), .1) for i, f in enumerate((1.0, .86))]
    for i in range(count):                                       # 輪石（真ん中は、上と横へ少し大きい要石。下の縁は輪石とそろえる。下へ出すと弧に段が出る。#1589）
        t0, t1 = (a0 * ((i + e) / count * 2 - 1) for e in (.05, .95))
        key = i == count // 2
        r0, r1 = r, r + RING + (.14 if key else 0)
        ring = [(q * math.sin(t), cz + q * math.cos(t)) for q, t in ((r0, t0), (r0, t1), (r1, t1), (r1, t0))]
        for s in (-1, 1):
            k.prism(ring, *span(s, FACE - .5, FACE + (.32 if key else .2)), tones[0 if key else i % 2])
    cornice(k)
    road(k)
    parapet(k)
    for v in (-HALF, HALF):                                      # 橋脚の上の控え壁と、高欄の台
        for s in (-1, 1):
            k.column(nose(s, v, inner=FACE - .02), low, SEAM, k.bare())
        for s in sides(k):
            k.column(nose(s, v), SEAM, REST, k.rail())
            k.column(nose(s, v, .14), REST, REST + CAP, k.cope())


def pier(k):
    """石の橋脚 1 段。升の手前の辺の真上。"""
    left, right = nose(-1, HALF), nose(1, HALF)
    k.column(left[1:5] + right[4:0:-1], -.25, STEP, k.masonry(), open_ends=True)


def end(k, part, sign):
    """橋の口（石の橋台）。sign は橋の続く側（v の符号）。"""
    rise = STEP * int(part[-1])
    tilt = rise * sign / C.TILE_M
    if part.startswith("ramp"):                                    # 平らな地面から上る坂
        k.slope, k.level, k.ground = tilt, rise / 2, lambda v: 0.0
    else:                                                          # 橋の側へ下がる斜面の上の、平らな床
        k.ground = lambda v: -rise / 2 - tilt * v
    wall = k.masonry()
    k.ends = (-HALF + .02, HALF - .02)                             # 控え壁・親柱の切り口と同じ面に重ねない（重なると黒くなる）

    def seam(v):
        return max(k.surf(v) + SEAM, k.ground(v) + .005)
    k.strip(-FACE, FACE, -HALF, HALF, -99, -SEAM, wall)
    cornice(k)
    road(k)
    parapet(k)
    top = k.surf(sign * HALF)                                      # 橋の側の控え壁と高欄の台（隣の升の半分と合わせて 1 本）
    for s in (-1, 1):
        k.column(half_nose(s, sign, inner=FACE - .02), k.ground, seam, k.bare())
    if sign > 0 and rise > STEP * 1.5:                             # 奥の橋台の下の段: 橋脚の手前の半分（上の段は、後に描く隣の升が持つ）
        a, b, foot = FACE + .05, FACE + NOSE, k.ground(HALF)
        k.column([(-b, HALF), (b, HALF), (b, HALF + NOSE_V), (a, HALF + PIER_V), (-a, HALF + PIER_V), (-b, HALF + NOSE_V)], foot, foot + STEP + .1, wall)
    for s in sides(k):
        k.column(half_nose(s, sign), seam, top + REST, k.rail())
        k.column(half_nose(s, sign, .14), top + REST, top + REST + CAP, k.cope())
    v0, v1 = sorted((-sign * HALF, -sign * (HALF - 1.15)))         # 地上の側の親柱（2 段の笠石）
    top = max(k.surf(v0), k.surf(v1)) + 1.3
    post = k.plain("post", tuple(c * .84 for c in PALE), .1)

    def square(s, grow, inner=None):
        u0, u1 = span(s, inner or WALL0 - .22 - grow, WALL1 + .32 + grow)
        a = v0 - (grow if sign < 0 or grow < 0 else 0)             # 升の辺からは出さない
        b = v1 + (grow if sign > 0 or grow < 0 else 0)
        return [(u0, a), (u1, a), (u1, b), (u0, b)]
    for s in (-1, 1):
        k.column(square(s, 0, FACE - .02), k.ground, seam, post)
    for s in sides(k):
        k.column(square(s, 0), seam, top, post)
        k.column(square(s, .16), top, top + .26, k.cope())
        k.column(square(s, -.14), top + .26, top + .46, k.cope())


def build(variant):
    part, way, layer, season = variant.split("_")
    bpy.context.scene.cycles.seed = 0
    k = Kit(way in ("ns", "n", "s"), layer, season == "snow", part == "flat")
    if part == "flat":
        for k.shift in (0, -1, 1):                                 # 隣の升は影だけ
            arch(k)
    elif part == "pier":
        pier(k)
    else:
        end(k, part, -1 if way in "nw" else 1)
