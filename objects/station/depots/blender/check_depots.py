"""車庫のモデルの寸法を見る（Blender の中で動く。#956）。MIT License。絵は描かない。CI では流さない。

    blender -b -P objects/station/depots/blender/check_depots.py -- [種類 ...]

- 高さ: 全部の向き・季節で、一番高い所が parts_depot.TOP（上を通る高架・橋の床の下面）以下。
- はみ出し: タイル（±13.2m）の外へ出た物が無い。
- 車両の空間: 入口の寸法（infra/*/dims.json）の幅・高さを、裏の壁の内側（中心から 11.3m。そこから奥は壁と柱）から口の辺まで通した空間に、入り込む物が無い。
- 夜に光らせる材質（名前が night_ で始まる）の面があること。
違反があれば挙げて、終了コード 1。
"""
import importlib.util
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
import common  # noqa: E402
import parts_depot  # noqa: E402

KINDS = ("rail", "road", "road_brick", "tram", "canal", "monorail", "narrow", "wide", "wide_brick")
EDGE, SLACK, FLOOR = 13.2005, 0.03, 0.1     # タイルの端・枠の 1.2cm の出を許す幅・床の印や溝のふたを数えない高さ


def look(key, variant):
    """(一番高い z, タイルの外の物, 車両の空間に入る物, 夜に光らせる面の数)。"""
    for o in list(bpy.data.objects):
        if o.type not in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    spec = importlib.util.spec_from_file_location("m_" + key, os.path.join(HERE, key + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    root = mod.build(variant)
    bpy.context.view_layer.update()
    back = root.matrix_world.inverted()
    half, high = mod.DW / 2, mod.DH
    top, out, block, night = 0.0, set(), set(), 0
    graph = bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.startswith("hall_light"):
            continue
        name = o.name.split(".")[0]
        mesh = o.evaluated_get(graph).to_mesh()
        co = [back @ o.matrix_world @ v.co for v in mesh.vertices]      # モデルの座標（Blender の並び。y は符号が逆）
        top = max(top, max(v.z for v in co))
        if max(max(abs(v.x), abs(v.y)) for v in co) > EDGE:
            out.add(name)
        for p in mesh.polygons:
            m = mesh.materials[p.material_index] if mesh.materials else None
            night += m is not None and m.name.startswith("night_")
            # 三角に割って、細かい点が空間に入るかを見る（凹んだ面も、口の開いた壁も数え間違えない）
        mesh.calc_loop_triangles()
        for t in mesh.loop_triangles:
            a, b, c = (co[i] for i in t.vertices)
            if min(a.z, b.z, c.z) > high or max(a.z, b.z, c.z) < FLOOR or min(a.x, b.x, c.x) > half or max(a.x, b.x, c.x) < -half:
                continue
            n = min(60, max(1, int(max((b - a).length, (c - a).length, (c - b).length) / 0.25)))
            for i in range(n + 1):
                for j in range(n + 1 - i):
                    q = Vector(a) + (b - a) * (i / n) + (c - a) * (j / n)
                    if abs(q.x) < half - SLACK and -13.2 < q.y < 11.3 and FLOOR < q.z < high - SLACK:
                        block.add(name)
        o.evaluated_get(graph).to_mesh_clear()
    return top, out, block, night


common.setup(256, 192)
bad = 0
for key in sys.argv[sys.argv.index("--") + 1:] or KINDS:
    for variant in ("f0", "f2", "f0w", "f2w"):
        top, out, block, night = look(key, variant)
        ng = top > parts_depot.TOP or out or block or not night
        bad += bool(ng)
        print(f"[check] {'NG ' if ng else ''}{key} {variant}: 上端 {top:.2f}m（上限 {parts_depot.TOP}）・タイルの外 {sorted(out) or 'なし'}・"
              f"車両の空間に入る物 {sorted(block) or 'なし'}・夜に光らせる面 {night}", flush=True)
sys.exit(1 if bad else 0)
