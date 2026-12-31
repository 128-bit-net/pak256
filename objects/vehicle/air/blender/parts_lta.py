"""空に浮く物（飛行船・気球）のモデルが共有する部品（#1714。元は airship.py の #1713）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る）。モデルは自分のフォルダから `sys.path` にこのフォルダを足して `import parts_lta` する。
- `Expr`: 材質の節点で式を組む。`sun_step`: 会社の色の段（日なたほど明るい）。`round_shade`: 下を向く面ほど暗くして、大きな丸みを読めるようにする。
- `strut`: 2 点を結ぶ丸い棒。
形や色を変えると、読み込む物の絵が全部変わる（直したら `tools/redraw_check.py --blender`）。
"""
import math

import bpy
from mathutils import Vector

import parts_air as A

SUN = (-0.542, -0.542, 0.643)   # 日の向き（common.setup の太陽。Blender の世界の座標）


class Expr:
    """材質の節点で式を組む（数か、節点の出力を受ける）"""
    def __init__(self, N, Lk):
        self.N, self.L = N, Lk

    def op(self, name, a, b=None, clamp=False):
        n = self.N.new("ShaderNodeMath")
        n.operation, n.use_clamp = name, clamp
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            elif v is not None:
                self.L.new(v, n.inputs[i])
        return n.outputs[0]

    def add(self, a, b): return self.op("ADD", a, b)
    def sub(self, a, b): return self.op("SUBTRACT", a, b)
    def mul(self, a, b): return self.op("MULTIPLY", a, b)
    def lt(self, a, b): return self.op("LESS_THAN", a, b)
    def gt(self, a, b): return self.op("GREATER_THAN", a, b)

    def near(self, v, pitch, w):
        """v が pitch の倍数から w / 2 以内なら 1"""
        f = self.op("FRACT", self.add(self.op("DIVIDE", v, pitch), 100.5))
        return self.lt(self.mul(self.op("ABSOLUTE", self.sub(f, 0.5)), pitch), self.op("MULTIPLY", w, 0.5))

    def sun(self):
        """面と日の向きの内積（世界の法線）"""
        g = self.N.new("ShaderNodeNewGeometry")
        d = self.N.new("ShaderNodeVectorMath")
        d.operation = "DOT_PRODUCT"
        self.L.new(g.outputs["Normal"], d.inputs[0])
        d.inputs[1].default_value = SUN
        return d.outputs["Value"]

    def grey(self, v):
        c = self.N.new("ShaderNodeCombineColor")
        for k in ("Red", "Green", "Blue"):
            self.L.new(v, c.inputs[k])
        return c.outputs[0]


def sun_step(e, k=3.1, mid=4.3, low=2.0):
    """会社の色の段 + 1。日なたほど明るく（既定は段 1〜6）。曲面の丸みが会社の色の中でも読めるようにする"""
    return e.op("MINIMUM", e.op("MAXIMUM", e.add(e.mul(e.sun(), k), mid), low), 7.0)


def round_shade(N, Lk):
    """空と地面の映り（parts_air._sky と同じ考え）。下を向く面ほど暗い地面を映し、大きな胴の丸みが 8 段きざみの色でも読めるようにする"""
    g, s = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeSeparateXYZ")
    Lk.new(g.outputs["Normal"], s.inputs["Vector"])
    e = Expr(N, Lk)
    ramp = N.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.05, (0.40, 0.40, 0.39, 1)
    els[1].position, els[1].color = 0.92, (1.0, 1.0, 1.0, 1)
    for pos, v in ((0.38, 0.60), (0.55, 0.78), (0.74, 0.94)):
        els.new(pos).color = (v, v, v, 1)
    Lk.new(e.add(e.mul(s.outputs["Z"], 0.5), 0.5), ramp.inputs["Fac"])
    return ramp.outputs["Color"]


def strut(name, p0, p1, r, m, P):
    """2 点を結ぶ丸い棒"""
    a, b = Vector(p0), Vector(p1)
    w = (b - a).normalized()
    u = w.cross(Vector((0, 0, 1)) if abs(w.z) < 0.9 else Vector((1, 0, 0))).normalized()
    v = w.cross(u)
    A.loft(name, [[tuple(c + r * (math.cos(t) * u + math.sin(t) * v)) for t in (math.pi * i / 5 for i in range(10))] for c in (a, b)], m, P)
