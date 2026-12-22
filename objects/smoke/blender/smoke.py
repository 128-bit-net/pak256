"""煙 4 種の Blender のモデル（docs/smoke.md）。MIT License。tools/blender/run.py が読む。

変種の名前は <煙>_<コマ>（chimney_0 など）。1 コマを 128px の四角（3 倍）に描き、粒の中心を四角の真ん中に置く。セルの中の置き場所・色・半透明の段は finish.py。
- 縁がほどけて薄れる、柔らかい煙（ボリューム）。濃さの模様は手続きで作る。カメラと太陽は建物・車両と同じ（common.setup）。
- 全部のコマが同じ模様を使う。粒の半径で割った座標で模様を読むので、煙が大きくなると模様も一緒に広がり、コマの間で形が飛ばない。
  少しずつ形が変わるのは、4 次元の模様の 4 つ目の軸（時間）を進めるため。
- 模様は、いったん格子に焼いてから描く（ジオメトリノードの Volume Cube）。描きながら計算すると遅い。

式の中の長さの単位は、粒の半径を 1 とした物。
"""
import os
import sys

import bpy
import common

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from finish import BOX  # noqa: E402
from smoke_spec import BY_STEM, SMOKES, frame_values, share  # noqa: E402

CELL = BOX
ORIGIN_Y = BOX // 2
VARIANTS = tuple(f"{s['stem']}_{i}" for s in SMOKES for i in range(s["frames"]))

SIZE = 1.7      # 焼く立方体の半分の辺
RES = 112       # 焼く格子の細かさ
CHURN = 0.55    # 最初から最後のコマまでに、模様の時間を進める量
ALBEDO = 0.97


class Graph:
    """式の形で節をつなぐ。"""

    def __init__(self, tree):
        self.N, self.L = tree.nodes, tree.links

    def put(self, a, socket):
        if isinstance(a, bpy.types.NodeSocket):
            self.L.new(a, socket)
        else:
            socket.default_value = a

    def math(self, op, *args):
        n = self.N.new("ShaderNodeMath")
        n.operation = op
        for k, a in enumerate(args):
            self.put(a, n.inputs[k])
        return n.outputs[0]

    def vec(self, op, *args):
        n = self.N.new("ShaderNodeVectorMath")
        n.operation = op
        for k, a in enumerate(args):
            self.put(a, n.inputs["Scale" if op == "SCALE" and k == 1 else k])
        return n.outputs["Value" if op == "LENGTH" else "Vector"]

    def noise(self, v, w, scale, detail, rough=0.5, color=False):
        n = self.N.new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D"
        for name, a in (("Vector", v), ("W", w), ("Scale", scale), ("Detail", detail), ("Roughness", rough)):
            self.put(a, n.inputs[name])
        return n.outputs["Color" if color else "Fac"]

    def ramp(self, x, lo, hi):
        n = self.N.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        for k, a in enumerate((x, lo, hi, 0.0, 1.0)):
            self.put(a, n.inputs[k])
        return n.outputs[0]


def density(g, p, seed, t, f):
    """球の中の濃さを、大きなむらでほどいて薄くする。f は 0（出た所）〜1（消える前）。"""
    warp = g.vec("SCALE", g.vec("SUBTRACT", g.noise(p, seed + t * 0.5, 1.1, 2.0, color=True), (0.5, 0.5, 0.5)), 0.9 + 0.5 * f)
    q = g.vec("ADD", p, warp)
    n = g.noise(q, seed + 7 + t, 1.7, 5.0, 0.58)
    ragged = g.math("MULTIPLY", g.math("SUBTRACT", 0.5, n), 1.5 + 1.1 * f)
    return g.ramp(g.math("ADD", g.vec("LENGTH", q), ragged), 1.05, 0.15)


def scene():
    """煙だけの描き方（ボリュームは跳ね返りが要る。空は色を付けない）。"""
    sc = bpy.context.scene
    sc.render.image_settings.color_depth = "16"
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.92, 0.92, 0.92, 1)
    sc.cycles.samples = 24
    sc.cycles.volume_bounces = 4
    sc.cycles.max_bounces = 12
    sc.cycles.volume_step_rate = 1.5


def build(variant):
    scene()
    stem, index = variant.rsplit("_", 1)
    spec, i = BY_STEM[stem], int(index)
    f = share(spec, i)
    radius_m = frame_values(spec, "radius")[i] / common.PXM

    m = bpy.data.materials.new("smoke")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    vol = N.new("ShaderNodeVolumePrincipled")
    L.new(vol.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Volume"])
    # 濃さは「半径 1 つ分を進む間に減る量」で決める。大きくなっても見た目の濃さが、値のとおりに変わる
    vol.inputs["Density"].default_value = frame_values(spec, "thick")[i] / radius_m
    vol.inputs["Color"].default_value = (ALBEDO,) * 3 + (1,)

    tree = bpy.data.node_groups.new("bake", "GeometryNodeTree")
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    g = Graph(tree)
    p = g.vec("SCALE", g.N.new("GeometryNodeInputPosition").outputs[0], 1 / radius_m)
    cube = g.N.new("GeometryNodeVolumeCube")
    side = radius_m * SIZE
    for name, v in (("Density", density(g, p, spec["seed"], f * CHURN, f)), ("Min", (-side,) * 3), ("Max", (side,) * 3),
                    ("Resolution X", RES), ("Resolution Y", RES), ("Resolution Z", RES)):
        g.put(v, cube.inputs[name])
    paint = g.N.new("GeometryNodeSetMaterial")
    paint.inputs["Material"].default_value = m
    g.L.new(cube.outputs[0], paint.inputs[0])
    g.L.new(paint.outputs[0], g.N.new("NodeGroupOutput").inputs[0])
    o = bpy.data.objects.new("smoke", bpy.data.meshes.new("smoke"))
    bpy.context.scene.collection.objects.link(o)
    o.modifiers.new("bake", "NODES").node_group = tree
