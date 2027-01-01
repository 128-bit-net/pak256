"""草の発着場（airfield_stop.py・airfield_depot.py）が共有する部品（#1716）。MIT License。bpy の中だけで読み込む。

変種は parts_airport.py と同じ（a・b・f と向き）に、影の元の `s<向き>`（物を写さず、影だけを落とした灰の地面）と `ref`（何も無い地面）を足した物。
地面（草の踏み跡・土の広場）は描かない。敷地の絵は Blender の外で足し、影は半透明の黒にする（tools/blender/shadow.py）。
"""
import math

from mathutils import Vector

from common import G, mat
from parts_airport import Site, _make_consistent, bmat, mesh_obj, rect, stripe


def ground_plane():
    """影を受ける灰の地面。"""
    e = 40
    return mesh_obj("shadowground", [G(-e, e, 0), G(e, e, 0), G(e, -e, 0), G(-e, -e, 0)], [(0, 1, 2, 3)],
                    mat("x_plane", (0.5, 0.5, 0.5), rough=1.0, spec=0.0), None)


def begin(variant, place):
    """変種の場面を始める。ref なら None。s<向き> は、Site の層がどれとも合わないので、全部の物がカメラに写らない。"""
    if variant == "ref":
        ground_plane()
        return None
    sc = Site(variant, place)
    if sc.layer == "s":
        ground_plane()
        sc.dark = True                     # 中の灯りが地面を照らして影を薄めないように
    materials(sc)
    return sc


def materials(sc):
    P = sc.P
    planks = bmat("planks", (0.30, 0.185, 0.095), P, rough=0.85, spec=0.15, noise=(1.3, 0.10), streak=(1.0, 0.12, True), grime=(0.28, 0.1, 1.5))
    stripe(planks, P, "xy", 0.62, 0.16)

    def cloth(name, color):
        return bmat(name, color, P, rough=0.95, spec=0.08, noise=(0.55, 0.07), noise2=(0.35, 0.05, 0.4, 0.6), grime=(0.16, 0.2, 3.0))

    sc.M.update(
        timber=bmat("timber", (0.215, 0.120, 0.055), P, rough=0.85, spec=0.15, noise=(1.6, 0.12)),
        timber_lt=bmat("timber_lt", (0.36, 0.225, 0.115), P, rough=0.85, spec=0.15, noise=(1.6, 0.10)),
        planks=planks,
        shingle=bmat("shingle", (0.175, 0.125, 0.090), P, rough=0.95, spec=0.1, noise=(1.8, 0.16), noise2=(0.6, 0.08, 0.4, 0.6)),
        shingle_dk=bmat("shingle_dk", (0.115, 0.080, 0.058), P, rough=0.95, spec=0.1, noise=(1.8, 0.10)),
        canvas=cloth("canvas", (0.550, 0.440, 0.275)),
        canvas2=cloth("canvas2", (0.505, 0.400, 0.245)),
        canvas3=cloth("canvas3", (0.590, 0.475, 0.302)),
        iron=bmat("iron", (0.085, 0.120, 0.105), P, rough=0.5, spec=0.4, noise=(1.2, 0.08)),
        seam=mat("seam", (0.380, 0.288, 0.165), rough=0.95, spec=0.05),
        turf=bmat("turf", (0.140, 0.185, 0.055), P, rough=1.0, spec=0.05, noise=(1.1, 0.14)),
        earth=bmat("earth", (0.255, 0.180, 0.098), P, rough=1.0, spec=0.05, noise=(0.9, 0.10), noise2=(0.25, 0.06, 0.35, 0.65)),
        brass=mat("brass", (0.55, 0.36, 0.10), rough=0.4),
        lantern=mat("lantern", (0.86, 0.56, 0.20), rough=0.5),
        sack=mat("sack", (0.42, 0.33, 0.20), rough=0.95),
        cream2=mat("cream2", (0.62, 0.55, 0.40), rough=0.8),
    )


def beam(sc, p, q, w, m, name="beam", h=None):
    """点 p から q への角材（幅 w・せい h）。"""
    a, b = Vector(p), Vector(q)
    d = (b - a).normalized()
    side = d.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
    up = side.cross(d).normalized()
    s, t = side * w / 2, up * (h or w) / 2
    v = [G(*(c + i * s + j * t)) for c in (a, b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    o = mesh_obj(name, v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], sc.M[m], sc.P)
    _make_consistent(o)
    return o


def pole(sc, x, y, z0, z1, r0, r1, m, verts=16, name="pole"):
    """先の細る丸い柱。"""
    ring = [(math.cos(2 * math.pi * k / verts), math.sin(2 * math.pi * k / verts)) for k in range(verts)]
    v = [G(x + r * c, y + r * s, z) for r, z in ((r0, z0), (r1, z1)) for c, s in ring]
    o = mesh_obj(name, v, [tuple(range(verts)), tuple(reversed(range(verts, 2 * verts)))]
                 + [(k, (k + 1) % verts, verts + (k + 1) % verts, verts + k) for k in range(verts)], sc.M[m], sc.P)
    _make_consistent(o)
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return o


def billow(sc, name, at, bays, amp, mats, hold=(0.0, 1.0), seams=1, nu=24, nv=24, dip=None):
    """骨に張った布。at(u, v) は面の点と外向きの向き。u は骨の並ぶ向き、v は骨に沿う向き（0〜1）。
    骨の間で amp m だけふくらみ（負ならたるみ）、hold の高さ（横木）では浅くなる。mats は 1 枚ごとに順に使う材質。
    seams は、骨の間に縦に入る縫い目の数（1 面分の幅の暗い筋）。dip(u, v) を渡すと、ふくらみ（m）を amp・hold の代わりにそれで決める。"""
    v, f = [], []
    n = bays * nu
    for i in range(n + 1):
        t = i % nu / nu
        for j in range(nv + 1):
            p, out = at(i / n, j / nv)
            a, b = next((a, b) for a, b in zip(hold, hold[1:]) if j / nv <= b + 1e-9)
            depth = 0.45 + 0.55 * math.sin(math.pi * (j / nv - a) / (b - a))
            crease = 0.16 * math.sin(11 * t + 9 * (j / nv) * (1 if i // nu % 2 else -1)) * math.sin(math.pi * t)   # 斜めに引かれたしわ
            k = amp * (math.sin(math.pi * t) ** 0.8 * depth + crease)
            if dip:
                k = dip(i / n, j / nv)
            v.append(G(*(Vector(p) + Vector(out).normalized() * k)))
    w = nv + 1
    for i in range(n):
        for j in range(nv):
            f.append((i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j))
    o = mesh_obj(name, v, f, sc.M[mats[0]], sc.P)
    for m in mats[1:] + ("seam",):
        o.data.materials.append(sc.M[m])
    at_seam = {round(nu * (s + 1) / (seams + 1)) for s in range(seams)}
    for k, p in enumerate(o.data.polygons):
        i = k // nv
        p.material_index = len(mats) if i % nu in at_seam else i // nu % len(mats)
        p.use_smooth = True
    return o


def pennant(sc, x, y, z0, z1, length=1.8, height=1.05, post="timber"):
    """細い竿と、会社の色1 の小さな旗。旗は +x の側へなびく。"""
    pole(sc, x, y, z0, z1, 0.13, 0.10, post, 10, "flagpole")
    sc.pc(x + 0.1, x + 0.1 + length, y - 0.07, y + 0.07, z1 - height - 0.05, z1 - 0.05, name="flag")


def barrel(sc, x, y, m="timber_lt"):
    sc.C(x, y, 0.55, 0.42, 1.1, "z", m, verts=14, name="barrel")
    for z in (0.28, 0.84):
        sc.C(x, y, z, 0.45, 0.10, "z", "iron", verts=14, name="hoop")


def pad(sc, x0, x1, y0, y1, path):
    """道具の絵の地面: 草の面と、土の踏み跡 path（x0, x1, y0, y1）。"""
    rect(sc, x0, x1, y0, y1, -0.02, "turf", "turf")
    rect(sc, *path, 0.0, "earth", "path")
