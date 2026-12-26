"""Blender で描く線路の車両の、屋根の描き込みの共通部品（#1029）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る。モデルは `from roof_parts import ...`）。
気動車 2 形・ディーゼル機関車 2 形（標準軌と広軌）と付随車 2 形（標準軌）の中くらいの灰の屋根と、郵便車の通風器が使う。
世代 1 の気動車 3 形（標準軌・広軌・狭軌）・付随車・客車の屋根は `roof_marks`・`disc`・`SLOT` を使う（灰は別。#1243）。
ディーゼル機関車の世代 1 の 3 形は `roof_marks`・`disc`・`hold`・`SLOT` を使う（#1243）。
路面電車・市電・路線バスの屋根も継ぎ目の塗り `roof_marks` などを使う（#1243）。
座標はモデルの座標（親のローカル。m）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
形や色を変えると、読み込む車両の絵が全部変わる（直したら `tools/redraw_check.py --blender`）。
"""
import vehicles as V
from common import box, cyl, mat, mul, scalar_to_color
from gap import GAP_TRIM_M

# 屋根の灰。空の青みを打ち消し、描いた色が R・G・B とも 8 段の真ん中（140 前後）でそろう値（ゲームで赤紫や緑のまだらが出ない）
ROOF = (0.253, 0.250, 0.243)
VENT = (0.40, 0.39, 0.383)       # 丸い通風器（屋根より明るい灰）
FANBOX = (0.35, 0.341, 0.336)    # 放熱器の箱（広い面なので、通風器より控えめに明るく）
SLOT = (0.05, 0.05, 0.055)       # ファン・排気筒の暗い灰


def hold(L, x0, x1):
    """gap.trim_ends が前後の半分の部品を寄せる分を、先に戻した x の範囲（描いた絵で x0..x1 に来る。並びの間隔が真ん中で詰まらない）。L は車両の長さ。"""
    x0, x1 = min(x0, x1), max(x0, x1)
    d = GAP_TRIM_M if x0 >= -L / 2 else -GAP_TRIM_M if x1 <= -L / 2 else 0.0
    return x0 + d, x1 + d


def roof_marks(color, seams=(), soot=(), origin=0.0, seam_k=0.72, half=0.14):
    """屋根の色 color に、継ぎ目と煤を塗る（mat の base_node に渡す）。屋根の面に塗るので、肩の丸みに沿い、縁で途切れない。
    seams: 継ぎ目の x（幅 half × 2。真横で約 2px、正面で約 1px）。soot: 煤 (x, 前後の半径, 左右の半径, 真ん中の濃さ)。origin は物の原点の x。"""
    def node(N, L, tc, sep):
        def calc(op, a, b):
            n = N.new("ShaderNodeMath")
            n.operation = op
            for i, v in enumerate((a, b)):
                if isinstance(v, (int, float)):
                    n.inputs[i].default_value = v
                else:
                    L.new(v, n.inputs[i])
            return n.outputs[0]

        x, y = calc("ADD", sep.outputs["X"], origin), sep.outputs["Y"]
        k = calc("ADD", 1.0, 0.0)
        for c in seams:
            on = calc("LESS_THAN", calc("ABSOLUTE", calc("SUBTRACT", x, c), 0.0), half)
            k = calc("MULTIPLY", k, calc("SUBTRACT", 1.0, calc("MULTIPLY", on, 1 - seam_k)))
        for c, rx, ry, dark in soot:   # 楕円の中心からなだらかに薄くなる 1 つの汚れ（むらや筋にしない）
            u, v = calc("DIVIDE", calc("SUBTRACT", x, c), rx), calc("DIVIDE", y, ry)
            r2 = calc("ADD", calc("MULTIPLY", u, u), calc("MULTIPLY", v, v))
            fade = calc("MAXIMUM", calc("SUBTRACT", 1.0, r2), 0.0)
            k = calc("MULTIPLY", k, calc("SUBTRACT", 1.0, calc("MULTIPLY", fade, dark)))
        rgb = N.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = (*color, 1)
        return mul(N, L, rgb.outputs[0], scalar_to_color(N, L, k))
    return node


def roof_mat(name, **marks):
    """屋根の灰の材質。marks は roof_marks の seams・soot・origin（省くと無地）。"""
    return mat(name, ROOF, rough=0.7, spec=0.3, base_node=roof_marks(ROOF, **marks))


def disc(P, L, name, x, r, z0, z1, m):
    """屋根の上の丸い物（通風器・ファン）。親の幅の拡大（RAIL_WIDTH_SCALE）を戻して、上から見て円にする。"""
    xa, xb = hold(L, x - r, x + r)
    o = cyl(name, (xa + xb) / 2, 0, (z0 + z1) / 2, r, z1 - z0, "z", m, verts=24, parent=P)
    o.scale = (1.0, 1 / V.RAIL_WIDTH_SCALE, 1.0)
    return o


def fan_box(P, L, x0, x1, half, h, fans, r, m_box, m_fan):
    """屋根（高さ h）の上の放熱器: 明るい灰の低い箱に、暗いファンを並べる。fans はファンの x。"""
    xa, xb = hold(L, x0, x1)
    box("radbox", xa, xb, -half, half, h - 0.03, h + 0.1, m_box, bevel=0.05, parent=P)
    for i, x in enumerate(fans):
        disc(P, L, f"fan{i}", x, r, h + 0.04, h + 0.12, m_fan)
