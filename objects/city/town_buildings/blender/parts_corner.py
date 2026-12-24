"""角の形（2 本の道の角を向く建物。turns.py の番号 4〜7）の部品: 多角形の壁・切り方・45° の面への置き方・L 字の切妻の屋根と雪。MIT License。#1051。

tools/blender/run.py がモデルを読むときに、同じフォルダのこのファイルを import する（bpy が要る）。
座標は「ゲームの座標」（x = 東、y = 南、z = 上。m）。物はどれも、原点に置いた親 P の子にする（回すのは最後に turns.turn）。
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import parts_apartment_2 as A2
from common import G, box, cyl
from parts import _make_consistent, mesh_obj, prism, roof_courses, slab, slope, snow_courses, snow_edge, snow_mat

S22, C22 = math.sin(math.radians(22.5)), math.cos(math.radians(22.5))


# ---------- 置き方・切り方 ----------
def place(P, before, at=(0.0, 0.0), deg=0.0):
    """before（作る前の set(P.children)）より後に作った物を、原点の周りに deg 回してから at へ移す（deg = 45 で、+y の面が +x と +y の角を向く）"""
    new = set(P.children) - before
    T = Matrix.Translation(G(*at, 0)) @ Matrix.Rotation(math.radians(deg), 4, "Z")
    for o in new:
        o.matrix_basis = T @ o.matrix_basis
    return new


def _bake(o):
    """角を丸める modifier を形にする（切った後に丸めると、切り口まで丸くなって継ぎ目に溝ができる）"""
    if o.modifiers:
        bpy.context.view_layer.update()
        o.data = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        o.modifiers.clear()


def clip(o, at, n):
    """物 o を、点 at を通る縦の面で切り、n（ゲームの x, y）の側を捨てる。残りが無ければ物を消して False"""
    _bake(o)
    M = o.matrix_basis
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=M.inverted() @ Vector(G(*at, 0)),
                           plane_no=(M.to_3x3().transposed() @ Vector((n[0], -n[1], 0))).normalized(), clear_outer=True)
    left = bool(bm.verts)
    bm.to_mesh(o.data)
    bm.free()
    if not left:
        bpy.data.objects.remove(o)
    return left


# ---------- 多角形 ----------
def outset(pts, d):
    """多角形の辺を外へ d ずらした多角形（負なら内へ）"""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    s = 1 if area > 0 else -1
    out = []
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = pts[i - 1], pts[i], pts[(i + 1) % n]
        l1, l2 = math.hypot(bx - ax, by - ay), math.hypot(cx - bx, cy - by)
        n1, n2 = (s * (by - ay) / l1, -s * (bx - ax) / l1), (s * (cy - by) / l2, -s * (cx - bx) / l2)
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((bx + k * (n1[0] + n2[0]), by + k * (n1[1] + n2[1])))
    return out


def poly(name, pts, z0, z1, m, P):
    """多角形の柱"""
    n = len(pts)
    v = [G(x, y, z) for z in (z0, z1) for x, y in pts]
    f = [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = mesh_obj(name, v, f, m, P)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data)
    bm.free()
    return o


def ring(name, pts, d_in, d_out, z0, z1, m, P):
    """多角形の縁に沿う帯（屋上の縁・笠木・その雪）"""
    a, b, n = outset(pts, d_out), outset(pts, -d_in), len(pts)
    v = [G(x, y, z) for q in (a, b) for z in (z0, z1) for x, y in q]
    f = []
    for i in range(n):
        j = (i + 1) % n
        f += [(i, j, n + j, n + i), (2 * n + i, 3 * n + i, 3 * n + j, 2 * n + j), (n + i, n + j, 3 * n + j, 3 * n + i), (i, 2 * n + i, 2 * n + j, j)]
    _make_consistent(mesh_obj(name, v, f, m, P))


# ---------- 屋根 ----------
def gable_roof(P, x0, x1, y0, y1, h, rh, ov, eave, pitch, mats, ds_x):
    """切妻の屋根（parts_apartment_2.gable_roof = 端の面をずらして、同じ平面で重ねない形）に、-y の側の縦樋も付ける。
    形と寸法は parts_house.gable_roof と同じ。mats = (瓦, 段の影, 鼻隠し, 樋)。(ym, ze, zr) を返す"""
    ym, ze, zr = A2.gable_roof(P, x0, x1, y0, y1, h, rh, ov, eave, pitch, *mats, ds_x)
    for xd in ds_x:
        box("dsp", xd - 0.07, xd + 0.07, y0 - 0.17, y0 - 0.03, 0.3, ze - 0.36, mats[3], parent=P)
        box("dsp2", xd - 0.085, xd + 0.085, y0 - eave - 0.1, y0 - 0.01, ze - 0.5, ze - 0.34, mats[3], parent=P)
    return ym, ze, zr


def _beam(name, P, a, b, m, w, up0, up1):
    """a から b（どちらも (x, y, z)）へ、下が幅 2w・上が 0.6 倍の台形の棒。高さは a・b の線の up0〜up1 上"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy)
    ux, uy = -dy / ln * w, dx / ln * w
    v = []
    for x, y, z in (a, b):
        v += [G(x + ux, y + uy, z + up0), G(x - ux, y - uy, z + up0), G(x - ux * 0.6, y - uy * 0.6, z + up1), G(x + ux * 0.6, y + uy * 0.6, z + up1)]
    o = mesh_obj(name, v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], m, P)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data)
    bm.free()


def roof_l(P, j, half, h, rh, arm, ov, eave, pitch, mats, wall, ds, winter=False):
    """角の棟の、L 字の切妻の屋根。棟は (j, j) で直角に出会い、-x と -y へ arm m 伸びて妻で終わる。
    出た角（+x と +y）は壁を 45° に落とした形に合わせて 3 枚目の面と 2 本の隅棟、くぼんだ角（中庭）は谷。
    half: 棟の奥行きの半分。ds: 縦樋の位置（棟の交点から。両方の棟で同じ）。winter: 瓦の上に雪を載せる"""
    tile, butt, fas, gut = mats
    lo, hi, e = -arm, half + 1.5, half + eave
    inner, outer = (1, -1), (C22, -S22)           # +x の側を捨てる縦の面（谷と棟の留め・隅棟）

    def both(make, cut_all=True):
        """x の向きの棟の物を作り、2 つの棟へ置いて、出会う所で切る"""
        for deg in (0, -90):
            before = set(P.children)
            make()
            for o in place(P, before, (j, j), deg):
                if not cut_all:
                    continue
                c = sum((o.matrix_basis @ v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
                off = (c.x if deg else -c.y) - j                # 棟より外（道の側）か中庭の側か
                n = outer if off > 0.05 else inner
                clip(o, (j, j), (n[1], n[0]) if deg else n)

    got = []
    both(lambda: got.append(gable_roof(P, lo, hi, -half, half, h, rh, ov, eave, pitch, mats, ds)))
    both(lambda: prism("gable", lo, 0, -half, half, h, h + rh, wall, P), cut_all=False)
    _, ze, zr = got[0]

    def face(make):
        """45° に落とした角の面の物（+y の向きに作る）"""
        before = set(P.children)
        make()
        for o in place(P, before, (j, j), 45):
            if clip(o, (j, j), (-outer[0], -outer[1])):
                clip(o, (j, j), (-outer[1], -outer[0]))

    w = half * 0.7

    def tiles():
        slab("roofC", -w, w, 0, e, zr, ze, 0.11, tile, P)
        roof_courses("crsC", P, -w, w, e, ze, 0, zr, 0.06, pitch, 0.14, tile, butt, 0.1)
        box("fascia", -w, w, e - 0.06, e, ze - 0.2, ze + 0.06, fas, parent=P)
        cyl("gut", 0, e + 0.1, ze - 0.12, 0.12, 2 * w, "x", gut, verts=12, parent=P)
    face(tiles)
    t = e * S22 / C22
    ends = ((j + t, j + e, ze), (j + e, j + t, ze))
    for b in ends:
        _beam("hip", P, (j, j, zr), b, tile, 0.2, 0.05, 0.33)
    if winter:
        snow = snow_mat(P)
        both(lambda: A2.gable_snow(P, lo, hi, -half, half, ov, eave, pitch, 0.0, ze, zr))

        def cover():
            snow_courses("snowC", P, -w, w, e, ze, 0, zr, 0.05, 0.21, pitch, 0.04, 0.10, snow)
            _, uy, uz, ny, nz = slope(e, ze, 0, zr)
            snow_edge("snowEave", P, -w, w, e - uy * 0.06 + ny * 0.13, ze - uz * 0.06 + nz * 0.13, 0.10, snow)
        face(cover)
        for b in ends:
            _beam("snowHip", P, (j, j, zr), b, snow, 0.36, 0.1, 0.46)
    return ze, zr
