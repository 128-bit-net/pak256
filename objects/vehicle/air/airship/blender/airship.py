"""小型の旅客飛行船の Blender モデル（#1713）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は向き（例: sw）。
- 特定の機体は写さない。胴 28 単位（46.2m）・直径 9m・全高 13m。胴の真ん中が基準点、ゴンドラの底が地面（z = 0）。拡大は掛けない。
- 色と形の組は DESIGNS の表。本番は cream（生成りの布がふくらむ胴。胴の横の帯と方向舵が会社の色）。
  silver（銀灰の布と格子の骨。十字の尾翼が会社の色）は大型の飛行船のために残した組（assemble("silver", 向き) で組む）。
- 木のゴンドラ・発動機の台・尾の灯は、2 つの組で同じ部品を使う。
モデルの座標（親のローカル。m）: x = 前、y = 右、z = 上。
"""
import math
import os
import sys

import bpy
from common import box, light_mat, mat, pivot, player_zone, principled
from vehicle_parts import mesh

import vehicles as V


sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import litwin  # noqa: E402
import parts_air as A  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")

L = 46.2                  # 胴の長さ（28 単位）
R = 4.5                   # 胴の半径
ZC = 8.5                  # 胴の軸の高さ
SUN = (-0.542, -0.542, 0.643)   # 日の向き（common.setup の太陽。Blender の世界の座標）

# prof: 機首からの割合 → 半径の割合。sides: 縦の骨（うね）の数。rings: 輪の間隔（m）。puff: 骨の間の布のふくらみ（0 = 平らな面）。
# *_w・*_k: 骨と輪の線の太さ（m）と濃さ（掛ける値）。band: 胴の横の帯を会社の色にする。色は線形
# nose: 機首の金具の長さ（m）。engine: 発動機の (x, y, z)。fins: 尾翼の (角, 骨の線の間隔か None, 会社の色にする所, 断面の表)
CROSS = ((1.0, -11.6, 11.0), (3.6, -14.8, 7.8), (4.2, -15.6, 7.0), (4.5, -16.5, 5.8))
FIN = ((0.6, -11.8, 10.4), (1.6, -14.2, 8.2), (2.8, -15.8, 6.8), (3.9, -16.7, 5.9), (4.6, -17.5, 4.9), (5.0, -18.7, 3.2))
STAB = ((0.4, -14.6, 7.6), (2.6, -16.0, 6.3), (3.6, -16.7, 5.4), (4.1, -17.8, 3.7))
DESIGNS = {
    "cream": dict(prof=((0.0, 0.05), (0.01, 0.30), (0.03, 0.50), (0.07, 0.72), (0.14, 0.91), (0.23, 0.99), (0.31, 1.0), (0.45, 0.97), (0.60, 0.85),
                        (0.75, 0.63), (0.88, 0.36), (0.96, 0.15), (1.0, 0.04)),
                  sides=16, rings=7.0, puff=0.055, color=(0.62, 0.475, 0.275), rib_w=0.22, rib_k=0.62, ring_w=0.20, ring_k=0.80, tint=0.05, band=True,
                  nose=0.25, engine=(-10.2, 2.1, 3.75), fins=((90, None, "rudder", FIN), (0, None, None, STAB), (180, None, None, STAB))),
    "silver": dict(prof=((0.0, 0.05), (0.012, 0.25), (0.04, 0.47), (0.09, 0.70), (0.16, 0.88), (0.25, 0.98), (0.35, 1.0), (0.58, 1.0), (0.70, 0.93),
                         (0.80, 0.78), (0.89, 0.54), (0.96, 0.27), (1.0, 0.05)),
                   sides=16, rings=3.3, puff=0.0, color=(0.465, 0.50, 0.545), rib_w=0.26, rib_k=0.56, ring_w=0.24, ring_k=0.66, tint=0.09, band=False,
                   nose=0.75, engine=(-9.6, 3.0, 2.9), fins=tuple((a, 1.25, "all", CROSS) for a in (0, 90, 180, 270))),
}


# ---------------- 節点の小さな道具 ----------------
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

    def polar(self, obj):
        """物の座標 → (x, 軸からの距離, 角。0 = 横・π/2 = 上。左右は同じ値, 軸からの高さ)"""
        s = self.N.new("ShaderNodeSeparateXYZ")
        self.L.new(obj, s.inputs["Vector"])
        y, z = self.op("ABSOLUTE", s.outputs["Y"]), self.sub(s.outputs["Z"], ZC)
        r = self.op("SQRT", self.add(self.mul(y, y), self.mul(z, z)))
        return s.outputs["X"], r, self.op("ARCTAN2", z, y), z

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


def band_step(e):
    """胴の帯の段 + 1（段 4〜6）。帯は細いので、陰の側で濃い線に見えないように、日なたと日陰の差を小さくする"""
    return sun_step(e, 1.6, 5.4, 5.0)


def hull_lines(e, obj, d):
    """胴の縦の骨の筋・輪の線の (筋, 輪) の印（0〜1）"""
    x, r, th, _ = e.polar(obj)
    ring = e.near(x, d["rings"], d["ring_w"])
    step = 2 * math.pi / d["sides"]
    w = e.op("DIVIDE", d["rib_w"], e.op("MAXIMUM", r, 0.1))      # 太さは m でそろえる
    rib = e.mul(e.near(th, step, w), e.op("MULTIPLY", e.sub(r, 0.9), 0.8, clamp=True))   # 先の細る所では消す（黒い塊にしない）
    if d["band"]:                        # 帯の縁に沿う骨の筋は、帯の縁が欠けた線に見えるので消す
        rib = e.mul(rib, e.gt(e.op("ABSOLUTE", e.sub(th, step / 2)), step * 0.75))
    return rib, ring


def band(e, obj, d):
    """胴の横の帯（横のうね 1 本分）の印（0・1）"""
    th, step = e.polar(obj)[2], 2 * math.pi / d["sides"]
    return e.mul(e.gt(th, 0.02), e.lt(th, step - 0.02))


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


def hull_material(key, d):
    m = bpy.data.materials.new(f"airship_{key}")
    nt, N, Lk, b = principled(m)
    e = Expr(N, Lk)
    obj = N.new("ShaderNodeTexCoord").outputs["Object"]
    x, r, th, z = e.polar(obj)
    col = A._rgb(N, d["color"])
    # 布の 1 枚ずつの色むら（輪と骨で区切った升ごと）
    cell = N.new("ShaderNodeCombineXYZ")
    Lk.new(e.op("FLOOR", e.op("DIVIDE", x, d["rings"])), cell.inputs["X"])
    Lk.new(e.op("FLOOR", e.op("DIVIDE", th, 2 * math.pi / d["sides"])), cell.inputs["Y"])
    wn = N.new("ShaderNodeTexWhiteNoise")
    wn.noise_dimensions = "3D"
    Lk.new(cell.outputs[0], wn.inputs["Vector"])
    col = A._mix(N, Lk, 1.0, col, e.grey(e.add(e.mul(wn.outputs["Value"], d["tint"]), 1 - d["tint"] / 2)), "MULTIPLY")
    col = A._mix(N, Lk, 1.0, col, A._noise(N, Lk, obj, 0.5, 0.03), "MULTIPLY")
    col = A._mix(N, Lk, 1.0, col, round_shade(N, Lk), "MULTIPLY")
    rib, ring = hull_lines(e, obj, d)
    if d["band"]:
        col = A._mix(N, Lk, band(e, obj, d), col, A._rgb(N, A.UNDER))
    for mask, k in ((ring, d["ring_k"]), (rib, d["rib_k"])):
        col = A._mix(N, Lk, mask, col, A._mix(N, Lk, 1.0, col, A._rgb(N, (k, k, k)), "MULTIPLY"))
    Lk.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.62
    b.inputs["Specular IOR Level"].default_value = 0.25
    if d["band"]:
        player_zone(m, 4, shade=False, extra=lambda N2, L2, obj2, v: (lambda e2: e2.mul(band_step(e2), band(e2, obj2, d)))(Expr(N2, L2)))
    return m


def fin_material(name, color, hinge, ribs, company):
    """尾翼の布。hinge は舵の付け根の x、ribs は骨の線の間隔（軸からの距離。None は線を引かない）。company: None・"all"（全部）・"rudder"（舵だけ）が会社の色"""
    m = bpy.data.materials.new(name)
    nt, N, Lk, b = principled(m)
    obj = N.new("ShaderNodeTexCoord").outputs["Object"]

    def lines(e, o):
        x, r, _, _ = e.polar(o)
        gap = e.lt(e.op("ABSOLUTE", e.sub(x, hinge)), 0.17)
        return x, e.op("MAXIMUM", gap, e.near(r, ribs, 0.20)) if ribs else gap
    e = Expr(N, Lk)
    x, mask = lines(e, obj)
    col = A._rgb(N, A.UNDER if company == "all" else color)
    if company == "rudder":
        col = A._mix(N, Lk, e.lt(x, hinge), col, A._rgb(N, A.UNDER))
    col = A._mix(N, Lk, 1.0, col, A._noise(N, Lk, obj, 0.8, 0.04), "MULTIPLY")
    col = A._mix(N, Lk, mask, col, A._mix(N, Lk, 1.0, col, A._rgb(N, (0.58,) * 3), "MULTIPLY"))
    Lk.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.7
    b.inputs["Specular IOR Level"].default_value = 0.2
    if company:
        def extra(N2, L2, obj2, v):
            e2 = Expr(N2, L2)
            x2, mk = lines(e2, obj2)
            v2 = e2.sub(sun_step(e2) if company == "all" else sun_step(e2, 1.6, 5.4, 4.2), mk)   # 舵だけの小さな面は、段の差を小さくする
            return v2 if company == "all" else e2.mul(v2, e2.lt(x2, hinge))
        player_zone(m, 4, shade=False, extra=extra)
    return m


# ---------------- 形 ----------------
def radius(d, x):
    return R * A.interp(d["prof"], 0.5 - x / L)[0]


def hull(d, m, P):
    n, p = d["sides"], d["rings"]
    if d["puff"]:
        k = n * 10
        us = [0.001, 0.004, 0.01, 0.02, 0.035, 0.05] + [0.07 + 0.0093 * i for i in range(97)] + [0.975, 0.985, 0.993, 0.999]
        xs = [L / 2 - u * L for u in us]
    else:                # 輪の所だけに断面を置き、骨の間を平らな面にする
        k = n
        xs = [L / 2 * s for s in (0.998, 0.985, 0.95)] + [i * p for i in range(6, -7, -1)] + [-L / 2 * s for s in (0.93, 0.97, 0.998)]
    rings = []
    for x in xs:
        r0, ring = radius(d, x), []
        for i in range(k):
            t = 2 * math.pi * i / k      # 骨の所がくぼみ、間の布がふくらむ
            r = r0 * (1 - d["puff"] * max(0.0, min(1.0, (r0 - 1.9) / 1.4)) * (1 - abs(math.sin(n * t / 2)) ** 0.8))
            ring.append((x, r * math.cos(t), ZC + r * math.sin(t)))
        rings.append(ring)
    A.loft("hull", rings, m, P, smooth=bool(d["puff"]))


def fin(name, ang, stations, m, P, thick=0.3):
    """胴の軸から角 ang（度。0 = 右・90 = 上）へ立つ尾翼。station = (軸からの距離, 前の縁の x, 弦)"""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    rings = []
    for r, xle, ch in stations:
        rings.append([(xle - u * ch, r * c - v * ch * s, ZC + r * s + v * ch * c) for u, v in A.airfoil(min(0.14, thick / ch))])
    o = A.loft(name, rings, m, P)
    o.visible_diffuse = o.visible_glossy = False
    return o


def strut(name, p0, p1, r, m, P):
    """2 点を結ぶ丸い棒"""
    from mathutils import Vector
    a, b = Vector(p0), Vector(p1)
    w = (b - a).normalized()
    u = w.cross(Vector((0, 0, 1)) if abs(w.z) < 0.9 else Vector((1, 0, 0))).normalized()
    v = w.cross(u)
    A.loft(name, [[tuple(c + r * (math.cos(t) * u + math.sin(t) * v)) for t in (math.pi * i / 5 for i in range(10))] for c in (a, b)], m, P)


def table_prof(table, y=0.0):
    """(x, 幅の半分, 下, 上) の表（x は降順）→ 断面の関数"""
    t = [(-x, hw, zb, zt) for x, hw, zb, zt in table]
    return lambda x: (y, *A.interp(t, -x))


def span(x0, x1, n):
    return [x0 + (x1 - x0) * i / n for i in range(n + 1)]


def engine(name, x, y, z, half, r, m, P, blades, prop_r):
    """紡錘形の発動機の覆いと、後ろ向きのプロペラ"""
    t = ((x + half, 0.10), (x + half * 0.88, r * 0.62), (x + half * 0.5, r * 0.95), (x + half * 0.1, r), (x - half * 0.45, r * 0.86), (x - half, 0.16))
    A.body(f"{name}b", span(x + half, x - half, 14), lambda q: (y, *(lambda v: (v, z - v, z + v))(A.interp([(-a, c) for a, c in t], -q)[0])), m["pod"], P, k=20)
    px = x - half - 0.18
    A.loft(f"{name}h", [A.ring(px + a, y, z, q, q, 2.0, 14) for a, q in ((0.35, 0.24), (0.0, 0.24), (-0.22, 0.05))], m["hub"], P)
    A.propeller(f"{name}p", px, y, z, prop_r, m["blade"], P, angles=blades, chord=0.42, root=0.2, thick=0.28, pitch=(15, 5))
    ex = x + half * 0.15
    for a in (-0.55, 0.0, 0.55):       # 排気の口（暗い縦の筋）
        box(f"{name}v{a}", ex + a - 0.12, ex + a + 0.12, y - r - 0.02, y + r + 0.02, z - 0.02, z + r * 0.42, m["dark"], parent=P)


def materials():
    pick = dict(cabin=(0.21, 0.105, 0.045), low=(0.10, 0.05, 0.025), pod=(0.26, 0.28, 0.30), trim=(0.40, 0.33, 0.22), blade=(0.20, 0.11, 0.05),
                keel=(0.44, 0.34, 0.20))
    m = {k: A.paint(f"airship_{k}", c, rough=0.6) for k, c in pick.items()}
    m["glass"] = A.glass("airship_glass", (0.030, 0.045, 0.062), (0.16, 0.18, 0.21))
    m["strut"] = mat("airship_strut", (0.13, 0.135, 0.145), rough=0.6)
    m["dark"] = mat("airship_dark", (0.030, 0.031, 0.034), rough=0.8)
    m["hub"] = mat("airship_hub", (0.22, 0.225, 0.235), rough=0.5, metal=0.3)
    m["cap"] = mat("airship_cap", (0.085, 0.085, 0.09), rough=0.8, spec=0.1)
    m["taillight"] = light_mat(m["cap"], "window")   # 昼は金具と同じ暗い灰、夜だけ暖色に灯る
    return A.night(m)


def gondola(m, P):
    """木の客室（客車のような箱）。胴との間は短い柱"""
    n = 6
    prof = table_prof(((8.6, 0.55, 0.75, 2.75), (7.9, 1.05, 0.45, 3.05), (6.8, 1.25, 0.35, 3.15), (-3.2, 1.25, 0.35, 3.15), (-4.0, 1.05, 0.5, 3.05), (-4.6, 0.6, 0.8, 2.8)))
    A.body("cabin", span(8.6, -4.6, 24), prof, m["cabin"], P, n=n, k=48)
    box("roof", -4.1, 7.9, -1.12, 1.12, 3.08, 3.28, m["low"], bevel=0.08, parent=P)
    for s in (-1, 1):
        A.side_window(f"belt{s}", prof, -3.6, 7.3, 1.12, 1.34, s, m["trim"], P, n=n, off=0.03, nx=20)
        A.side_window(f"sill{s}", prof, -3.6, 7.3, 0.42, 0.72, s, m["low"], P, n=n, off=0.03, nx=20)
        A.side_window(f"cock{s}", prof, 6.2, 8.35, 1.55, 2.62, s, m["glass"], P, n=n, off=0.03, nx=6)   # 操縦席の窓（灯さない）
        for x in (6.6, 2.6, -1.4, -3.4):
            strut(f"hang{s}{x}", (x, s * 0.95, 3.0), (x, s * 1.5, 4.6), 0.15, m["strut"], P)
    A.cabin_windows(prof, [(4.9 - i * 1.45 - 0.49, 4.9 - i * 1.45 + 0.49) for i in range(6)], 1.55, 2.62, m, P, n=n)
    box("skid", -1.5, 5.0, -0.35, 0.35, 0.0, 0.42, m["strut"], bevel=0.1, parent=P)


def engines(d, m, P):
    """胴から 2 本の柱でまっすぐ吊る発動機の台（左右）。柱の上の端は胴の中まで入れる"""
    ex, ey, ez = d["engine"]
    for s in (-1, 1):
        if litwin.facing(P, (0, s)) < -0.3:   # 向こう側の台は、胴の下から端だけがのぞいて浮いた点になるので描かない
            continue
        engine(f"eng{s}", ex, s * ey, ez, 1.9, 0.85, m, P, (62, 242), 1.75)
        for x in (ex + 1.0, ex - 0.8):
            y = min(ey, radius(d, x) * 0.6)
            strut(f"es{s}{x}", (x, s * ey, ez + 0.5), (x, s * y, ZC - math.sqrt(radius(d, x) ** 2 - y * y) + 0.5), 0.17, m["strut"], P)


def tail_cap(d, m, P):
    """尾の先の金具と、後ろと横から見える小さな灯（夜だけ灯る）"""
    if litwin.facing(P, (-1, 0)) < -0.9:      # 正面からは、尾翼の根元の両脇に 1 画素ずつのぞくだけなので描かない
        return
    A.loft("cap", [A.ring(-L / 2 + a, 0, ZC, q, q, 2.0, 16) for a, q in [(b, max(0.42, radius(d, -L / 2 + b) + 0.07)) for b in (1.1, 0.7, 0.3, 0.0)] + [(-0.2, 0.2)]],
           m["cap"], P)
    if litwin.facing(P, (-1, 0)) > -0.3:
        litwin.spot("navt", P, (-L / 2 + 0.35, 0.0, ZC), 2, 2, m["taillight"])


def assemble(key, direction):
    """DESIGNS の組 key の飛行船を、向き direction で組む"""
    d = DESIGNS[key]
    P = pivot("airship", (0.0, 0.0, 0.0), V.HEADING[direction])
    bpy.context.view_layer.update()       # litwin.facing が親の向きを読む
    m = materials()
    hull(d, hull_material(key, d), P)
    A.loft("nose", [A.ring(L / 2 - a, 0, ZC, q, q, 2.0, 20) for a, q in [(b, radius(d, L / 2 - b) + 0.07) for b in (d["nose"] * k / 5 for k in (5, 4, 3, 2, 1))] + [(-0.08, 0.3)]],
           m["pod"], P)
    for ang, ribs, company, stations in d["fins"]:
        end_on = direction in ("se", "nw") and ang % 180    # 正面・真後ろでは立つ板が線になるので、少し厚くする
        fin(f"fin{ang}", ang, stations, fin_material(f"airship_fin_{company}", d["color"], -20.1, ribs, company), P, 0.5 if end_on else 0.32)
    if d["band"]:         # 腹の竜骨（胴の下に沿う布の覆い）
        keel = table_prof(((14.0, 0.15, 4.6, 5.0), (11.5, 0.8, 3.95, 5.2), (6.0, 1.1, 3.55, 5.2), (-4.0, 1.05, 3.65, 5.4), (-11.0, 0.7, 4.7, 6.2), (-14.5, 0.15, 5.9, 6.4)))
        A.body("keel", span(14.0, -14.5, 30), keel, m["keel"], P, n=3, k=28)
    gondola(m, P)
    engines(d, m, P)
    tail_cap(d, m, P)
    return P


def build(variant):
    return assemble("cream", variant)
