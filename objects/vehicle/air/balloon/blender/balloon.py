"""熱気球の Blender モデル（#1714）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は向き（例: sw）。
- 特定の機体は写さない。球の直径 14m・高さ 16m、籠の底が地面（z = 0）で全高 約 20m。拡大は掛けない。
- 球の皮は 16 枚の縦の布（継ぎ目がくぼみ、間がふくらむ）。1 枚おきの縦縞が会社の色。
モデルの座標（親のローカル。m）: x = 前、y = 右、z = 上。
"""
import math
import os
import sys

import bpy
from common import box, light_mat, mat, pivot, player_zone, principled

import vehicles as V


sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import litwin  # noqa: E402
import parts_air as A  # noqa: E402
from parts_lta import Expr, round_shade, strut, sun_step  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")

D = 14.0                  # 球の直径
MOUTH = 4.6               # 口（球の下の端）の高さ
H = 16.0                  # 球の高さ
GORES = 16                # 縦の布の枚数
PUFF = 0.07               # 継ぎ目の間の布のふくらみ（半径に対する割合）
BASKET = 1.2              # 籠の一辺の半分
RIM = 1.45                # 籠の縁の高さ
CREAM = (0.62, 0.475, 0.275)
# 球の形: 下からの高さの割合 → 半径の割合
PROF = ((0.0, 0.22), (0.05, 0.34), (0.15, 0.57), (0.30, 0.81), (0.45, 0.95), (0.60, 1.0), (0.74, 0.95), (0.86, 0.78), (0.94, 0.54), (0.98, 0.31), (1.0, 0.02))

def radius(u):
    return D / 2 * A.interp(PROF, u)[0]


def company_mask(e, obj):
    """会社の色の所（0・1）。1 枚おきの縦の布。obj は球の物の座標"""
    s = e.N.new("ShaderNodeSeparateXYZ")
    e.L.new(obj, s.inputs["Vector"])
    th = e.add(e.op("ARCTAN2", s.outputs["Y"], s.outputs["X"]), math.pi)   # 0 〜 2π
    gore = e.op("FLOOR", e.op("DIVIDE", th, 2 * math.pi / GORES))
    return e.lt(e.op("FRACT", e.mul(gore, 0.5)), 0.25)


def seams(e, obj):
    """布の継ぎ目の筋（0・1）"""
    s = e.N.new("ShaderNodeSeparateXYZ")
    e.L.new(obj, s.inputs["Vector"])
    x, y = s.outputs["X"], s.outputs["Y"]
    r = e.op("SQRT", e.add(e.mul(x, x), e.mul(y, y)))
    th = e.add(e.op("ARCTAN2", y, x), math.pi)
    return e.mul(e.near(th, 2 * math.pi / GORES, e.op("DIVIDE", 0.24, e.op("MAXIMUM", r, 0.1))), e.gt(r, 1.2))


def side_drop(e):
    """会社の色の段を下げる量（0〜2）。画面の右側と下のすぼまりを、生成りの縞の陰にそろえる（色の段は明るさの差が小さく、平たく見えた）"""
    g = e.N.new("ShaderNodeNewGeometry")
    s = e.N.new("ShaderNodeSeparateXYZ")
    e.L.new(g.outputs["Normal"], s.inputs["Vector"])
    right = e.mul(e.add(s.outputs["X"], s.outputs["Y"]), math.sqrt(0.5))        # 画面の右向き（カメラは z まわりに 45°）
    side = e.op("MULTIPLY", e.sub(right, 0.15), 1.8, clamp=True)
    low = e.op("MULTIPLY", e.sub(0.15, s.outputs["Z"]), 1.8, clamp=True)
    return e.add(side, low)


def envelope_material():
    m = bpy.data.materials.new("balloon_envelope")
    nt, N, Lk, b = principled(m)
    e = Expr(N, Lk)
    obj = N.new("ShaderNodeTexCoord").outputs["Object"]
    col = A._rgb(N, CREAM)
    col = A._mix(N, Lk, 1.0, col, A._noise(N, Lk, obj, 0.5, 0.03), "MULTIPLY")
    col = A._mix(N, Lk, company_mask(e, obj), col, A._rgb(N, A.UNDER))   # 会社の色の面の下は灰（parts_air の決まり）
    col = A._mix(N, Lk, 1.0, col, round_shade(N, Lk), "MULTIPLY")
    mask = seams(e, obj)
    col = A._mix(N, Lk, mask, col, A._mix(N, Lk, 1.0, col, A._rgb(N, (0.66,) * 3), "MULTIPLY"))
    Lk.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.62
    b.inputs["Specular IOR Level"].default_value = 0.25

    def extra(N2, L2, obj2, v):
        e2 = Expr(N2, L2)
        step = e2.sub(sun_step(e2, 2.8, 4.5, 2.0), e2.add(seams(e2, obj2), side_drop(e2)))
        return e2.mul(e2.op("MAXIMUM", step, 1.0), company_mask(e2, obj2))
    player_zone(m, 4, shade=False, extra=extra)
    return m


def envelope(mt, P):
    k = GORES * 8
    us = [0.0, 0.015] + [0.03 + 0.0094 * i for i in range(101)] + [0.985, 0.996]
    rings = []
    for u in us:
        r0, ring = radius(min(u, 1.0)), []
        for i in range(k):
            t = 2 * math.pi * i / k
            r = r0 * (1 - PUFF * (1 - abs(math.sin(GORES * t / 2)) ** 0.8))
            ring.append((r * math.cos(t), r * math.sin(t), MOUTH + H * u))
        rings.append(ring)
    A.loft("envelope", rings, mt, P, smooth=True)


def build(direction):
    """気球を、向き direction で組む"""
    P = pivot("balloon", (0.0, 0.0, 0.0), V.HEADING[direction])
    bpy.context.view_layer.update()       # litwin.spot が親の向きを読む
    wicker = A.paint("balloon_wicker", (0.24, 0.12, 0.045), rough=0.8)
    weave = A.paint("balloon_weave", (0.12, 0.055, 0.022), rough=0.8)
    rope = mat("balloon_rope", (0.055, 0.045, 0.035), rough=0.8)
    burner = mat("balloon_burner", (0.10, 0.10, 0.11), rough=0.5, metal=0.4)
    skirt = mat("balloon_skirt", (0.035, 0.030, 0.028), rough=0.9, spec=0.1)
    flame = light_mat(burner, "window")   # 昼は暗い金具、夜だけ暖色に灯る
    # 籠
    box("basket", -BASKET, BASKET, -BASKET, BASKET, 0.0, RIM - 0.2, wicker, bevel=0.18, parent=P)
    box("rim", -BASKET - 0.1, BASKET + 0.1, -BASKET - 0.1, BASKET + 0.1, RIM - 0.2, RIM, weave, bevel=0.07, parent=P)
    for z in (0.35, 0.75):
        box(f"weave{z}", -BASKET - 0.02, BASKET + 0.02, -BASKET - 0.02, BASKET + 0.02, z, z + 0.08, weave, bevel=0.03, parent=P)
    # 籠の四隅から口へ張る綱と、バーナーの枠
    r = radius(0.0) * 0.96
    for sx in (-1, 1):
        for sy in (-1, 1):
            top = (sx * r * 0.707, sy * r * 0.707, MOUTH + 0.1)
            strut(f"rope{sx}{sy}", (sx * (BASKET - 0.05), sy * (BASKET - 0.05), RIM), top, 0.12, rope, P)
    for sx in (-1, 1):
        strut(f"frame{sx}", (sx * 0.55, -0.55, 3.2), (sx * 0.55, 0.55, 3.2), 0.09, burner, P)
    box("burner", -0.38, 0.38, -0.38, 0.38, 3.0, 3.45, burner, bevel=0.08, parent=P)
    # 口の下の暗い帯（口の中に見える陰）
    ring = lambda z, q: [(q * math.cos(2 * math.pi * i / 32), q * math.sin(2 * math.pi * i / 32), z) for i in range(32)]
    A.loft("skirt", [ring(MOUTH - 0.7, r * 0.82), ring(MOUTH + 0.05, radius(0.0))], skirt, P)
    envelope(envelope_material(), P)
    litwin.spot("flame", P, (0.0, 0.0, 3.15), 4, 4, flame)
    return P
