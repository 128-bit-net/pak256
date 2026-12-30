"""送電線の鉄塔（細い鉄骨の塔。#1275）。変種は <高さ>_<腕の向き>_<季節>（道具の絵の元だけ `icon`）。MIT License。
高さ: m = 普通、r1・r2 = 橋の上り口（1 段・2 段ぶん高い）、p<段><上がる向き> = 斜面に立つ物、q2<上がる向き> = 2 段の坂の橋の端（コンクリートの土台付き。#1622）。電線は描かない（draw_power.py が画素で引く）。
腕の向き: x = 南北の線（腕は東西）、y = 東西の線、d1 = 曲がり（南東・北西）、d2 = 曲がり（北東・南西）、c = T 字・十字。"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from power_kit import L, beam, heap, insulator, snow  # noqa: E402
from common import G, box, cyl, mat  # noqa: E402
import bmesh  # noqa: E402
import bpy  # noqa: E402

CELL = 256
DIRS = {"x": [(1, 0)], "y": [(0, 1)], "d1": [(1, 1)], "d2": [(1, -1)], "c": [(1, 0), (0, 1)]}
VARIANTS = (*L.PARTS["masts"][1], "icon")
S = L.S


def block(name, corners, top, m, east):
    """上が水平（高さ top）で、下が地面に沿う四角い柱。corners は上から見た 4 点 (x, y, 下の高さ)。"""
    vs = [G(x, y, z) for x, y, z in corners] + [G(x, y, top) for x, y, _ in corners]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], faces)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(m)
    o.data.materials.append(east)
    o.data.polygons[3].material_index = 1      # 東の面（画面の右下を向く）は一段暗くして、角を読めるようにする
    return o


def plinth(high, level, winter, drop):
    """坂の鉄塔の土台（#1622）。橋と高架の端の台と同じ、薄い灰のコンクリート。"""
    con = mat("abut", (0.40, 0.39, 0.36), rough=0.85, noise=(2.0, 0.05))
    east = mat("abut_east", (0.27, 0.265, 0.245), rough=0.85, noise=(2.0, 0.05))
    line = mat("abut_joint", (0.20, 0.20, 0.18), rough=0.9)
    top, h = L.plinth_top(level, drop), L.PLINTH["half"]
    block("plinth", [(x, y, L.ground_z(high, level, x, y, drop) - 0.04) for x, y in ((-h, -h), (h, -h), (h, h), (-h, h))], top, con, east)
    # 上の縁の下の打ち継ぎの筋（カメラの側の 2 面: 南と東）
    box("joint_s", -h, h, h, h + 0.02, top - 0.24, top - 0.14, line)
    box("joint_e", h, h + 0.02, -h, h, top - 0.24, top - 0.14, line)
    if winter:
        box("plinth_snow", -h, h, -h, h, top, top + 0.08, snow(), bevel=0.04)
    return top


def under_ground(high, level, drop):
    """地面より下をカメラから隠す（描かない物）。山の側の脚の端は地面の下になり、隠さないと土台の下に出る。"""
    n, r = 48, 4.0
    xs = [-r + 2 * r * i / n for i in range(n + 1)]
    verts = [G(x, y, L.ground_z(high, level, x, y, drop)) for y in xs for x in xs]
    faces = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
    me = bpy.data.meshes.new("ground")
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new("ground", me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat("ground_hold", (0.2, 0.3, 0.15)))
    o.is_holdout = True
    for name in ("visible_diffuse", "visible_glossy", "visible_shadow", "visible_transmission"):
        setattr(o, name, False)


def lattice(o, winter, extra=0.0, base=None):
    """四角い鉄骨の塔。根元 2.24m 角 → 上 0.72m 角、腕の高さ 9.05m（extra だけ高い）。"""
    st = mat("steel", (0.40, 0.43, 0.46), rough=0.5, metal=0.0, spec=0.5, noise=(1.2, 0.08))
    dk = mat("steel_dark", (0.22, 0.24, 0.26), rough=0.6)
    con = mat("concrete", (0.42, 0.41, 0.38), rough=0.9)
    ins = mat("ins_brown", (0.16, 0.055, 0.03), rough=0.25)
    top, b0, b1 = 9.0 + extra, 1.12 + 0.05 * extra, 0.36
    hold = L.HOLD / L.HZ + extra
    for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        near = (sx, sy) != (-1, -1)
        beam((sx * b0, sy * b0, 0), (sx * b1, sy * b1, top), 0.27 if near else 0.2, st if near else dk)
        if base is None:
            box("foot", sx * b0 - 0.28, sx * b0 + 0.28, sy * b0 - 0.28, sy * b0 + 0.28, 0, 0.35, con)
            if winter:      # 基礎の上の薄い雪の蓋。丸い雪の山は基礎より大きく、白い玉に見えた（#1631）
                box("foot_snow", sx * b0 - 0.28, sx * b0 + 0.28, sy * b0 - 0.28, sy * b0 + 0.28, 0.35, 0.45, snow(), bevel=0.04)
        beam((sx * b1, sy * b1, top), (0, 0, top + 0.75), 0.2, st)
    zs = [0.35, 2.7, 4.8, 6.6, 8.1]
    if extra:
        n = round(extra / 2.7)
        zs = [0.35 + (extra + 2.35) * i / (n + 1) for i in range(n + 1)] + [z + extra for z in zs[1:]]
    for i, (z0, z1) in enumerate(zip(zs, zs[1:])):
        a, b = (b0 + (b1 - b0) * z / top for z in (z0, z1))
        f = 1 if i % 2 else -1
        beam((f * a, a, z0), (-f * b, b, z1), 0.21, st)       # 南の面（画面の左）
        beam((a, -f * a, z0), (b, f * b, z1), 0.21, dk)       # 東の面（画面の右）
        beam((-b, b, z1), (b, b, z1), 0.19, st)
        beam((b, b, z1), (b, -b, z1), 0.19, dk)
    zarm = 9.05 + extra
    for dx, dy in DIRS[o]:
        for s in (-1, 1):
            tip = (s * S * dx, s * S * dy)
            u = (s * b1 * dx, s * b1 * dy)
            ln = math.hypot(dx, dy)
            for w in (-1, 1):   # 上から見て三角の腕
                off = (-dy / ln * w * b1 * 0.8, dx / ln * w * b1 * 0.8)
                beam((u[0] + off[0], u[1] + off[1], zarm), (*tip, zarm), 0.2, st)
            beam((*(v * 0.8 for v in u), zarm - 0.95), (*tip, zarm - 0.05), 0.17, dk)
            insulator(*tip, zarm - 0.1, hold - 0.1, ins)
            if winter:
                beam((*u, zarm + 0.16), (*tip, zarm + 0.16), 0.24, snow())
    beam((0, 0, hold - 0.05), (0, 0, zarm), 0.4, ins, sides=10)
    cyl("tip", 0, 0, top + 0.6, 0.16, 0.7, "z", st, 10)
    if winter:
        heap(0, 0, 0.3, 0.2, top + 0.9)


def build(variant):
    if variant == "icon":
        variant = "m_x_summer"
    kind, o, season = variant.split("_")
    if kind[0] in "pq":      # p = 坂の鉄塔、q = 橋の端（地面が足元より下）
        level, high = int(kind[1]), kind[2]
        drop = L.start_drop(level) if kind[0] == "q" else 0.0
        plinth(high, level, season == "winter", drop)
        under_ground(high, level, drop)
        lattice(o, season == "winter", base=level)
        return
    lattice(o, season == "winter", {"m": 0, "r1": 1, "r2": 2}[kind] * L.LEVEL / L.HZ)
