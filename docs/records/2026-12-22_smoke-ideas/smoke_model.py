"""煙 4 種の案 A・B を Blender のボリュームで描く（#913）。MIT License。

    blender -b --factory-startup --python-exit-code 1 --python smoke_model.py -- <出力のフォルダ（絶対パス）> [描く物 ...]

- 描く物は `<案>_<煙>`（例 a_chimney）か `<案>_<煙>_<コマ>`。省くと 2 案 × 4 種の全部。
- 1 コマごとに `<案>_<煙>_<コマ>_raw.png`（16 ビットの RGBA、3 倍）を書く。セルの中の置き場所と、色・半透明の段に落とすのは finish.py。
- カメラ・太陽・空は本番の建物や車両と同じ（tools/blender/common.py の setup）。粒の中心を画面の真ん中に置く。
- 全部のコマが同じ模様を使う。粒の半径で割った座標で模様を読むので、煙が大きくなると模様も一緒に広がり、コマの間で形が飛ばない。
  少しずつ形が変わるのは、4 次元の模様の 4 つ目の軸（時間）を進めるため。

長さの単位は、粒の半径を 1 とした物。
"""
import math
import os
import random
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools", "blender"))
sys.path.insert(0, HERE)
import common  # noqa: E402
from smoke_spec import CELL, IDEAS, KINDS, SS  # noqa: E402


SIZE = 1.7      # 焼く立方体の半分の辺（粒の半径を 1 とした長さ）
RES = 112       # 焼く格子の細かさ


class Graph:
    """式の形で節をつなぐ。"""

    def __init__(self, tree):
        self.N, self.L = tree.nodes, tree.links

    def math(self, op, *args):
        n = self.N.new("ShaderNodeMath")
        n.operation = op
        self.feed(n, args)
        return n.outputs[0]

    def vec(self, op, *args):
        n = self.N.new("ShaderNodeVectorMath")
        n.operation = op
        for k, a in enumerate(args):
            if op == "SCALE" and k == 1:
                self.put(a, n.inputs["Scale"])
            else:
                self.put(a, n.inputs[k])
        return n.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT") else "Vector"]

    def put(self, a, socket):
        if isinstance(a, bpy.types.NodeSocket):
            self.L.new(a, socket)
        else:
            socket.default_value = a

    def feed(self, n, args):
        for k, a in enumerate(args):
            self.put(a, n.inputs[k])

    def noise(self, v, w, scale, detail, rough=0.5, color=False):
        n = self.N.new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D"
        self.put(v, n.inputs["Vector"])
        self.put(w, n.inputs["W"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        return n.outputs["Color" if color else "Fac"]

    def balls(self, v, w, scale, smooth=0.35):
        """いちばん近い点からの距離（丸いこぶの模様）。4 次元は 1 コマで 1 分を超えるので、3 次元の模様を時間 w でずらす。"""
        n = self.N.new("ShaderNodeTexVoronoi")
        n.voronoi_dimensions = "3D"
        n.feature = "SMOOTH_F1"
        self.put(self.vec("ADD", v, (w, -0.6 * w, -1.3 * w)), n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Smoothness"].default_value = smooth
        return n.outputs["Distance"]

    def ramp(self, x, lo, hi, a=0.0, b=1.0):
        n = self.N.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        self.feed(n, (x, lo, hi, a, b))
        return n.outputs[0]


def density_soft(g, p, seed, t, f, px):
    """案 A。球の中の濃さを、大きなむらでほどいて薄くする。f は 0（出た所）〜1（消える前）。"""
    warp = g.vec("SCALE", g.vec("SUBTRACT", g.noise(p, seed + t * 0.5, 1.1, 2.0, color=True), (0.5, 0.5, 0.5)), 0.9 + 0.5 * f)
    q = g.vec("ADD", p, warp)
    r = g.vec("LENGTH", q)
    n = g.noise(q, seed + 7 + t, 1.7, 5.0, 0.58)
    body = g.ramp(g.math("ADD", r, g.math("MULTIPLY", g.math("SUBTRACT", 0.5, n), 1.5 + 1.1 * f)), 1.05, 0.15)
    return body


def lumps(seed, f):
    """案 B の雲を組む丸い玉（中心, 半径）。真ん中の 1 つを、下は大きく上は小さい玉で囲む。コマが進むと少し離れる。"""
    rnd = random.Random(f"lumps:{seed}")
    out = [((0.0, 0.0, -0.05), 0.60)]
    for ring, (n, height, dist, size) in enumerate(((6, -0.22, 0.48, 0.38), (6, 0.16, 0.56, 0.36), (4, 0.52, 0.36, 0.33))):
        turn = rnd.uniform(0, math.tau)
        for k in range(n):
            a = turn + math.tau * (k + rnd.uniform(-0.45, 0.45)) / n
            d = dist * rnd.uniform(0.88, 1.12) * (1 + 0.10 * f)
            out.append(((d * math.cos(a), d * math.sin(a), height + rnd.uniform(-0.08, 0.08)), size * rnd.uniform(0.72, 1.28) * (1 - 0.06 * f)))
    return out


def density_billow(g, p, seed, t, f, px):
    """案 B。丸い玉を寄せ、表面に小さなこぶを付けた、形のある雲。コマが進むと表面から細かくほどける。"""
    e = 0.40 + 0.60 * f         # ほどけ具合。0 から始めると、最初のコマの縁が硬くて石に見える
    s = None
    for c, size in lumps(seed, f):
        d = g.math("SUBTRACT", g.vec("LENGTH", g.vec("SUBTRACT", p, c)), size)
        s = d if s is None else g.math("SMOOTH_MIN", s, d, 0.16)
    small = g.balls(p, seed + 5 + t * 0.4, 3.3, 0.1)
    fine = g.noise(p, seed + 9 + t, 3.6, 4.0, 0.6)
    s = g.math("ADD", s, g.math("MULTIPLY", g.math("SUBTRACT", small, 0.40), 0.20 * min(1, px / 30)))   # 小さい煙では 2px のこぶになり、しわに見えるので弱める
    s = g.math("ADD", s, g.math("MULTIPLY", g.math("SUBTRACT", fine, 0.5 - 0.10 * e), 0.10 + 0.75 * e))
    return g.ramp(s, 0.05 + 0.03 * e, -0.05 - 0.17 * e)


def cloud(idea, kind, i):
    """濃さの模様を、いったん立方体の格子（ジオメトリノードの Volume Cube）に焼いてから描く。
    描きながら模様を計算すると、案 B は 1 コマで 1 分を超えるため。"""
    spec, k = IDEAS[idea], KINDS[kind]
    radius_m = k["radius"][i] / common.PXM
    f = i / (len(k["radius"]) - 1)
    m = bpy.data.materials.new("smoke")
    m.use_nodes = True
    m.node_tree.nodes.clear()
    out, vol = m.node_tree.nodes.new("ShaderNodeOutputMaterial"), m.node_tree.nodes.new("ShaderNodeVolumePrincipled")
    m.node_tree.links.new(vol.outputs[0], out.inputs["Volume"])
    # 濃さは「半径 1 つ分を進む間に減る量」で決める。大きくなっても見た目の濃さが、値のとおりに変わる
    vol.inputs["Density"].default_value = k["thick_" + idea][i] / radius_m
    vol.inputs["Color"].default_value = (spec["albedo"],) * 3 + (1,)

    tree = bpy.data.node_groups.new("bake", "GeometryNodeTree")
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    g = Graph(tree)
    p = g.vec("SCALE", g.N.new("GeometryNodeInputPosition").outputs[0], 1 / radius_m)
    d = (density_soft if idea == "a" else density_billow)(g, p, k["seed_" + idea], f * spec["churn"], f, k["radius"][i])
    cube = g.N.new("GeometryNodeVolumeCube")
    side = radius_m * SIZE
    for name, v in (("Density", d), ("Min", (-side,) * 3), ("Max", (side,) * 3),
                    ("Resolution X", RES), ("Resolution Y", RES), ("Resolution Z", RES)):
        g.put(v, cube.inputs[name])
    paint = g.N.new("GeometryNodeSetMaterial")
    g.L.new(cube.outputs[0], paint.inputs[0])
    paint.inputs["Material"].default_value = m
    g.L.new(paint.outputs[0], g.N.new("NodeGroupOutput").inputs[0])
    o = bpy.data.objects.new("smoke", bpy.data.meshes.new("smoke"))
    bpy.context.scene.collection.objects.link(o)
    o.modifiers.new("bake", "NODES").node_group = tree


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, want = argv[0], argv[1:]
    for idea in IDEAS:
        for kind in KINDS:
            for i in range(len(KINDS[kind]["radius"])):
                key = f"{idea}_{kind}_{i}"
                if want and not any(key == w or key.startswith(w + "_") for w in want):
                    continue
                sc = common.setup(CELL, CELL // 2, SS, IDEAS[idea]["samples"])
                sc.render.image_settings.color_depth = "16"
                sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.92, 0.92, 0.92, 1)
                sc.cycles.volume_bounces = IDEAS[idea]["bounces"]
                sc.cycles.max_bounces = 12
                sc.cycles.volume_step_rate = 1.5
                cloud(idea, kind, i)
                t = time.time()
                common.render(os.path.join(out, key + "_raw.png"))
                print(f"[smoke] {key} {time.time() - t:.1f}s", flush=True)


main()
