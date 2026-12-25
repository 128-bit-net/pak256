"""1960・1990・2015 年ごろの街の車の Blender モデルの共有の部品（#1203）。MIT License。

compact_1960.py などの 9 つの入口が `build(car, direction)` を呼ぶ（docs/blender-art.md の「モデルの決まり」）。1930 年ごろの 3 台は street_car.py。
- 座標は street_car.py と同じ、描いた後の m（親の拡大は 1）: x = 前（前の端が 0、後ろへ負）、y = 右、z = 上。
- 形は SPECS の値だけで作り分ける。側面から見た線（deck = 胴の上の線、roof = 客室の上の線。(x, z, 角の丸みの長さ)）を、
  前から後ろへ断面でつないで車体にする（`skin`）。
- 窓・灯り・格子・飾りの帯は、車体の面へ真横か真ん前・真後ろから投影して貼る（`Drape`）。面に沿うので、浮きも、同じ平面の重なりも出ない。
- 小さく描くため、柱・灯り・帯は実物より太い（斜めの向きでは x の 0.2m が約 1px）。
- 夜の灯りは前照灯と尾灯だけ（road_vehicle_parts.lit_lamps）。自家用車なので、客室の窓は光らせない（#963）。
- 色は COLORS（車ごとに単色か 2 色）。明るさと彩度は #1012 の落とし方に合わせる（道路から浮かず、沈まない）。
"""
import math

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import vehicles as V
from common import G, box, cyl, mat
from road_vehicle_parts import lin, lit_lamps, place
from street_car import M_PX, smooth
from vehicle_parts import mesh

BODY_IN = 0.055   # 車体の側面を、幅の決まりの線から内へ下げる量（車輪の円板の出の分）

# px: 長さ・幅・高さ。z0: 車体の下の端。w: 屋根の半分の幅（下・上）。axle: 車軸の x（前・後ろ）。r: 車輪の半径。
# deck・roof: 側面の線 (x, z[, 角の丸み])。shoulder: 胴の肩の丸み。corner: 上から見た角の丸み（前・後ろ）。bow: 前後の面の反り。
# belt: 窓の下の高さ。win: 側面の窓の範囲と、間の柱（下の x、上の x）。ws・rw: 前と後ろの窓の z の範囲。doors: 戸の境の x。split: 2 色の境の高さ。edge: 屋根の前の縁の暗い帯の x（単色で要る車だけ）
SPECS = {
    # ---- 1960 年ごろ: クローム、丸い前照灯、細い柱
    "compact_1960": dict(title="丸い小型", year=1960, px=(46, 22, 16), z0=0.34, r=0.55, axle=(-1.35, -5.25), belt=1.66, split=1.02,
                         deck=((-0.14, 0.34), (-0.14, 1.12, 0.4), (-0.7, 1.50, 0.6), (-2.1, 1.62, 0.5), (-4.9, 1.62, 0.7), (-6.2, 1.34, 0.7), (-6.57, 0.85, 0.4), (-6.57, 0.34)),
                         roof=((-1.75, 1.45), (-2.65, 2.52, 0.8), (-3.7, 2.69, 1.0), (-4.9, 2.52, 1.2), (-6.15, 1.35)),
                         w=(1.36, 1.10), round=0.36, shoulder=0.34, corner=(0.75, 0.9), bow=0.22,
                         win=(-2.0, -5.75), pillars=((-4.15, -4.15),), ws=(1.74, 2.42), rw=(1.80, 2.36), doors=(-2.3, -4.2)),
    "sedan_1960": dict(title="三箱のセダン", year=1960, px=(60, 22, 14), z0=0.34, r=0.54, axle=(-1.65, -6.85), belt=1.52, split=1.06,
                       deck=((-0.16, 0.34), (-0.16, 1.24, 0.14), (-0.45, 1.40, 0.2), (-3.0, 1.48, 0.3), (-6.4, 1.48, 0.3), (-8.35, 1.38, 0.15), (-8.6, 1.16, 0.12), (-8.6, 0.34)),
                       roof=((-2.85, 1.40), (-3.65, 2.28, 0.25), (-4.4, 2.36, 0.5), (-5.6, 2.34, 0.2), (-6.0, 2.24, 0.2), (-6.7, 1.40)),
                       w=(1.38, 1.20), round=0.22, shoulder=0.16, corner=(0.25, 0.2), bow=0.10,
                       win=(-3.1, -6.4), pillars=((-4.75, -4.75),), ws=(1.58, 2.18), rw=(1.60, 2.14), doors=(-3.2, -4.8, -6.1)),
    "wagon_1960": dict(title="ステーションワゴン", year=1960, px=(57, 22, 15), z0=0.34, r=0.54, axle=(-1.5, -6.55), belt=1.54, split=1.12,
                       deck=((-0.16, 0.34), (-0.16, 1.2, 0.2), (-0.5, 1.42, 0.3), (-2.6, 1.50, 0.3), (-8.0, 1.52, 0.12), (-8.14, 1.1, 0.12), (-8.14, 0.34)),
                       roof=((-2.45, 1.42), (-3.2, 2.34, 0.25), (-4.0, 2.43, 0.5), (-7.3, 2.41, 0.18), (-7.95, 1.42)),
                       w=(1.38, 1.20), round=0.2, shoulder=0.18, corner=(0.3, 0.2), bow=0.10,
                       win=(-2.7, -7.7), pillars=((-4.25, -4.25), (-5.85, -5.85)), ws=(1.60, 2.24), rw=(1.62, 2.20), doors=(-2.8, -4.3, -5.9)),
    # ---- 1990 年ごろ: 黒い樹脂の帯と緩衝器、四角い灯り
    "hatchback_1990": dict(title="角いハッチバック", year=1990, px=(48, 22, 15), z0=0.40, r=0.54, axle=(-1.3, -5.5), belt=1.58, split=1.08,
                           deck=((-0.08, 0.40), (-0.08, 1.24, 0.05), (-0.2, 1.40, 0.06), (-1.95, 1.54, 0.05), (-6.7, 1.60, 0.05), (-6.9, 1.3, 0.05), (-6.9, 0.40)),
                           roof=((-1.75, 1.44), (-2.7, 2.42, 0.1), (-3.2, 2.525, 0.2), (-6.1, 2.50, 0.08), (-6.75, 1.44)),
                           w=(1.42, 1.24), round=0.12, shoulder=0.09, corner=(0.14, 0.12), bow=0.05,
                           win=(-2.0, -6.35), pillars=((-3.9, -3.9), (-5.35, -5.5)), ws=(1.66, 2.30), rw=(1.74, 2.30), doors=(-2.2, -3.95, -5.3), edge=(-2.98, -2.74)),
    "sedan_1990": dict(title="くさび形のセダン", year=1990, px=(56, 22, 14), z0=0.31, r=0.55, axle=(-1.55, -6.45), belt=1.46, split=1.0,
                       deck=((-0.05, 0.31), (-0.05, 0.94, 0.2), (-0.4, 1.14, 0.35), (-2.6, 1.46, 0.6), (-6.3, 1.60, 0.6), (-7.8, 1.60, 0.3), (-8.1, 1.25, 0.3), (-8.1, 0.31)),
                       roof=((-2.1, 1.34), (-3.65, 2.24, 0.7), (-4.6, 2.36, 0.8), (-5.7, 2.24, 0.8), (-7.05, 1.46)),
                       w=(1.36, 1.12), round=0.28, shoulder=0.24, corner=(0.55, 0.38), bow=0.16,
                       win=(-2.4, -6.8), pillars=((-4.45, -4.45),), ws=(1.54, 2.18), rw=(1.68, 2.16), doors=(-2.9, -4.5, -5.9)),
    "minivan_1990": dict(title="ミニバン", year=1990, px=(54, 22, 19), z0=0.27, r=0.56, axle=(-1.4, -6.1), belt=1.84, split=1.18,
                         deck=((-0.05, 0.27), (-0.05, 1.02, 0.25), (-0.4, 1.36, 0.35), (-1.6, 1.74, 0.4), (-7.65, 1.84, 0.12), (-7.8, 1.2, 0.12), (-7.8, 0.27)),
                         roof=((-0.95, 1.46), (-2.55, 2.98, 0.45), (-3.5, 3.2, 0.7), (-7.0, 3.16, 0.25), (-7.65, 1.7)),
                         w=(1.44, 1.20), round=0.26, shoulder=0.22, corner=(0.5, 0.18), bow=0.16,
                         win=(-1.5, -7.35), pillars=((-3.2, -3.2), (-5.35, -5.35)), ws=(1.74, 2.92), rw=(2.0, 2.92), doors=(-1.9, -3.25, -5.4)),
    # ---- 2015 年ごろ: 大きな車輪、高い窓の下の線、つり上がった灯り
    "tall_2015": dict(title="ハイトワゴン", year=2015, px=(46, 22, 20), z0=0.42, r=0.56, axle=(-1.1, -5.6), belt=1.98, split=1.2,
                      deck=((-0.03, 0.42), (-0.03, 1.36, 0.25), (-0.3, 1.72, 0.25), (-1.15, 1.90, 0.2), (-6.5, 1.96, 0.12), (-6.66, 1.3, 0.12), (-6.66, 0.42)),
                      roof=((-0.85, 1.7), (-1.65, 3.12, 0.3), (-2.3, 3.37, 0.5), (-6.05, 3.35, 0.2), (-6.5, 1.8)),
                      w=(1.46, 1.26), round=0.22, shoulder=0.18, corner=(0.42, 0.25), bow=0.12,
                      win=(-1.25, -6.15), pillars=((-2.95, -2.95), (-4.75, -4.75)), ws=(1.98, 3.06), rw=(2.12, 3.02), doors=(-1.65, -3.0, -4.8)),
    "suv_2015": dict(title="SUV", year=2015, px=(55, 22, 19), z0=0.26, r=0.68, axle=(-1.5, -6.35), belt=2.10, split=0.94,
                     deck=((-0.03, 0.26), (-0.03, 1.5, 0.22), (-0.3, 1.80, 0.3), (-2.2, 1.98, 0.4), (-7.6, 2.10, 0.2), (-7.95, 1.5, 0.2), (-7.95, 0.26)),
                     roof=((-1.85, 1.8), (-3.0, 2.90, 0.5), (-3.9, 3.05, 0.8), (-6.4, 2.97, 0.7), (-7.6, 1.95)),
                     w=(1.42, 1.16), round=0.26, shoulder=0.24, corner=(0.45, 0.12), bow=0.14,
                     win=(-2.2, -7.2), pillars=((-4.1, -4.1), (-5.75, -5.9)), ws=(2.08, 2.92), rw=(2.24, 2.86), doors=(-2.5, -4.15, -5.8), edge=(-3.45, -3.12)),
    "electric_2015": dict(title="電気自動車", year=2015, px=(57, 22, 15), z0=0.21, r=0.62, axle=(-1.45, -6.75), belt=1.54, split=0.86,
                          deck=((-0.03, 0.21), (-0.03, 0.96, 0.35), (-0.55, 1.28, 0.6), (-1.9, 1.52, 0.7), (-6.6, 1.68, 0.8), (-7.9, 1.62, 0.3), (-8.26, 1.15, 0.35), (-8.26, 0.21)),
                          roof=((-1.3, 1.34), (-3.0, 2.34, 1.3), (-4.5, 2.62, 1.6), (-6.1, 2.30, 1.6), (-7.85, 1.52)),
                          w=(1.36, 1.08), round=0.32, shoulder=0.30, corner=(0.65, 0.35), bow=0.20,
                          win=(-1.9, -7.2), pillars=((-4.4, -4.4),), ws=(1.56, 2.36), rw=(1.78, 2.34), doors=(-2.6, -4.45, -6.0)),
}

# 色（sRGB）。body = 車体。roof（客室と屋根）・lower（split より下）は、2 色の車だけに書く（無ければ body）
COLORS = {
    "compact_1960": dict(body=(158, 124, 56), roof=(170, 161, 138)),                      # からし色 + クリームの屋根
    "sedan_1960": dict(body=(54, 108, 98), roof=(170, 163, 143), lower=(170, 163, 143)),  # 青緑 + クリームの屋根と裾
    "wagon_1960": dict(body=(138, 78, 44)),                                               # 赤茶
    "hatchback_1990": dict(body=(134, 38, 36)),                                           # 赤
    "sedan_1990": dict(body=(138, 141, 138)),                                             # 銀
    "minivan_1990": dict(body=(40, 80, 52)),                                              # 深い緑
    "tall_2015": dict(body=(130, 148, 92), roof=(172, 170, 157)),                         # 若草 + 白い屋根
    "suv_2015": dict(body=(32, 52, 102)),                                                 # 濃い青（会社の色の青より紫に寄せて暗くする。裾は黒い樹脂）
    "electric_2015": dict(body=(172, 171, 163), roof=(40, 42, 44)),                       # 白 + 黒い屋根
}


def materials(car):
    c = COLORS[car]
    m = {}
    for k in ("body", "roof", "lower"):
        m[k] = mat(f"{car}_{k}", lin(c.get(k, c["body"]), 1.12), rough=0.6, spec=0.35, coat=0.04)   # 丸い角に太陽が白い点で映らないよう、street_car.py よりつやを抑える
    if car == "suv_2015":
        m["lower"] = mat("cladding", (0.055, 0.055, 0.06), rough=0.65, spec=0.3)   # SUV の裾は黒い樹脂
    m["seam"] = mat("seam", lin(c["body"], 0.72), rough=0.6, spec=0.2)   # 戸の境（車体の色を暗くした線。黒にすると縮小で汚れに見える）
    m["glass"] = mat("glass", (0.05, 0.085, 0.11), rough=0.55, spec=0.22)   # 傾いた前の窓に太陽が白く映らないよう、street_car.py より粗い
    m["dark"] = mat("dark", (0.02, 0.02, 0.022), rough=0.7)
    m["shade"] = mat("shade", (0.018, 0.018, 0.019), rough=1.0, spec=0.0)
    m["rubber"] = mat("rubber", (0.04, 0.04, 0.043), rough=0.9)
    m["plastic"] = mat("plastic", (0.055, 0.055, 0.06), rough=0.65, spec=0.3)   # 樹脂の緩衝器・裾
    m["chrome"] = mat("chrome", (0.62, 0.63, 0.62), rough=0.35, metal=0.35)
    m["alloy"] = mat("alloy", (0.42, 0.43, 0.44), rough=0.4, metal=0.3)
    m["lamp"] = mat("lamp", (0.92, 0.84, 0.56), rough=0.5, spec=0.3)
    m["tail"] = mat("tail", (0.60, 0.04, 0.03), rough=0.4)
    return lit_lamps(m)


# ---- 形の部品
def rounded(path, extra=()):
    """折れ線 (x, z[, 丸み]) の角を丸めた点の並び。長い辺は 0.3m ごとに刻む。extra の高さ z を横切る所にも点を置く（色の境）。"""
    pts = [(p[0], p[1], p[2] if len(p) > 2 else 0.0) for p in path]
    out = [pts[0][:2]]
    for i in range(1, len(pts) - 1):
        (ax, az, _), (bx, bz, r), (cx, cz, _) = pts[i - 1], pts[i], pts[i + 1]
        la, lc = math.hypot(ax - bx, az - bz), math.hypot(cx - bx, cz - bz)
        ra, rc = min(r, la * 0.5), min(r, lc * 0.5)
        if r <= 0:
            out.append((bx, bz))
            continue
        p = (bx + (ax - bx) * ra / la, bz + (az - bz) * ra / la)
        q = (bx + (cx - bx) * rc / lc, bz + (cz - bz) * rc / lc)
        for k in range(9):
            t = k / 8
            out.append(tuple((1 - t) ** 2 * p[j] + 2 * t * (1 - t) * (bx, bz)[j] + t * t * q[j] for j in (0, 1)))
    out.append(pts[-1][:2])
    fine = [out[0]]
    for (ax, az), (bx, bz) in zip(out, out[1:]):
        d = math.hypot(bx - ax, bz - az)
        if d < 1e-6:
            continue
        ts = {k / max(1, math.ceil(d / 0.12)) for k in range(1, max(1, math.ceil(d / 0.12)) + 1)}
        ts |= {(z - az) / (bz - az) for z in extra if (az - z) * (bz - z) < 0}
        fine += [(ax + (bx - ax) * t, az + (bz - az) * t) for t in sorted(ts)]
    return fine


def height_at(line, x):
    """側面の線の x での高さ（前から後ろへ x が減る線。縦の辺では高い方）。"""
    z = [az + (bz - az) * ((x - ax) / (bx - ax) if bx != ax else 1.0) for (ax, az), (bx, bz) in zip(line, line[1:]) if bx <= x <= ax]
    return max(z) if z else -1.0


def skin(name, sections, bow, mats, pick, P, angle=38):
    """断面（左右対称の右半分の点 [(y, z), ...]。下から上の真ん中へ）をつないだ立体。bow は前後の面の反り（端ほど真ん中へ寄る）。
    pick(z) は面の真ん中の高さから mats の番号。"""
    xs = [x for x, _ in sections]
    mid, half = (xs[0] + xs[-1]) / 2, (xs[0] - xs[-1]) / 2
    ymax = max(y for _, prof in sections for y, _ in prof)
    verts, n = [], 0
    for x, prof in sections:
        ring = [(-y, z) for y, z in prof] + [(y, z) for y, z in reversed(prof[:-1])]
        n = len(ring)
        t = (x - mid) / half
        for y, z in ring:
            verts.append((x - bow * math.copysign(t * t, t) * (abs(y) / ymax) ** 2.5, y, z))
    faces = [tuple(range(n)), tuple(range((len(sections) - 1) * n, len(sections) * n))]
    for s in range(len(sections) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((s * n + i, s * n + j, s * n + n + j, s * n + n + i))
    o = mesh(name, [G(*v) for v in verts], faces, mats[0], P)
    for m in mats[1:]:
        o.data.materials.append(m)
    for p in o.data.polygons:
        p.material_index = pick(sum(verts[i][2] for i in p.vertices) / len(p.vertices))
    return smooth(o, angle)


def corner_in(x, x0, x1, corner, depth=0.55):
    """上から見た角の丸み: 前の端 x0・後ろの端 x1 の近くで、半分の幅を狭める量。"""
    out = 0.0
    for d, r in ((x0 - x, corner[0]), (x - x1, corner[1])):
        if d < r:
            u = 1 - max(0.0, d) / r
            out = max(out, r * depth * (1 - math.sqrt(max(0.0, 1 - u * u))))
    return out


def arc_points(y, z, ry, rz, n=6):
    """外の肩 (y, z - rz) から内の上 (y - ry, z) までの四分の一の楕円。"""
    return [(y - ry * (1 - math.cos(math.pi / 2 * k / n)), z - rz * (1 - math.sin(math.pi / 2 * k / n))) for k in range(n + 1)]


class Drape:
    """車体の面へ投影して貼る薄い面。view は side（±y から）か front・rear（±x から）。layer が大きいほど外。"""

    def __init__(self, objs, P):
        verts, faces = [], []
        for o in objs:
            b = len(verts)
            verts += [v.co.copy() for v in o.data.vertices]
            faces += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
        self.tree, self.P = BVHTree.FromPolygons(verts, faces), P

    def hit(self, view, s, a, z):
        """view が side なら a = x、front・rear なら a = y、top なら a = x で z の所に y を渡す。当たった点（モデルの座標）か None。"""
        if view == "side":
            o, d = G(a, 9.0 * s, z), G(0, -s, 0)
        elif view == "top":
            o, d = G(a, z, 9.0), G(0, 0, -1)
        else:
            q = 1 if view == "front" else -1
            o, d = G(20.0 if q > 0 else -30.0, a, z), G(-q, 0, 0)
        loc = self.tree.ray_cast(Vector(o), Vector(d))[0]
        return loc

    def put(self, name, view, s, grid, m, layer=1):
        """grid は (a, z) の 2 次元の並び（view が top なら (x, y)）。面から外れた点を含む升は貼らない。
        光る材質（light_mat）は、丸い角を回り込んで反対の向き（前照灯なら後ろの見える向き）から見える升にも貼らない。"""
        off = 0.012 * layer
        push = Vector(G(*{"side": (0, s * off, 0), "front": (off, 0, 0), "rear": (-off, 0, 0), "top": (0, 0, off)}[view]))
        verts, faces, index = [], [], {}
        for i, line in enumerate(grid):
            for j, (a, z) in enumerate(line):
                p = self.hit(view, s, a, z)
                if p is not None:
                    index[i, j] = len(verts)
                    verts.append(tuple(p + push))
        for i in range(len(grid) - 1):
            for j in range(len(grid[0]) - 1):
                k = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                if not all(c in index for c in k):
                    continue
                f = tuple(index[c] for c in k)
                if "light" in m:
                    a, b, c, d = (Vector(verts[v]) for v in f)
                    n = (c - a).cross(d - b).normalized()
                    if 0.612 * (abs(n.y) - abs(n.x)) + 0.5 * abs(n.z) > (-0.2 if view == "front" else -0.03):   # カメラは見下ろし 30 度・斜め 45 度
                        continue
                faces.append(f)
        if faces:
            smooth(mesh(name, verts, faces, m, self.P), 38)

    def quad(self, name, view, s, a0, a1, z0, z1, m, layer=1, slant=0.0, n=12, k=6):
        """四角。slant は a1 の側を上げる量（つり上がった灯り・くさびの線）。"""
        self.put(name, view, s, [[(a0 + (a1 - a0) * i / n, z0 + (z1 - z0) * j / k + slant * i / n) for j in range(k + 1)] for i in range(n + 1)], m, layer)

    def disc(self, name, view, s, a, z, ra, rz, m, layer=1, n=28):
        self.put(name, view, s, [[(a + ra * k / 4 * math.cos(2 * math.pi * i / n), z + rz * k / 4 * math.sin(2 * math.pi * i / n)) for k in range(5)] for i in range(n + 1)], m, layer)


def bumper(name, x, front, hw, bow, z0, z1, thick, m, P, wrap=0.0):
    """前後の緩衝器。上から見て反った帯で、wrap だけ角を回り込む。x は外の面の真ん中。"""
    q = -1 if front else 1
    n, line = 16, []
    for i in range(n + 1):
        y = -hw + 2 * hw * i / n
        line.append((x + q * bow * (abs(y) / hw) ** 2.5, y))
    if wrap:
        line = [(line[0][0] + q * wrap, -hw)] + line + [(line[-1][0] + q * wrap, hw)]
    c = len(line)
    verts = []
    for z in (z0, z1):
        verts += [G(px, y, z) for px, y in line]
        verts += [G(px + q * thick, y * (1 - thick / hw), z) for px, y in line]
    faces = []
    for i in range(c - 1):
        a, b, d, e = i, c + i, 2 * c + i, 3 * c + i
        faces += [(a, a + 1, d + 1, d), (b, b + 1, e + 1, e), (d, d + 1, e + 1, e), (a, a + 1, b + 1, b)]
    faces += [(0, c, 3 * c, 2 * c), (c - 1, 2 * c - 1, 4 * c - 1, 3 * c - 1)]
    smooth(mesh(name, verts, faces, m, P), 38)


def fin(name, s, x0, x1, y0, y1, z0, z1, zb, m, P):
    """尾びれ: x0（前。高さ z0）から x1（後ろ。高さ z1）へ上がる薄い山。下は zb（胴の中）。"""
    verts = [G(x, s * y, z) for x, zt in ((x0, z0), (x1, z1)) for y, z in ((y0, zb), (y0 + 0.05, zt), (y1 - 0.02, zt), (y1, zb))]
    mesh(name, verts, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, P)


# ---- 年代ごとの顔と飾り
def trim_1960(car, s, m, P, D, L, HW):
    z0, z1 = 0.25, 0.60
    bumper("bumpf", 0.0, True, HW - 0.1, s["bow"], z0, z1, 0.16, m["chrome"], P, wrap=0.35)
    bumper("bumpr", -L, False, HW - 0.1, s["bow"], z0, z1, 0.16, m["chrome"], P, wrap=0.35)
    if car == "compact_1960":
        for q in (-1, 1):
            D.disc(f"rim{q}", "front", q, q * 0.98, 1.14, 0.30, 0.27, m["chrome"], 1)
            D.disc(f"lamp{q}", "front", q, q * 0.98, 1.14, 0.22, 0.20, m["lamp"], 2)
            D.disc(f"tail{q}", "rear", q, q * 1.06, 1.02, 0.18, 0.20, m["tail"], 2)
        D.quad("grille", "front", 1, -0.45, 0.45, 0.76, 0.98, m["dark"], 1)
        band = (1.24, 1.42)
        span = (-0.95, -5.55)
    else:
        D.quad("grille", "front", 1, -1.36, 1.36, 0.80, 1.18, m["chrome"], 1, n=24)
        D.quad("grille2", "front", 1, -1.30, 1.30, 0.80, 1.12, m["dark"], 2, n=24)
        for q in (-1, 1):
            D.disc(f"lamp{q}", "front", q, q * 1.02, 0.97, 0.22, 0.17, m["lamp"], 3)
        band = (1.00, 1.20) if car == "sedan_1960" else (1.06, 1.26)
        span = (-0.5, -L + 0.4)
    for q in (-1, 1):
        D.quad(f"band{q}", "side", q, *span, *band, m["chrome"], 2, n=50, k=2)
    if car == "sedan_1960":
        for q in (-1, 1):   # 小さい尾びれ（胴の色）と、その後ろの縦長の尾灯
            fin(f"fin{q}", q, -6.7, -L + 0.17, 1.24, 1.53, 1.40, 1.62, 1.1, m["body"], P)
            box(f"tailbox{q}", -L + 0.10, -L + 0.18, *sorted((q * 1.30, q * 1.48)), 0.98, 1.36, m["body"], parent=P)
            box(f"tailf{q}", -L + 0.09, -L + 0.095, *sorted((q * 1.29, q * 1.50)), 0.94, 1.38, m["tail"], parent=P)
        D.quad("plate", "rear", 1, -0.95, 0.95, 0.86, 0.98, m["chrome"], 1)
    if car == "wagon_1960":
        for q in (-1, 1):
            D.quad(f"tail{q}", "rear", q, q * 1.10, q * 1.40, 0.88, 1.32, m["tail"], 2)
            box(f"rack{q}", -7.1, -4.3, *sorted((q * 0.78, q * 0.90)), 2.36, 2.525, m["chrome"], parent=P)   # 屋根の荷台の棒
        for x in (-4.4, -5.7, -7.0):
            box(f"rackx{x}", x - 0.06, x + 0.06, -0.8, 0.8, 2.36, 2.50, m["chrome"], parent=P)
        D.quad("gate", "rear", 1, -1.0, 1.0, 0.98, 1.06, m["chrome"], 1)


def head(D, m, q, y0, y1, z0, z1, slant=0.0, under=0.13):
    """四角い前照灯: 暗い囲い（下と内側に太い）の中の淡い面。白い車体でも灯りと読める。"""
    D.quad(f"lampbox{q}", "front", q, y0 - q * 0.12, y1 + q * 0.04, z0 - under, z1 + 0.03, m["dark"], 1, slant=slant)
    D.quad(f"lamp{q}", "front", q, y0, y1, z0, z1, m["lamp"], 2, slant=slant)


def trim_1990(car, s, m, P, D, L, HW):
    z = dict(hatchback_1990=(0.44, 0.80), sedan_1990=(0.42, 0.72), minivan_1990=(0.44, 0.80))[car]
    kind = m["plastic"]
    if car == "hatchback_1990":
        bumper("bumpf", 0.0, True, HW - 0.05, s["bow"], *z, 0.2, kind, P, wrap=0.5)
        bumper("bumpr", -L, False, HW - 0.05, s["bow"], *z, 0.2, kind, P, wrap=0.5)
        D.quad("grille", "front", 1, -1.42, 1.42, 0.90, 1.22, m["dark"], 1, n=24)
        for q in (-1, 1):
            head(D, m, q, q * 0.88, q * 1.38, 0.93, 1.20)
            D.quad(f"tail{q}", "rear", q, q * 1.00, q * 1.40, 0.90, 1.32, m["tail"], 2)
        D.quad("plate", "rear", 1, -0.42, 0.42, 0.94, 1.16, m["seam"], 1)
    elif car == "sedan_1990":
        D.quad("grille", "front", 1, -0.42, 0.42, 0.84, 0.99, m["dark"], 1)
        for q in (-1, 1):
            head(D, m, q, q * 0.56, q * 1.32, 0.82, 1.01)
            D.quad(f"tail{q}", "rear", q, q * 0.62, q * 1.36, 1.02, 1.28, m["tail"], 2)
        D.quad("garnish", "rear", 1, -0.62, 0.62, 1.05, 1.25, m["seam"], 1)
    else:
        D.quad("intake", "front", 1, -1.05, 1.05, 0.50, 0.78, m["dark"], 1)
        for q in (-1, 1):
            head(D, m, q, q * 0.60, q * 1.36, 0.90, 1.16)
            D.quad(f"tail{q}", "rear", q, q * 1.10, q * 1.42, 1.02, 1.74, m["tail"], 2)
        D.quad("bumprd", "rear", 1, -1.4, 1.4, 0.50, 0.76, kind, 1)
    for q in (-1, 1):   # 側面の樹脂の帯
        a, b = dict(hatchback_1990=(0.86, 1.08), sedan_1990=(0.42, 0.64), minivan_1990=(0.44, 0.68))[car]   # 角いハッチバックは戸の真ん中、ほかは裾。1px より細くすると点線になる
        D.quad(f"mould{q}", "side", q, s["axle"][0] - s["r"] - 0.12, s["axle"][1] + s["r"] + 0.12, a, b, kind, 2, n=40, k=2)


def trim_2015(car, s, m, P, D, L, HW):
    if car == "tall_2015":
        D.quad("intake", "front", 1, -0.95, 0.95, 0.50, 0.80, m["dark"], 1)
        D.quad("grille", "front", 1, -0.62, 0.62, 1.08, 1.26, m["dark"], 1)
        for q in (-1, 1):
            head(D, m, q, q * 0.80, q * 1.34, 1.10, 1.34, 0.1)
            D.quad(f"tail{q}", "rear", q, q * 1.12, q * 1.42, 1.10, 1.86, m["tail"], 2)
        D.quad("bumprd", "rear", 1, -1.1, 1.1, 0.48, 0.68, m["plastic"], 1)
    elif car == "suv_2015":
        D.quad("grille", "front", 1, -0.72, 0.72, 1.02, 1.48, m["dark"], 1)
        D.quad("grillebar", "front", 1, -0.72, 0.72, 1.22, 1.30, m["chrome"], 2)
        for q in (-1, 1):
            head(D, m, q, q * 0.84, q * 1.38, 1.26, 1.44, 0.12)
            D.quad(f"tail{q}", "rear", q, q * 0.86, q * 1.42, 1.42, 1.66, m["tail"], 2, slant=0.08)
            box(f"rail{q}", -6.0, -4.2, *sorted((q * 0.62, q * 0.82)), 2.9, V_H(s) - 0.005, m["alloy"], bevel=0.03, parent=P)
    else:
        for q in (-1, 1):   # 細い灯り（白い車体でも読めるよう、下に 1px 余りの暗い縁）
            head(D, m, q, q * 0.66, q * 1.32, 0.76, 0.91, 0.06, under=0.25)
        D.quad("tailbar", "rear", 1, -1.34, 1.34, 1.18, 1.36, m["tail"], 2, n=24)   # 左右のつながった尾灯
        for q in (-1, 1):
            D.quad(f"sill{q}", "side", q, s["axle"][0] - 0.8, s["axle"][1] + 0.8, 0.42, 0.56, m["plastic"], 1, n=40, k=2)


def V_H(s):
    """決まりの高さ（m）。"""
    return s["px"][2] / V.PX_PER_M_Z


def wheels(s, m, P, HW, era):
    r = s["r"]
    for q in (-1, 1):
        for x in s["axle"]:
            tag = f"{q}{x:.1f}"
            cyl(f"arch{tag}", x, q * (HW - 0.24), r + 0.02, r + 0.11, 0.42, "y", m["dark"], verts=36, parent=P)   # 車輪の上の暗いすき間
            cyl(f"tire{tag}", x, q * (HW - 0.215), r, r, 0.40, "y", m["rubber"], verts=36, parent=P)
            disc = m["chrome"] if era == 1960 else m["alloy"]
            cyl(f"disc{tag}", x, q * (HW - 0.045), r, r * (0.52 if era == 1960 else 0.60 if era == 1990 else 0.70), 0.08, "y", disc, verts=24, parent=P)
            if era != 1960:
                cyl(f"cap{tag}", x, q * (HW - 0.040), r, r * 0.24, 0.08, "y", m["plastic"], verts=16, parent=P)


def build(car, direction):
    s = SPECS[car]
    L, HW, H = s["px"][0] * M_PX, s["px"][1] * M_PX / 2, V_H(s)
    P = place(car, direction, (1, 1, 1))
    m = materials(car)
    w, z0 = HW - BODY_IN, s["z0"]

    # 胴
    deck = rounded(s["deck"], extra=(s["split"],))
    x0, x1 = deck[0][0], deck[-1][0]
    rs = s["shoulder"]
    sections = []
    for x, top in deck:
        hw = w - corner_in(x, x0, x1, s["corner"])
        top = max(top, z0 + 0.02)
        k = min(rs, (top - z0) * 0.6)
        side = top - k
        cut = min(s["split"], side - 0.004)
        lo = min(z0 + 0.14, cut - 0.004)
        prof = [(hw - 0.12, z0), (hw - 0.02, lo), (hw, cut)] + arc_points(hw - 0.03 * min(1, (side - cut) / 0.4), top, rs * 1.25, k)
        prof += [(prof[-1][0] * 0.5, top + 0.03), (0.0, top + 0.04)]
        sections.append((x, prof))
    body = skin("body", sections, s["bow"], [m["body"], m["lower"]], lambda z: int(z < s["split"]), P)

    # 客室（屋根と柱。窓は後で貼る）
    roof = rounded(s["roof"])
    zb = min(roof[0][1], roof[-1][1]) - 0.02
    zt = max(z for _, z in roof)
    roof = [(x, z + (H - 0.02 - zt if car not in ("wagon_1960", "suv_2015") else 0.0)) for x, z in roof]
    zt = max(z for _, z in roof)
    gb, gt = s["w"]
    rr = s["round"]
    sections = []
    for x, top in roof:
        top = max(top, zb + 0.03)
        k = min(rr, (top - zb) * 0.6)
        width = lambda z: gb + (gt - gb) * max(0.0, z - zb) / (zt - rr - zb)   # noqa: E731
        prof = [(gb, zb - 0.02), (width(top - k), top - k)] + arc_points(width(top - k), top, rr * 1.3, k)[1:]
        prof += [(prof[-1][0] * 0.5, top + 0.015), (0.0, top + 0.02)]
        sections.append((x, prof))
    cabin = skin("cabin", sections, s["bow"], [m["roof"]], lambda z: 0, P)

    # 窓: 側面は屋根の線の下に沿う帯を柱で分ける。前と後ろは台形
    G_ = Drape([cabin], P)
    margin = rr * 0.5 + 0.12
    lo = s["belt"] + 0.05
    xs = [(s["win"][0],) * 2] + list(s["pillars"]) + [(s["win"][1],) * 2]
    for q in (-1, 1):
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            ga, gb_ = (0.11 if i else 0.0), (0.11 if i < len(xs) - 2 else 0.0)
            grid = []
            for u in range(25):
                xl = a[0] - ga + (b[0] + gb_ - a[0] + ga) * u / 24
                xh = a[1] - ga + (b[1] + gb_ - a[1] + ga) * u / 24
                hi = max(lo, height_at(roof, xh) - margin)
                grid.append([(xl + (xh - xl) * v / 8, lo + (hi - lo) * v / 8) for v in range(9)])
            # 屋根の線の下へ高さが無い所は貼らない
            grid = [g for g in grid if g[-1][1] - lo > 0.03]
            if len(grid) > 1:
                G_.put(f"win{q}{i}", "side", q, grid, m["glass"])
    for view, (za, ze) in (("front", s["ws"]), ("rear", s["rw"])):
        grid = []
        for v in range(13):
            z = za + (ze - za) * v / 12
            y = gb + (s["w"][1] - gb) * (z - zb) / (zt - rr - zb) - 0.17 - (0.10 * max(0.0, (z - (zt - rr * 1.2)) / rr) if z > zt - rr * 1.2 else 0.0)
            grid.append([(-y + 2 * y * u / 20, z) for u in range(21)])
        G_.put(view + "glass", view, 1, grid, m["glass"])

    if "edge" in s:   # 屋根の前の縁の暗い帯。後ろから見て、同じ色のボンネットと屋根がつながって見えないように分ける
        G_.quad("roofedge", "top", 1, *s["edge"], -s["w"][1] + 0.08, s["w"][1] - 0.08, m["seam"])

    # 下回り: 車輪の間と前後の端の下をふさぐ不透明の暗い影（street_car.py と同じ考え。外接枠の外へ出さない）
    xf, xr = s["axle"]
    box("shade", xr, xf, -HW + 0.07, HW - 0.07, 0.0, z0 + 0.03, m["shade"], parent=P)
    box("shadein", x1 + 0.6, x0 - 0.6, -HW + 0.6, HW - 0.6, 0.22, z0 + 0.03, m["shade"], parent=P)
    wheels(s, m, P, HW, s["year"])

    D = Drape([body], P)
    for q in (-1, 1):   # 戸の境
        for x in s["doors"]:
            D.quad(f"door{q}{x}", "side", q, x - 0.05, x + 0.05, z0 + 0.12, height_at(deck, x) - rs * 0.8, m["seam"], 1, n=2)
    {1960: trim_1960, 1990: trim_1990, 2015: trim_2015}[s["year"]](car, s, m, P, D, L, HW)
    bpy.context.view_layer.update()
    return P
