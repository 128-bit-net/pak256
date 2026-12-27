"""打ち放しのコンクリートの材質（Blender の中で使う。#942）。MIT License。

AMI の tiled_concrete_material の代わりに pak256 で使う材質。細かい粒でなく、画面で読める大きさ（1m ≒ 7px）の物だけで質感を作る:
型枠 1 枚ごとの明るさの差と継ぎ目・薄い雨だれ・大きなむら・高さごとの明暗（縁の影、地際の汚れ）・桁の継ぎ目と周りの汚れ。
細かい粒は、本体が色を 8 段きざみに落とすと虫食いの模様になるので、入れない。
色と模様の大きさ・濃さは引数で決める（線路と道路の高架・橋でも使えるように）。継ぎ目を南・東の辺に置くこと、斜めの向きでの弱め方、
端の面の扱いは固定で、ほかの道に使うときは見直す。

座標は AMI の部品の座標（1 単位 = 2.64m、タイルの 1 辺 = 10、中心が原点）。どの模様も周期がタイルの 1 辺なので、隣の升とつながる。
高さは坂を当てる前の値（AMI の core.SLOPE_DZ）で見るので、坂でも同じ所に出る。
"""
import math

import bpy

TILE = 10.0


class Nodes:
    """材質のノードを、式の形で足すための小さな道具。値は数かノードの出力。"""

    def __init__(self, tree):
        self.tree = tree

    def math(self, kind, *args, clamp=False):
        n = self.tree.nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp = kind, clamp
        for i, v in enumerate(args):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def put(self, socket, v):
        if isinstance(v, (int, float)):
            socket.default_value = v
        else:
            self.tree.links.new(v, socket)

    def add(self, a, b):
        return self.math("ADD", a, b)

    def sub(self, a, b):
        return self.math("SUBTRACT", a, b)

    def mul(self, a, b):
        return self.math("MULTIPLY", a, b)

    def step(self, v, lo, hi):
        """v が lo で 0、hi で 1（間は直線。lo > hi なら逆向き）。"""
        return self.math("MULTIPLY", self.sub(v, lo), 1 / (hi - lo), clamp=True)

    def dark(self, amount, mask):
        """mask（0〜1）の所を amount だけ暗くする倍率。"""
        return self.sub(1.0, self.mul(mask, amount))

    def wrap(self, v):
        """v をタイルの 1 辺の周期で −5〜5 に折り返す。"""
        return self.math("WRAP", v, TILE / 2, -TILE / 2)

    def noise(self, vec, w, scale, detail=0.0):
        n = self.tree.nodes.new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D"
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        self.tree.links.new(vec, n.inputs["Vector"])
        self.put(n.inputs["W"], w)
        return n.outputs["Fac"]

    def white(self, x, y):
        n = self.tree.nodes.new("ShaderNodeTexWhiteNoise")
        n.noise_dimensions = "2D"
        c = self.tree.nodes.new("ShaderNodeCombineXYZ")
        self.put(c.inputs[0], x)
        self.put(c.inputs[1], y)
        self.tree.links.new(c.outputs[0], n.inputs["Vector"])
        return n.outputs["Value"]


def concrete(name, rgb, cloud=0.05, cloud_scale=0.9, mottle=0.0, mottle_scale=2.6, panel=None, lifts=(), lift_dark=0.12,
             bands=(), streak=None, joint=None, top_grid=None, rough=0.92):
    """材質を返す関数を返す（AMI の部品の材質の渡し方）。rgb は元の色（線形）、ほかは色に掛ける倍率を決める。
    cloud・mottle: 大きなむら・中くらいのむらの幅（±）。_scale は 1 単位あたりの細かさ
    panel: 型枠。dict(length=1 枚の長さ（10 の約数）, tone=1 枚ごとの明るさの差（±）, line=継ぎ目の暗さ, width=継ぎ目の幅, at=継ぎ目を置く位置)
    lifts: 横の打ち継ぎの線を引く高さ（縦の面だけ）。lift_dark は暗さ
    bands: 縦の面の、高さごとの倍率 [(高さ, 倍率), ...]（低い順。間は直線でつなぐ）
    top_grid: 上を向いた面の縦横の目地 (間隔, 幅, 暗さ)。間隔は 10 の約数で、升の辺からは半分ずらす
    streak: 雨だれ。dict(top=垂れ始める高さ, length=いちばん長い垂れ, dark=暗さ, scale=横の細かさ, cover=筋のある割合)
    joint: 桁の継ぎ目。dict(inset=タイルの南・東の辺から内への距離, width=すき間の幅, dark=すき間の暗さ, plate=継ぎ目の板の半幅,
           plate_k=板の明るさの倍率, dirt=周りの汚れの暗さ, reach=汚れの届く距離)。升 1 つに 1 か所（桁の長さ 26.4m）"""
    def make():
        found = bpy.data.materials.get(name)
        if found:
            return found
        from sheetlib.core import SLOPE_DZ

        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m[SLOPE_DZ] = True  # 坂の高さの属性を付けてもらう印
        tree = m.node_tree
        N = Nodes(tree)
        bsdf = tree.nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Specular IOR Level"].default_value = 0.2  # 空の青の映り込みで、日陰の面が青くなるのを抑える

        pos = tree.nodes.new("ShaderNodeSeparateXYZ")
        tree.links.new(tree.nodes.new("ShaderNodeTexCoord").outputs["Object"], pos.inputs[0])
        nor = tree.nodes.new("ShaderNodeSeparateXYZ")
        tree.links.new(tree.nodes.new("ShaderNodeNewGeometry").outputs["Normal"], nor.inputs[0])
        x, y = pos.outputs[0], pos.outputs[1]
        dz = tree.nodes.new("ShaderNodeAttribute")
        dz.attribute_name = SLOPE_DZ
        z = N.sub(pos.outputs[2], dz.outputs["Fac"])
        side = N.math("LESS_THAN", N.math("ABSOLUTE", nor.outputs[2]), 0.5)
        # 縦の面に沿う横の座標: 南北を向く面は x、東西を向く面は y
        faces_x = N.math("GREATER_THAN", N.math("ABSOLUTE", nor.outputs[0]), 0.72)

        def pick(a, b):
            """東西を向く面なら b、ほかは a"""
            return N.add(N.mul(a, N.sub(1.0, faces_x)), N.mul(b, faces_x))

        # タイルの 1 辺を周期にする: x・y を円に巻いた 4 次元のノイズ（AMI の tiled_concrete_material と同じやり方）
        rad = TILE / (2 * math.pi)
        circle = tree.nodes.new("ShaderNodeCombineXYZ")
        ax, ay = N.mul(x, 1 / rad), N.mul(y, 1 / rad)
        for i, (kind, a) in enumerate((("COSINE", ax), ("SINE", ax), ("COSINE", ay))):
            tree.links.new(N.mul(N.math(kind, a), rad), circle.inputs[i])
        w_flat = N.mul(N.math("SINE", ay), rad)
        w = N.add(w_flat, N.mul(N.mul(z, side), 1.0))
        vec = circle.outputs[0]
        ks = []
        for amount, scale, shift in ((cloud, cloud_scale, 0.0), (mottle, mottle_scale, 7.3)):
            if amount:
                n = N.noise(vec, N.add(w, shift), scale)
                ks.append(N.add(1.0, N.mul(N.sub(N.step(n, 0.3, 0.7), 0.5), 2 * amount)))

        # 桁の継ぎ目からの距離（升の周期で折り返す）。南の辺（y = −5）と東の辺（x = 5）の内側に 1 つずつ
        inset = joint["inset"] if joint else 0.0
        dx, dy = N.wrap(N.sub(x, TILE / 2 - inset)), N.wrap(N.sub(y, inset - TILE / 2))
        d_side = N.math("ABSOLUTE", pick(dx, dy))
        d_top = N.math("MINIMUM", N.math("ABSOLUTE", dx), N.math("ABSOLUTE", dy))
        # 斜めの桁の側面: 両端の辺（南・東）に、桁に沿う距離で引く（片方の座標だけで引くと、片端にだけ太い線が出る）
        turn = N.math("ABSOLUTE", nor.outputs[0])
        diag = N.mul(side, N.mul(N.math("GREATER_THAN", turn, 0.4), N.math("LESS_THAN", turn, 0.86)))
        d_side = N.add(N.mul(d_side, N.sub(1.0, diag)), N.mul(N.mul(d_top, math.sqrt(2)), diag))
        near = N.add(N.mul(d_side, side), N.mul(d_top, N.sub(1.0, side)))
        soft = N.sub(1.0, N.mul(diag, 0.55))  # 分岐では隣の桁の継ぎ目と並ぶので、斜めの側面は弱く引く

        if panel:
            t = N.math("DIVIDE", N.add(pick(dx, dy), panel.get("at", 0.0) + TILE), panel["length"])
            f = N.math("FRACT", t)
            edge = N.mul(N.math("MINIMUM", f, N.sub(1.0, f)), panel["length"])
            half = panel.get("width", 0.07) / 2
            ks.append(N.dark(panel["line"], N.mul(side, N.step(edge, half * 1.6, half * 0.4))))
            index = N.math("MODULO", N.math("FLOOR", N.add(t, 1e-4)), round(TILE / panel["length"]))
            ks.append(N.add(1.0, N.mul(N.mul(N.sub(N.white(index, faces_x), 0.5), 2 * panel["tone"]), side)))
        if top_grid:
            every, wide, dark = top_grid
            lines = []
            for v in (x, y):
                f = N.math("FRACT", N.math("DIVIDE", N.add(v, TILE + every / 2), every))
                lines.append(N.mul(N.math("MINIMUM", f, N.sub(1.0, f)), every))
            ks.append(N.dark(dark, N.mul(N.sub(1.0, side), N.step(N.math("MINIMUM", *lines), wide * 0.8, wide * 0.2))))
        for h in lifts:
            ks.append(N.dark(lift_dark, N.mul(side, N.step(N.math("ABSOLUTE", N.sub(z, h)), 0.06, 0.02))))
        if bands:
            lo, hi = bands[0][0], bands[-1][0]
            ramp = tree.nodes.new("ShaderNodeValToRGB").color_ramp
            node = tree.nodes[-1]
            while len(ramp.elements) < len(bands):
                ramp.elements.new(0.5)
            for e, (h, _) in zip(ramp.elements, bands):
                e.position = (h - lo) / (hi - lo)
            top_k = max(k for _, k in bands)
            for e, (_, k) in zip(ramp.elements, bands):
                e.color = (k / top_k,) * 3 + (1,)
            tree.links.new(N.step(z, lo, hi), node.inputs[0])
            value = tree.nodes.new("ShaderNodeSeparateColor")
            tree.links.new(node.outputs[0], value.inputs[0])
            ks.append(N.add(N.sub(1.0, side), N.mul(side, N.mul(value.outputs[0], top_k))))
        if streak or joint:
            # 縦に長い筋: 高さをほとんど入れないノイズ
            thin = N.noise(vec, N.add(w_flat, N.mul(z, 0.12)), (streak or {}).get("scale", 2.0))
        if streak:
            c = 0.5 + (0.5 - streak.get("cover", 0.35)) * 0.4
            strong = N.step(thin, c, c + 0.10)
            # 筋の濃い所ほど長く垂れる
            down = N.math("DIVIDE", N.sub(streak["top"], z), N.add(N.mul(strong, streak["length"]), 0.02))
            ks.append(N.dark(streak["dark"], N.mul(side, N.mul(strong, N.step(down, 1.0, 0.35)))))
        if joint:
            if joint.get("dirt"):
                close = N.step(near, joint["reach"], joint["width"])
                ks.append(N.dark(joint["dirt"], N.mul(N.mul(close, soft), N.step(thin, 0.36, 0.56))))
            if joint.get("plate"):
                on = N.step(near, joint["plate"] + 0.02, joint["plate"] - 0.02)
                ks.append(N.add(1.0, N.mul(N.mul(on, soft), joint["plate_k"] - 1.0)))
            half = joint["width"] / 2
            ks.append(N.dark(joint["dark"], N.mul(soft, N.step(near, half + 0.02, half - 0.02))))

        total = ks[0] if ks else 1.0
        for k in ks[1:]:
            total = N.mul(total, k)
        if joint:
            # 線路の終わりの端の面（升の辺にある、辺を向いた面）には、側面の筋・型枠・継ぎ目を描かない
            end = N.mul(side, N.math("GREATER_THAN", N.math("ABSOLUTE", pick(y, x)), TILE / 2 - 0.005))
            total = N.add(N.mul(total, N.sub(1.0, end)), N.mul(end, 0.95))
        mix = tree.nodes.new("ShaderNodeCombineColor")
        for i in range(3):
            tree.links.new(N.mul(total, rgb[i]), mix.inputs[i])
        tree.links.new(mix.outputs[0], bsdf.inputs["Base Color"])
        return m

    return make


def snowed(make, name, rgb=(0.92, 0.94, 0.97), glow=0.0, slant=0.9):
    """make の材質の写しで、上を向いた面だけを雪の色にした材質を返す関数。
    glow: 雪の面に足す明るさ。桁の影の中の小さな面が、雪に見えない灰色になるのを防ぐ（日なたが明るくなりすぎない分、元の色を下げる）
    slant: 雪の載る面の傾きの限り（法線の上向きの成分がこれより大きい面に載せる）"""
    def snow():
        found = bpy.data.materials.get(name)
        if found:
            return found
        m = make().copy()
        m.name = name
        tree = m.node_tree
        N = Nodes(tree)
        color = tree.nodes["Principled BSDF"].inputs["Base Color"]
        nor = tree.nodes.new("ShaderNodeSeparateXYZ")
        tree.links.new(tree.nodes.new("ShaderNodeNewGeometry").outputs["Normal"], nor.inputs[0])
        mix = tree.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        up = N.math("GREATER_THAN", nor.outputs[2], slant)
        tree.links.new(up, mix.inputs["Factor"])
        if glow:
            shader = tree.nodes["Principled BSDF"]
            shader.inputs["Emission Color"].default_value = (*rgb, 1)
            tree.links.new(N.mul(up, glow), shader.inputs["Emission Strength"])
            rgb_lit = tuple(v * (1 - 1.25 * glow) for v in rgb)
        tree.links.new(color.links[0].from_socket, mix.inputs[6])
        mix.inputs[7].default_value = (*(rgb_lit if glow else rgb), 1)
        tree.links.new(mix.outputs[2], color)
        return m
    return snow
