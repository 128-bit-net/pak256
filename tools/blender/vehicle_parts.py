"""Blender で描く線路の車両のモデルが共有する部品（#748）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る。モデルは `from vehicle_parts import ...`）。
座標はモデルの座標（親のローカル。m）: x = 前、y = 右、z = 上（docs/blender-art.md）。車両ごとに違う値（大きさ・指数など）は引数で受ける。
形を変えると、読み込む車両の絵が全部変わる（直したら `tools/redraw_check.py --blender`）。
"""
import math

import bmesh
import bpy

from common import G, box, cyl

# パンタグラフの値（今の電気機関車 draw_trains.py の _pantograph を m に直した値。機関車は長さ 13.2m・幅 2.4m の割合で書いてある）
PANTO_LO, PANTO_MID = 3.83, 4.45   # 菱形の下の頂点・左右の頂点
PANTO_HALF = 0.095 * 13.2    # 菱形の半分の長さ 1.25m
PANTO_FRAME_Y = (0.29, 0.41) # 菱形の枠 2 枚の横の位置（片側。機関車の 0.33〜0.38 の割合 × 2.4m）
PANTO_BAR = 0.24             # 腕の縦の太さ（約 1.7px。細いと α で点線になる）
SHOE = (0.21, 0.77, 4.9)     # 集電舟: 前後の半分・横の半分・下（上は車両の HEIGHT_M）


def side_y(s, e, d0, d1):
    """側面 s（+1 = 右、−1 = 左）の外面 e から外へ d0..d1 の y の範囲"""
    return (e + d0, e + d1) if s > 0 else (-e - d1, -e - d0)


def mirror(spans, length):
    """前の半分の (x0, x1) の並びに、長さ length の車両の前後対称の後ろの半分を足す"""
    return tuple(spans) + tuple((-length - b, -length - a) for a, b in spans)


def mesh(name, verts, faces, m, parent, smooth=()):
    """頂点（Blender の座標）と面から物を作る。smooth はなめらかにする面の番号"""
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for k, p in enumerate(me.polygons):
        p.use_smooth = k in smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m)
    o.parent = parent
    return o


def hull(name, pts, m, parent, smooth=False):
    """点（モデルの座標）の凸包の立体"""
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(G(*p))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m)
    o.parent = parent
    return o


def slant_panel(x_face, name, sgn, y0, y1, z0, z1, off0, off1, m, parent):
    """前面の傾いた面に貼る板（y0..y1・z0..z1。面から外へ off0..off1）。x_face(z, sgn, off) は車両の前面の x"""
    pts = [(x_face(z, sgn, o), y, z) for z in (z0, z1) for y in (y0, y1) for o in (off0, off1)]
    return hull(name, pts, m, parent)


def roof_profile(hw, eave, rise, n, segs=24):
    """丸い屋根の断面（y, z）。左の肩 (−hw, eave) から頂 (0, eave + rise) を通って右の肩 (hw, eave) まで。
    超楕円 |y/hw|^n + |(z−eave)/rise|^n = 1"""
    pts = []
    for i in range(2 * segs + 1):
        th = math.pi * i / (2 * segs)
        c, s = math.cos(th), math.sin(th)
        y = -hw * math.copysign(abs(c) ** (2 / n), c)
        z = eave + rise * abs(s) ** (2 / n)
        pts.append((y, z))
    return pts


def extrude_roof(name, prof, x0, x1, m, parent):
    """x0..x1（x0 < x1）に断面 prof（roof_profile）を押し出した屋根。上の面はなめらかに（丸みの陰を出す）、両端の面と下の面は平ら。
    端と下の面は上の面と別の頂点にする。頂点を共有すると、なめらかな上の面の端の頂点の法線に端の面の向き（前後）が混ざり、
    それが全長に補間されて、長い屋根が長さの向きに明るい・暗いの陰を持つ（#763 の路線バス、#774 の客車・電車）"""
    n = len(prof)
    top = [G(x, y, z) for x in (x0, x1) for (y, z) in prof]
    faces = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]       # 上の面（0..2n-1 の頂点）
    o = 2 * n
    caps = [G(x, y, z) for x in (x0, x1) for (y, z) in prof]           # 端と下の面の頂点（2n..4n-1）
    faces.append((o + n - 1, o, o + n, o + 2 * n - 1))                  # 下の面（肩と肩を結ぶ）
    faces.append(tuple(range(o, o + n)))                                # 後ろの端の面
    faces.append(tuple(range(o + 2 * n - 1, o + n - 1, -1)))            # 前の端の面
    return mesh(name, top + caps, faces, m, parent, smooth=range(n - 1))


def bar(name, p0, p1, y0, y1, m, parent, t=PANTO_BAR):
    """x-z の面で p0 → p1 の斜めの腕（縦の太さ t）を y0..y1 に押し出した角柱"""
    (xa, za), (xb, zb) = p0, p1
    quad = ((xa, za - t / 2), (xb, zb - t / 2), (xb, zb + t / 2), (xa, za + t / 2))
    verts = [G(x, y, z) for y in (y0, y1) for (x, z) in quad]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return mesh(name, verts, faces, m, parent)


def pantograph(P, m, c, top_z, tag=""):
    """屋根の上のパンタグラフ 1 基（中心 x = c）: 碍子 4 つ + 台の枠、菱形の枠 2 枚（腕 4 本ずつ）、集電舟（上の面 top_z）。
    m は材質の辞書（insul・panto）。tag は 2 基以上あるときに物の名前を分ける"""
    for sx in (-0.45, 0.45):
        for sy in (-0.42, 0.42):
            cyl(f"insul{tag}{sx}{sy}", c + sx, sy, 3.66, 0.09, 0.2, "z", m["insul"], verts=12, parent=P)
    box(f"pbase{tag}", c - 0.53, c + 0.53, -0.53, 0.53, 3.75, PANTO_LO, m["panto"], parent=P)
    lo = (c, PANTO_LO + PANTO_BAR / 2)
    top = (c, SHOE[2] - 0.02)
    for s in (-1, 1):
        y0, y1 = (PANTO_FRAME_Y[0], PANTO_FRAME_Y[1]) if s > 0 else (-PANTO_FRAME_Y[1], -PANTO_FRAME_Y[0])
        for k in (-1, 1):
            knee = (c + k * PANTO_HALF, PANTO_MID)
            bar(f"plo{tag}{s}{k}", lo, knee, y0, y1, m["panto"], P)
            bar(f"phi{tag}{s}{k}", knee, top, y0, y1, m["panto"], P)
    box(f"shoe{tag}", c - SHOE[0], c + SHOE[0], -SHOE[1], SHOE[1], SHOE[2], top_z, m["panto"], parent=P)
    # 屋根に落ちる影を描かない（細い腕の影が屋根の上で灰のしみに見えた。今の電気機関車の PIL の絵にも影は無い）
    for o in P.children:
        if o.name.startswith((f"insul{tag}", f"pbase{tag}", f"plo{tag}", f"phi{tag}", f"shoe{tag}")):
            o.visible_shadow = False
