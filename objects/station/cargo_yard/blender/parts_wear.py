"""港の舗装（荷さばき場の部品と護岸）の汚れと雪の踏み残し（#1448）。MIT License。bpy の中だけで読み込む。

模様は升の 1 辺で一周する 4 次元の点で引くので、隣の升（別の部品でも）と切れずにつながる。
選んだ案と落とした案は docs/records/2026-12-28_port-refine.md。
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "station_plaza", "blender"))
import parts_plaza as PZ  # noqa: E402

TILE = 26.4
R = TILE / (2 * math.pi)
WET = 0.70                   # 水際の染みの濃さ（縁石の石の、水の側の端の明るさ）


def ring(k, x, y, size, shift=0.0, detail=3):
    """升で一周するむら（大きさ size m）。"""
    a, b = (k.math("MULTIPLY", v, 2 * math.pi / TILE) for v in (x, y))
    vec = k.vec(k.math("MULTIPLY", k.math("COSINE", a), R), k.math("MULTIPLY", k.math("SINE", a), R), k.math("MULTIPLY", k.math("COSINE", b), R))
    return k.noise(vec, 1.0 / size, detail, k.math("ADD", k.math("MULTIPLY", k.math("SINE", b), R), shift))


def mul(k, cur, value, color=None):
    """cur に value を掛ける（color があれば、cur と color を value で混ぜる）。"""
    mx = k.N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    if color is None:
        mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        k.L.new(cur, mx.inputs["A"])
        k.L.new(value, mx.inputs["B"])
    else:
        k.L.new(value, mx.inputs["Factor"])
        k.L.new(cur, mx.inputs["A"])
        mx.inputs["B"].default_value = (*color, 1)
    return mx.outputs["Result"]


def near_items(k, distance):
    """物の足元ほど小さい値（床だけなら 1）。"""
    ao = k.N.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = distance
    ao.samples = 32
    return ao.outputs["AO"]


def stains(k, x, y, cur, water=(), edge=0.0, spill=()):
    """床の汚れ。雪はこの上にかぶる。x・y は升の角からの m（ゲームの向き）。
    water は水の側の辺、edge は縁石・笠石の幅。spill はばら積みの山 [(荷の色, [(中心 x, 中心 y, 裾の半径)])]（升の中心が原点）。"""
    # 大きな弱いまだら（暗いむらと明るいむら）
    cur = mul(k, cur, k.ramp(ring(k, x, y, 4.5, 3.1, 4), 0.50, 0.68, 1.0, 0.91))
    cur = mul(k, cur, k.ramp(ring(k, x, y, 7.0, 19.0), 0.48, 0.66, 1.0, 1.045))
    if water:                      # 水際の濡れ帯
        far = None                 # 縁石の内側の面からの遠さ（南と東の辺は x・y の大きい側）
        for w in water:
            d = y if w in (0, 2) else x
            if w in (0, 1):
                d = k.math("SUBTRACT", TILE, d)
            d = k.math("SUBTRACT", d, edge)
            far = d if far is None else k.math("MINIMUM", far, d)
        ragged = k.math("ADD", far, k.math("MULTIPLY", k.math("SUBTRACT", 0.5, ring(k, x, y, 1.6, 71.0)), 1.6))
        cur = mul(k, cur, k.ramp(ragged, 0.3, 1.5, 0.80, 1.0))
    for n, (color, cones) in enumerate(spill):     # 山の裾に散った粒（色は山の荷）
        out = None
        for cx, cy, reach in cones:
            dx, dy = k.math("SUBTRACT", x, cx + TILE / 2), k.math("SUBTRACT", y, cy + TILE / 2)
            d = k.math("SQRT", k.math("ADD", k.math("MULTIPLY", dx, dx), k.math("MULTIPLY", dy, dy)))
            near = k.ramp(k.math("SUBTRACT", d, reach), 0.2, 1.3, 1.0, 0.0)
            out = near if out is None else k.math("MAXIMUM", out, near)
        grains = k.ramp(ring(k, x, y, 0.7, 97.0 + n, 2), 0.59, 0.66, 0.0, 0.9)
        cur = mul(k, cur, k.math("MULTIPLY", out, grains), color)
    return cur


def snow(k, x, y, amount, line, seed, joints):
    """雪の床の踏み残しのまだら。amount は今の雪の量（0〜1）。joints なら目地を雪の間に残す（荷さばき場と縁石の後ろの床）。"""
    broad = ring(k, x, y, 5.0, 113.0, 4)
    fine = ring(k, x, y, 1.4, 127.0 + seed, 4)
    mix = k.math("ADD", k.math("MULTIPLY", broad, 0.45), k.math("MULTIPLY", fine, 0.55))
    patch = k.ramp(k.math("ADD", mix, k.math("MULTIPLY", line, 0.07)), 0.45, 0.62, 0.0, 0.36)
    if not joints:
        patch = k.math("MAXIMUM", patch, k.math("MULTIPLY", line, 0.45))
    foot = k.ramp(k.math("ADD", near_items(k, 2.0), k.math("MULTIPLY", k.math("SUBTRACT", fine, 0.5), 0.5)), 0.55, 0.92, 0.60, 0.0)
    out = k.math("MAXIMUM", amount, k.math("MAXIMUM", patch, foot))
    if joints:
        out = k.math("MULTIPLY", out, k.math("SUBTRACT", 1.0, k.math("MULTIPLY", line, 0.6)))
    return out


def wet(m, water):
    """縁石・笠石の石の、水の側の端の染み。材質の写しを返す。
    手前の辺（南と東）だけに入れる。奥の辺は天端の端を暗くすると床の色に紛れて、縁が読めなくなる。"""
    water = [w for w in water if w in (0, 1)]
    if not water:
        return m
    m = m.copy()
    nt = m.node_tree
    k = PZ.Nodes(nt.nodes, nt.links)
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    cur = bsdf.inputs["Base Color"].links[0].from_socket
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"], sep.inputs[0])
    far = None
    for w in water:
        v = sep.outputs["Y" if w in (0, 2) else "X"]
        d = k.math("SUBTRACT" if w == 1 else "ADD", TILE / 2, v)           # Blender の Y は南が負
        far = d if far is None else k.math("MINIMUM", far, d)
    x, y = k.math("ADD", sep.outputs["X"], TILE / 2), k.math("SUBTRACT", TILE / 2, sep.outputs["Y"])
    ragged = k.math("ADD", far, k.math("MULTIPLY", k.math("SUBTRACT", 0.5, ring(k, x, y, 1.0, 71.0)), 0.5))
    cur = mul(k, cur, k.ramp(ragged, 0.15, 0.45, WET, 1.0))
    nt.links.new(cur, bsdf.inputs["Base Color"])
    return m
