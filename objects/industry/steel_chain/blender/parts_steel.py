"""鉄鋼の産業（#1185）の Blender モデルが共有する部品: 高炉・熱風炉・鋳床・建屋・煙突・クレーン・コンベヤー・鉱石の山・段のある地形・鋼材・線路・重機。MIT License。

本番の部品（objects/industry/oil_chain/blender/parts_oil.py の Kit・管・塔・手すり、wood_chain/blender/parts_furniture.py の窓・木・車・地面、
objects/industry/blender/parts_coal.py の山と塊）を読むだけで、変えない。座標は「ゲームの座標」（x = 画面の右下、y = 画面の左下、z = 上。m）。
敷地の北の角が (0, 0)、地面の上面は Z0。材質は手続きだけ（写真・質感の画像は使わない）。会社・商標の印は入れない。
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "oil_chain", "blender"))
sys.path.insert(0, HERE)
import parts_oil as O  # noqa: E402
from parts_oil import F, Z0, rad  # noqa: E402
import parts_coal as C  # noqa: E402
from parts_industry import SNOW_GROUND, _lin, bmat, light_mat, mat, site  # noqa: E402,F401
import parts_industrial as I  # noqa: E402
from parts import SNOW_COLOR, mesh_obj  # noqa: E402
from common import G  # noqa: E402

TAU = 2 * math.pi
_TURN = {"x": "y", "y": "x", "+x": "+y", "+y": "+x", "-x": "-y", "-y": "-x"}


class Kit(O.Kit):
    """parts_oil の Kit に、x と y を入れ替えて置く仕組みを足した物（swap = True。画面では左右が裏返る。光の向きは変わらない）"""
    swap = False

    def convex(self, mt, pts, faces):
        super().convex(mt, [(p[1], p[0], p[2]) for p in pts] if Kit.swap else pts, faces)

    def _raw(self, mt, pts, faces):
        if Kit.swap:
            pts, faces = [(p[1], p[0], p[2]) for p in pts], [tuple(reversed(f)) for f in faces]
        super()._raw(mt, pts, faces)

    def sheet(self, axis, *a, **kw):
        super().sheet(_TURN[axis] if Kit.swap else axis, *a, **kw)


def plate(name, axis, *a, **kw):
    return I.plate(name, _TURN[axis] if Kit.swap else axis, *a, **kw)


def roof_sheet(name, axis, *a, **kw):
    return I.roof_sheet(name, _TURN[axis] if Kit.swap else axis, *a, **kw)


def wall_sheet(name, P, side, *a, **kw):
    return I.wall_sheet(name, P, _TURN[side] if Kit.swap else side, *a, **kw)


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def smooth(e0, e1, v):
    t = max(0.0, min(1.0, (v - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def nz(x, y, z=0.0):
    return noise.noise(Vector((x, y, z)))


# ---------- 材質の上に重ねる使い込みの濃淡 ----------
# ゲームの色は 8 段きざみなので、±5% のむらは 1 色に落ちて消える。1 枚の板・1 回の打ち継ぎの単位（幅 1m = 7px より大きい）で 1〜2 段変える。
class Wear:
    """材質 m の基本色に、濃淡と汚れを順に重ねる。座標は敷地（親 P）の x・y・z（ゲームの座標。m）"""

    def __init__(self, m, P):
        self.N, self.L = m.node_tree.nodes, m.node_tree.links
        self.b = next(n for n in self.N if n.type == "BSDF_PRINCIPLED")
        lk = next(q for q in self.L if q.to_socket == self.b.inputs["Base Color"])
        self.cur = lk.from_socket
        self.L.remove(lk)
        tc = self.N.new("ShaderNodeTexCoord")
        tc.object = P
        sep = self.N.new("ShaderNodeSeparateXYZ")
        self.L.new(tc.outputs["Object"], sep.inputs[0])
        self.x, self.y, self.z = sep.outputs["X"], self.op("MULTIPLY", sep.outputs["Y"], -1.0), sep.outputs["Z"]

    def _in(self, sock, v):
        if isinstance(v, (int, float)):
            sock.default_value = v
        else:
            self.L.new(v, sock)

    def op(self, kind, *a):
        n = self.N.new("ShaderNodeMath")
        n.operation = kind
        for i, v in enumerate(a):
            self._in(n.inputs[i], v)
        return n.outputs[0]

    def ramp(self, v, f0, f1, t0=0.0, t1=1.0):
        """v の f0〜f1 を t0〜t1 に（外は端の値）"""
        n = self.N.new("ShaderNodeMapRange")
        n.clamp = True
        for key, q in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)):
            n.inputs[key].default_value = q
        self.L.new(v, n.inputs["Value"])
        return n.outputs[0]

    def vec(self, u, v, w=0.0):
        n = self.N.new("ShaderNodeCombineXYZ")
        for i, q in enumerate((u, v, w)):
            self._in(n.inputs[i], q)
        return n.outputs[0]

    def noise(self, su, sv, u=None, v=None, detail=3, seed=0.0):
        """むら（0.3〜0.7 あたりの値）。su・sv は u・v の向きの細かさ（1/m）"""
        n = self.N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 1.0
        n.inputs["Detail"].default_value = detail
        self.L.new(self.vec(self.op("MULTIPLY", self.x if u is None else u, su), self.op("MULTIPLY", self.y if v is None else v, sv), seed), n.inputs["Vector"])
        return n.outputs["Fac"]

    def cell(self, u, v, w, h, seed=0.0, shift=0.0):
        """幅 w・奥行き h の升ごとの乱数（0〜1）。shift = 列ごとに段をずらす量（0〜1）"""
        cu = self.op("FLOOR", self.op("DIVIDE", u, w))
        r = self.op("DIVIDE", v, h)
        if shift:
            r = self.op("ADD", r, self.op("MULTIPLY", cu, shift))
        n = self.N.new("ShaderNodeTexWhiteNoise")
        n.noise_dimensions = "3D"
        self.L.new(self.vec(cu, self.op("FLOOR", r), seed), n.inputs["Vector"])
        return n.outputs["Value"]

    def edge(self, v, h):
        """h m ごとの線からの距離（m）"""
        return self.op("MULTIPLY", self.op("PINGPONG", self.op("DIVIDE", v, h), 0.5), h)

    def mul(self, k):
        c = self.N.new("ShaderNodeCombineColor")
        for i in range(3):
            self._in(c.inputs[i], k)
        n = self.N.new("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", "MULTIPLY"
        n.inputs["Factor"].default_value = 1.0
        self.L.new(self.cur, n.inputs["A"])
        self.L.new(c.outputs[0], n.inputs["B"])
        self.cur = n.outputs["Result"]
        return self

    def blend(self, color, f):
        n = self.N.new("ShaderNodeMix")
        n.data_type = "RGBA"
        self._in(n.inputs["Factor"], f)
        self.L.new(self.cur, n.inputs["A"])
        n.inputs["B"].default_value = (*color, 1)
        self.cur = n.outputs["Result"]
        return self

    def done(self):
        self.L.new(self.cur, self.b.inputs["Base Color"])


def tracks(w, lines, color, amt, seed=0.0):
    """車の通り道の 2 本の筋。lines = (走る向き "x"・"y", 中心, 始め, 終わり)"""
    for i, (axis, c, a0, a1) in enumerate(lines):
        u, v = (w.x, w.y) if axis == "x" else (w.y, w.x)
        wob = w.op("MULTIPLY", w.op("SUBTRACT", w.noise(0.09, 0.0, u, v, 1, seed + i), 0.5), 1.8)
        d = w.op("ABSOLUTE", w.op("SUBTRACT", w.op("ABSOLUTE", w.op("SUBTRACT", w.op("ADD", v, wob), c)), 0.92))
        ends = w.op("MULTIPLY", w.ramp(u, a0, a0 + 3.0), w.ramp(u, a1 - 3.0, a1, 1.0, 0.0))
        f = w.op("MULTIPLY", w.op("MULTIPLY", w.ramp(d, 0.18, 0.46, 1.0, 0.0), ends), w.ramp(w.noise(0.35, 0.8, u, v, 3, seed + 9 + i), 0.36, 0.60, 0.25, amt))
        w.blend(color, f)


def worn_paving(m, P, panel=None, var=0.10, oil=0.55, oil_color=(0.075, 0.066, 0.058), crack=0.22, dust=0.0, dust_color=(0.42, 0.38, 0.31), lines=(), mottle=0.10):
    """舗装の使い込み: 打ち継ぎの板ごとの明るさ（1 割は打ち直した明るい板）・目地にたまる土・ひび・油の染み・車の通り道・砂ぼこり"""
    w = Wear(m, P)
    if panel:
        r = w.cell(w.x, w.y, *panel, seed=3.0)
        w.mul(w.ramp(r, 0.0, 0.88, 1 - var, 1 + var * 0.6))
        w.mul(w.ramp(r, 0.90, 0.905, 1.0, 1 + var * 1.1))
        near = w.op("MINIMUM", w.edge(w.x, panel[0]), w.edge(w.y, panel[1]))
        w.mul(w.op("SUBTRACT", 1.0, w.op("MULTIPLY", w.ramp(near, 0.1, 0.9, 0.16, 0.0), w.ramp(w.noise(0.3, 0.3, seed=5.0), 0.40, 0.60))))
    w.mul(w.ramp(w.noise(0.55, 0.55, detail=5, seed=1.0), 0.32, 0.68, 1 - mottle, 1 + mottle))
    if dust:
        w.blend(dust_color, w.ramp(w.noise(0.12, 0.12, detail=5, seed=11.0), 0.50, 0.68, 0.0, dust))
    if crack:
        n = w.N.new("ShaderNodeTexVoronoi")
        n.feature = "DISTANCE_TO_EDGE"
        n.inputs["Scale"].default_value = 1.0
        wx, wy = (w.op("ADD", w.op("MULTIPLY", c, 0.17), w.op("MULTIPLY", w.noise(0.5, 0.5, detail=4, seed=s), 0.45)) for c, s in ((w.x, 21.0), (w.y, 23.0)))
        w.L.new(w.vec(wx, wy), n.inputs["Vector"])
        w.mul(w.op("SUBTRACT", 1.0, w.op("MULTIPLY", w.ramp(n.outputs["Distance"], 0.008, 0.026, crack, 0.0), w.ramp(w.noise(0.10, 0.10, seed=25.0), 0.48, 0.54))))
    tracks(w, lines, oil_color, 0.42, 40.0)
    if oil:
        w.blend(oil_color, w.ramp(w.noise(0.42, 0.42, detail=3, seed=31.0), 0.62, 0.72, 0.0, oil))
    w.done()
    return m


def worn_soil(m, P, lines=(), wet=(0.150, 0.085, 0.055), pale=(0.42, 0.31, 0.21), amt=0.45):
    """土の地面: 乾いた明るい所・湿った暗い所・小石のざらつき・わだち"""
    w = Wear(m, P)
    w.mul(w.ramp(w.noise(0.8, 0.8, detail=6, seed=1.0), 0.32, 0.68, 0.86, 1.14))
    w.blend(pale, w.ramp(w.noise(0.16, 0.16, detail=5, seed=7.0), 0.52, 0.68, 0.0, amt))
    w.blend(wet, w.ramp(w.noise(0.14, 0.14, detail=5, seed=17.0), 0.55, 0.70, 0.0, amt))
    w.mul(w.ramp(w.noise(2.6, 2.6, detail=2, seed=27.0), 0.62, 0.70, 1.0, 1.22))
    tracks(w, lines, wet, 0.60, 40.0)
    w.done()
    return m


def worn_roof(m, P, axis, sheet=1.9, lap=3.7, var=0.10, rust=(0.155, 0.078, 0.048), rusty=0.45, soot=0.22, patch=0.35):
    """屋根の板: 1 枚ごとの色あせ・重ね目の段・張り替えた明るい板と錆びた板・棟から軒へ流れる汚れ。axis = 棟の向き"""
    w = Wear(m, P)
    u, v = (w.x, w.y) if axis == "x" else (w.y, w.x)
    r = w.cell(u, v, sheet, lap, 3.0)
    w.mul(w.ramp(r, 0.0, 1.0, 1 - var, 1 + var))
    r2 = w.cell(u, v, sheet, lap, 8.0)
    w.mul(w.ramp(r2, 0.94, 0.945, 1.0, 1 + patch))
    w.blend(rust, w.op("MULTIPLY", w.ramp(r2, 0.10, 0.0, 0.0, 1.0), rusty))
    w.mul(w.ramp(w.edge(v, lap), 0.08, 0.24, 0.76, 1.0))                                      # 重ね目の影
    w.mul(w.ramp(w.noise(0.85, 0.07, u, v, 3, 5.0), 0.46, 0.68, 1.0, 1 - soot))                 # 流れた汚れ
    w.blend(rust, w.ramp(w.noise(0.22, 0.10, u, v, 5, 15.0), 0.56, 0.72, 0.0, rusty))
    w.done()
    return m


def worn_wall(m, P, sheet=1.9, lap=2.7, var=0.09, rust=(0.190, 0.095, 0.058), rusty=0.40, seam=0.82, soot=0.16):
    """外壁の板: 1 枚ごとの色あせ・横の継ぎ目・継ぎ目から下がる錆の筋。u = x + y なので、2 つの壁の面のどちらでも縦の板に並ぶ"""
    w = Wear(m, P)
    u = w.op("ADD", w.x, w.y)
    w.mul(w.ramp(w.cell(u, w.z, sheet, lap, 3.0), 0.0, 1.0, 1 - var, 1 + var))
    w.mul(w.ramp(w.edge(w.op("SUBTRACT", w.z, 0.5), lap), 0.07, 0.20, seam, 1.0))
    w.mul(w.ramp(w.noise(0.9, 0.12, u, w.z, 3, 5.0), 0.48, 0.70, 1.0, 1 - soot))
    w.blend(rust, w.op("MULTIPLY", w.ramp(w.noise(1.5, 0.16, u, w.z, 3, 9.0), 0.55, 0.70, 0.0, rusty), w.ramp(w.noise(0.12, 0.12, u, w.z, 2, 13.0), 0.44, 0.58)))
    w.done()
    return m


def worn_brick(m, P, var=0.09):
    """れんが: 数段ずつの焼き色の違いと、雨の当たる所のくすみ"""
    w = Wear(m, P)
    u = w.op("ADD", w.x, w.y)
    w.mul(w.ramp(w.cell(u, w.z, 0.62, 0.36, 3.0, 0.5), 0.0, 1.0, 1 - var, 1 + var))
    w.mul(w.ramp(w.noise(0.32, 0.22, u, w.z, 4, 5.0), 0.36, 0.64, 1.08, 0.86))
    w.done()
    return m


def worn_tile(m, P, axis, var=0.13):
    """瓦: 列の段の影・1 枚ごとの焼き色・苔と煤のくすみ"""
    w = Wear(m, P)
    u, v = (w.x, w.y) if axis == "x" else (w.y, w.x)
    w.mul(w.ramp(w.cell(u, v, 0.6, 0.85, 3.0, 0.5), 0.0, 1.0, 1 - var, 1 + var))
    w.mul(w.ramp(w.edge(v, 0.85), 0.05, 0.20, 0.84, 1.0))
    w.mul(w.ramp(w.noise(0.35, 0.10, u, v, 4, 5.0), 0.42, 0.66, 1.05, 0.80))
    w.blend((0.135, 0.120, 0.070), w.ramp(w.noise(0.22, 0.22, u, v, 5, 15.0), 0.57, 0.72, 0.0, 0.45))
    w.done()
    return m


def worn_flat(m, P):
    """平らな屋根の防水の面: 1m 幅の敷き並べと、水のたまった跡"""
    w = Wear(m, P)
    w.mul(w.ramp(w.cell(w.x, w.y, 1.3, 6.0, 3.0, 0.4), 0.0, 1.0, 0.90, 1.12))
    w.mul(w.ramp(w.edge(w.x, 1.3), 0.05, 0.16, 0.84, 1.0))
    w.blend((0.215, 0.205, 0.185), w.ramp(w.noise(0.28, 0.28, detail=4, seed=7.0), 0.52, 0.64, 0.0, 0.5))
    w.done()
    return m


def trodden_snow(m, name, P, lines, slush=(0.42, 0.41, 0.40)):
    """冬の敷地: 雪の地面の写しに、車の通った筋と踏まれて薄くなった所を入れる（材質は辞書の name を替える）"""
    c = m[name].copy()
    w = Wear(c, P)
    w.mul(w.ramp(w.noise(0.16, 0.16, detail=5, seed=7.0), 0.40, 0.66, 1.03, 0.88))
    tracks(w, lines, slush, 0.75, 40.0)
    w.done()
    m[name] = c


# ---------- 材質 ----------
ORE = (0.235, 0.075, 0.036)          # 赤茶の鉱石
ORE_HI = (0.36, 0.135, 0.062)
ORE_DK = (0.120, 0.040, 0.026)


def steel_mats(P):
    """石油・家具の材質に、鉄鋼の設備・鉱石・鋼材の材質を足した辞書"""
    m = O.oil_mats(P)

    def add(key, color, **kw):
        m[key] = bmat("st_" + key, color, P, **kw)
    # 鉱石・石炭
    add("ore", ORE, rough=0.95, spec=0.08, noise=(1.1, 0.22), noise2=(0.35, 0.12, 0.35, 0.65), bump=(5, 0.9))
    add("ore_lump", ORE_HI, rough=0.95, spec=0.08, noise=(2.0, 0.2))
    add("ore_dark", ORE_DK, rough=0.95, spec=0.08, noise=(2.0, 0.2))
    m.update(C.coal_materials("st_", P))
    add("lime", (0.50, 0.475, 0.42), rough=0.95, spec=0.1, noise=(1.3, 0.12), bump=(5, 0.7))
    # 高炉・熱風炉
    add("shell", (0.200, 0.120, 0.098), rough=0.62, spec=0.3, noise=(0.9, 0.10), noise2=(0.4, 0.09, 0.35, 0.65), streak=(1.1, 0.28, True))
    add("shell_hi", (0.300, 0.190, 0.150), rough=0.6, spec=0.3, noise=(1.2, 0.08))
    add("shell_dk", (0.085, 0.062, 0.058), rough=0.7, spec=0.25, noise=(1.2, 0.08))
    add("stove", (0.40, 0.405, 0.40), rough=0.5, metal=0.15, spec=0.4, noise=(0.9, 0.05), streak=(1.0, 0.18, True), grime=(0.2, 0.2, 3.0))
    add("stove_dome", (0.47, 0.475, 0.47), rough=0.5, metal=0.15, spec=0.4, noise=(0.9, 0.05))
    add("gas", (0.355, 0.300, 0.265), rough=0.55, metal=0.1, spec=0.35, noise=(1.0, 0.07), streak=(1.0, 0.16, True))      # 炉の頂のガスの太い管
    add("truss", (0.255, 0.115, 0.075), rough=0.65, spec=0.25, noise=(1.5, 0.08))                                          # 錆止めの赤茶の鉄骨
    # 建屋
    add("clad_g", (0.235, 0.275, 0.270), rough=0.6, spec=0.28, noise=(0.8, 0.06), noise2=(0.25, 0.05, 0.35, 0.65), streak=(1.0, 0.16, True), grime=(0.18, 0.2, 2.6))
    add("clad_b", (0.215, 0.290, 0.345), rough=0.55, spec=0.3, noise=(0.8, 0.05), noise2=(0.25, 0.05, 0.35, 0.65), streak=(1.0, 0.13, True), grime=(0.15, 0.2, 2.6))
    add("clad_w", (0.520, 0.530, 0.515), rough=0.55, spec=0.3, noise=(0.8, 0.04), streak=(1.0, 0.13, True), grime=(0.15, 0.2, 2.6))
    add("roof_s", (0.165, 0.168, 0.172), rough=0.65, spec=0.26, noise=(0.7, 0.08), noise2=(0.16, 0.12, 0.35, 0.65))
    add("roof_r", (0.205, 0.138, 0.112), rough=0.72, spec=0.2, noise=(0.7, 0.10), noise2=(0.16, 0.14, 0.35, 0.65))           # 粉じんで赤茶けた屋根
    add("roof_b", (0.170, 0.215, 0.250), rough=0.55, spec=0.3, noise=(0.7, 0.06), noise2=(0.16, 0.08, 0.35, 0.65))
    add("stackbrick", (0.36, 0.165, 0.110), rough=0.9, spec=0.12, noise=(1.8, 0.08), streak=(1.2, 0.22, True), bump=(40, 0.2))
    add("soot", (0.050, 0.044, 0.042), rough=0.9, spec=0.1)
    add("crane", (0.60, 0.385, 0.060), rough=0.5, spec=0.35, noise=(1.2, 0.05), streak=(1.2, 0.10, True))
    add("crane_dk", (0.30, 0.185, 0.045), rough=0.55, spec=0.3)
    # 鋼材: 冷えた黒皮・圧延の青みの灰・切り口の明るい面・錆の浮いた鉄筋
    add("coil", (0.300, 0.320, 0.345), rough=0.36, metal=0.45, spec=0.5, noise=(1.8, 0.05))
    add("coil_edge", (0.44, 0.455, 0.475), rough=0.4, metal=0.35, spec=0.5)
    add("beam", (0.165, 0.178, 0.200), rough=0.65, spec=0.28, noise=(1.6, 0.09))
    add("beam_hi", (0.270, 0.285, 0.310), rough=0.62, spec=0.28, noise=(1.6, 0.07))
    add("sheet", (0.415, 0.435, 0.455), rough=0.38, metal=0.35, spec=0.5, noise=(1.2, 0.05))
    add("sheet_dk", (0.200, 0.212, 0.228), rough=0.45, metal=0.3, spec=0.4)
    add("rebar", (0.260, 0.125, 0.075), rough=0.75, spec=0.2, noise=(2.0, 0.10))
    add("tubes", (0.350, 0.370, 0.385), rough=0.4, metal=0.35, spec=0.45, noise=(1.4, 0.05))
    add("slab", (0.150, 0.130, 0.125), rough=0.7, spec=0.25, noise=(1.2, 0.10))
    # 線路・車
    add("rail_s", (0.33, 0.29, 0.265), rough=0.42, metal=0.45, spec=0.4)
    add("tie", (0.115, 0.082, 0.060), rough=0.92, spec=0.1, noise=(2.6, 0.14))
    add("ballast", (0.165, 0.145, 0.130), rough=0.96, spec=0.1, noise=(4.0, 0.16), bump=(20, 0.5))
    add("wagon", (0.150, 0.125, 0.115), rough=0.6, spec=0.3, noise=(1.5, 0.08))
    add("loco", (0.105, 0.205, 0.150), rough=0.45, spec=0.4, noise=(1.2, 0.04))
    add("hauler", (0.62, 0.385, 0.055), rough=0.5, spec=0.35, noise=(1.2, 0.05), grime=(0.35, 0.2, 2.2))
    add("hauler_dk", (0.36, 0.215, 0.045), rough=0.55, spec=0.3)
    add("ladle", (0.105, 0.088, 0.082), rough=0.75, spec=0.2, noise=(1.4, 0.1))
    add("water", (0.060, 0.110, 0.105), rough=0.12, spec=0.6)
    for key in ("roof_s", "roof_r"):                       # 屋根の板は棟の向きごとに写しを作る（ridge_roof・slope_mat が選ぶ）
        for axis in "xy":
            m[f"{key}_{axis}"] = worn_roof(m[key].copy(), P, axis, **({"rusty": 0.55} if key == "roof_r" else {"rusty": 0.30, "rust": (0.120, 0.108, 0.096)}))
    for key in ("clad_g", "clad_b", "clad_w"):
        worn_wall(m[key], P)
    worn_brick(m["brick"], P)
    worn_brick(m["stackbrick"], P, 0.07)
    worn_flat(m["roof"], P)
    worn_paving(m["concrete"], P, oil=0.40, crack=0.0, mottle=0.12)
    m["molten"] = light_mat(mat("st_molten", (1.0, 0.30, 0.05), rough=0.5, emit=((1.0, 0.27, 0.035), 1.15)), "molten")
    m["ember"] = light_mat(mat("st_ember", (0.075, 0.030, 0.022), rough=0.85, emit=((1.0, 0.13, 0.02), 0.022)), "ember")
    return m


SNOWED = tuple((k, a) for k, a in (("shell", 0.7), ("shell_hi", 0.8), ("stove_dome", 0.92), ("gas", 0.85), ("truss", 0.7), ("crane", 0.8), ("coil", 0.85), ("coil_edge", 0.7), ("beam", 0.85),
                                   ("beam_hi", 0.85), ("sheet", 0.9), ("rebar", 0.85), ("tubes", 0.85), ("slab", 0.8), ("tie", 0.8), ("wagon", 0.85), ("loco", 0.9), ("hauler", 0.85),
                                   ("hauler_dk", 0.8), ("stackbrick", 0.6), ("ladle", 0.5), ("shell_dk", 0.6)))


def winter(P, m, ground):
    """冬の材質。鉱石・石炭・石灰の山は、数 m の斑で雪を載せて元の色を残す"""
    O.winter(P, m, ground)
    for key, amt in SNOWED:
        F.snowy(m[key], P, amt)
    C.coal_snow(m, P)
    C.snowy(m["ore"], P, 0.88, 0.40, 0.72, scale=0.34, bare=1.0, band=(0.47, 0.60))
    C.snowy(m["lime"], P, 0.88, 0.40, 0.72, scale=0.34, bare=0.8, band=(0.44, 0.58))
    m["ballast"] = m["soil"]


# ---------- 段のある地形（露天掘り） ----------
def rock_mat(P, name="st_rock"):
    """地形の材質。色は頂点の色（col）。細かいむらと凹凸を足す"""
    m = bmat(name, (1, 1, 1), P, rough=0.95, spec=0.08, noise=(1.7, 0.10), bump=(6, 0.7))
    N, L = m.node_tree.nodes, m.node_tree.links
    rgb = next(n for n in N if n.type == "RGB")
    att = N.new("ShaderNodeAttribute")
    att.attribute_name = "col"
    for lk in list(rgb.outputs[0].links):
        L.new(att.outputs["Color"], lk.to_socket)
    return m


def terrain(P, hfn, cfn, x0, x1, y0, y1, step, name="terrain"):
    """高さの関数 hfn(x, y)（Z0 からの高さ。負で掘り下げ）と色の関数 cfn(x, y, h, 面の傾き 0〜1) の地形。縁は z = 0 まで下ろす"""
    nx, ny = round((x1 - x0) / step), round((y1 - y0) / step)
    xs, ys = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)], [y0 + (y1 - y0) * j / ny for j in range(ny + 1)]
    H = [[hfn(x, y) for x in xs] for y in ys]
    vs = [G(x, y, Z0 + H[j][i]) for j, y in enumerate(ys) for i, x in enumerate(xs)]
    fs, cs = [], []
    w = nx + 1
    for j in range(ny + 1):
        for i in range(nx + 1):
            i0, i1, j0, j1 = max(0, i - 1), min(nx, i + 1), max(0, j - 1), min(ny, j + 1)
            s = math.hypot((H[j][i1] - H[j][i0]) / (i1 - i0), (H[j1][i] - H[j0][i]) / (j1 - j0)) / step
            cs.append(cfn(xs[i], ys[j], H[j][i], s / math.hypot(1, s)))
    for j in range(ny):
        for i in range(nx):
            a = j * w + i
            fs.append((a, a + w, a + w + 1, a + 1))
    rim = [j * w + nx for j in range(ny + 1)], [ny * w + i for i in range(nx + 1)]
    for line in rim:                                  # 手前の 2 辺を地面まで閉じる
        base = len(vs)
        vs += [(vs[i][0], vs[i][1], 0.0) for i in line]
        for q in range(len(line) - 1):
            fs.append((line[q], line[q + 1], base + q + 1, base + q))
        cs += [(0.16, 0.12, 0.09)] * len(line)
    o = mesh_obj(name, vs, fs, rock_mat(P), P)
    att = o.data.attributes.new("col", "FLOAT_COLOR", "POINT")
    for i, c in enumerate(cs):
        att.data[i].color = (*c, 1)
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=rad(50))
    return o


def strata(x, y, z):
    """掘った壁の色。赤い鉱石の層と、くすんだ岩の層が、少しうねって重なる"""
    t = z * 0.62 + 0.9 * nz(x * 0.05, y * 0.05, 3.0) + 0.35 * nz(x * 0.3, y * 0.3, 7.0)
    c = mix(ORE, ORE_HI, 0.5 + 0.5 * math.sin(t * TAU * 0.55))
    c = mix(c, (0.285, 0.190, 0.130), 0.75 * smooth(0.45, 0.9, math.sin(t * TAU * 0.27 + 1.3)))
    k = 1 + 0.45 * nz(x * 0.9, y * 0.9, z * 0.7)
    return tuple(v * k for v in c)


def pile(P, k, key, cx, cy, rx, ry, h, seed, lump=("ore_lump", "ore_dark"), step=0.5, ridge=0.0, n=(110, 130)):
    """円すい（ridge > 0 なら x の向きに尾根が ridge m 続く）の山と、裾・斜面の塊。ry は y の向きの半径"""
    def fn(x, y):
        u = max(0.0, abs(x - cx) - ridge / 2) / rx
        v = (y - cy) / ry
        r = math.hypot(u, v)
        a = math.atan2(v, u + 1e-6)
        r *= 1 + 0.07 * nz(math.cos(a) * 1.6 + seed, math.sin(a) * 1.6) + 0.03 * nz(x * 0.4, y * 0.4, seed)
        top = 1 - 0.10 * smooth(0.22, 0.0, r)
        return h * (1 - r) * top + 0.22 * nz(x * 0.9 + seed, y * 0.9) + (0.12 * h * nz(x * 0.13, seed * 1.7) if ridge else 0)
    x0, x1, y0, y1 = cx - rx - ridge / 2 - 1.5, cx + rx + ridge / 2 + 1.5, cy - ry - 1.5, cy + ry + 1.5
    if Kit.swap:
        base, x0, x1, y0, y1 = fn, y0, y1, x0, x1

        def fn(x, y):
            return base(y, x)
    C.coal_heap(P, f"pile{seed}", fn, x0, x1, y0, y1, Z0, step, k.m[key])
    rnd = random.Random(seed)
    if lump:
        foot = C.foot_points(rnd, fn, x0, x1, y0, y1, Z0, n[0])
        face = C.face_points(rnd, fn, x0, x1, y0, y1, Z0, n[1])
        C.coal_lumps(P, foot[::2] if "snow" in k.m else foot, k.m[lump[0]], seed + 1, 0.16, 0.38)
        C.coal_lumps(P, face[::2], k.m[lump[0]], seed + 2, 0.18, 0.40)
        C.coal_lumps(P, face[1::2], k.m[lump[1]], seed + 3, 0.18, 0.40)
    return fn


# ---------- 高炉 ----------
def ring(k, mt, x, y, z, R, r, n=36, seg=10):
    """水平の輪の管（環状管）"""
    k.lathe(mt, (x, y, z), [(R + r * math.cos(TAU * i / seg), r * math.sin(TAU * i / seg)) for i in range(seg + 1)], n=n)


def deck_ring(k, x, y, z, r0, r1, a0=-45, a1=135, gap=2.4, mt="deck"):
    """胴のまわりの輪の足場（見える側だけ手すり）"""
    k.arc(mt, x, y, r0, r1, z - 0.2, z, 0, 360, 20)
    n = max(3, round(abs(a1 - a0) / 22))
    O.rail(k, [(x + (r1 - 0.07) * math.cos(rad(a0 + (a1 - a0) * i / n)), y + (r1 - 0.07) * math.sin(rad(a0 + (a1 - a0) * i / n)), z) for i in range(n + 1)], gap=gap)


def furnace(k, x, y, s=1.0, down=None, skip=None, seed=1):
    """高炉 1 基。s = 1 で頂の弁まで約 36m。down = (x, y, z)（除塵器の頭。太い下降管を渡す）、skip = 巻き上げの橋の足元までの距離（−x の向き）"""
    def z(v):
        return Z0 + s * v
    L = k.lathe
    c = (x, y, 0)
    L("concrete", c, ((s * 6.0, Z0), (s * 6.0, z(1.2)), (s * 5.2, z(1.4)), (0, z(1.4))), n=36)
    # 炉床（冷却の帯）・朝顔・炉腹・炉胸
    prof = [(3.9, 1.4), (3.9, 6.4), (4.7, 9.6), (4.7, 11.0), (2.85, 23.4), (2.85, 25.2)]
    L("shell_dk", c, [(s * r, z(h)) for r, h in prof[:2]], n=40)
    L("shell", c, [(s * r, z(h)) for r, h in prof[1:]], n=40)
    for h in (2.4, 3.6, 4.8, 6.0):
        L("shell_hi", c, ((s * 3.9, z(h - 0.14)), (s * 4.05, z(h - 0.1)), (s * 4.05, z(h + 0.1)), (s * 3.9, z(h + 0.14))), n=40)
    h = 12.6
    while h < 23:
        r = 4.7 + (2.85 - 4.7) * (h - 11.0) / 12.4
        L("shell_hi", c, ((s * r, z(h - 0.13)), (s * (r + 0.13), z(h - 0.1)), (s * (r + 0.11), z(h + 0.1)), (s * (r - 0.03), z(h + 0.13))), n=40)
        h += 1.55
    # 羽口へ熱風を配る輪の管と、下りる短い管
    ring(k, "gas", x, y, z(8.1), s * 5.75, s * 0.55)
    for i in range(14):
        a = TAU * (i + 0.5) / 14
        ca, sa = math.cos(a), math.sin(a)
        k.tube("stove", ((x + s * 5.4 * ca, y + s * 5.4 * sa, z(7.8)), (x + s * 5.0 * ca, y + s * 5.0 * sa, z(5.6)), (x + s * 3.9 * ca, y + s * 3.9 * sa, z(5.2))), s * 0.2, 8)
    # 支えの柱 8 本と受けの輪
    L("truss", c, ((s * 4.7, z(10.6)), (s * 6.1, z(10.6)), (s * 6.1, z(11.3)), (s * 4.6, z(11.3))), n=36)
    for i in range(8):
        a = TAU * (i + 0.5) / 8
        px, py = x + s * 5.9 * math.cos(a), y + s * 5.9 * math.sin(a)
        k.rod("truss", px, py, z(1.2), z(10.7), s * 0.34, n=12)
    # 足場 4 段
    for h, r in ((11.35, 4.65), (15.6, 4.02), (19.8, 3.4)):
        deck_ring(k, x, y, z(h), s * (r - 0.2), s * (r + 1.55), -70, 160)
    # 頂の四角い床と、装入装置（ホッパーと鐘）
    q = s * 4.1
    k.box("deck", x - q, x + q, y - q, y + q, z(24.0), z(24.3))
    k.box("truss", x - q - 0.1, x + q + 0.1, y - q - 0.1, y + q + 0.1, z(23.55), z(24.0))
    O.rail(k, [(x - q, y + q, z(24.3)), (x + q, y + q, z(24.3)), (x + q, y - q, z(24.3))], gap=2.0)
    L("shell_hi", c, [(s * r, z(h)) for r, h in ((2.6, 24.3), (2.6, 26.0), (1.5, 27.4), (1.5, 28.0), (2.1, 28.6), (2.1, 29.8), (1.9, 29.8), (0.6, 28.7), (0, 28.7))], n=28)
    # ガスの上昇管 4 本 → 2 本に合わせ → 太い下降管。頂の逃がし弁
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.tube("gas", ((x + s * 1.9 * sx, y + s * 1.9 * sy, z(24.2)), (x + s * 2.9 * sx, y + s * 2.6 * sy, z(26.4)), (x + s * 2.9 * sx, y + s * 2.2 * sy, z(30.6)), (x + s * 2.9 * sx, y, z(32.4))), s * 0.62, 14)
    k.tube("gas", ((x - s * 2.9, y, z(32.2)), (x + s * 2.9, y, z(32.2))), s * 0.78, 16)
    for sx in (-1, 1):
        k.rod("gas", x + s * 2.9 * sx, y, z(32.2), z(35.0), s * 0.5, n=14)
        k.lathe("shell_dk", (x + s * 2.9 * sx, y, 0), ((s * 0.5, z(35.0)), (s * 0.85, z(35.1)), (s * 0.85, z(35.5)), (0, z(35.7))), n=14)
    k.box("deck", x - s * 4.0, x + s * 4.0, y - s * 1.3, y + s * 1.3, z(33.3), z(33.5))
    O.rail(k, [(x - s * 4.0, y + s * 1.25, z(33.5)), (x + s * 4.0, y + s * 1.25, z(33.5)), (x + s * 4.0, y - s * 1.25, z(33.5))], gap=2.6)
    for sx in (-1, 1):                       # 床から上の台を支える柱
        for sy in (-1, 1):
            k.bar("truss", (x + s * 3.7 * sx, y + s * 3.6 * sy, z(24.3)), (x + s * 3.7 * sx, y + s * 1.1 * sy, z(33.3)), s * 0.34)
    if down:
        k.tube("gas", ((x + s * 2.9, y, z(32.2)), (x + s * 4.6, y + 0.02, z(31.9)), (down[0], down[1], down[2] + 1.4), (down[0], down[1], down[2] - 0.2)), s * 0.95, 18, bend=s * 2.6)
    if skip:
        skip_bridge(k, x - s * 2.3, y, z(28.6), x - skip, s)
    O.beacon(k, x + s * 3.95, y + s * 1.3, z(33.7), 0.17)
    for a, h, r in ((62, 11.0, 6.35), (20, 15.3, 5.7), (75, 19.5, 5.05), (30, 11.0, 6.35)):
        O.lamp(k, x + s * r * math.cos(rad(a)), y + s * r * math.sin(rad(a)), z(h), 0.10)


def skip_bridge(k, xt, y, zt, xb, s=1.0, w=2.5):
    """鉱石を巻き上げる斜めの橋（格子の桁 2 枚・床・中ほどの支え・小さな運搬の箱）"""
    a, b = Vector((xb, y, Z0 + 0.6)), Vector((xt, y, zt))
    d = b - a
    up = Vector((-d.z, 0, d.x)).normalized() * 2.0
    n = max(5, round(d.length / 3.0))
    for sy in (-w / 2, w / 2):
        o = Vector((0, sy, 0))
        k.bar("truss", a + o, b + o, 0.3, 0.42)
        k.bar("truss", a + o + up, b + o + up, 0.26, 0.32)
        for i in range(n + 1):
            p = a + d * (i / n) + o
            k.bar("truss", p, p + up, 0.2)
            if i < n:
                q = a + d * ((i + 1) / n) + o
                k.bar("truss", p + (up if i % 2 else up * 0), q + (up * 0 if i % 2 else up), 0.17)
    k.bar("deck", a, b, w - 0.4, 0.2)
    p = a + d * 0.62 + up * 0.62
    e = d.normalized() * 1.5
    k.bar("hauler_dk", p - e, p + e, w - 0.9, 1.5)
    k.bar("ore", p - e * 0.8 + up * 0.42, p + e * 0.8 + up * 0.42, w - 1.2, 0.25)
    p = a + d * 0.5
    for sy in (-w / 2, w / 2):
        k.bar("truss", (p.x + 0.8, y + sy * 1.6, Z0), (p.x, y + sy, p.z - 0.2), 0.36)
        k.bar("truss", (p.x - 2.6, y + sy * 1.6, Z0), (p.x - 0.3, y + sy, p.z - 0.4), 0.32)
    k.bar("truss", (p.x - 0.4, y - w * 0.68, p.z * 0.55), (p.x - 0.4, y + w * 0.68, p.z * 0.55), 0.26)
    k.box("concrete", xb - 2.2, xb + 1.6, y - w, y + w, Z0, Z0 + 0.9)


def stoves(k, xs, y, r=2.65, h=19.0, main=None):
    """熱風炉（丸い頭の塔）の列。main = 熱風の太い管の行き先 (x, y, z)"""
    for i, x in enumerate(xs):
        z1 = Z0 + h
        k.box("concrete", x - r - 0.4, x + r + 0.4, y - r - 0.4, y + r + 0.4, Z0, Z0 + 0.6)
        k.lathe("stove", (x, y, 0), ((r, Z0 + 0.5), (r, z1)), n=36)
        R = r + 0.42
        k.lathe("stove_dome", (x, y, 0), [(r, z1 - 0.7), (R, z1), (R, z1 + 0.7)] + [(R * math.cos(rad(a)), z1 + 0.7 + R * 0.92 * math.sin(rad(a))) for a in (12, 25, 38, 52, 66, 80)] + [(0, z1 + 0.7 + R * 0.93)], n=36)
        k.rod("clad", x, y, z1 + R * 0.8, z1 + R + 1.5, 0.34, n=12)
        for j in range(1, 7):
            zz = Z0 + 0.5 + (h - 0.8) * j / 7
            k.lathe("clad_seam", (x, y, 0), ((r, zz - 0.09), (r + 0.06, zz - 0.07), (r + 0.06, zz + 0.07), (r, zz + 0.09)), n=36)
        deck_ring(k, x, y, z1 - 1.2 + 0.03 * (i % 2), r - 0.1, r + 1.1, -60, 150)      # 隣の足場と同じ高さで重ねない
        O.ladder(k, x, y, 62, r, Z0 + 0.6, z1 - 0.3)
        k.box("frame", x - 0.9, x + 0.9, y + r - 0.2, y + r + 1.1, Z0 + 0.6, Z0 + 2.7)
        k.rod("valve", x, y + r + 1.0, Z0 + 1.2, Z0 + 2.1, 0.3, n=12)
        k.tube("gas", ((x + 0.02, y + r - 0.2, Z0 + 6.4), (x + 0.02, y + r + 1.5, Z0 + 6.4)), 0.55, 12)
        if i:
            k.box("deck", xs[i - 1] + r, x - r, y - 0.6, y + 0.6, z1 - 1.4, z1 - 1.22)
    ye = y + r + 1.5
    a = (max(xs) + 1.4, ye, Z0 + 6.4)
    pts = [a] + ([(main[0] , ye, Z0 + 6.4), main] if main else [(min(xs) - 1.4, ye, Z0 + 6.4)])
    k.tube("gas", pts, 0.78, 16)
    for x in xs:
        k.box("frame", x + 1.6, x + 1.95, ye - 0.18, ye + 0.18, Z0, Z0 + 5.7)


def dust_catcher(k, x, y, r=2.7, top=14.0):
    """除塵器: 円すいの頭と底の太い胴を、脚で持ち上げた物。頭の口の高さ（管の下端）を返す"""
    k.lathe("gas", (x, y, 0), ((0.45, Z0 + 1.7), (r, Z0 + 5.4), (r, Z0 + top - 3.0), (0.95, Z0 + top), (0.0, Z0 + top)), n=32)
    for z in (5.4, top - 3.0):
        k.lathe("shell_dk", (x, y, 0), ((r - 0.02, Z0 + z - 0.16), (r + 0.12, Z0 + z - 0.12), (r + 0.12, Z0 + z + 0.12), (r - 0.02, Z0 + z + 0.16)), n=32)
    for i in range(6):
        a = TAU * (i + 0.5) / 6
        k.rod("truss", x + (r + 0.1) * math.cos(a), y + (r + 0.1) * math.sin(a), Z0, Z0 + 6.2, 0.26, n=10)
    k.box("concrete", x - r - 0.6, x + r + 0.6, y - r - 0.6, y + r + 0.6, Z0, Z0 + 0.35)
    return Z0 + top


# ---------- 建屋 ----------
SHEET_OUT = 0.09      # 波板の壁に付ける窓・戸を、波の山より外へ出す量


def slope_mat(m, roof, axis):
    """屋根の材質。棟の向き axis の写し（板の並びが向きに合う物）があればそれ"""
    return m.get(f"{roof}_{_TURN[axis] if Kit.swap else axis}", m[roof])


def ridge_roof(k, axis, a0, a1, b0, b1, ze, zr, roof, over=0.7, period=0.95, snow=True, t=0.16):
    """切妻の波板の屋根 2 枚（軒を over 出す）と棟の笠・雪"""
    P, m = k.P, k.m
    bm = (b0 + b1) / 2
    sl = (zr - ze) / (bm - b0)
    for bE in (b0 - over, b1 + over):
        z = ze - sl * over
        plate("roofp", axis, a0 - over * 0.7, a1 + over * 0.7, bE, z, bm, zr, 0.0, t, slope_mat(m, roof, axis), P)
        roof_sheet("roofs", axis, a0 - over * 0.7 + 0.01, a1 + over * 0.7 - 0.01, bE, z, bm, zr, t + 0.01, period, 0.10, slope_mat(m, roof, axis), P)
        if snow:
            k.sheet(axis, a0 - over * 0.7, a1 + over * 0.7, bE, z, bm, zr, t + 0.11, ridge=True, s0=0.12)
    if "snow" not in m:
        q = (a0 - over * 0.7 - 0.03, a1 + over * 0.7 + 0.03)
        k.box("trim", *(q + (bm - 0.3, bm + 0.3) if axis == "x" else (bm - 0.3, bm + 0.3) + q), zr + t - 0.02, zr + t + 0.2)


def gable_wall(k, mt, axis, a, d, b0, b1, z0, zr):
    """妻の三角の壁（a の位置に、厚さ d）"""
    bm = (b0 + b1) / 2
    pts = [((aa, b, z) if axis == "x" else (b, aa, z)) for aa in (a, a + d) for b, z in ((b0, z0), (b1, z0), (bm, zr))]
    k.convex(mt, pts, [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])


def hall(k, axis, a0, a1, b0, b1, h, rise, wall="clad_g", roof="roof_s", base="concrete", base_h=1.4, monitor=None, ends=(True, True), sheet=True, period=0.95, ribs=None):
    """大きな建屋: 腰の壁・波板の壁・切妻の屋根・柱形・越屋根。棟は axis の向き。monitor = (始め, 終わり, 半幅, 高さ)"""
    P, m = k.P, k.m
    ze, zr = Z0 + h, Z0 + h + rise

    def bx(mt, p0, p1, q0, q1, z0, z1):
        k.box(mt, *((p0, p1, q0, q1) if axis == "x" else (q0, q1, p0, p1)), z0, z1)
    bx(base, a0 - 0.1, a1 + 0.1, b0 - 0.1, b1 + 0.1, Z0, Z0 + base_h)
    bx(wall, a0, a1, b0, b1, Z0 + base_h - 0.1, ze)
    for a, on in ((a0, ends[0]), (a1 - 0.3, ends[1])):
        if on:
            gable_wall(k, wall, axis, a, 0.3, b0, b1, ze - 0.01, zr)
    sides = (("+y", b1, a0, a1), ("+x", a1, b0, b1)) if axis == "x" else (("+x", b1, a0, a1), ("+y", a1, b0, b1))
    if sheet:
        for side, p, q0, q1 in sides:
            wall_sheet("wsheet", P, side, p, q0, q1, Z0 + base_h, ze, 0.012, period, 0.07, m[wall])
    if ribs:
        side, p, q0, q1 = sides[0]
        n = max(1, round((q1 - q0) / ribs))
        for i in range(n + 1):
            a = q0 + 0.18 + (q1 - q0 - 0.36) * i / n
            k.wall("trim", side, p, a - 0.18, a + 0.18, 0, 0.24, Z0 + base_h, ze - 0.2)
    ridge_roof(k, axis, a0, a1, b0, b1, ze, zr, roof, period=period)
    if monitor:
        m0, m1, mw, mh = monitor
        bm = (b0 + b1) / 2
        sl = rise / ((b1 - b0) / 2)
        zb = zr - sl * mw
        bx("sash", m0, m1, bm - mw, bm + mw, zb - 0.1, zr + mh)
        nb = max(2, round((m1 - m0) / 3.4))
        for i in range(nb):                            # 越屋根の側面の、煤けたガラスの帯
            p0, p1 = m0 + (m1 - m0) * i / nb + 0.22, m0 + (m1 - m0) * (i + 1) / nb - 0.22
            z0, z1 = zb + 0.45, zr + mh - 0.35
            side, p = ("+y", bm + mw) if axis == "x" else ("+x", bm + mw)
            k.wall("glass_lo", side, p, p0, p1, 0, 0.03, z0, z0 + (z1 - z0) * 0.55)
            k.wall("glass_hi", side, p, p0, p1, 0, 0.03, z0 + (z1 - z0) * 0.55, z1)
        ridge_roof(k, axis, m0, m1, bm - mw, bm + mw, zr + mh, zr + mh + mw * 0.34, roof, over=0.45, period=period)
    return ze, zr


def monitor_lights(k, axis, m0, m1, bm, mw, zb, zt, which, name="warm"):
    """hall の越屋根のガラスの帯のうち which 番目を夜に点ける（引数は hall と同じ値。zb = 帯の下、zt = 上）"""
    nb = max(2, round((m1 - m0) / 3.4))
    side, p = ("+y", bm + mw) if axis == "x" else ("+x", bm + mw)
    zm = zb + (zt - zb) * 0.55
    for i in which:
        p0, p1 = m0 + (m1 - m0) * i / nb + 0.36, m0 + (m1 - m0) * (i + 1) / nb - 0.36
        k.wall(F.lit(k, "glass_lo", name), side, p, p0, p1, 0.02, 0.040, zb + 0.14, zm + 0.008)
        k.wall(F.lit(k, "glass_hi", name), side, p, p0, p1, 0.02, 0.040, zm + 0.008, zt - 0.14)


def light_window(k, side, p, a, z, w, h, ny, name, frame="sash", lo="glass_lo", hi="glass_hi", g=0.18, nx=1):
    """F.light_window と同じ窓の灯り。光る面を元のガラス（0.012）・桟（0.055 と 0.065）から 5mm より離す（F の 2mm では同じ平面の扱いになり、面の前後が入れ替わる）"""
    a0, a1, zm = a - w / 2 + g, a + w / 2 - g, z + h * 0.6
    k.wall(F.lit(k, lo, name), side, p, a0, a1, 0.0, 0.020, z + g, zm + 0.008)
    k.wall(F.lit(k, hi, name), side, p, a0, a1, 0.0, 0.020, zm + 0.008, z + h - g)
    for i in range(1, ny):
        c = z + i * h / ny
        k.wall(F.lit(k, frame, name), side, p, a0 + 0.04, a1 + 0.04, 0.04, 0.071, c - 0.057, c + 0.057)
    for i in range(1, nx):
        c = a - w / 2 + i * w / nx
        k.wall(F.lit(k, frame, "floor"), side, p, c - 0.057, c + 0.057, 0.04, 0.077, z + g, z + h - g)


def windows(k, side, p, a0, a1, n, z, w, h, lit=(), nx=3, ny=2, frame="sash", name="warm", skip=(), sheet=True):
    """壁の窓の列（n 枚。lit の番号を夜に点ける）"""
    for i in range(n):
        if i in skip:
            continue
        q = p + SHEET_OUT if sheet else p
        a = a0 + (a1 - a0) * (i + 0.5) / n
        F.window(k, side, q, a, z, w, h, nx, ny, frame=frame, sill=None)
        if i in lit:
            light_window(k, side, q, a, z, w, h, ny, name, frame=frame, nx=nx)


def flat_block(k, x0, x1, y0, y1, z0, z1, wall, top="roof", coping="coping"):
    """平らな屋根の箱（笠木と屋上の面・雪）"""
    k.box(wall, x0, x1, y0, y1, z0, z1 - 0.2)
    k.box(coping, x0 - 0.14, x1 + 0.14, y0 - 0.14, y0 + 0.4, z1 - 0.35, z1)
    k.box(coping, x0 - 0.14, x1 + 0.14, y1 - 0.4, y1 + 0.14, z1 - 0.35, z1)
    k.box(coping, x0 - 0.14, x0 + 0.4, y0 + 0.4, y1 - 0.4, z1 - 0.35, z1)
    k.box(coping, x1 - 0.4, x1 + 0.14, y0 + 0.4, y1 - 0.4, z1 - 0.35, z1)
    k.box(top, x0 + 0.38, x1 - 0.38, y0 + 0.38, y1 - 0.38, z1 - 0.3, z1 - 0.19)
    k.cap(x0 + 0.38, x1 - 0.38, y0 + 0.38, y1 - 0.38, z1 - 0.19, 0.16, 0.0)
    for b in ((x0 - 0.14, x1 + 0.14, y1 - 0.4, y1 + 0.14), (x1 - 0.4, x1 + 0.14, y0 - 0.14, y1 - 0.4)):
        k.cap(*b, z1, 0.10)


def chimney(k, x, y, z1, r0, r1, mt="stackbrick", bands=0, z0=Z0, lamp=False):
    """煉瓦（か鋼）の煙突: 裾・締めの帯・口の飾り・煤"""
    def rr(z):
        return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    if bands:
        O.stack(k, x, y, z0, z1, r0, r1, bands=bands, zband=0.45)
    else:
        zs = z1 - (z1 - z0) * 0.13
        k.lathe(mt, (x, y, 0), ((r0 + 0.35, z0), (r0 + 0.35, z0 + 1.6), (rr(z0 + 1.6), z0 + 1.9), (rr(zs), zs)), n=28)
        k.lathe("soot", (x, y, 0), ((rr(zs), zs), (rr(z1 - 1.0), z1 - 1.0)), n=28)
        k.lathe(mt, (x, y, 0), ((rr(z1), z1 - 1.0), (r1 + 0.22, z1 - 0.8), (r1 + 0.22, z1), (r1 - 0.28, z1), (r1 - 0.28, z1 - 0.5)), n=28)
        k.lathe("dark", (x, y, 0), ((r1 - 0.28, z1 - 0.4), (0, z1 - 0.4)), n=20)
        z = z0 + 5
        while z < zs - 1:
            k.lathe("shell_dk", (x, y, 0), ((rr(z), z - 0.1), (rr(z) + 0.06, z - 0.08), (rr(z) + 0.06, z + 0.08), (rr(z), z + 0.1)), n=28)
            z += 4.2
    if lamp:
        O.beacon(k, x + r1 * 0.75, y + r1 * 0.75, z1 - 0.45, 0.17)


# ---------- コンベヤー・クレーン ----------
def gallery(k, a, b, w=2.6, h=2.5, legs=(0.35, 0.7), wall="clad_g", roof="roof_s", win=True):
    """覆いの付いた斜めのコンベヤー。a・b は床の下の中心 (x, y, z)。legs = 鉄骨の脚を立てる位置（0〜1）"""
    A, B = Vector(a), Vector(b)
    d = B - A
    e = Vector((d.x, d.y, 0)).normalized()
    s = Vector((-e.y, e.x, 0))

    def quad(mt, o0, o1, z0, z1, t0=0.0, t1=1.0):
        pts = []
        for zz in (z0, z1):
            for t, o in ((t0, o0), (t1, o0), (t1, o1), (t0, o1)):
                p = A + d * t + s * o
                pts.append((p.x, p.y, p.z + zz))
        k.convex(mt, pts, F.QUADS)
    quad("truss", -w / 2 - 0.1, w / 2 + 0.1, -0.35, 0.05)
    quad(wall, -w / 2, w / 2, 0.05, h)
    quad(roof, -w / 2 - 0.2, w / 2 + 0.2, h, h + 0.18)
    if "snow" in k.m:
        quad("snow", -w / 2 - 0.12, w / 2 + 0.12, h + 0.15, h + 0.34)
    else:                                      # 屋根の継ぎ目
        n = max(2, round(d.length / 3.6))
        for i in range(n + 1):
            t = max(0.004, min(0.990, i / n))
            quad("trim", -w / 2 - 0.24, w / 2 + 0.24, h + 0.02, h + 0.25, t, t + 0.004 + 0.16 / d.length)
    if win:                                    # 窓は、面に沿った細い帯を区切って置く
        n = max(3, round(d.length / 3.2))
        for i in range(n):
            quad("glass_lo", -w / 2 - 0.03, w / 2 + 0.03, h * 0.46, h * 0.76, (i + 0.25) / n, (i + 0.75) / n)
    for t in legs:
        p = A + d * t
        if p.z < 2:
            continue
        for o in (-1, 1):
            foot = p + s * o * (w / 2 + 0.55 + p.z * 0.05)
            for u in (-0.9, 0.9):
                q = foot + e * u
                k.bar("truss", (q.x, q.y, Z0), tuple(p + s * o * (w / 2 - 0.1) + e * u * 0.6 + Vector((0, 0, -0.3))), 0.3)
            k.box("concrete", foot.x - 1.3, foot.x + 1.3, foot.y - 1.3 if abs(e.y) > 0.5 else foot.y - 0.5, foot.y + 1.3 if abs(e.y) > 0.5 else foot.y + 0.5, Z0, Z0 + 0.35)
        n = max(1, round(p.z / 4.5))
        for i in range(n):
            z = Z0 + (p.z - 0.6) * (i + 0.55) / n
            f = 1 - z / p.z
            g = w / 2 - 0.1 + (0.65 + p.z * 0.05) * f
            k.bar("truss", (p.x - s.x * g, p.y - s.y * g, z), (p.x + s.x * g, p.y + s.y * g, z), 0.24)


def boom(k, a, b, w=1.5, post=None):
    """覆いの無いコンベヤー（格子の桁とベルト）。a → b。post = 途中の支えの位置（0〜1）"""
    A, B = Vector(a), Vector(b)
    d = B - A
    e = Vector((d.x, d.y, 0)).normalized()
    s = Vector((-e.y, e.x, 0)) * (w / 2)
    n = max(3, round(d.length / 2.0))
    for o in (-1, 1):
        k.bar("truss", A + s * o, B + s * o, 0.22)
        k.bar("truss", A + s * o + Vector((0, 0, 1.1)), B + s * o + Vector((0, 0, 1.1)), 0.2)
        for i in range(n):
            p, q = A + d * (i / n) + s * o, A + d * ((i + 1) / n) + s * o
            k.bar("truss", p + Vector((0, 0, 1.1 * (i % 2))), q + Vector((0, 0, 1.1 * ((i + 1) % 2))), 0.15)
    k.bar("ore_dark", A + Vector((0, 0, 0.75)), B + Vector((0, 0, 0.75)), w * 0.72, 0.22)
    if post is not None:
        p = A + d * post
        for o in (-1, 1):
            for u in (-1.2, 1.2):
                k.bar("truss", (p.x + s.x * o * 1.8 + e.x * u, p.y + s.y * o * 1.8 + e.y * u, Z0), tuple(p + s * o + Vector((0, 0, -0.05))), 0.28)


def bridge_crane(k, axis, c, b0, b1, h, over=(0.0, 0.0), mt="crane", trolley=0.5, cargo=None, leg=5.0):
    """門形のクレーン: 脚 2 組と格子の桁（axis の向きに直交して b0〜b1 をまたぐ）。c は走る向きの位置。trolley は台車の位置（0〜1）。
    cargo(x, y, z) を渡すと、つり具の下に荷を置く"""
    def T(a, b, z):
        return (a, b, z) if axis == "x" else (b, a, z)
    zt = Z0 + h
    for b, rigid in ((b0, True), (b1, False)):
        for u in (-1, 1):
            k.bar(mt, T(c + u * leg / 2, b, Z0 + 0.7), T(c + u * (0.9 if not rigid else 1.5), b, zt), 0.42)
        k.bar(mt, T(c - leg / 2, b, Z0 + 0.75), T(c + leg / 2, b, Z0 + 0.75), 0.5)
        k.bar(mt, T(c - leg * 0.36, b, Z0 + h * 0.45), T(c + leg * 0.36, b, Z0 + h * 0.45), 0.28)
        for u in (-1, 1):
            k.bar("wire", T(c + u * leg / 2 - 0.7, b, Z0 + 0.35), T(c + u * leg / 2 + 0.7, b, Z0 + 0.35), 0.58, 0.5)
    g0, g1 = b0 - over[0], b1 + over[1]
    n = max(4, round((g1 - g0) / 2.6))
    for u in (-1.2, 1.2):
        k.bar(mt, T(c + u, g0, zt + 0.1), T(c + u, g1, zt + 0.1), 0.42, 0.5)
        k.bar(mt, T(c + u, g0, zt + 2.0), T(c + u, g1, zt + 2.0), 0.28)
        for i in range(n):
            p, q = g0 + (g1 - g0) * i / n, g0 + (g1 - g0) * (i + 1) / n
            k.bar(mt, T(c + u, p, zt + 0.2 + 1.8 * (i % 2)), T(c + u, q, zt + 0.2 + 1.8 * ((i + 1) % 2)), 0.2)
        for g in (g0, g1):
            k.bar(mt, T(c + u, g, zt + 0.1), T(c + u, g, zt + 2.0), 0.28)
    t = g0 + (g1 - g0) * trolley
    a, b = T(c, t, 0), None
    x, y = a[0], a[1]
    k.box("crane_dk", x - 1.5, x + 1.5, y - 1.2, y + 1.2, zt + 0.36, zt + 1.5)
    cab = T(c + 1.9, t, 0)
    k.box("clad", cab[0] - 0.8, cab[0] + 0.8, cab[1] - 0.8, cab[1] + 0.8, zt - 1.8, zt - 0.1)
    k.box("glass_lo", cab[0] - 0.84, cab[0] + 0.84, cab[1] - 0.84, cab[1] + 0.84, zt - 1.3, zt - 0.6)
    for o in (-0.35, 0.35):
        k.bar("wire", (x + o, y, zt - 4.0), (x + o, y, zt + 0.3), 0.14)
    if cargo:
        cargo(x, y, zt - 4.0)
    O.lamp(k, *T(c + 1.45, b0 + (b1 - b0) * 0.3, zt - 0.3), 0.10)
    O.lamp(k, *T(c + 1.45, b0 + (b1 - b0) * 0.75, zt - 0.3), 0.10)


def grab(k):
    """門形のクレーンの、鉱石をつかむ口"""
    def put(x, y, z):
        k.frustum("crane_dk", (x - 0.5, x + 0.5, y - 0.5, y + 0.5), z - 1.8, (x - 1.1, x + 1.1, y - 0.9, y + 0.9), z - 0.5)
        k.box("wire", x - 0.8, x + 0.8, y - 0.6, y + 0.6, z - 0.5, z)
    return put


# ---------- 鋼材 ----------
def coil(k, x, y, r=0.95, w=1.5, axis="y", z=Z0, mt="coil"):
    """丸めた鋼板。軸は axis の向き。明るい巻きの端・暗い芯の穴・締め帯"""
    zc = z + r
    c = (x - w / 2, y, zc) if axis == "x" else (x, y - w / 2, zc)
    k.lathe(mt, c, ((r, 0.04), (r, w - 0.04)), axis=axis, n=28)
    k.lathe("coil_edge", c, ((r * 0.36, 0.0), (r * 0.97, 0.0), (r, 0.04)), axis=axis, n=28)
    k.lathe("coil_edge", c, ((r, w - 0.04), (r * 0.97, w), (r * 0.36, w)), axis=axis, n=28)
    k.lathe("sheet_dk", c, ((r * 0.66, w + 0.004), (r * 0.72, w + 0.012), (r * 0.78, w + 0.004)), axis=axis, n=28)
    k.lathe("dark", c, ((r * 0.38, w - 0.02), (0, w - 0.02)), axis=axis, n=20)
    k.lathe("strap", c, ((r, w * 0.44), (r + 0.03, w * 0.45), (r + 0.03, w * 0.55), (r, w * 0.56)), axis=axis, n=28)


def coil_rows(k, x0, y0, nx, ny, r=0.95, w=1.5, axis="y", top=True, gapx=0.1, gapy=0.35):
    """コイルの列（軸は axis）。並びの方向に触れ合わせ、上に 1 段積む"""
    dr, dw = 2 * r + gapx, w + gapy
    for j in range(ny):
        for i in range(nx):
            a, b = x0 + dr * i, y0 + dw * j
            coil(k, *((a, b) if axis == "y" else (y0 + dw * j, x0 + dr * i)), r, w, axis)
        if top:
            for i in range(nx - 1):
                if (i * 7 + j * 3) % 5 == 0:
                    continue
                a, b = x0 + dr * (i + 0.5), y0 + dw * j
                coil(k, *((a, b) if axis == "y" else (y0 + dw * j, x0 + dr * (i + 0.5))), r, w, axis, Z0 + r * 1.72)


def ibeam(k, mt, p, L, axis, h=0.62, w=0.5, t=0.13):
    """形鋼 1 本（H の断面。p = 下の面の端の中心）"""
    x, y, z = p

    def bx(b0, b1, z0, z1):
        k.box(mt, *((x, x + L, y + b0, y + b1) if axis == "x" else (x + b0, x + b1, y, y + L)), z0, z1)
    bx(-w / 2, w / 2, z, z + t)
    bx(-t / 2, t / 2, z + t, z + h - t)
    bx(-w / 2, w / 2, z + h - t, z + h)


def beams(k, x0, y0, L, axis="x", n=5, tiers=3, h=0.62, w=0.55, gap=0.12, z=Z0, seed=1, mt=("beam", "beam_hi")):
    """形鋼の山。段ごとに敷き木をはさむ。端に H の切り口が見える"""
    rnd = random.Random(seed)
    for t in range(tiers):
        zz = z + 0.18 + t * (h + 0.18)
        for f in (0.12, 0.5, 0.88):
            a = L * f
            k.box("sticker", *((x0 + a - 0.13, x0 + a + 0.13, y0 - w / 2 + 0.03, y0 + (n - 1) * (w + gap) + w / 2 - 0.03) if axis == "x" else (x0 - w / 2 + 0.03, x0 + (n - 1) * (w + gap) + w / 2 - 0.03, y0 + a - 0.13, y0 + a + 0.13)), zz - 0.19, zz + 0.01)
        for i in range(n):
            e = rnd.uniform(0, 0.35)
            b = i * (w + gap)
            ibeam(k, mt[(i + t) % 2], (x0 + e, y0 + b, zz) if axis == "x" else (x0 + b, y0 + e, zz), L - e - rnd.uniform(0, 0.3), axis, h, w)


def plates(k, x0, x1, y0, y1, n, z=Z0, mt="sheet", seed=1, h=0.22):
    """厚い鋼板の束（1 枚ずつ少しずらす）"""
    rnd = random.Random(seed)
    for f in (0.15, 0.5, 0.85):
        a = x0 + (x1 - x0) * f
        k.box("sticker", a - 0.13, a + 0.13, y0 + 0.1, y1 - 0.1, z, z + 0.2)
    z += 0.2
    for i in range(n):
        a, b = rnd.uniform(-0.14, 0.14), rnd.uniform(-0.1, 0.1)
        k.box(mt if i % 2 else "sheet_dk", x0 + a, x1 + a, y0 + b, y1 + b, z + h * i, z + h * (i + 1) - 0.02)
    k.cap(x0, x1, y0, y1, z + h * n - 0.02, 0.12)


def bundle(k, mt, x0, x1, y, z, r, rows, axis="x", n=10):
    """丸い棒・管の束（俵積み。下の段が rows 本）"""
    for t in range(rows):
        for i in range(rows - t):
            b = y + (i - (rows - 1 - t) / 2) * 2 * r
            zz = z + r + t * r * 1.74
            c = (x0, b, zz) if axis == "x" else (b, x0, zz)
            k.lathe(mt, c, ((r, 0.0), (r, x1 - x0)), axis=axis, n=n)
            k.lathe("dark" if mt == "tubes" else "beam_hi", c, ((r * 0.72, x1 - x0 - 0.02), (0, x1 - x0 - 0.02)), axis=axis, n=n)
            k.lathe("coil_edge" if mt == "tubes" else mt, c, ((r, x1 - x0), (r * 0.7, x1 - x0)), axis=axis, n=n)


def rebar(k, x0, x1, y0, y1, z=Z0, n=6, h=0.42, axis="x"):
    """鉄筋の束（細い棒を 1 束ずつ、締め帯で区切る）"""
    w = (y1 - y0) / n
    for f in (0.12, 0.5, 0.88):
        a = x0 + (x1 - x0) * f
        k.box("sticker", *((a - 0.12, a + 0.12, y0, y1) if axis == "x" else (y0, y1, a - 0.12, a + 0.12)), z, z + 0.16)
    for i in range(n):
        b0, b1 = y0 + w * i + 0.05, y0 + w * (i + 1) - 0.05
        k.box("rebar", *((x0, x1 - 0.2 * (i % 2), b0, b1) if axis == "x" else (b0, b1, x0, x1 - 0.2 * (i % 2))), z + 0.16, z + 0.16 + h)
        for f in (0.25, 0.5, 0.75):
            a = x0 + (x1 - x0) * f
            k.box("strap", *((a - 0.06, a + 0.06, b0 - 0.02, b1 + 0.02) if axis == "x" else (b0 - 0.02, b1 + 0.02, a - 0.06, a + 0.06)), z + 0.14, z + 0.18 + h)


# ---------- 線路と車 ----------
def track(k, axis, a0, a1, c, ballast=True):
    """線路（軌間 1.44m）。まくらぎは 1.3m ごと（等倍で縞に見える太さ）"""
    def bx(mt, p0, p1, q0, q1, z0, z1):
        k.box(mt, *((p0, p1, q0, q1) if axis == "x" else (q0, q1, p0, p1)), z0, z1)
    if ballast:
        bx("ballast", a0, a1, c - 1.75, c + 1.75, 0.1, Z0 + (0.05 if axis == "x" else 0.035))
    n = max(1, round((a1 - a0) / 1.3))
    for i in range(n):
        a = a0 + (a1 - a0) * (i + 0.5) / n
        bx("tie", a - 0.2, a + 0.2, c - 1.3, c + 1.3, 0.12, Z0 + (0.13 if axis == "x" else 0.115))
    for s in (-0.76, 0.76):
        bx("rail_s", a0, a1, c + s - 0.09, c + s + 0.09, Z0 + 0.1, Z0 + (0.3 if axis == "x" else 0.285))


def rwheels(k, axis, a, c, r=0.45):
    for s in (-0.86, 0.86):
        q = (a, c + s - 0.07, Z0 + 0.3 + r) if axis == "x" else (c + s - 0.07, a, Z0 + 0.3 + r)
        k.lathe("wire", q, ((0, 0), (r, 0), (r, 0.14), (0, 0.14)), axis="y" if axis == "x" else "x", n=16)


def ladle_car(k, axis, a, c, full=True, r=1.45):
    """溶けた鉄を運ぶ鍋の車（鍋は台枠の耳に掛かる）"""
    def bx(mt, p0, p1, q0, q1, z0, z1):
        k.box(mt, *((a + p0, a + p1, c + q0, c + q1) if axis == "x" else (c + q0, c + q1, a + p0, a + p1)), Z0 + z0, Z0 + z1)
    for s in (-1, 1):
        lo, hi = sorted((s * 1.75, s * 3.1))
        bx("wagon", lo, hi, -1.15, 1.15, 0.9, 1.45)
        bx("wagon", *sorted((s * 1.55, s * 2.0)), -0.9, 0.9, 1.4, 2.5)
        for u in (2.05, 2.8):
            rwheels(k, axis, a + s * u, c, 0.4)
    for q in (-1.32, 1.32):
        bx("wagon", -2.9, 2.9, q - 0.14, q + 0.14, 0.95, 1.3)
    x, y = (a, c) if axis == "x" else (c, a)
    k.lathe("ladle", (x, y, Z0), ((0.0, 0.75), (r * 0.62, 0.75), (r * 0.86, 1.3), (r, 3.1), (r + 0.12, 3.12), (r + 0.12, 3.4), (r - 0.14, 3.4), (r - 0.14, 3.05)), n=28)
    k.lathe("shell_hi", (x, y, Z0), ((r * 0.96, 2.35), (r + 0.10, 2.38), (r + 0.10, 2.62), (r * 0.97, 2.65)), n=28)
    k.lathe("molten" if full else "dark", (x, y, Z0), ((r - 0.14, 3.16), (0.0, 3.16)), n=24)


def shunter(k, axis, a, c, d=1, paint="loco"):
    """構内の小さなディーゼル機関車"""
    def bx(mt, p0, p1, q0, q1, z0, z1):
        lo, hi = sorted((a + d * p0, a + d * p1))
        k.box(mt, *((lo, hi, c + q0, c + q1) if axis == "x" else (c + q0, c + q1, lo, hi)), Z0 + z0, Z0 + z1)
    bx("wire", -3.9, 3.9, -1.3, 1.3, 0.75, 1.2)
    bx(paint, -0.6, 3.6, -0.95, 0.95, 1.2, 2.75)
    bx(paint, -3.0, -0.6, -1.3, 1.3, 1.2, 3.9)
    bx("trim", -3.2, -0.4, -1.4, 1.4, 3.9, 4.05)
    bx("glass_lo", -2.7, -0.9, -1.33, 1.33, 2.75, 3.55)
    bx("glass_lo", -3.03, -0.57, -0.95, 0.95, 2.85, 3.55)
    bx("guard", 3.6, 3.92, -1.36, 1.36, 0.8, 1.15)
    bx("guard", -3.92, -3.6, -1.36, 1.36, 0.8, 1.15)
    for i in range(4):
        bx("wire", 0.0 + 0.8 * i, 0.4 + 0.8 * i, -0.98, 0.98, 1.6, 2.4)
    for u in (-2.4, 0, 2.4):
        rwheels(k, axis, a + u, c, 0.46)
    x, y = (a + d * 1.4, c) if axis == "x" else (c, a + d * 1.4)
    k.rod("wire", x, y, Z0 + 2.7, Z0 + 3.2, 0.22, n=10)
    if "snow" in k.m:
        q = sorted((a + d * -3.2, a + d * -0.4))
        k.cap(*((q[0], q[1], c - 1.4, c + 1.4) if axis == "x" else (c - 1.4, c + 1.4, q[0], q[1])), Z0 + 4.05, 0.14)


def flatcar(k, axis, a, c, load="coil", L=11.0):
    """構内の平らな貨車（鋼材を載せる）"""
    def bx(mt, p0, p1, q0, q1, z0, z1):
        k.box(mt, *((a + p0, a + p1, c + q0, c + q1) if axis == "x" else (c + q0, c + q1, a + p0, a + p1)), Z0 + z0, Z0 + z1)
    bx("wagon", -L / 2, L / 2, -1.35, 1.35, 1.0, 1.35)
    for s in (-1, 1):
        for u in (L * 0.36 - 0.8, L * 0.36 + 0.8):
            rwheels(k, axis, a + s * u, c, 0.42)
    if load == "coil":
        n = int((L - 1) // 2.2)
        for i in range(n):
            u = (i - (n - 1) / 2) * 2.2
            coil(k, *((a + u, c) if axis == "x" else (c, a + u)), 0.95, 1.7, "y" if axis == "x" else "x", Z0 + 1.35)
    elif load == "beam":
        beams(k, *((a - L / 2 + 0.4, c - 1.0) if axis == "x" else (c - 1.0, a - L / 2 + 0.4)), L - 0.8, axis, 4, 2, 0.5, 0.5, 0.14, Z0 + 1.35, 5)


def dumper(k, P, m, x, y, z=0.0, d=(1, 0), load="ore", s=1.0):
    """鉱山の大きなダンプ（長さ 7.6m・幅 3.6m・高さ 3.6m）。d = 前の向き。z は地面の高さの足し分"""
    def T(u, v, h):
        return (x + s * (d[0] * u - d[1] * v), y + s * (d[1] * u + d[0] * v), Z0 + z + s * h)

    def bx(mt, u0, u1, v0, v1, z0, z1):
        k.convex(mt, [T(u, v, h) for h in (z0, z1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], F.QUADS)
    bx("wire", -3.4, 3.6, -0.9, 0.9, 0.75, 1.35)
    bx("hauler", 1.7, 3.8, -1.7, 1.7, 1.2, 2.05)
    bx("wire", 3.78, 3.84, -0.8, 0.8, 1.25, 1.95)
    bx("hauler", 1.75, 3.1, 0.1, 1.6, 2.05, 3.25)
    bx("carglass", 1.95, 3.14, 0.22, 1.63, 2.4, 3.0)
    bx("carglass", 1.72, 3.0, 0.22, 1.5, 2.4, 3.0)
    # 荷箱（前が高く、運転台の上へ庇を出す）
    side = [(-3.8, 2.3), (-3.3, 1.35), (1.4, 1.35), (1.5, 3.1), (-3.6, 2.9)]
    for v0, v1 in ((-1.8, -1.62), (1.62, 1.8)):
        k.convex("hauler", [T(u, v, h) for v in (v0, v1) for u, h in side], [(0, 1, 2, 3, 4), (5, 6, 7, 8, 9)] + [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)])
    for u in (-2.6, -1.2, 0.2):
        for v in (-1.86, 1.86):
            bx("hauler_dk", u - 0.13, u + 0.13, v - 0.07, v + 0.07, 1.4, 2.95)
    bx("hauler_dk", -3.3, 1.45, -1.62, 1.62, 1.3, 1.6)
    bx("hauler", 1.3, 1.5, -1.62, 1.62, 1.4, 3.1)
    bx("hauler", 1.35, 3.2, -1.7, 1.7, 3.28, 3.45)
    if load:
        pts = [(-3.2, -1.55, 2.6), (1.25, -1.55, 2.85), (1.25, 1.55, 2.85), (-3.2, 1.55, 2.6), (-2.0, -0.6, 3.45), (0.4, -0.6, 3.6), (0.4, 0.6, 3.6), (-2.0, 0.6, 3.45)]
        k.convex(load, [T(*p) for p in pts], F.QUADS)
    for u in (2.6, -1.55, -2.75) if s > 1.05 else (2.55, -2.1):
        for v in (-1.45, 1.45):
            c = T(u, v, 0.86)
            ax = "y" if abs(d[0]) > 0.5 else "x"
            w = 0.62 * s
            o = (c[0], c[1] - w / 2, c[2]) if ax == "y" else (c[0] - w / 2, c[1], c[2])
            k.lathe("tyre", o, ((0, 0), (0.86 * s, 0.02), (0.86 * s, w - 0.02), (0, w)), axis=ax, n=20)
            k.lathe("hub", o, ((0.4 * s, w + 0.02), (0, w + 0.02)), axis=ax, n=14)


def shovel(k, x, y, z=0.0, ang=0.0, s=1.0, mt="hauler"):
    """油圧でない昔ながらの形の動力ショベル（履帯・機械室・斜めの腕・爪のあるバケット）。ang = 腕の向き（度）"""
    ca, sa = math.cos(rad(ang)), math.sin(rad(ang))

    def T(u, v, h):
        return (x + s * (ca * u - sa * v), y + s * (sa * u + ca * v), Z0 + z + s * h)

    def bx(mt, u0, u1, v0, v1, z0, z1):
        k.convex(mt, [T(u, v, h) for h in (z0, z1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], F.QUADS)
    for v in (-1.6, 1.6):
        k.convex("wire", [T(u, v + o, h) for o in (-0.45, 0.45) for u, h in ((-2.4, 0.35), (-2.0, 0.0), (2.0, 0.0), (2.4, 0.35), (2.2, 1.0), (-2.2, 1.0))],
                 [(0, 1, 2, 3, 4, 5), (6, 7, 8, 9, 10, 11)] + [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)])
    bx("frame", -1.3, 1.3, -1.2, 1.2, 0.8, 1.35)
    bx(mt, -3.6, 1.5, -1.7, 1.7, 1.35, 3.5)
    bx("roof", -3.7, 1.6, -1.8, 1.8, 3.5, 3.68)
    bx("wire", -3.0, -0.6, 1.70, 1.74, 1.9, 3.0)
    bx("carglass", 0.2, 1.54, 0.4, 1.74, 2.3, 3.2)
    if "snow" in k.m:
        bx("snow", -3.6, 1.5, -1.7, 1.7, 3.66, 3.84)
    k.bar("crane_dk", T(1.3, 0, 1.6), T(6.6, 0, 7.0), 0.7 * s, 0.55 * s)
    k.bar("wire", T(-1.0, 0, 3.6), T(-0.4, 0, 5.4), 0.3 * s)
    for v in (-0.3, 0.3):
        k.bar("wire", T(-0.4, v, 5.4), T(6.5, v, 7.1), 0.13)
        k.bar("wire", T(6.6, v, 7.0), T(6.9, v, 3.2), 0.13)
    k.bar("crane_dk", T(3.2, 0, 4.7), T(7.0, 0, 2.6), 0.42 * s, 0.42 * s)
    k.convex("hauler_dk", [T(u, v, h) for v in (-0.95, 0.95) for u, h in ((6.4, 3.2), (6.3, 1.7), (7.9, 1.4), (8.1, 3.0))], F.QUADS)
    k.convex("ore", [T(u, v, h) for v in (-0.8, 0.8) for u, h in ((6.55, 3.1), (6.5, 2.9), (7.9, 2.85), (7.7, 3.45))], F.QUADS)


def lorry_flat(k, P, m, x, y, d=(1, 0), cab="lorry", load="coil", z=0.0, old=False):
    """平らな荷台のトラック（鋼材・板を積む。長さ 7.4m）"""
    if old:                                    # 鼻のある 1930 年代の形
        F._loft("fcab", P, m[cab], [(1.45, 1.0, 0.92, Z0 + 0.6, Z0 + 2.5), (2.35, 1.0, 0.88, Z0 + 0.6, Z0 + 2.45), (2.5, 0.96, 0.80, Z0 + 0.6, Z0 + 1.65)], x, y, d, 0.06)
        F._loft("fhood", P, m[cab], [(2.4, 0.66, 0.50, Z0 + 0.65, Z0 + 1.62), (3.62, 0.56, 0.40, Z0 + 0.65, Z0 + 1.5)], x, y, d, 0.07)
        F._loft("ffend", P, m["wire"], [(1.9, 1.10, 1.0, Z0 + 0.5, Z0 + 0.7), (2.4, 1.14, 1.0, Z0 + 0.75, Z0 + 1.12), (3.0, 1.14, 1.0, Z0 + 0.75, Z0 + 1.12), (3.6, 1.06, 0.96, Z0 + 0.5, Z0 + 0.75)], x, y, d, 0.06)
    else:
        F._loft("fcab", P, m[cab], [(1.75, 1.08, 1.0, Z0 + 0.55, Z0 + 2.65), (3.05, 1.08, 0.96, Z0 + 0.55, Z0 + 2.6), (3.45, 1.08, 1.0, Z0 + 0.55, Z0 + 1.55), (3.6, 1.04, 0.98, Z0 + 0.55, Z0 + 1.4)], x, y, d, 0.08)

    def b(mt, u0, u1, v0, v1, z0, z1):
        if d[0] == 0:
            ys = sorted((y + d[1] * v0, y + d[1] * v1))
            k.box(mt, x + u0, x + u1, ys[0], ys[1], Z0 + z0, Z0 + z1)
        else:
            xs = sorted((x + d[0] * v0, x + d[0] * v1))
            k.box(mt, xs[0], xs[1], y + u0, y + u1, Z0 + z0, Z0 + z1)
    if old:
        b("carglass", -0.74, 0.74, 2.2, 2.46, 1.72, 2.28)
    else:
        b("carglass", -0.86, 0.86, 3.0, 3.34, 1.72, 2.36)
    for s in (-1, 1):
        b("carglass", *sorted((s * 0.9, s * (1.0 if old else 1.09))), 1.6 if old else 2.0, 2.25 if old else 2.9, 1.7, 2.3)
        b("carlamp", *sorted((s * 0.62, s * 0.95)), 3.5, 3.66, 0.85, 1.1)
        b("cartail", *sorted((s * 0.7, s * 1.0)), -3.78, -3.68, 0.72, 0.9)
    b("carlow", -0.75, 0.75, -3.6, 3.4, 0.5, 0.85)
    b("wood", -1.18, 1.18, -3.7, 1.55, 0.95, 1.12)
    b(cab, -1.2, 1.2, 1.5, 1.62, 1.1, 1.9)
    for v in (-2.6, 2.6):
        for s in (-1, 1):
            u = s * 0.95
            F.wheel(P, m, *((x + u, y + d[1] * v) if d[0] == 0 else (x + d[0] * v, y + u)), 0.5, 0.32, "x" if d[0] == 0 else "y")
    ax = "x" if d[0] else "y"
    if load == "coil":
        for v in (-2.6, -0.4):
            coil(k, *((x + d[0] * v, y) if d[0] else (x, y + d[1] * v)), 0.85, 1.6, "y" if d[0] else "x", Z0 + 1.12)
    elif load == "beam":
        q = x - 3.6 if d[0] > 0 else x - 1.5
        q2 = y - 3.6 if d[1] > 0 else y - 1.5
        beams(k, *((q, y - 0.8) if d[0] else (x - 0.8, q2)), 5.1, ax, 4, 2, 0.42, 0.42, 0.12, Z0 + 1.12, 3)
    elif load == "board":
        lo, hi = (x - d[0] * 3.55, x + d[0] * 1.35) if d[0] else (y - d[1] * 3.55, y + d[1] * 1.35)
        lo, hi = sorted((lo, hi))
        boards(k, *((lo, hi, y - 1.05, y + 1.05) if d[0] else (x - 1.05, x + 1.05, lo, hi)), 2, 4, z=Z0 + 1.12, axis=ax)


def boards(k, x0, x1, y0, y1, tiers, seed, z=Z0, axis="x", th=0.55, strips=4, snow=True):
    """木の板の束（長い向きは axis）。段ごとに敷き木と、板 2 枚の層。締め帯"""
    rnd = random.Random(seed)

    def bx(mt, a0, a1, b0, b1, z0, z1):
        k.box(mt, *((a0, a1, b0, b1) if axis == "x" else (b0, b1, a0, a1)), z0, z1)
    (a0, a1, b0, b1) = (x0, x1, y0, y1) if axis == "x" else (y0, y1, x0, x1)
    w = (b1 - b0) / strips
    for t in range(tiers):
        zz = z + t * th
        for f in (0.12, 0.5, 0.88):
            c = a0 + (a1 - a0) * f
            bx("sticker", c - 0.12, c + 0.12, b0 + 0.04, b1 - 0.04, zz, zz + 0.13)
        for j in range(2):
            for i in range(strips):
                e0, e1 = rnd.uniform(0, 0.10), rnd.uniform(0, 0.14)
                h = (th - 0.13) / 2
                bx(f"board{rnd.randrange(3)}", a0 + e0, a1 - e1, b0 + w * i + 0.012, b0 + w * (i + 1) - 0.012, zz + 0.13 + h * j, zz + 0.13 + h * (j + 1) - 0.02)
        for f in (0.3, 0.7):
            c = a0 + (a1 - a0) * f
            bx("strap", c - 0.07, c + 0.07, b0 - 0.02, b1 + 0.02, zz + 0.14, zz + th - 0.005)
    if snow:
        k.cap(x0 + 0.05, x1 - 0.06, y0 - 0.02, y1 + 0.02, z + tiers * th - 0.01, 0.16)


def forklift(k, P, m, x, y, d=(1, 0), paint="crane", load=True):
    """フォークリフト（長さ 3.2m）。爪に板の束か鋼板"""
    def T(u, v, h):
        return (x + d[0] * u - d[1] * v, y + d[1] * u + d[0] * v, Z0 + h)

    def bx(mt, u0, u1, v0, v1, z0, z1):
        k.convex(mt, [T(u, v, h) for h in (z0, z1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], F.QUADS)
    bx(paint, -1.5, 0.7, -0.75, 0.75, 0.45, 1.25)
    bx(paint, -1.6, -0.8, -0.7, 0.7, 1.2, 1.55)
    bx("wire", -0.5, 0.1, -0.35, 0.35, 1.2, 1.6)
    for u in (-0.9, 0.6):
        for v in (-0.62, 0.62):
            bx("wire", u - 0.08, u + 0.08, v - 0.07, v + 0.07, 1.2, 2.45)
    bx(paint, -1.05, 0.75, -0.75, 0.75, 2.42, 2.55)
    for v in (-0.42, 0.42):
        bx("steel", 0.85, 1.05, v - 0.09, v + 0.09, 0.25, 2.9)
    bx("steel", 0.85, 2.3, -0.5, -0.3, 0.72, 0.84)
    bx("steel", 0.85, 2.3, 0.3, 0.5, 0.72, 0.84)
    if load:
        bx("board0", 1.1, 2.3, -1.3, 1.3, 0.84, 1.1)
        bx("board2", 1.1, 2.3, -1.3, 1.3, 1.12, 1.4)
    for u in (-1.0, 0.45):
        for v in (-0.62, 0.62):
            c = T(u, v, 0.4)
            ax = "y" if abs(d[0]) > 0.5 else "x"
            o = (c[0], c[1] - 0.15, c[2]) if ax == "y" else (c[0] - 0.15, c[1], c[2])
            k.lathe("tyre", o, ((0, 0), (0.4, 0.0), (0.4, 0.3), (0, 0.3)), axis=ax, n=16)


# ---------- 鋳床（高炉の前の、溶けた鉄が流れ出る建屋） ----------
def cast_house(k, x0, x1, y0, y1, fl=5.0, h=11.0, rise=2.6, spout=2.9, wall="clad_g", roof="roof_r"):
    """手前（+y）の妻が大きく開いた建屋。高い床の樋を溶けた鉄が流れ、口から下の鍋へ落ちる。口の先は y1 + spout"""
    P, m = k.P, k.m
    xm = (x0 + x1) / 2
    zf, ze = Z0 + fl, Z0 + h
    k.box("brick", x0, x1, y0, y1, Z0, zf - 0.4)
    k.box("concrete", x0 - 0.25, x1 + 0.25, y0, y1 + 0.5, zf - 0.4, zf)
    n = 3
    for i in range(n):                                # 床の下の暗い口
        a = x0 + (x1 - x0) * (i + 0.5) / n
        k.wall("dark", "+y", y1, a - 1.3, a + 1.3, -0.02, 0.03, Z0, Z0 + 3.0)
        k.wall("coping", "+y", y1, a - 1.6, a + 1.6, -0.02, 0.10, Z0 + 3.0, Z0 + 3.4)
    n = max(2, round((y1 - y0) / 4.4))
    for i in range(n):
        a = y0 + (y1 - y0) * (i + 0.5) / n
        F.window(k, "+x", x1, a, Z0 + 1.3, 1.9, 2.0, 2, 2, frame="sash", sill=None)
    k.box(wall, x1 - 0.3, x1, y0, y1 - 0.31, zf, ze)
    k.box(wall, x0, x0 + 0.3, y0, y1 - 0.31, zf, ze)
    wall_sheet("castE", P, "+x", x1, y0, y1, zf, ze, 0.012, 0.95, 0.07, m[wall])
    for i in range(n):
        a = y0 + (y1 - y0) * (i + 0.5) / n
        F.window(k, "+x", x1 + SHEET_OUT, a, zf + 1.6, 2.3, 2.2, 3, 2, frame="sash", sill=None)
        light_window(k, "+x", x1 + SHEET_OUT, a, zf + 1.6, 2.3, 2.2, 2, "warm_bright", nx=3)
    # 開いた妻: 両脇の柱と上の壁
    z1 = ze - 0.6
    k.box(wall, x0, x0 + 1.5, y1 - 0.3, y1, zf, z1 + 0.01)
    k.box(wall, x1 - 1.5, x1, y1 - 0.3, y1, zf, z1 + 0.01)
    k.box(wall, x0, x1, y1 - 0.3, y1, z1, ze)
    gable_wall(k, wall, "y", y1 - 0.3, 0.3, x0, x1, ze - 0.01, ze + rise)
    gable_wall(k, wall, "y", y0, 0.3, x0, x1, ze - 0.01, ze + rise)
    k.wall("truss", "+y", y1, x0 + 1.4, x1 - 1.4, 0, 0.33, z1 - 0.1, z1 + 0.35)
    for a in (x0 + 1.5, x1 - 1.5):
        k.wall("truss", "+y", y1, a - 0.2, a + 0.2, 0, 0.32, zf, z1)
    ridge_roof(k, "y", y0, y1, x0, x1, ze, ze + rise, roof)
    k.box("sash", xm - 1.5, xm + 1.5, y0 + 1.5, y1 - 1.5, ze + rise - 0.9, ze + rise + 1.3)
    ridge_roof(k, "y", y0 + 1.5, y1 - 1.5, xm - 1.5, xm + 1.5, ze + rise + 1.3, ze + rise + 1.9, roof, over=0.4)
    # 中: 照り返しの床と奥の壁、溶けた鉄の樋
    k.box("ember", x0 + 0.3, x1 - 0.3, y1 - 7.0, y1 + 0.3, zf, zf + 0.03)
    k.box("ember", x0 + 0.3, x1 - 0.3, y1 - 7.3, y1 - 7.0, zf, ze - 0.1)
    k.box("ember", x0 + 0.3, x0 + 0.36, y1 - 7.0, y1 - 0.34, zf, ze - 0.1)
    for s in (-0.75, 0.62):
        k.box("shell_dk", xm + s, xm + s + 0.13, y1 - 7.0, y1 + 1.0, zf, zf + 0.35)
    k.box("molten", xm - 0.62, xm + 0.62, y1 - 7.0, y1 + 0.95, zf + 0.04, zf + 0.22)
    k.tube("molten", ((xm, y1 + 0.7, zf + 0.12), (xm, y1 + 1.7, zf - 0.1), (xm, y1 + spout, Z0 + 3.3)), 0.36, 10, bend=1.4)
    k.tube("molten", ((xm - 0.7, y1 - 4.0, zf + 0.12), (x0 + 2.4, y1 - 2.0, zf + 0.12)), 0.3, 8)
    for s in (-1, 1):
        O.lamp(k, xm + s * (x1 - x0) * 0.36, y1 + 0.42, z1 + 0.1, 0.11)
    O.rail(k, [(x0 + 0.1, y1 + 0.42, zf), (xm - 1.4, y1 + 0.42, zf)], gap=1.8)
    O.rail(k, [(xm + 1.4, y1 + 0.42, zf), (x1 + 0.15, y1 + 0.42, zf)], gap=1.8)


def ingots(k, axis, a, c, n=4, hot=True):
    """赤く焼けた鋼塊を立てた台車"""
    L = 2.1 * n + 0.6

    def bx(mt, p0, p1, q0, q1, z0, z1):
        k.box(mt, *((a + p0, a + p1, c + q0, c + q1) if axis == "x" else (c + q0, c + q1, a + p0, a + p1)), Z0 + z0, Z0 + z1)
    bx("wagon", -L / 2, L / 2, -1.2, 1.2, 0.85, 1.25)
    for s in (-1, 1):
        rwheels(k, axis, a + s * (L / 2 - 0.9), c, 0.36)
    for i in range(n):
        u = (i - (n - 1) / 2) * 2.1
        bx("ladle", u - 0.85, u + 0.85, -0.95, 0.95, 1.25, 2.95)
        bx("molten" if hot else "slab", u - 0.55, u + 0.55, -0.65, 0.65, 2.9, 3.05)


def trestle_pipe(k, pts, r, mt="gas", gap=9.0, w=1.2):
    """太い管と、それを支える門形の脚（折れ線 (x, y, z)）"""
    k.tube(mt, pts, r, 16)
    for (ax, ay, az), (bx, by, bz) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, by - ay)
        if L < 4:
            continue
        n = max(1, round(L / gap))
        e = ((bx - ax) / L, (by - ay) / L)
        for i in range(n):
            t = (i + 0.5) / n
            x, y, z = ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t
            for s in (-w, w):
                k.bar("truss", (x - e[1] * s * 1.25, y + e[0] * s * 1.25, Z0), (x - e[1] * s, y + e[0] * s, z - r), 0.3)
            k.bar("truss", (x - e[1] * w * 1.3, y + e[0] * w * 1.3, z - r - 0.1), (x + e[1] * w * 1.3, y - e[0] * w * 1.3, z - r - 0.1), 0.34)
            k.lathe("shell_dk", (x, y, z) if abs(e[0]) < 0.5 else (x, y, z), ((r, -0.14), (r + 0.09, -0.12), (r + 0.09, 0.12), (r, 0.14)), axis="x" if abs(e[0]) > 0.5 else "y", n=20)


def clarifier(k, x, y, r=5.0, h=1.8):
    """丸い沈殿池: 低い縁・水・回る橋・真ん中の柱"""
    k.lathe("concrete", (x, y, 0), ((r + 0.35, Z0), (r + 0.35, Z0 + h), (r, Z0 + h), (r, Z0 + h - 0.6)), n=48)
    k.lathe("water", (x, y, 0), ((r, Z0 + h - 0.45), (0.0, Z0 + h - 0.45)), n=48)
    k.lathe("coping", (x, y, 0), ((r - 0.55, Z0 + h - 0.42), (r - 0.55, Z0 + h - 0.2), (r - 0.8, Z0 + h - 0.2), (r - 0.8, Z0 + h - 0.42)), n=48)
    k.rod("concrete", x, y, Z0 + h - 0.6, Z0 + h + 0.7, 0.7, n=16)
    a, b = (x - (r + 0.2) * 0.8, y + (r + 0.2) * 0.6, Z0 + h + 0.35), (x, y, Z0 + h + 0.55)
    k.bar("deck", a, b, 1.0, 0.18)
    O.rail(k, [(a[0] + 0.3, a[1] + 0.4, a[2]), (b[0] + 0.3, b[1] + 0.4, b[2])], gap=1.8)

