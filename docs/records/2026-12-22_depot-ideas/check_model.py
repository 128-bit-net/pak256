"""車庫の案（#944）のモデルの数値を見る（Blender の中で動く）。MIT License。

    blender -b -P docs/records/2026-12-22_depot-ideas/check_model.py -- <案> ...

- はみ出し: タイル（±13.2m）の外へ出た物。上端の高さ。
- 車両の通る空間（site/spec の入口の寸法。半幅・高さ。地面の 0.1m 上から）に入り込んだ、反対の壁より口の側の物（四角の面だけ）。手前の絵・奥の絵の両方。
- 夜に光らせる材質（名前が night_ で始まる）の面の数。
"""
import importlib.util
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "tools", "blender"), os.path.join(HERE, "..", "..", "..", "tools")]
import common  # noqa: E402

DOOR = {"rail": (4.0, 7.6), "road": (7.5, 5.8), "tram": (4.0, 7.6), "canal": (6.0, 7.4), "narrow": (4.0, 7.6), "wide": (4.0, 7.6), "monorail": (3.0, 7.0)}
common.setup(256, 192)
for key in sys.argv[sys.argv.index("--") + 1:]:
    for o in list(bpy.data.objects):
        if o.type not in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    spec = importlib.util.spec_from_file_location("m_" + key, os.path.join(HERE, key + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.build("f0")
    bpy.context.view_layer.update()
    half, high = DOOR[key.split("_")[0]]
    out, block, top, night = set(), set(), 0.0, 0
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.startswith("hall_light"):
            continue
        co = [o.matrix_world @ v.co for v in o.data.vertices]
        name = o.name.split(".")[0]
        top = max(top, max(v.z for v in co))
        if max(max(abs(v.x), abs(v.y)) for v in co) > 13.2005:
            out.add((name, round(max(max(abs(v.x), abs(v.y)) for v in co), 2)))
        for p in o.data.polygons:
            m = o.data.materials[p.material_index]
            night += m is not None and m.name.startswith("night_")
            # 面を細かく割って、点が空間の中に入るかを見る（1.2cm の枠の出は数えない）
            q = [co[i] for i in p.vertices]
            c = sum(q, Vector()) / len(q)
            for a, b in zip(q, q[1:] + q[:1]):
                n = max(1, int((b - a).length / 0.4))
                for i in range(n):
                    e = a.lerp(b, i / n)
                    for k in (0.0, 0.33, 0.66):
                        t = e.lerp(c, k)
                        if abs(t.x) < half - 0.03 and t.y < 11.3 and 0.1 < t.z < high - 0.03 and len(q) <= 4:
                            block.add(name)
    print(f"[check] {key}: 上端 {top:.2f}m・タイルの外 {sorted(out) or 'なし'}・車両の空間に入る物 {sorted(block) or 'なし'}・夜に光らせる面 {night}", flush=True)
