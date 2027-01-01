"""大型の貨物飛行船の Blender モデル（#1715）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 積み荷_向き（例: e_sw = 空、f_sw = コンテナを積んだ）。
- 特定の機体は写さない。面取りした角ばった胴 40 単位（66m）と、尾を囲む輪の翼。前後の左右に上向きの推進器。胴の真ん中が基準点、荷台の足の底が地面（z = 0）。拡大は掛けない。
- 胴から吊った骨組みの荷台に、20 フィートのコンテナを 2 列 × 2 段 × 5 個積む。会社の色は、胴の前の斜めの帯と、輪の翼の外側。
- 機首と尾は少し上へ反らし、輪の中は細い羽根だけにする。正面（se）と真後ろ（nw）で、胴の下に荷台の端がのぞき、積み荷の有無が読める。
モデルの座標（親のローカル。m）: x = 前、y = 右、z = 上。
"""
import math
import os
import sys

import bpy
from common import G, box, light_mat, mat, pivot, player_zone, principled
from vehicle_parts import mesh

import vehicles as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import litwin  # noqa: E402
import parts_air as A  # noqa: E402
from parts_lta import Expr, round_shade, strut, sun_step  # noqa: E402

CELL = 1024
ORIGIN_Y = 576
VARIANTS = tuple(f"{load}_{d}" for load in ("e", "f") for d in V.DIRECTIONS)

L = 66.0                  # 胴の長さ（40 単位）
# 20 フィートのコンテナ（長さ・幅・高さ）と、並べる間隔・数・真ん中の x
CL, CW, CH = 6.06, 2.44, 2.59
PITCH, BAYS, MID = 6.42, 5, 0.5
FLOOR = 1.25              # 荷の下の端の高さ（下は足）
DECK = FLOOR + 2 * CH + 0.1
HW, HH = 5.7, 4.7         # 胴の幅・高さの半分
ZC = DECK + 0.9 + HH      # 胴の軸の高さ
# 胴の断面（8 角形）と、(x, 太さの割合, 軸の上下のずれ)
SECTION = ((1.0, -0.30), (1.0, 0.30), (0.50, 1.0), (-0.50, 1.0), (-1.0, 0.30), (-1.0, -0.30), (-0.52, -1.0), (0.52, -1.0))
HULL = ((33.0, 0.10, 0.7), (31.0, 0.31, 0.7), (25.0, 0.64, 0.5), (16.0, 0.93, 0.1), (9.0, 1.0, 0.0), (-13.0, 1.0, 0.0),
        (-22.0, 0.74, 0.8), (-28.0, 0.40, 1.4), (-32.2, 0.14, 1.5))
RING_X, RING_R, RING_L, RING_Z = -29.4, 5.9, 4.4, ZC + 1.5      # 尾の輪の真ん中の x・半径・長さ・高さ
FANS = (17.0, -19.0)      # 上向きの推進器の x
# 色（線形）
HULL_C = (0.40, 0.425, 0.44)
DARK_C = (0.115, 0.125, 0.14)
BOXES = dict(rust=(0.40, 0.095, 0.045), ochre=(0.50, 0.28, 0.05), green=(0.065, 0.21, 0.12), slate=(0.10, 0.17, 0.27), stone=(0.38, 0.37, 0.33))
# 後ろから前へ並ぶ 5 個の色。左右の列は同じ色にして、面でまとめて読ませる。両端は正面・真後ろで目に付く色
UPPER = ("ochre", "green", "green", "stone", "ochre")
LOWER = ("rust", "slate", "stone", "rust", "rust")


# ---------------- 材質 ----------------
class Axis:
    """材質の節点の座標。th は軸のまわりの角（0 = 横・π/2 = 上。左右は同じ値）、r は軸からの距離"""
    def __init__(self, e, obj, zc):
        s = e.N.new("ShaderNodeSeparateXYZ")
        e.L.new(obj, s.inputs["Vector"])
        self.x, self.z = s.outputs["X"], e.sub(s.outputs["Z"], zc)
        y = e.op("ABSOLUTE", s.outputs["Y"])
        self.r = e.op("SQRT", e.add(e.mul(y, y), e.mul(self.z, self.z)))
        self.th = e.op("ARCTAN2", self.z, y)


def skin(name, color, zc, player, layers=(), seam=None):
    """胴・輪の外皮。player = 会社の色の印、layers = ((印, 色), ...)。印は関数 (e, 座標) -> 0〜1。seam は外板の継ぎ目の間隔（m）"""
    m = bpy.data.materials.new(name)
    nt, N, Lk, b = principled(m)
    e, obj = Expr(N, Lk), N.new("ShaderNodeTexCoord").outputs["Object"]
    c = Axis(e, obj, zc)
    col = A._rgb(N, color)
    for f, v in layers:
        col = A._mix(N, Lk, f(e, c), col, A._rgb(N, v))
    col = A._mix(N, Lk, 1.0, col, round_shade(N, Lk), "MULTIPLY")
    col = A._mix(N, Lk, player(e, c), col, A._rgb(N, A.UNDER))
    if seam:
        col = A._mix(N, Lk, e.near(c.x, seam, 0.24), col, A._mix(N, Lk, 1.0, col, A._rgb(N, (0.72,) * 3), "MULTIPLY"))
    Lk.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    b.inputs["Specular IOR Level"].default_value = 0.2

    def extra(N2, L2, obj2, v):
        e2 = Expr(N2, L2)
        return e2.mul(sun_step(e2, 2.2, 4.9, 3.0), e2.gt(player(e2, Axis(e2, obj2, zc)), 0.5))
    return player_zone(m, 4, shade=False, extra=extra)


def hull_material():
    def slant(e, c, x, w):
        return e.lt(e.op("ABSOLUTE", e.sub(e.sub(c.x, e.mul(c.z, 0.55)), x)), w)

    def bands(e, c):
        return e.mul(e.gt(c.th, -0.26), e.op("MAXIMUM", slant(e, c, 15.5, 2.1), slant(e, c, 10.9, 0.75)))
    return skin("airship_cargo_hull", HULL_C, ZC, bands, seam=5.5,
                layers=((lambda e, c: e.lt(c.th, -0.26), DARK_C), (lambda e, c: e.gt(c.x, 27.0), DARK_C)))


def materials():
    pick = dict(frame=(0.27, 0.285, 0.305), yellow=(0.62, 0.37, 0.04), fan=(0.30, 0.32, 0.34), duct=DARK_C, belly=(0.15, 0.16, 0.175))
    m = {k: A.paint(f"airship_cargo_{k}", c, rough=0.55, spec=0.3) for k, c in pick.items()}
    m["glass"] = A.paint("airship_cargo_glass", (0.030, 0.045, 0.062), rough=0.5, spec=0.1)   # parts_air.night が要る
    m["dark"] = mat("airship_cargo_dark", (0.030, 0.031, 0.034), rough=0.8)
    m["hub"] = mat("airship_cargo_hub", (0.24, 0.245, 0.255), rough=0.5, metal=0.3)
    m["cap"] = mat("airship_cargo_cap", (0.085, 0.085, 0.09), rough=0.8, spec=0.1)
    m["taillight"] = light_mat(m["cap"], "window")   # 昼は金具と同じ暗い灰、夜だけ暖色に灯る
    return A.night(m)


# ---------------- 形 ----------------
def fin(name, root, ang, table, m, P, thick):
    """(y, z) = root から角 ang（度。0 = 右・90 = 上）へ伸びる支え。table = (根元からの距離, 前の縁の x, 弦)"""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    o = A.loft(name, [[(xle - u * ch, root[0] + r * c - v * ch * s, root[1] + r * s + v * ch * c)
                       for u, v in A.airfoil(min(0.16, thick / ch))] for r, xle, ch in table], m, P)
    o.visible_diffuse = o.visible_glossy = False
    return o


def duct(name, c, r, length, axis, ring_m, m, P, disc, blades, wall, sweep):
    """丸い筒に入った推進器。axis は "x"（前向き）か "z"（上向き）。disc は筒の奥の暗い面、sweep は羽根の幅"""
    a, u, v = ((1, 0, 0), (0, 1, 0), (0, 0, 1)) if axis == "x" else ((0, 0, 1), (1, 0, 0), (0, 1, 0))

    def at(h, q, t):
        return tuple(c[i] + h * a[i] + q * (math.cos(t) * u[i] + math.sin(t) * v[i]) for i in range(3))
    sec = ((0.5, 1 - wall * 0.55), (0.42, 1.0), (0.1, 1.05), (-0.5, 0.97), (-0.5, 0.97 - wall * 0.5), (0.1, 1 - wall))
    n, k = 48, len(sec)
    verts = [G(*at(h * length, q * r, 2 * math.pi * i / n)) for i in range(n) for h, q in sec]
    faces = [(i * k + j, i * k + (j + 1) % k, (i + 1) % n * k + (j + 1) % k, (i + 1) % n * k + j) for i in range(n) for j in range(k)]
    mesh(f"{name}r", verts, faces, ring_m, P, smooth=range(len(faces)))
    q = r * (1 - wall)
    if disc:
        A.loft(f"{name}d", [[at(h, q, 2 * math.pi * i / 32) for i in range(32)] for h in (-0.05, 0.05)], m["dark"], P, smooth=False)
        A.loft(f"{name}h", [[at(h, w * r, 2 * math.pi * i / 16) for i in range(16)] for h, w in ((-0.55, 0.06), (-0.3, 0.17), (0.3, 0.17), (0.55, 0.06))], m["hub"], P)
    for b in range(blades):
        t0 = 2 * math.pi * (b + 0.3) / blades
        A.loft(f"{name}b{b}", [[at(h, w * q, t0 + s * sweep / (0.35 + w)) for h, s in ((0.13, -1), (0.13, 1), (-0.13, 1), (-0.13, -1))]
                               for w in (0.15, 0.55, 0.96)], m["fan"], P, smooth=False)


def container(P, x, y, z, key, side):
    """真ん中 (x, y)・底 z のコンテナ。side は波板を描く外側。波板は弱い差にして、1 個ずつを 1 つの色の面で読ませる"""
    c = BOXES[key]
    face, rib, edge, roof = (mat(f"airship_cargo_{key}{i}", tuple(v * k for v in c), rough=0.75) for i, k in enumerate((1.0, 0.80, 0.68, 1.1)))
    a, b, w, top = x - CL / 2, x + CL / 2, CW / 2, z + CH
    box("cb", a, b, y - w, y + w, z, top, face, parent=P)
    box("cr", a + 0.14, b - 0.14, y - w + 0.14, y + w - 0.14, top, top + 0.03, roof, parent=P)
    y0, y1 = sorted((y + side * (w - 0.01), y + side * (w + 0.04)))
    for i in range(5):
        q = a + 0.75 + i * (CL - 1.5) / 4
        box("cv", q - 0.24, q + 0.24, y0, y1, z + 0.28, top - 0.28, rib, parent=P)
    box("ce", a, b, y0, y1 + 0.01, z, z + 0.18, edge, parent=P)
    for e in (a - 0.03, b + 0.03):      # 端の扉の合わせ目
        box("cl", e - 0.03, e + 0.03, y - 0.08, y + 0.08, z + 0.2, top - 0.2, edge, parent=P)


def cradle(P, m, loaded):
    """胴から吊った骨組みの荷台。枠と足は、半分の大きさの表示でも残る太さ（0.45m ≒ 3 画素）"""
    half, w = BAYS * PITCH / 2, 2.9
    a, b = MID - half - 0.25, MID + half + 0.25
    for s in (-1, 1):
        y0, y1 = sorted((s * (w - 0.25), s * (w + 0.22)))
        box(f"sill{s}", a, b, y0, y1, FLOOR - 0.55, FLOOR + 0.05, m["yellow"], parent=P)
        box(f"top{s}", a, b, y0, y1, DECK + 0.10, DECK + 0.6, m["frame"], parent=P)
        for i in range(BAYS + 1):       # 足（柱の下）
            x = min(max(MID - half + i * PITCH, a + 0.6), b - 0.6)
            box(f"leg{s}{i}", x - 0.3, x + 0.3, *sorted((s * (w - 0.35), s * (w + 0.2))), 0.25, FLOOR - 0.5, m["frame"], parent=P)
            box(f"foot{s}{i}", x - 0.9, x + 0.9, *sorted((s * (w - 0.7), s * (w + 0.45))), 0.0, 0.36, m["dark"], parent=P)
    box("floor", a, b, -w + 0.2, w - 0.2, FLOOR - 0.35, FLOOR - 0.06, m["belly"], parent=P)
    for x in (a, b):                    # 両端の下の縁
        box(f"end{x}", x - 0.2, x + 0.2, -w - 0.2, w + 0.2, FLOOR - 0.55, FLOOR + 0.03, m["yellow"], parent=P)
    for i in range(BAYS + 1):
        x = MID - half + i * PITCH
        for s in (-1, 1):
            box(f"post{i}{s}", x - 0.23, x + 0.23, *sorted((s * (w - 0.18), s * (w + 0.20))), FLOOR - 0.5, ZC - HH * 0.8, m["frame"], parent=P)
            if i < BAYS and not loaded:      # 荷の無いときに張る筋交い
                up = i % 2
                strut(f"brace{i}{s}", (x, s * w, FLOOR if up else DECK), (x + PITCH, s * w, DECK if up else FLOOR), 0.17, m["frame"], P)
    if loaded:
        for i in range(BAYS):
            for s in (-1, 1):
                for k, row in enumerate((LOWER, UPPER)):
                    container(P, MID - half + (i + 0.5) * PITCH, s * 1.27, FLOOR + k * (CH + 0.04), row[i], s)


def ring_tail(m, P):
    """尾を囲む輪の翼と、胴から出る 4 本の支え、細い羽根"""
    ring = skin("airship_cargo_ring", DARK_C, RING_Z, lambda e, c: e.gt(c.r, RING_R - 0.25))
    duct("ring", (RING_X, 0, RING_Z), RING_R, RING_L, "x", ring, m, P, False, 4, 0.10, 0.06)
    for a in (45, 135, 225, 315):
        fin(f"vane{a}", (0, RING_Z), a, ((0.8, -26.6, 3.8), (RING_R - 0.3, -28.0, 2.8)), m["hub"], P, 0.4)


def lifters(m, P):
    """上向きの推進器（左右に 2 つずつ）"""
    for s in (-1, 1):
        if litwin.facing(P, (0, s)) < -0.3:   # 向こう側の台は、胴の陰から端だけがのぞいて浮いた点になるので描かない
            continue
        for i, x in enumerate(FANS):
            y = HW * 0.85 + 3.4
            fin(f"arm{s}{i}", (s * 2.5, ZC - 0.6), 0 if s > 0 else 180, ((0.0, x + 1.5, 3.2), (y - 4.4, x + 1.0, 2.2)), m["hub"], P, 0.6)
            duct(f"fan{s}{i}", (x, s * y, ZC - 0.5), 2.7, 1.5, "z", m["duct"], m, P, True, 5, 0.14, 0.17)


def tail_cap(m, P):
    """輪の後ろへ出る尾の先の金具と、後ろと横から見える小さな灯（夜だけ灯る）"""
    if litwin.facing(P, (-1, 0)) < -0.9:
        return
    z = RING_Z
    A.loft("cap", [A.ring(-L / 2 + a, 0, z, q, q, 2.0, 16) for a, q in ((1.2, 0.62), (0.3, 0.5), (0.0, 0.28))], m["cap"], P)
    if litwin.facing(P, (-1, 0)) > -0.3:
        litwin.spot("navt", P, (-L / 2 + 0.4, 0.0, z), 2, 2, m["taillight"])


def build(variant):
    load, d = variant.split("_")
    P = pivot("airship_cargo", (0.0, 0.0, 0.0), V.HEADING[d])
    bpy.context.view_layer.update()       # litwin.facing が親の向きを読む
    m = materials()
    A.loft("hull", [[(x, y * HW * q, ZC + dz + z * HH * q) for y, z in SECTION] for x, q, dz in HULL], hull_material(), P, smooth=False)
    # 背の細い覆い（通路と機器）と点検の蓋
    box("spine", -16, 12, -0.9, 0.9, ZC + HH - 0.1, ZC + HH + 0.45, m["duct"], bevel=0.2, parent=P)
    for x in (-11, -4, 3):
        box(f"hatch{x}", x - 1.0, x + 1.0, 1.5, 2.3, ZC + HH - 0.1, ZC + HH + 0.12, m["belly"], parent=P)
    ring_tail(m, P)
    lifters(m, P)
    cradle(P, m, load == "f")
    tail_cap(m, P)
    return P
