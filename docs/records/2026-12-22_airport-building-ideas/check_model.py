"""空港の案（#885）のモデルの、足元・はみ出し・浮きを数値で見る（Blender の中で動く）。MIT License。

    blender -b -P docs/records/2026-12-22_airport-building-ideas/check_model.py -- <案> ...

- はみ出し: 敷地（1 升 か 3×3 升）の外へ出た物。
- 浮き: 地面にも、ほかの物の外接の箱（1cm の余裕）にも触れていない物の集まり。箱で見るので、細かい浮きは絵で見る。
"""
import importlib.util
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "tools", "blender"), os.path.join(HERE, "..", "..", "..", "tools")]
import common  # noqa: E402


def check(key):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    spec = importlib.util.spec_from_file_location("m_" + key, os.path.join(HERE, key + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.build("all")
    bpy.context.view_layer.update()
    lim = 39.6 if "hangar3" in key else 13.2
    bb = []
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.split(".")[0] != "hall_light":
            p = [o.matrix_world @ Vector(c) for c in o.bound_box]
            bb.append((o.name, [min(v[i] for v in p) for i in range(3)], [max(v[i] for v in p) for i in range(3)]))
    out = [(n, [round(v, 2) for v in lo], [round(v, 2) for v in hi]) for n, lo, hi in bb if min(lo[:2]) < -lim - 0.001 or max(hi[:2]) > lim + 0.001]
    e = 0.01
    reach = {i for i, (_, lo, _) in enumerate(bb) if lo[2] <= 0.09}
    front = list(reach)
    while front:
        i = front.pop()
        _, lo, hi = bb[i]
        for j, (_, l2, h2) in enumerate(bb):
            if j not in reach and all(lo[k] - e <= h2[k] and l2[k] - e <= hi[k] for k in range(3)):
                reach.add(j)
                front.append(j)
    loose = [bb[i][0] for i in range(len(bb)) if i not in reach]
    top = max(hi[2] for _, _, hi in bb)
    print(f"[check] {key}: 物 {len(bb)}・上端 {top:.2f}m・はみ出し {out or 'なし'}・浮き {loose or 'なし'}", flush=True)


common.setup()
for k in sys.argv[sys.argv.index("--") + 1:]:
    check(k)
