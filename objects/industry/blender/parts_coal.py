"""石炭の作り（粒の見える山・塊・材質・冬のまだらの雪）。炭鉱（coal_mine.py）と発電所（coal_power_plant.py）が共有する（#881）。MIT License。

炭鉱の本番の絵（#866。案 W6 の石炭）の部品を、そのまま移した物。値を変えると炭鉱の絵も変わる（変えたら両方を描き直す）。
使い方: m = coal_materials(接頭辞, P) → coal_heap（高さの関数の山）→ foot_points・face_points（裾と斜面の塊の位置）→ pile_lumps。
まとめて 1 つのメッシュにする Batch と、上を向く面に雪を混ぜる snowy は、石炭でない物（炭鉱の鉄の構造・丸太）にも使う。
冬は形を作る前に coal_snow(m, P)。車両の積荷のような小さい山は coal_heap と heap_lumps。
座標は parts_industry.py と同じ「ゲームの座標」（m）。
"""
import math
import random

from mathutils import Vector

import parts_industry  # noqa: F401  （街の建物の部品のフォルダを sys.path に足す）
from common import G  # noqa: E402
from parts import SNOW_COLOR, _range, bmat, mesh_obj  # noqa: E402


# ---------- まとめて 1 つのメッシュにする部品 ----------
class Batch:
    """凸の小さな部品（箱・斜めの材・多角形の板）を 1 つのメッシュにまとめる。面は部品の中心から外へ向ける。"""

    def __init__(self):
        self.v, self.f = [], []

    def convex(self, pts, faces):
        base = len(self.v)
        q = [Vector(G(*p)) for p in pts]
        c = sum(q, Vector()) / len(q)
        self.v += [tuple(p) for p in q]
        for f in faces:
            n = (q[f[1]] - q[f[0]]).cross(q[f[2]] - q[f[1]])
            fc = sum((q[i] for i in f), Vector()) / len(f)
            f = f if n.dot(fc - c) > 0 else tuple(reversed(f))
            self.f.append(tuple(base + i for i in f))

    def box(self, x0, x1, y0, y1, z0, z1):
        self.frustum((x0, x1, y0, y1), z0, (x0, x1, y0, y1), z1)

    def frustum(self, a, z0, b, z1):
        """下の矩形 a（z0）と上の矩形 b（z1）を結ぶ四角い台"""
        v = [(a[0], a[2], z0), (a[1], a[2], z0), (a[1], a[3], z0), (a[0], a[3], z0),
             (b[0], b[2], z1), (b[1], b[2], z1), (b[1], b[3], z1), (b[0], b[3], z1)]
        self.convex(v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])

    def bar(self, a, b, w, h=None):
        """a と b（断面の中心）を結ぶ角材。w は水平の幅、h はそれに直交する厚さ"""
        h = h or w
        A, B = Vector(a), Vector(b)
        d = (B - A).normalized()
        side = d.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > 1e-4 else Vector((0, 1, 0))
        up = side.cross(d).normalized()
        s, u = side * w / 2, up * h / 2
        v = [A - s - u, A + s - u, A + s + u, A - s + u, B - s - u, B + s - u, B + s + u, B - s + u]
        self.convex(v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])

    def prism(self, side, p, pts, d0, d1):
        """壁の面 side の上の凸の多角形 pts（面に沿った a, z）を、壁から d0〜d1 m の板にする"""
        sg = 1 if side[0] == "+" else -1
        out = []
        for d in (d0, d1):
            for a, z in pts:
                out.append((a, p + sg * d, z) if side[1] == "y" else (p + sg * d, a, z))
        n = len(pts)
        self.convex(out, [tuple(range(n)), tuple(range(n, 2 * n))] +
                    [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])

    def done(self, name, m, P, smooth=False):
        o = mesh_obj(name, self.v, self.f, m, P)
        if smooth:
            for poly in o.data.polygons:
                poly.use_smooth = True
        return o


# ---------- 材質 ----------
def coal_materials(prefix, P):
    """石炭の材質 3 つ（coal = 山、coal_lump = 塊、coal_hi = 塊の、光って見える石）。prefix は材質の名前の頭"""
    base = dict(rough=0.62, spec=0.45, noise=(1.3, 0.25), bump=(5, 1.0))
    return {
        "coal": bmat(prefix + "coal", (0.024, 0.023, 0.025), P, **base),
        "coal_lump": bmat(prefix + "coal_lump", (0.024, 0.023, 0.025), P, **base),   # coal と同じ。冬に雪を載せないので分ける
        "coal_hi": bmat(prefix + "coal_hi", (0.034, 0.034, 0.037), P, rough=0.6, spec=0.4)}


def snowy(m, P, amt, lo=0.62, hi=0.86, scale=0.8, bare=0.25, band=(0.35, 0.60)):
    """冬: 材質 m の、上を向く面に雪を混ぜる（法線の z が lo〜hi で 0 → amt）。細い材・丸太・石炭の塊のように、
    雪の板を載せられない物に使う。bare: 雪の薄い斑の量（0 で一様、1 で斑の所は雪が無い）。band: 斑の境（ノイズの値。狭いと境がはっきりする）"""
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    lk = next(k for k in L if k.to_socket == b.inputs["Base Color"])
    src = lk.from_socket
    L.remove(lk)
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Normal"], sep.inputs[0])
    tc = N.new("ShaderNodeTexCoord")
    tc.object = P
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 4
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    f = N.new("ShaderNodeMath")
    f.operation = "MULTIPLY"
    L.new(_range(N, L, sep.outputs["Z"], lo, hi, 0.0, amt), f.inputs[0])
    L.new(_range(N, L, nz.outputs["Fac"], *band, 1.0 - bare, 1.0), f.inputs[1])
    mx = N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    L.new(f.outputs[0], mx.inputs["Factor"])
    L.new(src, mx.inputs["A"])
    mx.inputs["B"].default_value = (*SNOW_COLOR, 1)
    L.new(mx.outputs["Result"], b.inputs["Base Color"])


def coal_snow(m, P):
    """冬: 石炭の山に、数 m の広がりの斑で雪を載せる。その上に出た粒（coal_lump・coal_hi）は黒く残る
    （面ごとの向きだけで載せると、白と黒の細かいざらつきになった）"""
    snowy(m["coal"], P, 0.80, 0.40, 0.72, scale=0.34, bare=1.0, band=(0.49, 0.63))


# ---------- 山と塊 ----------
def coal_heap(P, name, fn, x0, x1, y0, y1, zbase, step, m):
    """高さの関数 fn の山。0 より下がった所は切る"""
    nx, ny = round((x1 - x0) / step), round((y1 - y0) / step)
    idx, vs, fs = {}, [], []
    hs = [[fn(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny) for i in range(nx + 1)] for j in range(ny + 1)]

    def vid(i, j):
        if (i, j) not in idx:
            idx[(i, j)] = len(vs)
            vs.append(G(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, zbase + max(-0.15, hs[j][i])))
        return idx[(i, j)]
    for j in range(ny):
        for i in range(nx):
            if max(hs[j][i], hs[j][i + 1], hs[j + 1][i], hs[j + 1][i + 1]) > 0:
                fs.append((vid(i, j), vid(i, j + 1), vid(i + 1, j + 1), vid(i + 1, j)))
    return mesh_obj(name, vs, fs, m, P)


def coal_lumps(P, pts, m, seed, r0=0.18, r1=0.42):
    """石炭の塊（案 W6 の作り。面の荒い小さな石）を 1 つのメッシュにまとめて散らす。pts: 塊の中心 (x, y, z)"""
    rnd = random.Random(seed)
    b = Batch()
    for x, y, z in pts:
        r, ang = rnd.uniform(r0, r1), rnd.uniform(0, math.pi)
        ca, sa = math.cos(ang), math.sin(ang)
        v = []
        for dx, dy, dz in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0.1, 0.1, 0.8), (0, 0, -0.6)):
            k = r * rnd.uniform(0.75, 1.15)
            v.append((x + k * (dx * ca - dy * sa), y + k * (dx * sa + dy * ca), z + k * dz))
        b.convex(v, [f for i in range(4) for f in ((i, (i + 1) % 4, 4), ((i + 1) % 4, i, 5))])
    return b.done("lumps", m, P)


def heap_lumps(P, m, fn, x0, x1, y0, y1, zbase, n, seed, r0, r1):
    """積荷の表面に、山と同じ作りの塊を n 個（明るい石と暗い石を半分ずつ）のせる"""
    rnd = random.Random(seed)
    pts = []
    for _ in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        pts.append((x, y, zbase + fn(x, y)))
    coal_lumps(P, pts[::2], m["coal_lump"], seed + 1, r0, r1)
    coal_lumps(P, pts[1::2], m["coal_hi"], seed + 2, r0, r1)


def foot_points(rnd, fn, x0, x1, y0, y1, zbase, n):
    """山の裾にこぼれた塊の位置を n 個（山の外か薄い所で、0.9m 以内に山がある所）"""
    pts = []
    while len(pts) < n:
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        z = fn(x, y)
        near = max(fn(x + 0.9 * math.cos(a), y + 0.9 * math.sin(a)) for a in (k * math.pi / 4 for k in range(8)))
        if z < 0.45 and near > 0.05:
            pts.append((x, y, zbase + max(0.0, z) + 0.08))
    return pts


def face_points(rnd, fn, x0, x1, y0, y1, zbase, n):
    """斜面の塊の位置を n 個（光る面が見える）"""
    pts = []
    while len(pts) < n:
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        z = fn(x, y)
        if z > 0.35:
            pts.append((x, y, zbase + z))
    return pts


def pile_lumps(P, m, foot, face, winter):
    """山の裾と斜面に塊を置く。冬は裾の半分が雪に埋もれる（雪の上の黒い点を減らす）"""
    coal_lumps(P, foot[::2] if winter else foot, m["coal_lump"], 1)
    coal_lumps(P, face, m["coal_hi"], 2, 0.16, 0.36)
