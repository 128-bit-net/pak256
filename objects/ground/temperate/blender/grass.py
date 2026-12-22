"""温帯の草の房のモデル（render_grass.py が描かせる）。Blender の中で動く（tools/blender/run.py から）。MIT License。

1 タイル（26.4m 四方）ぶんの草を 1 つのメッシュに作り、周りの 6×6 升に同じ物を並べる。真ん中の絵は隣とそのままつながる。
草の房は、升目を少しずつ乱した点に置く（まばらな所と濃い所を作らない。くり返しが目立つため）。
葉は実物より太く長い（256px のタイルで房が 3〜6px に見えるように誇張した）。
"""
import math
import random

import bpy
import common as C

CELL, ORIGIN_Y = 256, 192
VARIANTS = ("grass",)
T = C.TILE_M
ROWS = 30            # 1 辺に並べる房の数（間は 0.88m ≒ 6px）


def build(_v):
    rnd = random.Random(905)
    verts, faces, cols = [], [], []

    def blade(x, y, ang, length, width, lean, col):
        dx, dy = math.cos(ang), math.sin(ang)
        px, py = -dy * width / 2, dx * width / 2
        n = len(verts)
        for t, w in ((0, 1.0), (0.55, 0.8), (1.0, 0.12)):
            r, z = lean * length * t ** 1.6, length * (t - 0.30 * lean * t * t)
            verts.append((x + dx * r - px * w, y + dy * r - py * w, z))
            verts.append((x + dx * r + px * w, y + dy * r + py * w, z))
            k = 0.62 + 0.55 * t
            cols.extend([(col[0] * k, col[1] * k, col[2] * k, 1)] * 2)
        faces.extend([(n, n + 1, n + 3, n + 2), (n + 2, n + 3, n + 5, n + 4)])

    for i in range(ROWS):
        for j in range(ROWS):
            x = (i + 0.5 + rnd.uniform(-0.42, 0.42)) / ROWS * T
            y = (j + 0.5 + rnd.uniform(-0.42, 0.42)) / ROWS * T
            size, dry = rnd.uniform(0.75, 1.15), rnd.random() ** 2
            base = [a + (b - a) * dry for a, b in zip((0.115, 0.205, 0.045), (0.235, 0.260, 0.085))]
            for _ in range(26):
                a, r = rnd.uniform(0, 2 * math.pi), 0.42 * math.sqrt(rnd.random()) * size
                k = rnd.uniform(0.85, 1.15)
                blade(x + r * math.cos(a), y + r * math.sin(a), a + rnd.uniform(-0.8, 0.8), rnd.uniform(0.35, 0.72) * size,
                      rnd.uniform(0.10, 0.17), rnd.uniform(0.35, 0.95), [c * k for c in base])
    me = bpy.data.meshes.new("grass")
    me.from_pydata(verts, [], faces)
    att = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    att.data.foreach_set("color", [c for v in cols for c in v])
    m = bpy.data.materials.new("grass")
    nt, N, L, b = C.principled(m)
    a = N.new("ShaderNodeAttribute")
    a.attribute_name = "col"
    L.new(a.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    b.inputs["Specular IOR Level"].default_value = 0.2
    me.materials.append(m)
    for i in range(-3, 4):
        for j in range(-4, 4):
            o = bpy.data.objects.new("g", me)
            o.location = (i * T, j * T, 0)
            bpy.context.scene.collection.objects.link(o)
    C.box("soil", -6 * T, 6 * T, -6 * T, 6 * T, -1, 0, C.mat("soil", (0.060, 0.085, 0.028), 0.95, spec=0.1))
