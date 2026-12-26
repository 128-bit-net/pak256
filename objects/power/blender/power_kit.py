"""送電線のモデルの共有の部品（#1275）。Blender の中で動く。座標はゲームの座標（m）。MIT License。"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import power_layout as L  # noqa: E402
from common import G, cyl, ico, mat  # noqa: E402


def beam(p, q, t, m, t2=None, sides=4):
    """p から q への棒。t は太さ（m。角棒は一辺）、t2 は q の側の太さ。"""
    a, b = Vector(G(*p)), Vector(G(*q))
    d = b - a
    k = math.sqrt(2) if sides == 4 else 1.0
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=t / 2 * k, radius2=(t2 or t) / 2 * k, depth=d.length)
    if sides == 4:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(45), 3, "Z"))
    me = bpy.data.meshes.new("beam")
    bm.to_mesh(me)
    bm.free()
    if sides > 4:
        me.shade_smooth()
    o = bpy.data.objects.new("beam", me)
    bpy.context.collection.objects.link(o)
    o.matrix_world = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    me.materials.append(m)
    return o


def hexa(name, bottom, top, m):
    """下の 4 点と上の 4 点（どちらも上から見て同じ回り）の、6 面の立体。坂に沿う溝・地面のくさびに使う。"""
    bm = bmesh.new()
    vs = [bm.verts.new(G(*p)) for p in (*bottom, *top)]
    bm.faces.new(vs[:4])
    bm.faces.new(vs[4:])
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((vs[i], vs[j], vs[4 + j], vs[4 + i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def snow():
    return mat("snow", (0.80, 0.84, 0.90), rough=0.9, spec=0.2, noise=(3.0, 0.03))


def heap(x, y, r, h, z=0.0):
    """根元の雪の山。"""
    o = ico("heap", 1.0, 3)
    o.scale = (r, r, h)
    o.location = G(x, y, z)
    o.data.shade_smooth()
    o.data.materials.append(snow())


def insulator(x, y, z0, z1, m, r=0.24):
    """縦のがいし（笠 3 枚。画面で約 3px）。"""
    n = 3
    cyl("pin", x, y, (z0 + z1) / 2, r * 0.6, abs(z1 - z0), "z", m, 12)
    for i in range(n):
        z = z0 + (z1 - z0) * (i + 0.5) / n
        cyl("shed", x, y, z, r, abs(z1 - z0) / n * 0.5, "z", m, 12)
