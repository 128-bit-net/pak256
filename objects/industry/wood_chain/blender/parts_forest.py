"""植林地（pak256_forest_plantation）の部品: 針葉樹・下草・切り株・丸太・地面・作業小屋・トラック・積み込み機（#883。案は #867）。MIT License。

同じフォルダの forest_plantation.py が読む（bpy が要る）。座標は敷地の北の角が原点の「ゲームの座標」（x = 画面の右下、y = 画面の左下、z = 上。m）。
木・丸太・地面は、頂点に色を持つメッシュを式で作る（写真・質感の画像は使わない）。乱数は種を決めて使う。
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "blender"))
from parts_industry import SNOW_GROUND, G, _lin, bmat, box, cyl, lit_window, mesh_obj, wbox  # noqa: E402
from parts import SNOW_COLOR, _range, slope  # noqa: E402
from parts_industrial import gable, plate, roof_sheet, stripe  # noqa: E402

Z0 = 0.2          # 地面の高さ
SITE = 79.2


def rgb(r, g, b, k=1.0):
    """sRGB 0〜255 を線形にする（k は明るさの倍率）"""
    return tuple(_lin(c) * k for c in (r, g, b))


def lerp(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def tint(c, k):
    return tuple(v * k for v in c)


# ---------- 頂点に色を持つメッシュ ----------
class Mesh:
    """頂点（ゲームの座標）・面・面の角ごとの色を集めて、1 つのメッシュにする。w は雪の載りやすさ（0〜1。冬の材質 snowy だけが読む）"""

    def __init__(self):
        self.v, self.f, self.c, self.s, self.w = [], [], [], [], []

    def add(self, pts, faces, cols, smooth=True, snow=1.0):
        """cols は頂点ごとの色の並びか、全体の 1 色。snow も頂点ごとの並びか、全体の 1 つの値"""
        b = len(self.v)
        self.v += [G(*p) for p in pts]
        one = not isinstance(cols[0], (tuple, list))
        for f in faces:
            self.f.append(tuple(b + i for i in f))
            self.c += [cols if one else cols[i] for i in f]
            self.s.append(smooth)
            self.w += [snow[i] for i in f] if isinstance(snow, list) else [snow] * len(f)

    def tube(self, a, b, r0, r1, c, n=10, cut=None, cut_a=True, cut_b=True, rim=0.84):
        """a から b への先細りの丸太。cut を渡すと、両端を樹皮の縁と明るい木口にする（渡さなければ樹皮の色でふさぐ）"""
        A, B = Vector(a), Vector(b)
        d = (B - A).normalized()
        u = d.cross(Vector((0, 0, 1)))
        u = u.normalized() if u.length > 1e-3 else Vector((1, 0, 0))
        w = d.cross(u)
        ring = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)) for k in range(n)]

        def circ(o, r):
            return [tuple(o + u * (p * r) + w * (q * r)) for p, q in ring]
        self.add(circ(A, r0) + circ(B, r1), [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], c)
        for o, r, s, on in ((A, r0, -1, cut_a), (B, r1, 1, cut_b)):
            if cut and on:
                self.add(circ(o, r) + circ(o, r * rim), [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], tint(c, 0.8), False)
                self.add(circ(o, r * rim), [tuple(range(n))], cut, False)
                self.add(circ(o + d * s * 0.012, r * 0.3), [tuple(range(n))], tint(cut, 0.78), False)
            else:
                self.add(circ(o, r), [tuple(range(n))], tint(c, 0.8), False)

    def box(self, x0, x1, y0, y1, z0, z1, c):
        self.bar(((x0 + x1) / 2, y0, (z0 + z1) / 2), ((x0 + x1) / 2, y1, (z0 + z1) / 2), x1 - x0, z1 - z0, c)

    def bar(self, a, b, w, h, c, w1=None, h1=None):
        """a と b（断面の中心）を結ぶ角材。w は水平の幅、h は厚さ（w1・h1 は b の側）"""
        A, B = Vector(a), Vector(b)
        d = (B - A).normalized()
        s = d.cross(Vector((0, 0, 1)))
        s = s.normalized() if s.length > 1e-3 else Vector((1, 0, 0))
        u = s.cross(d).normalized()
        w1, h1 = w if w1 is None else w1, h if h1 is None else h1
        p = [tuple(o + s * (i * ww / 2) + u * (j * hh / 2)) for o, ww, hh in ((A, w, h), (B, w1, h1))
             for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.add(p, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], c, False)

    def data(self, name, m):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        me.update()
        at = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        at.data.foreach_set("color", np.array([(*c, 1.0) for c in self.c], dtype=np.float32).ravel())
        me.attributes.new("Snow", "FLOAT", "CORNER").data.foreach_set("value", self.w)
        me.polygons.foreach_set("use_smooth", self.s)
        me.materials.append(m)
        return me

    def done(self, name, m, P):
        return put(self.data(name, m), P)


def put(me, P, x=0.0, y=0.0, z=0.0, s=1.0, rot=0.0, sz=None):
    """メッシュを置く（同じメッシュを何度でも。回転と大きさは物ごと）"""
    o = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = P
    o.location = G(x, y, z)
    o.scale = (s, s, s if sz is None else sz)
    o.rotation_euler = (0, 0, rot)
    return o


def vc_mat(name, vary=0.0, warm=0.0, rough=0.92, spec=0.12, noise=None, bump=None, P=None):
    """頂点の色を基本色にする材質。vary: 物ごとの明るさの差、warm: 物ごとの黄み・青みの差。noise=(scale, 量)・bump=(scale, 強さ)"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    at = N.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    cur = at.outputs["Color"]

    def ramp(src, lo, hi, a, c):
        r = N.new("ShaderNodeMapRange")
        for k, v in (("From Min", lo), ("From Max", hi), ("To Min", a), ("To Max", c)):
            r.inputs[k].default_value = v
        L.new(src, r.inputs["Value"])
        return r.outputs[0]

    def times(col, r, g, bl):
        cc = N.new("ShaderNodeCombineColor")
        for k, s in (("Red", r), ("Green", g), ("Blue", bl)):
            L.new(s, cc.inputs[k])
        mx = N.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        L.new(col, mx.inputs["A"])
        L.new(cc.outputs[0], mx.inputs["B"])
        return mx.outputs["Result"]
    if vary or warm:
        oi = N.new("ShaderNodeObjectInfo")
        r = oi.outputs["Random"]
        w = N.new("ShaderNodeMath")       # 明るさと別の乱数にする
        w.operation = "FRACT"
        k = N.new("ShaderNodeMath")
        k.operation = "MULTIPLY"
        k.inputs[1].default_value = 7.31
        L.new(r, k.inputs[0])
        L.new(k.outputs[0], w.inputs[0])
        v = ramp(r, 0, 1, 1 - vary, 1 + vary)
        cur = times(cur, v, v, v)
        cur = times(cur, ramp(w.outputs[0], 0, 1, 1 - warm, 1 + warm), ramp(w.outputs[0], 0, 1, 1.0, 1.0),
                    ramp(w.outputs[0], 0, 1, 1 + warm, 1 - warm))
    co = None
    if noise or bump:
        tc = N.new("ShaderNodeTexCoord")
        tc.object = P
        co = tc.outputs["Object"]
    if noise:
        nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = noise[0]
        nz.inputs["Detail"].default_value = 4
        L.new(co, nz.inputs["Vector"])
        v = ramp(nz.outputs["Fac"], 0.3, 0.7, 1 - noise[1], 1 + noise[1])
        cur = times(cur, v, v, v)
    if bump:
        nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = bump[0]
        nz.inputs["Detail"].default_value = 5
        L.new(co, nz.inputs["Vector"])
        bp = N.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump[1]
        bp.inputs["Distance"].default_value = 0.06
        L.new(nz.outputs["Fac"], bp.inputs["Height"])
        L.new(bp.outputs["Normal"], b.inputs["Normal"])
    L.new(cur, b.inputs["Base Color"])
    return m


# ---------- 雪 ----------
def snowy(m, P, amt, lo=0.62, hi=0.86, scale=0.8, bare=0.25, band=(0.35, 0.60), weight=None):
    """冬: 材質 m の、上を向く面に雪の色を混ぜる（法線の z が lo〜hi で 0 → amt）。炭鉱の snowy と同じ作り。
    bare: 雪の薄い斑の量（0 で一様、1 で斑の所は雪が無い）。band: 斑の境（ノイズの値）。
    weight=(w0, w1): メッシュの「Snow」の値（雪の載りやすさ）が w0〜w1 で 0 → 1 になる係数を掛ける"""
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    lk = next(k for k in L if k.to_socket == b.inputs["Base Color"])
    src = lk.from_socket
    L.remove(lk)

    def times(p, q):
        n = N.new("ShaderNodeMath")
        n.operation = "MULTIPLY"
        L.new(p, n.inputs[0])
        L.new(q, n.inputs[1])
        return n.outputs[0]
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Normal"], sep.inputs[0])
    tc = N.new("ShaderNodeTexCoord")
    tc.object = P
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 4
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    f = times(_range(N, L, sep.outputs["Z"], lo, hi, 0.0, amt), _range(N, L, nz.outputs["Fac"], *band, 1.0 - bare, 1.0))
    if weight:
        at = N.new("ShaderNodeAttribute")
        at.attribute_name = "Snow"
        f = times(f, _range(N, L, at.outputs["Fac"], *weight, 0.0, 1.0))
    mx = N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    L.new(f, mx.inputs["Factor"])
    L.new(src, mx.inputs["A"])
    mx.inputs["B"].default_value = (*SNOW_COLOR, 1)
    L.new(mx.outputs["Result"], b.inputs["Base Color"])
    return m


def roof_snow(name, x0, x1, bE, zE, bR, zR, base, m, P, ridge=True):
    """冬: 波板の屋根の上の雪（板と浅い波。炭鉱の roof_snow と同じ作り）。棟は x の向き、base は波の山の上端。
    ridge: 切妻の棟で、反対の斜面の雪と合わさる所まで延ばす"""
    top = base + 0.05
    _, ub, uz, nb, nz = slope(bE, zE, bR, zR)
    ext = top * abs(nb) / nz if ridge else 0.0
    d = 0.015 if ridge and bE < bR else 0.0         # 棟で重なる 2 枚の、端の面をそろえない（同じ平面で重ねない）
    x0, x1, bR, zR = x0 + d, x1 - d, bR + ub * ext, zR + uz * ext
    plate(name, "x", x0, x1, bE, zE, bR, zR, base - 0.10, top, m, P, s0=-0.06)
    roof_sheet(name + "w", "x", x0 + 0.01, x1 - 0.01, bE, zE, bR, zR, top + 0.006, 0.75, 0.03, m, P, over=0.05)


def log_snow(name, logs, m, P, thick=0.09, seed=1):
    """冬: 丸太の山の一番上の段に載る雪。logs は (x0, x1, y, z, r) の並び（y の順。z は丸太の芯）。
    丸太の丸みに沿ってうねり、谷を埋める 1 枚の面。両端は丸太ごとの長さに合わせて少し引き、縁は丸太の中まで下ろす"""
    rnd = random.Random(seed)
    M = Mesh()
    y0, y1 = logs[0][2] - logs[0][4] * 0.72, logs[-1][2] + logs[-1][4] * 0.72
    ny, nx = 10 * len(logs), 12
    cut = [(rnd.uniform(0.10, 0.34), rnd.uniform(0.10, 0.34)) for _ in logs]
    pts, faces = [], []
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * j / ny
        k = min(range(len(logs)), key=lambda i: abs(logs[i][2] - y))
        a, b, yc, zc, r = logs[k]
        lo = zc + math.sqrt(max(0.0, r * r - (y - yc) ** 2))         # 丸太の上の面
        e = min(1.0, min(j, ny - j) / 3)                               # 両脇の縁は薄く
        hi = max(lo, zc + r * 0.83) if 3 < j < ny - 3 else lo          # 丸太の間の谷を埋める
        ca, cb = cut[k]
        row = []
        for i in range(nx + 1):
            x = a + ca + (b - cb - a - ca) * i / nx
            w = 0.03 * math.sin(1.7 * x + 2.1 * k + seed) + 0.02 * math.sin(4.3 * x + y)
            row.append((x, y, hi + (thick + w) * (0.35 + 0.65 * e)))
        pts += [(row[0][0] - 0.01, y, lo - 0.12)] + row + [(row[-1][0] + 0.01, y, lo - 0.12)]
    c = nx + 3
    for j in range(ny):
        faces += [(j * c + i, j * c + i + 1, (j + 1) * c + i + 1, (j + 1) * c + i) for i in range(c - 1)]
    for j in (0, ny):                 # 両脇の縁を丸太の中へ下ろす
        s = len(pts)
        pts += [(p[0], p[1], p[2] - 0.16) for p in pts[j * c:(j + 1) * c]]
        faces += [(j * c + i, j * c + i + 1, s + i + 1, s + i) for i in range(c - 1)]
    M.add(pts, faces, SNOW_COLOR)
    return M.done(name, m, P)


def stump_snow(M, x, y, r, z, rnd):
    """冬: 切り株の木口に載る、丸く盛った雪。z は木口の高さ。縁の樹皮を少し残す"""
    n, h = 12, rnd.uniform(0.14, 0.20)
    dx, dy = rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04)
    rings = [[(x + dx + math.cos(6.2832 * i / n) * r * k, y + dy + math.sin(6.2832 * i / n) * r * k, z + dz) for i in range(n)]
             for k, dz in ((0.86, -0.03), (0.88, h * 0.45), (0.66, h * 0.86), (0.30, h))]
    for a, b in zip(rings, rings[1:]):
        M.add(a + b, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], SNOW_COLOR)
    M.add(rings[-1], [tuple(range(n))], SNOW_COLOR)


# ---------- 針葉樹 ----------
BARK = rgb(128, 90, 54)
CUT = rgb(222, 184, 124)


def bough(M, phi, zb, r0, ln, w, rise, droop, c_in, c_tip, teeth=4, o=(0.0, 0.0)):
    """枝 1 本分の葉の房。幹から外へ伸びて垂れる、山形の断面の細長い葉の面。縁は teeth 個の小枝の歯。
    面の幅を画面の数 px に取るので、葉の 1 枚ずつを描いたときのざらつきが出ない"""
    cx, cy = math.cos(phi), math.sin(phi)
    n = teeth * 2
    pts, cols, faces, snow = [], [], [], []
    for k in range(n + 1):
        t = k / n
        load = min(1.0, 0.35 + 2.6 * t) * min(1.0, 0.25 + 2.4 * (1 - t))     # 雪: 枝の中ほどの背に載り、付け根と先は少ない
        d = r0 + ln * t
        z = zb + ln * (rise * t - droop * t * t)
        ww = w * 1.5 * (t + 0.12) ** 0.5 * max(0.0, 1.02 - t) ** 0.6 * (1.0 if k % 2 else 0.74)
        c = lerp(c_in, c_tip, t ** 1.1)
        for s in (-1, 0, 1):
            pts.append((o[0] + cx * d - cy * ww * s / 2, o[1] + cy * d + cx * ww * s / 2, z + (0.16 * w if s == 0 else -0.2 * ww)))
            cols.append(tint(c, 1.0 if s == 0 else 1.12))
            snow.append(load if s == 0 else 0.12 * load)                       # 縁の小枝は緑のまま残す
        if k:
            a = (k - 1) * 3
            faces += [(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4)]
    M.add(pts, faces, cols, snow=snow)


def conifer(name, m, seed, h, r, bare, layers, per, c_in, c_tip, rise=0.10, droop=0.45, width=1.0, power=0.85, ragged=0.12, trunk=0.26, teeth=4,
            bark=BARK, cut=None):
    """針葉樹のメッシュ（根元が原点）。h 高さ、r 一番下の枝の長さ、bare 枝の無い幹の高さの割合、layers 枝の段、per 一番下の段の枝の数。
    rise・droop で枝の上がり方と垂れ方、power で樹形の丸み（小さいほどふくらむ）を変える"""
    rnd = random.Random(seed)
    M = Mesh()
    zb = h * bare
    M.tube((0, 0, -0.1), (0, 0, h * 0.8), trunk, trunk * 0.3, bark, 11, cut)
    # 幹のまわりの暗い芯（枝の間から向こうが抜けない）
    n = 9
    core = [(math.cos(2 * math.pi * k / n) * r * 0.42, math.sin(2 * math.pi * k / n) * r * 0.42, zb + 0.25) for k in range(n)] + [(0, 0, h * 0.93)]
    M.add(core, [(k, (k + 1) % n, n) for k in range(n)] + [tuple(reversed(range(n)))], tint(c_in, 0.75))
    for i in range(layers):
        s = i / layers
        z = zb + (h * 0.95 - zb) * s ** 0.95
        ln = r * (1 - s) ** power + 0.12 * r
        k = max(4, round(per * (0.45 + 0.55 * (1 - s))))
        off = rnd.uniform(0, 6.3)
        for j in range(k):
            q = rnd.uniform(1 - ragged, 1 + ragged)
            g = rnd.uniform(0.88, 1.12)
            bough(M, off + 2 * math.pi * (j + rnd.uniform(-0.18, 0.18)) / k, z + rnd.uniform(-0.12, 0.12) * h / layers, 0.05, ln * q,
                  width * (2 * math.pi * ln * 0.62 / k + 0.12 * r), rise + 0.5 * s, droop, tint(c_in, g), tint(c_tip, g), teeth)
    n = 7                 # 梢（細い円錐の芽）
    tip = [(math.cos(6.2832 * k / n) * 0.11 * r, math.sin(6.2832 * k / n) * 0.11 * r, h * 0.915) for k in range(n)] + [(0, 0, h)]
    M.add(tip, [(k, (k + 1) % n, n) for k in range(n)], [lerp(c_in, c_tip, 0.6)] * n + [c_tip])
    return M.data(name, m)


def tree_set(m):
    """育った木・若木・苗の形の組（同じ木の写しに見えないように、樹形・枝の垂れ方・緑を変えた形を混ぜる）"""
    oi, ot = rgb(26, 52, 36), rgb(74, 116, 72)
    old = [
        conifer("old1", m, 11, 11.0, 3.15, 0.24, 11, 11, oi, ot),
        conifer("old2", m, 12, 11.0, 2.75, 0.27, 12, 10, rgb(24, 50, 40), rgb(66, 110, 78), rise=0.02, droop=0.62, power=0.95),
        conifer("old3", m, 13, 11.0, 3.00, 0.21, 10, 10, rgb(30, 56, 34), rgb(86, 124, 68), rise=0.22, droop=0.42, power=0.72, ragged=0.2),
        conifer("old4", m, 14, 11.0, 2.55, 0.30, 11, 9, oi, rgb(78, 114, 66), rise=0.16, droop=0.38, power=0.62, ragged=0.16),
        conifer("old5", m, 15, 11.0, 2.95, 0.25, 9, 11, rgb(24, 48, 34), rgb(68, 108, 64), rise=0.05, droop=0.55, ragged=0.22, width=1.12),
    ]
    yi, yt = rgb(44, 76, 34), rgb(118, 156, 72)
    young = [
        conifer("young1", m, 21, 6.0, 1.90, 0.09, 8, 9, yi, yt, rise=0.30, droop=0.36, trunk=0.13),
        conifer("young2", m, 22, 6.0, 1.68, 0.07, 9, 8, yi, rgb(108, 152, 76), rise=0.38, droop=0.34, trunk=0.12, power=0.95),
        conifer("young3", m, 23, 6.0, 1.86, 0.10, 7, 9, rgb(48, 78, 32), rgb(128, 160, 68), rise=0.24, droop=0.46, trunk=0.13, ragged=0.2),
        conifer("young4", m, 24, 6.0, 1.58, 0.08, 8, 8, yi, rgb(112, 150, 66), rise=0.45, droop=0.30, trunk=0.12, power=0.7, ragged=0.18),
    ]
    si, st = rgb(62, 98, 40), rgb(142, 178, 84)
    seed = [
        conifer("seed1", m, 31, 2.4, 0.85, 0.12, 5, 7, si, st, rise=0.45, droop=0.40, trunk=0.07, teeth=2),
        conifer("seed2", m, 32, 2.4, 0.70, 0.14, 5, 6, si, rgb(134, 176, 90), rise=0.6, droop=0.36, trunk=0.07, teeth=2),
        conifer("seed3", m, 33, 2.4, 0.90, 0.10, 4, 7, si, rgb(150, 180, 80), rise=0.36, droop=0.44, trunk=0.07, teeth=2, ragged=0.22),
        conifer("seed4", m, 34, 2.4, 0.76, 0.12, 5, 6, rgb(66, 100, 38), st, rise=0.5, droop=0.3, trunk=0.07, teeth=2, power=0.6),
    ]
    return {"old": old, "young": young, "seed": seed}


def plant(P, shapes, spots, base_h, seed, jitter=0.4, zf=None):
    """木を植える。spots は (x, y, 高さ)。隣どうしが同じ形にならないように、形を順にずらして選ぶ"""
    rnd = random.Random(seed)
    last = -1
    for x, y, h in spots:
        k = rnd.randrange(len(shapes))
        if k == last:
            k = (k + 1) % len(shapes)
        last = k
        x, y = x + rnd.uniform(-jitter, jitter), y + rnd.uniform(-jitter, jitter)
        sz = h / base_h
        put(shapes[k], P, x, y, zf(x, y) if zf else Z0, sz * rnd.uniform(0.94, 1.06), rnd.uniform(0, 6.28), sz)


def rows(x0, y0, cols, n, step, h, dh=0.08):
    """規則どおりの並び（今の絵の grove と同じ。高さだけ少し差を付ける）"""
    return [(x0 + i * step, y0 + j * step, h * (1.0 - dh * ((i + 2 * j) % 3))) for j in range(n) for i in range(cols)]


# ---------- 下草・切り株・枝の山 ----------
def tuft_set(m):
    out = []
    for k, (a, b) in enumerate(((rgb(80, 92, 46), rgb(122, 132, 72)), (rgb(74, 92, 48), rgb(110, 130, 72)), (rgb(90, 94, 50), rgb(138, 138, 82)))):
        rnd = random.Random(50 + k)
        M = Mesh()
        for n, ln, up in ((13, 0.62, 0.75), (10, 0.5, 1.3), (6, 0.36, 2.0)):      # 外へ寝る葉・中ほど・立つ葉の 3 重の株
            for j in range(n):
                bough(M, 6.283 * (j + rnd.uniform(-0.4, 0.4)) / n, 0.0, 0.03, ln * rnd.uniform(0.8, 1.15), 0.24, up, up * 0.8, a, b, 1)
        out.append(M.data(f"tuft{k}", m))
    return out


def tufts(P, shapes, spots, seed, zf=None, s=(0.8, 1.4)):
    rnd = random.Random(seed)
    for x, y in spots:
        put(shapes[rnd.randrange(len(shapes))], P, x, y, (zf(x, y) if zf else Z0) - 0.02, rnd.uniform(*s), rnd.uniform(0, 6.28))


def stump(M, x, y, r, h, rnd, z=Z0):
    """切り株。根の張った裾、樹皮の縁、明るい木口（芯と年輪の濃い輪）"""
    n = 12
    c = tint(BARK, rnd.uniform(0.8, 1.05))
    rings = []
    for zz, k, fl in ((-0.06, 1.55, 0.22), (0.16, 1.18, 0.10), (h, 1.0, 0.02)):
        rings.append([(x + math.cos(6.2832 * i / n) * r * k * (1 + fl * math.cos(6.2832 * i / 4 + x)),
                       y + math.sin(6.2832 * i / n) * r * k * (1 + fl * math.cos(6.2832 * i / 4 + x)), z + zz) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        M.add(a + b, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], c)
    top = rings[-1]

    def inset(k, dz):
        return [(x + (p[0] - x) * k, y + (p[1] - y) * k, z + h + dz) for p in top]
    M.add(top + inset(0.86, 0.0), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], tint(c, 0.85), False)
    cut = tint(CUT, rnd.uniform(0.82, 1.0))
    M.add(inset(0.86, 0.0), [tuple(range(n))], cut, False)
    M.add(inset(0.52, 0.012), [tuple(range(n))], tint(cut, 0.82), False)
    M.add(inset(0.40, 0.024), [tuple(range(n))], cut, False)


def brush(name, P, m, x, y, rx, ry, h, seed, n=70, c=(rgb(86, 84, 50), rgb(150, 142, 84)), z=Z0):
    """伐った枝の山。葉の房と枝を、低い山の上に寝かせて重ねる"""
    rnd = random.Random(seed)
    M = Mesh()
    k, q = 14, 5        # 山の土台（丸い丘）
    pts = [(x, y, z + h * 0.8)]
    for j in range(1, q + 1):
        u = j / q
        for i in range(k):
            a = 6.2832 * i / k
            w = 0.86 + 0.14 * math.sin(3 * a + seed)
            pts.append((x + math.cos(a) * rx * 0.86 * u * w, y + math.sin(a) * ry * 0.86 * u * w, z - 0.03 + h * 0.83 * (1 - u * u)))
    f = [(0, 1 + i, 1 + (i + 1) % k) for i in range(k)]
    for j in range(q - 1):
        f += [(1 + j * k + i, 1 + j * k + (i + 1) % k, 1 + (j + 1) * k + (i + 1) % k, 1 + (j + 1) * k + i) for i in range(k)]
    M.add(pts, f, tint(c[0], 0.8))
    for j in range(n):
        a, u = rnd.uniform(0, 6.28), math.sqrt(rnd.uniform(0.0, 0.92))
        px, py = x + math.cos(a) * rx * u * 0.9, y + math.sin(a) * ry * u * 0.9
        g = rnd.uniform(0.8, 1.15)
        bough(M, rnd.uniform(0, 6.28), z + h * 0.86 * (1 - u * u) + 0.14, 0.0, rnd.uniform(0.7, 1.1), 0.46, 0.10, 0.22 + 0.2 * u,
              tint(c[0], g), tint(c[1], g), 3, (px, py))
    for j in range(max(6, n // 5)):
        a, u = rnd.uniform(0, 6.28), rnd.uniform(0.1, 0.6)
        px, py = x + math.cos(a) * rx * u, y + math.sin(a) * ry * u
        b, t = rnd.uniform(0, 3.14), rnd.uniform(0.8, 1.3)
        zz = z + h * 0.86 * (1 - u * u) + 0.30
        M.tube((px - math.cos(b) * t, py - math.sin(b) * t, zz - 0.1), (px + math.cos(b) * t, py + math.sin(b) * t, zz + 0.08), 0.11, 0.08, tint(BARK, 1.15), 7, CUT)
    return M.done(name, m, P)


# ---------- 丸太 ----------
def log_deck(M, x0, x1, y0, n, rows_, r, seed, axis="x", z=Z0, bearers=True, tops=None):
    """丸太の山（俵積み）。axis の向きに寝かせ、上の段ほど 1 本ずつ減らす。下に台木 2 本。M に足す。山の幅（y の終わり）を返す。
    tops を渡すと、一番上の段の丸太 (x0, x1, y, z, r) を足す（log_snow が読む）"""
    rnd = random.Random(seed)

    def at(a, b, zz):
        return (a, b, zz) if axis == "x" else (b, a, zz)
    lift = 0.22 if bearers else 0.0
    if bearers:
        for a in (x0 + (x1 - x0) * 0.2, x0 + (x1 - x0) * 0.8):
            p, q = at(a, y0 - 0.25, z + 0.10), at(a, y0 + 2 * r * n + 0.25, z + 0.10)
            M.bar(p, q, 0.26, 0.24, tint(BARK, 0.7))
    for lv in range(rows_):
        for i in range(n - lv):
            y = y0 + r + lv * r + i * 2 * r
            zz = z + lift + r + lv * 2 * r * 0.866
            a, b = x0 + rnd.uniform(-0.25, 0.25), x1 + rnd.uniform(-0.3, 0.3)
            rr = r * rnd.uniform(0.90, 0.985)
            c = tint(lerp(BARK, rgb(152, 114, 70), rnd.uniform(0, 0.9)), rnd.uniform(0.74, 1.10))
            ends = (rr, rr * 0.9) if rnd.random() < 0.6 else (rr * 0.9, rr)
            M.tube(at(a, y, zz), at(b, y, zz), *ends, c, 12, tint(CUT, rnd.uniform(0.82, 1.06)))
            if tops is not None and lv == rows_ - 1:
                tops.append((a, b, y, zz, rr))
    return y0 + 2 * r * n


def deck_stakes(M, xs, y0, y1, h, c, z=Z0):
    """丸太の山を両脇で止める杭"""
    for x in xs:
        for y in (y0 - 0.32, y1 + 0.32):
            M.box(x - 0.14, x + 0.14, y - 0.14, y + 0.14, z - 0.05, z + h, c)


def fallen_tree(P, m, x, y, ang, seed, h=10.5, z=Z0):
    """伐り倒した木。(x, y) が根元（木口が見える）、ang が梢の向き。立ち木と同じ作りの木を寝かせ、上下につぶす（下の枝は地面に埋まる）"""
    me = conifer("fallen", m, seed, h, 2.6, 0.33, 10, 10, rgb(54, 80, 44), rgb(122, 150, 84), rise=0.3, droop=0.25, ragged=0.22, trunk=0.36, cut=CUT)
    o = put(me, P, x, y, z + 0.30)
    o.scale = (0.55, 0.95, 1.0)
    o.rotation_euler = (0, math.radians(89), -ang)
    return o


# ---------- 地面 ----------
def vnoise(x, y, scale, seed, octaves=3):
    """なめらかな雑音（0〜1。平均 0.5）。x・y は numpy の配列"""
    out, amp, tot = np.zeros_like(x), 1.0, 0.0
    for k in range(octaves):
        rs = np.random.RandomState(seed + k * 101)
        g = rs.rand(256, 256)
        u, v = x * scale * 2 ** k + 17.3, y * scale * 2 ** k + 5.1
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        fu, fv = u - i, v - j
        fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        a, b = g[i % 256, j % 256], g[(i + 1) % 256, j % 256]
        c, d = g[i % 256, (j + 1) % 256], g[(i + 1) % 256, (j + 1) % 256]
        out += amp * ((a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv)
        tot += amp
        amp *= 0.5
    return out / tot


def smooth(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Ground:
    """敷地の地面。0.2m おきの格子に、色と高さの起伏を重ねて塗る。敷地の縁では起伏を 0 にして、足跡（79.2m 四方）を変えない"""

    def __init__(self, base, seed, n=396):
        self.n = n
        t = np.linspace(0, SITE, n + 1)
        self.x, self.y = np.meshgrid(t, t)
        self.z = np.zeros_like(self.x)
        self.c = np.ones(self.x.shape + (3,)) * np.array(base)
        self.tracks = np.zeros_like(self.x)       # 車輪の跡（冬に土が見える所）
        self.w1, self.w2 = (vnoise(self.x, self.y, 0.55, seed) - 0.5) * 2, (vnoise(self.x, self.y, 0.14, seed + 7) - 0.5) * 2

    def paint(self, k, color):
        self.c = self.c * (1 - k[..., None]) + np.array(color) * k[..., None]

    def rect(self, x0, x1, y0, y1, soft=0.8, wob=1.0):
        """縁が雑音でゆらぐ矩形（1 = 中、0 = 外）"""
        d = np.minimum(np.minimum(self.x - x0, x1 - self.x), np.minimum(self.y - y0, y1 - self.y)) + wob * self.w1
        return smooth(d, -soft, soft)

    def disc(self, x, y, r, soft=0.4, wob=0.3):
        return 1 - smooth(np.hypot(self.x - x, self.y - y) + wob * self.w1, r - soft, r + soft)

    def dist(self, pts):
        """折れ線までの距離と、線の右左（符号）"""
        best, sgn = np.full(self.x.shape, 1e9), np.zeros(self.x.shape)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            dx, dy = bx - ax, by - ay
            t = np.clip(((self.x - ax) * dx + (self.y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
            d = np.hypot(self.x - ax - t * dx, self.y - ay - t * dy)
            s = np.sign((self.x - ax) * dy - (self.y - ay) * dx)
            sgn = np.where(d < best, s, sgn)
            best = np.minimum(best, d)
        return best, sgn

    def patches(self, color, lo, hi, amt, scale, seed, mask=1.0):
        self.paint(smooth(vnoise(self.x, self.y, scale, seed), lo, hi) * amt * mask, color)

    def road(self, pts, half, gravel, rut, verge=None, gauge=1.0, wide=0.42, deep=0.07, crown=None, amt=0.55, fade=0.0):
        """作業の道。砂利の帯に、車輪の跡 2 本（少し沈めて暗く）と、真ん中の草の帯（crown）"""
        d, _ = self.dist(pts)
        k = 1 - smooth(d + 0.55 * self.w1, half - 0.35, half + 0.45)
        self.paint(k, gravel)
        self.z = self.z * (1 - k)
        r = (1 - smooth(np.abs(d - gauge) + 0.12 * self.w1, wide * 0.5, wide * 1.35)) * k
        if fade:            # 道の始まりと終わりで、車輪の跡を消していく（2 本の跡が輪につながって見えないように）
            q = np.minimum(np.hypot(self.x - pts[0][0], self.y - pts[0][1]), np.hypot(self.x - pts[-1][0], self.y - pts[-1][1]))
            r = r * smooth(q, 1.4, 1.4 + fade)
        self.paint(r * amt, rut)
        self.z -= r * deep
        self.tracks = np.maximum(self.tracks, r)
        if crown is not None:
            self.paint((1 - smooth(d + 0.35 * self.w1, 0.15, 0.6)) * 0.6 * smooth(self.w2, -0.5, 0.3) * k, crown)
        return k

    def snow(self, bare):
        """冬: 地面を雪の色で覆う（製材所・炭鉱の雪の地面と同じ色）。bare は、下の土が透ける割合（0〜1）"""
        k = np.clip(bare, 0, 1)[..., None]
        self.c = rgb(*SNOW_GROUND) * (1 - k) + self.c * k
        self.edge_color = rgb(*SNOW_GROUND)

    edge_color = rgb(112, 94, 68)

    def height(self, x, y):
        i, j = min(self.n, max(0, round(y / SITE * self.n))), min(self.n, max(0, round(x / SITE * self.n)))
        return Z0 + float(self.z[i, j]) * float(self.edge()[i, j])

    def edge(self):
        d = np.minimum(np.minimum(self.x, SITE - self.x), np.minimum(self.y, SITE - self.y))
        return smooth(d, 0.0, 1.6)

    def done(self, P, m):
        n = self.n + 1
        z = Z0 + self.z * self.edge()
        pts = np.stack([self.x, -self.y, z], -1).reshape(-1, 3)
        idx = np.arange(n * n).reshape(n, n)
        a, b, c, d = idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]
        faces = np.stack([a, b, c, d], -1).reshape(-1, 4)
        me = bpy.data.meshes.new("ground")
        me.from_pydata(pts.tolist(), [], faces.tolist())
        me.update()
        at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", np.concatenate([self.c.reshape(-1, 3), np.ones((n * n, 1))], 1).astype(np.float32).ravel())
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.materials.append(m)
        o = put(me, P)
        edge = Mesh()    # 敷地の縁の土の厚み（手前の 2 辺）
        c = self.edge_color
        edge.add([(0, SITE, 0), (SITE, SITE, 0), (SITE, SITE, Z0), (0, SITE, Z0)], [(0, 1, 2, 3)], c, False)
        edge.add([(SITE, SITE, 0), (SITE, 0, 0), (SITE, 0, Z0), (SITE, SITE, Z0)], [(0, 1, 2, 3)], c, False)
        edge.done("ground_edge", m, P)
        return o


# ---------- 作業小屋 ----------
def hut_mats(P):
    m = {
        "wall": bmat("hut_wall", rgb(158, 114, 74), P, rough=0.85, spec=0.15, noise=(1.8, 0.07), noise2=(0.5, 0.05, 0.35, 0.65), grime=(0.25, 0.4, 1.3)),
        "post": bmat("hut_post", rgb(112, 78, 52), P, rough=0.85, spec=0.15, noise=(2.2, 0.06)),
        "roof": bmat("hut_roof", rgb(112, 74, 62), P, rough=0.6, spec=0.3, noise=(0.9, 0.09), noise2=(0.45, 0.06, 0.35, 0.65)),
        "ridge": bmat("hut_ridge", rgb(92, 62, 54), P, rough=0.6, spec=0.3),
        "stone": bmat("hut_stone", rgb(140, 134, 124), P, rough=0.95, spec=0.1, noise=(3.0, 0.1), bump=(20, 0.3)),
        "frame": bmat("hut_frame", rgb(206, 196, 172), P, rough=0.6),
        "door": bmat("hut_door", rgb(72, 92, 78), P, rough=0.6, noise=(2.0, 0.05)),
        "g_lo": bmat("hut_glo", (0.05, 0.075, 0.10), P, rough=0.08), "g_hi": bmat("hut_ghi", (0.16, 0.21, 0.27), P, rough=0.08),
        "deck": bmat("hut_deck", rgb(150, 118, 84), P, rough=0.85, noise=(2.5, 0.07)),
    }
    stripe(m["wall"], P, "xy", 0.62, 0.11)
    stripe(m["deck"], P, "y", 0.62, 0.10)
    return m


def hut(P, x0, x1, y0, y1, top=4.0, porch=1.7, snow=None):
    """作業小屋。板張りの壁・石の基礎・切妻の波板の屋根（棟は x の向き）。+y の面に縁側と下屋、+x の妻に窓。
    snow: 冬の屋根の雪の材質（渡すと、棟の笠の代わりに雪を載せる）"""
    m = hut_mats(P)
    yw = y1 - porch                  # +y の壁の面（縁側の奥）
    ze, zr = 2.75, top - 0.12        # 壁の上端・棟
    box("hstone", x0 - 0.12, x1 + 0.12, y0 - 0.12, yw + 0.12, 0.05, 0.55, m["stone"], parent=P)
    box("hwall", x0, x1, y0, yw, 0.55, ze, m["wall"], parent=P)
    gable("hgable", "x", x0, x1, y0, yw, ze, zr - 0.1, m["wall"], P)
    ym = (y0 + yw) / 2
    eave = 0.5
    drop = (zr - ze) / ((yw - y0) / 2) * eave
    ga, gb = x0 - 0.45, x1 + 0.45
    for b, s in ((y0, -1), (yw, 1)):
        plate("hroofb", "x", ga, gb, b + s * eave, ze - drop + 0.02, ym, zr, 0.0, 0.10, m["ridge"], P)
        roof_sheet("hroof", "x", ga - 0.02, gb + 0.02, b + s * eave, ze - drop + 0.02, ym, zr, 0.115, 0.62, 0.09, m["roof"], P, over=0.06)
        if snow:
            roof_snow("hsnow", ga - 0.04, gb + 0.04, b + s * eave, ze - drop + 0.02, ym, zr, 0.21, snow, P)
    if not snow:
        box("hridge", ga - 0.05, gb + 0.05, ym - 0.24, ym + 0.24, zr + 0.13, zr + 0.24, m["ridge"], parent=P)
    # 縁側: 床・柱・下屋の屋根
    zf = 0.62
    box("hdeck", x0 + 0.02, x1 - 0.02, yw + 0.13, y1 - 0.02, 0.36, zf, m["deck"], parent=P)
    for x in (x0 + 0.2, (x0 + x1) / 2 + 0.6, x1 - 0.2):
        box("hpost", x - 0.11, x + 0.11, y1 - 0.3, y1 - 0.08, zf - 0.02, 2.22, m["post"], parent=P)
        box("hfoot", x - 0.17, x + 0.17, y1 - 0.36, y1 - 0.04, 0.05, 0.35, m["stone"], parent=P)
    box("hbeam", x0 + 0.05, x1 - 0.05, y1 - 0.28, y1 - 0.10, 2.10, 2.32, m["post"], parent=P)
    plate("hporchb", "x", ga + 0.1, gb - 0.1, y1 + 0.2, 2.30, yw + 0.02, 2.62, 0.0, 0.08, m["ridge"], P)
    roof_sheet("hporch", "x", ga + 0.08, gb - 0.08, y1 + 0.2, 2.30, yw + 0.02, 2.62, 0.095, 0.62, 0.08, m["roof"], P, over=0.05)
    if snow:                         # 下屋の雪は、上の屋根の軒の少し手前まで（軒の線を残す）
        ye, zq = yw + eave + 0.14, 2.30 + 0.32 * (y1 + 0.2 - yw - eave - 0.14) / (y1 + 0.18 - yw)
        roof_snow("hsnowp", ga + 0.06, gb - 0.06, y1 + 0.2, 2.30, ye, zq, 0.18, snow, P, ridge=False)
    xd = x0 + (x1 - x0) * 0.62
    wbox(P, "+y", yw, xd - 0.62, xd + 0.62, -0.02, 0.08, 0.60, 2.2, m["frame"], name="hdf")
    wbox(P, "+y", yw, xd - 0.5, xd + 0.5, -0.05, 0.11, 0.58, 2.08, m["door"], name="hdoor")
    for x in (x0 + (x1 - x0) * 0.2, x0 + (x1 - x0) * 0.86):
        lit_window(P, "warm", "+y", yw, x, 1.2, 1.3, 0.85, 2, 1, m["frame"], m["g_lo"], m["g_hi"], inset=(0.12, 0.1, 0.12))
    lit_window(P, "warm", "+x", x1, ym, 1.35, 1.7, 1.0, 2, 1, m["frame"], m["g_lo"], m["g_hi"], m["frame"], inset=(0.12, 0.1, 0.12))
    for yy in (y0, yw):              # 角の柱
        wbox(P, "+x", x1, yy + (-0.04 if yy == y0 else -0.2), yy + (0.2 if yy == y0 else 0.04), -0.1, 0.05, 0.56, ze - 0.02, m["post"], name="hcorner")
    box("hstep", xd - 0.8, xd + 0.8, y1 + 0.0, y1 + 0.55, 0.05, 0.34, m["stone"], parent=P)
    return m


# ---------- 機械 ----------
def machine_mats(P):
    return {
        "body": bmat("mc_body", rgb(222, 158, 44), P, rough=0.45, spec=0.4, noise=(1.6, 0.05), grime=(0.18, 0.4, 1.8)),
        "cab": bmat("mc_cab", rgb(176, 66, 48), P, rough=0.42, spec=0.45, noise=(1.6, 0.04), grime=(0.2, 0.5, 1.6)),
        "steel": bmat("mc_steel", rgb(104, 108, 112), P, rough=0.55, spec=0.4, noise=(2.2, 0.06)),
        "dark": bmat("mc_dark", rgb(58, 58, 60), P, rough=0.8, spec=0.25, noise=(2.4, 0.08)),
        "track": bmat("mc_track", rgb(84, 80, 76), P, rough=0.85, spec=0.2, noise=(3.0, 0.1)),
        "tyre": bmat("mc_tyre", rgb(46, 45, 45), P, rough=0.9, spec=0.15),
        "glass": bmat("mc_glass", (0.07, 0.10, 0.13), P, rough=0.1), "light": bmat("mc_light", rgb(214, 208, 190), P, rough=0.4),
    }


MACHINE = 1.2      # 道路の車両の絵と同じくらいの誇張（tools/vehicles.py は長さ 1.24・幅 1.22・高さ 1.30）


def pivot_at(P, name, x, y, ang, z=0.0, s=MACHINE):
    """P の子の向きつきの親。ローカルの x が、ゲームの座標で角度 ang（x の向きから y の向きへ）を向く"""
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.parent = P
    e.location = G(x, y, z)
    e.rotation_euler = (0, 0, -ang)
    e.scale = (s, s, s)
    return e


def log_truck(P, x, y, ang, m, m_vc, rows_=3, seed=9, snow=None):
    """丸太を積むトラック（全長 9.6m・3 軸。前 = ローカルの +x）。前の端が x = 4.8。
    snow: 冬の、荷の丸太の上の雪の材質"""
    T = pivot_at(P, "truck", x, y, ang, -0.04)      # 車輪の跡で沈んだ地面に合わせる
    z = Z0 / MACHINE
    for s in (-1, 1):
        box("tframe", -4.7, 4.3, s * 0.45 - 0.12, s * 0.45 + 0.12, z + 0.62, z + 0.92, m["dark"], parent=T)
        for ax in (3.1, -1.9, -3.3):
            cyl("twheel", ax, s * 1.02, z + 0.52, 0.52, 0.42, "y", m["tyre"], verts=20, parent=T)
            cyl("thub", ax, s * 1.10, z + 0.52, 0.27, 0.32, "y", m["steel"], verts=14, parent=T)
        box("tguard", -4.0, -1.2, s * 1.03 - 0.22, s * 1.03 + 0.22, z + 1.10, z + 1.17, m["dark"], parent=T)
        box("tarch", 2.48, 3.72, s * 0.98 - 0.26, s * 0.98 + 0.26, z + 1.07, z + 1.2, m["dark"], parent=T)
        box("ttank", 0.6, 1.9, s * 0.92 - 0.24, s * 0.92 + 0.24, z + 0.5, z + 0.95, m["steel"], parent=T)
    # 運転台
    box("tcab", 2.35, 4.62, -1.18, 1.18, z + 1.22, z + 1.95, m["cab"], bevel=0.06, parent=T)
    box("tcabu", 2.45, 4.38, -1.10, 1.10, z + 1.93, z + 2.72, m["cab"], bevel=0.10, parent=T)
    box("tnose", 3.74, 4.60, -1.12, 1.12, z + 0.72, z + 1.24, m["cab"], bevel=0.04, parent=T)
    box("twind", 4.30, 4.41, -0.94, 0.94, z + 2.0, z + 2.56, m["glass"], parent=T)
    for s in (-1, 1):
        box("tside", 3.0, 4.15, s * 1.08 - 0.05, s * 1.08 + 0.05, z + 2.0, z + 2.52, m["glass"], parent=T)
        box("tlamp", 4.57, 4.66, s * 0.82 - 0.2, s * 0.82 + 0.2, z + 0.98, z + 1.2, m["light"], parent=T)
    box("tgrill", 4.57, 4.65, -0.5, 0.5, z + 0.98, z + 1.5, m["dark"], parent=T)
    box("tbump", 4.56, 4.80, -1.2, 1.2, z + 0.52, z + 0.80, m["steel"], parent=T)
    # 荷台: 前の枠と、枕木・立て杭 3 組
    box("thead", 2.0, 2.16, -1.12, 1.12, z + 0.94, z + 2.75, m["steel"], parent=T)
    M = Mesh()
    r, zb = 0.29, z + 1.30
    for ax in (1.4, -1.3, -4.1):
        box("tbolster", ax - 0.14, ax + 0.14, -1.2, 1.2, z + 0.93, zb - 0.01, m["steel"], parent=T)
        for s in (-1, 1):
            box("tstake", ax - 0.11, ax + 0.11, s * 1.23 - 0.09, s * 1.23 + 0.09, z + 0.95, z + 2.55, m["steel"], parent=T)
    rnd = random.Random(seed)
    tops = []
    for lv in range(rows_):
        k = 3 if lv % 2 else 4
        for i in range(k):
            yy = (i - (k - 1) / 2) * 2 * r * 0.985
            rr = r * rnd.uniform(0.9, 0.98)
            a, b, zz = -4.85 + rnd.uniform(-0.25, 0.2), 1.86 + rnd.uniform(-0.2, 0.05), zb + r + lv * r * 1.732
            if lv == rows_ - 1:
                tops.append((a, b, yy, zz, rr))
            M.tube((a, yy, zz), (b, yy, zz), rr, rr * 0.93,
                   tint(BARK, rnd.uniform(0.85, 1.15)), 12, tint(CUT, rnd.uniform(0.85, 1.05)))
    M.done("tlogs", m_vc, T)
    if snow:
        log_snow("tsnow", tops, snow, T, 0.06, seed)
    return T


def loader(P, x, y, ang, m, m_vc, reach=5.6, tip=4.9, track=None, logs=3, log_ang=0.0):
    """丸太をつかむ積み込み機（履帯の台車・回る車体・運転室・2 つ折れの腕・つかみ）。腕の先 = ローカルの (reach, 0)、つかみの上の高さ tip。
    track は履帯の向き（車体と別の角度）、log_ang はつかんだ丸太の向き（ローカル）"""
    U = pivot_at(P, "ld_low", x, y, ang if track is None else track, -0.02)
    z = Z0 / MACHINE
    for s in (-1, 1):
        yy = s * 1.12
        box("ld_track", -1.85, 1.85, yy - 0.30, yy + 0.30, z + 0.02, z + 0.84, m["track"], parent=U)
        for xx in (-1.85, 1.85):
            cyl("ld_trk", xx, yy, z + 0.43, 0.408, 0.57, "y", m["track"], verts=18, parent=U)
            cyl("ld_spr", xx, yy, z + 0.43, 0.20, 0.66, "y", m["dark"], verts=12, parent=U)
        for xx in (-1.1, -0.37, 0.37, 1.1):
            cyl("ld_rol", xx, yy, z + 0.30, 0.16, 0.66, "y", m["steel"], verts=10, parent=U)
    box("ld_frame", -1.1, 1.1, -0.84, 0.84, z + 0.42, z + 0.80, m["dark"], parent=U)
    T = pivot_at(P, "ld_up", x, y, ang, -0.02)
    cyl("ld_turn", 0, 0, z + 0.93, 0.72, 0.28, "z", m["steel"], verts=20, parent=T)
    zb = z + 1.05
    box("ld_plate", -1.75, 1.45, -1.25, 1.25, zb, zb + 0.22, m["dark"], parent=T)
    box("ld_eng", -1.72, 0.25, -1.20, 1.20, zb + 0.21, zb + 1.20, m["body"], bevel=0.08, parent=T)
    box("ld_cw", -2.35, -1.70, -1.22, 1.22, zb + 0.05, zb + 1.08, m["steel"], bevel=0.14, parent=T)
    box("ld_vent", -1.35, -0.35, -1.23, 1.23, zb + 0.5, zb + 0.95, m["dark"], parent=T)
    box("ld_hood", -1.3, -0.4, -0.7, 0.7, zb + 1.18, zb + 1.32, m["dark"], parent=T)
    # 運転室（腕の左右どちらか。画面の手前の側 = ローカルの +y）
    box("ld_cab", 0.28, 1.62, 0.22, 1.22, zb + 0.21, zb + 1.95, m["body"], bevel=0.07, parent=T)
    box("ld_gf", 1.55, 1.66, 0.34, 1.10, zb + 0.75, zb + 1.75, m["glass"], parent=T)
    for yy in (0.22, 1.22):
        box("ld_gs", 0.45, 1.45, yy - 0.04, yy + 0.04, zb + 0.95, zb + 1.72, m["glass"], parent=T)
    box("ld_cabroof", 0.22, 1.70, 0.16, 1.28, zb + 1.94, zb + 2.06, m["dark"], parent=T)
    # 腕
    M, S = Mesh(), Mesh()
    yl, body, st = rgb(222, 158, 44), rgb(204, 142, 38), rgb(92, 96, 100)
    a = (0.75, -0.42, zb + 0.55)
    kz = max(tip + 1.1, zb + 3.3)
    k = (reach * 0.55, -0.42, kz)
    e = (reach, -0.42, tip + 0.55)
    mid = (a[0] + (k[0] - a[0]) * 0.42, -0.42, a[2] + (k[2] - a[2]) * 0.62)
    M.bar(a, mid, 0.44, 0.52, yl, 0.42, 0.62)
    M.bar(mid, k, 0.42, 0.62, yl, 0.36, 0.42)
    M.bar((k[0] - 0.35, k[1], k[2] + 0.22), e, 0.35, 0.50, body, 0.28, 0.32)
    for p in (mid, k):
        M.tube((p[0], p[1] - 0.29, p[2]), (p[0], p[1] + 0.29, p[2]), 0.2, 0.2, st, 12)
    for s in (-0.30, 0.30):       # 油圧の筒
        S.tube((1.35, -0.42 + s, zb + 0.35), (mid[0] + 0.12, -0.42 + s, mid[2] - 0.2), 0.09, 0.08, st, 8)
    S.tube((mid[0] + 0.25, -0.42, mid[2] + 0.52), (k[0] - 0.25, -0.42, k[2] + 0.46), 0.1, 0.08, st, 8)
    # つかみ: 吊り元・回転の頭・爪 2 枚
    ex, ey = e[0], e[1]
    S.tube((ex, ey, e[2] - 0.02), (ex, ey, tip + 0.02), 0.12, 0.12, st, 10)
    S.tube((ex, ey, tip + 0.05), (ex, ey, tip - 0.22), 0.26, 0.26, tint(st, 0.8), 12)
    ca, sa = math.cos(log_ang), math.sin(log_ang)
    for s in (-1, 1):
        pts = [(0.10, tip - 0.2), (0.62, tip - 0.55), (0.66, tip - 1.0), (0.22, tip - 1.42)]
        for (q0, z0), (q1, z1), ww in zip(pts, pts[1:], (0.42, 0.38, 0.34)):
            S.bar((ex - sa * s * q0, ey + ca * s * q0, z0), (ex - sa * s * q1, ey + ca * s * q1, z1), ww, 0.13, tint(st, 0.85))
    r = 0.27
    for i, (q, zz) in enumerate(((-r, tip - 1.05), (r, tip - 1.05), (0.0, tip - 1.05 + r * 1.73))[:logs]):
        L, sh = 2.3, 0.2 * (i - 1)
        S.tube((ex - ca * (L - sh) - sa * q, ey - sa * (L - sh) + ca * q, zz), (ex + ca * (L + sh) - sa * q, ey + sa * (L + sh) + ca * q, zz),
               r * 0.97, r * 0.9, tint(BARK, 0.95 + 0.08 * i), 12, CUT)
    M.done("ld_arm", m_vc, T)
    S.done("ld_grab", m_vc, T)
    return T
