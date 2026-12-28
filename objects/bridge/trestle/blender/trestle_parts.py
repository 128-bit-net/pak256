"""谷を渡る鉄橋の部材（床の下のトラス桁・鉄の塔の脚 1 段ぶん）のモデル（#1445）。MIT License。

tools/blender/run.py が読む。流すのは render_trestle.py。変種は `<部材>_<向き>_<錆の強さ>`（under・pier / ns・ew / 0〜3）。
後ろに `_snow` を付けると雪の版。
座標は (u = 線路を横切る, v = 線路に沿う, z)。m。u の + が画面の手前。桁は床の上の面が z = 0、脚は地面が z = 0。
- 桁は 1 タイル（26.4m）に格間 4 つ。下の節点がタイルの真ん中（脚の上）とタイルの辺に来る。模様は 1 タイルで一周する。
- 脚は高さ 1 段（画面の 32px）ぶん。本体が段の数だけ積み、上の段を後から描く。段の境の水平材は、下の端にだけ置く。
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import common as C

CELL, ORIGIN_Y = 512, 256
RUSTS = {"0": 0.0, "1": 0.4, "2": 0.65, "3": 0.95}     # 錆の強さ → 錆の色を混ぜる割合の上限
VARIANTS = tuple(f"{p}_{ax}_{r}{s}" for r in RUSTS for p in ("under", "pier") for ax in ("ns", "ew") for s in ("", "_snow"))

STEP = 32 / (C.PXM * math.sqrt(3) / 2)      # 高さ 1 段 = 5.39m
HALF = C.TILE_M / 2
DECK_U = 7.45                               # 元の橋の床の半幅
PANEL = C.TILE_M / 4                        # 格間
TRUSS_U, TOP, BOTTOM = 6.3, -1.35, -6.1     # 桁の位置と、上と下の弦の中心の高さ（桁の高さ 4.75m）
PIER_U, PIER_V = 3.7, 2.3                   # 脚の柱の位置
COLUMN, SPLICE = .52, .63                   # 柱と、柱の継ぎ目の板の半幅
BEAM = .15                                  # 段の境の水平材の半幅
STEEL = (0.125, 0.200, 0.170)               # 灰緑の塗装
RUST = (0.250, 0.105, 0.036)
SNOW = (0.80, 0.83, 0.90)
SNOW_LEVELS = {"under": 2, "pier": 2}       # 部材 → 雪の段（1 は水平な面に薄く、2 は厚め）
SNOW_COVER = {1: .85, 2: 1.0}                # 雪の段 → 雪の色を混ぜる割合
SNOW_FACE = {1: (.86, .94), 2: (.55, .75)}  # 雪の段 → 面の法線の z がこの間で雪になり始め、なり終わる（2 は斜材の上の面も）


def math_node(N, L, op, a, b=0.0, clamp=False):
    n = N.new("ShaderNodeMath")
    n.operation, n.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L.new(v, n.inputs[i])
    return n.outputs[0]


class Kit:
    """向き（ns・ew）に合わせて部材を置く。"""

    def __init__(self, ns, rust, snow=0):
        self.ns, self.rust, self.hidden = ns, rust, False
        self.snow, self.snow_top = snow, 100.0

    def steel(self, name, k=1.0):
        """塗った鉄。ゆるい明暗のむらと、斑の錆。線路に沿う向きは 1 タイルで一周する（隣のタイルと模様がつながる）。"""
        def base(N, L, tc, sep):
            v = math_node(N, L, "MULTIPLY", sep.outputs["Y" if self.ns else "X"], 2 * math.pi / C.TILE_M)
            radius = C.TILE_M / (2 * math.pi)

            def noise(scale, detail, squash):
                at = N.new("ShaderNodeCombineXYZ")
                L.new(math_node(N, L, "MULTIPLY", math_node(N, L, "COSINE", v), radius), at.inputs[0])
                L.new(math_node(N, L, "MULTIPLY", math_node(N, L, "SINE", v), radius), at.inputs[1])
                L.new(sep.outputs["X" if self.ns else "Y"], at.inputs[2])
                n = N.new("ShaderNodeTexNoise")
                n.noise_dimensions = "4D"
                n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
                L.new(at.outputs[0], n.inputs["Vector"])
                L.new(math_node(N, L, "MULTIPLY", sep.outputs["Z"], squash), n.inputs["W"])
                return n.outputs["Fac"]

            tone = math_node(N, L, "ADD", math_node(N, L, "MULTIPLY", noise(0.45, 2, 1.0), 0.5), 0.75)   # 明暗 ±12% ほど
            spots = math_node(N, L, "MULTIPLY", math_node(N, L, "SUBTRACT", noise(1.25, 3, 0.5), 0.55), 7.0, clamp=True)
            mix = N.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            L.new(math_node(N, L, "MULTIPLY", spots, self.rust), mix.inputs["Factor"])
            colors = [s for s in mix.inputs if s.type == "RGBA"]
            colors[0].default_value = (*(c * k for c in STEEL), 1)
            colors[1].default_value = (*(c * k for c in RUST), 1)
            out = next(s for s in mix.outputs if s.type == "RGBA")
            paint = C.mul(N, L, out, C.scalar_to_color(N, L, tone))
            return self._dust(N, L, paint, sep.outputs["Z"]) if self.snow else paint

        return C.mat(name, STEEL, rough=0.55, spec=0.35, base_node=base)

    def _dust(self, N, L, paint, z):
        """上を向く面を雪の色にする。床のすぐ下（snow_top より上）には積もらせない（床の縁の下の影の線を残す）。"""
        facing = N.new("ShaderNodeSeparateXYZ")
        L.new(N.new("ShaderNodeNewGeometry").outputs["Normal"], facing.inputs[0])
        ramp = N.new("ShaderNodeMapRange")
        ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = SNOW_FACE[self.snow]
        L.new(facing.outputs["Z"], ramp.inputs["Value"])
        open_sky = math_node(N, L, "MULTIPLY", math_node(N, L, "LESS_THAN", z, self.snow_top), SNOW_COVER[self.snow])
        mix = N.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        L.new(math_node(N, L, "MULTIPLY", ramp.outputs[0], open_sky), mix.inputs["Factor"])
        L.new(paint, mix.inputs["A"])
        mix.inputs["B"].default_value = (*SNOW, 1)
        return mix.outputs["Result"]

    def cap(self, u0, u1, v0, v1, z, h=.36):
        """雪の盛り（厚めの雪のときだけ置く）。"""
        if self.snow == 2:
            self.box(u0, u1, v0, v1, z, z + h, C.mat("snow", SNOW, rough=0.9, spec=0.1, emit=(SNOW, .12)))

    def _place(self, bm, m, clip):
        for v in bm.verts:
            u, w, z = v.co
            v.co = Vector(C.G(u, w, z) if self.ns else C.G(w, u, z))
        if clip:                     # タイルの辺でまっすぐ切る（隣のタイルとつながる）
            axis = Vector((0, 1, 0)) if self.ns else Vector((1, 0, 0))
            for s in (1, -1):
                cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5,
                                             plane_co=axis * (HALF * s), plane_no=axis * s, clear_outer=True)
                edges = [e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
                if edges:
                    bmesh.ops.holes_fill(bm, edges=edges)
        if not bm.faces:
            bm.free()
            return
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        o = C._add_mesh("part", bm, Matrix.Identity(4))
        o.data.materials.append(m)
        o.visible_camera = not self.hidden

    def box(self, u0, u1, v0, v1, z0, z1, m, clip=True):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = Vector((u0 + (v.co.x + 0.5) * (u1 - u0), v0 + (v.co.y + 0.5) * (v1 - v0), z0 + (v.co.z + 0.5) * (z1 - z0)))
        self._place(bm, m, clip)

    def bar(self, p, q, normal, thick, width, m):
        """p から q への棒。thick は面の法線 normal の向きの厚み、width は面の中の幅。"""
        p, q, n = Vector(p), Vector(q), Vector(normal)
        d = (q - p).normalized()
        w = d.cross(n).normalized()
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            a, b, c = v.co
            v.co = (p + q) / 2 + d * (a * (q - p).length) + n * (b * thick) + w * (c * width)
        self._place(bm, m, True)


def under(k):
    """床の下のトラス桁（奥の絵。床の絵の下に敷く）。"""
    k.snow_top = TOP - .4
    s, flange, dark = k.steel("steel"), k.steel("steel_light", 1.8), k.steel("steel_dark", 0.38)
    chord, diagonal, post = k.steel("chord", 1.3), k.steel("diagonal", 0.9), k.steel("post", 0.75)
    end = HALF + 1
    for u in (-TRUSS_U, TRUSS_U):
        k.box(u - .26, u + .26, -end, end, TOP - .3, TOP + .3, chord)
        k.box(u - .24, u + .24, -end, end, BOTTOM - .2, BOTTOM + .2, chord)
        k.box(u - .46, u + .46, -end, end, BOTTOM + .2, BOTTOM + .34, flange)     # 下の弦のフランジ（上は明るい線になる）
        k.box(u - .44, u + .44, -end, end, BOTTOM - .34, BOTTOM - .2, chord)
        k.cap(u - .44, u + .44, -end, end, BOTTOM + .34)
        for i in range(-3, 4):
            v = PANEL * i
            low = i % 2 == 0                                                      # 下の節点（タイルの真ん中と辺）
            k.box(u - .12, u + .12, v - .19, v + .19, BOTTOM, TOP, post)          # 縦の材
            z = BOTTOM if low else TOP
            for d in (-1, 1):
                if low:
                    k.bar((u, v, BOTTOM), (u, v + d * PANEL, TOP), (1, 0, 0), .34, .44, diagonal)
            a, b = (z + .25, z + 1.0) if low else (z - 1.0, z - .25)
            k.box(u - .3, u + .3, v - .72, v + .72, a, b, s)                      # 節点の板
            if low:
                k.cap(u - .3, u + .3, v - .72, v + .72, b)
    for i in range(-3, 4):
        v = PANEL * i
        k.box(-TRUSS_U + .3, TRUSS_U - .3, v - .17, v + .17, BOTTOM - .15, BOTTOM + .12, dark)   # 下の横つなぎ
        k.cap(-TRUSS_U + .3, TRUSS_U - .3, v - .17, v + .17, BOTTOM + .12, .16)
        k.bar((TRUSS_U + .2, v, TOP - 1.0), (DECK_U - .2, v, -.8), (0, 1, 0), .3, .32, s)        # 床の張り出しの腕
    k.hidden = True                  # 床は影だけ落とす（絵は元の橋の画素を使う）
    k.box(-DECK_U, DECK_U, -40, 40, -.65, -.05, C.mat("deck", (.3, .3, .3)), clip=False)


def pier(k):
    """鉄の塔の脚 1 段ぶん。上下の段は影だけのために、カメラに写さずに置く。"""
    s, light, dark = k.steel("steel", 1.5), k.steel("steel_light", 1.15), k.steel("steel_dark", 0.38)
    thin = k.steel("brace", 0.72)
    U, V, c, w, b = PIER_U, PIER_V, COLUMN, SPLICE, BEAM
    for n in (0, -1, 1):
        k.hidden = n != 0
        z0, z1 = n * STEP, (n + 1) * STEP
        for u in (-U, U):
            for v in (-V, V):
                near = u > 0 or v > 0
                k.box(u - c, u + c, v - c, v + c, z0 - .3, z1, s if near else dark)
                k.box(u - w, u + w, v - w, v + w, z0 - .42, z0 + .5, s if near else dark)             # 柱の継ぎ目の板
                k.cap(u - w, u + w, v - w, v + w, z0 + .5, .2)
        for v in (-V, V):
            k.box(-U, U, v - b, v + b, z0 - .04 - b, z0 + .04 + b, light if v > 0 else dark)          # 段の境の水平材
            k.cap(-U, U, v - b, v + b, z0 + .04 + b)
        for u in (-U, U):
            k.box(u - b, u + b, -V, V, z0 - .02 - b, z0 + .02 + b, light if u > 0 else dark)
            k.cap(u - b, u + b, -V, V, z0 + .02 + b)
        for a in (1, -1):                                                                             # 手前の 2 面の筋交い
            k.bar((-U * a, V + .06 * a, z0 + .2), (U * a, V + .06 * a, z1 - .1), (0, 1, 0), .10, .25, thin)
            k.bar((U + .06 * a, -V * a, z0 + .2), (U + .06 * a, V * a, z1 - .1), (1, 0, 0), .10, .25, thin)
        k.bar((-U, -V, z0 + .2), (U, -V, z1 - .1), (0, 1, 0), .10, .20, dark)                         # 奥の 2 面は 1 本ずつ
        k.bar((-U, -V, z0 + .2), (-U, V, z1 - .1), (1, 0, 0), .10, .20, dark)


def build(variant):
    part, ax, rust, *snow = variant.split("_")
    bpy.context.scene.cycles.seed = 0
    {"under": under, "pier": pier}[part](Kit(ax == "ns", RUSTS[rust], SNOW_LEVELS[part] if snow else 0))
