"""駅の種類の案（#1072）のモデルの寸法を見る（Blender の中で動く）。MIT License。

    blender -b -P docs/records/2026-12-24_station-variants-ideas/check_model.py -- [案 ...]

- 車両の通る所: 線路の中心から 1.96m（一番広い車両の半幅）の内側で、高さ 0.05〜7.1m（架線の柱のふたの上端）に入る物。行き止まりの駅は、車止めの受け（e = 4.85m）より先を数えない。
- 升の外（±13.2m。大きい駅舎は 2 升）へ出た物と出の量（続く屋根・雪の重ねは今の駅と同じ作り）、上端の高さ。
- 跨線橋: 線路の上に掛かる物の一番低い所。
- 高さ: ホームの床（slab）の上面と、屋根（roof・canopy）の上面・下面が今の駅の値か。
"""
import importlib.util
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "tools", "blender"), os.path.join(HERE, "..", "..", "..", "tools")]
import common  # noqa: E402

CAR, TOP, T = 1.96, 7.1, 13.2
KEYS = {"terminus": range(4), "both_a": range(8), "both_b": range(8), "bridge": range(8), "house_small": range(4), "house_large": range(4)}
common.setup(256, 192)
for key in sys.argv[sys.argv.index("--") + 1:] or KEYS:
    spec = importlib.util.spec_from_file_location("m_" + key, os.path.join(HERE, key + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    stop = not key.startswith("house")
    for i in KEYS[key]:
        for w in ("", "_snow"):
            for o in list(bpy.data.objects):
                if o.type not in ("CAMERA", "LIGHT"):
                    bpy.data.objects.remove(o, do_unlink=True)
            for m in list(bpy.data.materials):
                bpy.data.materials.remove(m)
            mod.build(f"{'f' if stop else 'r'}{i}{w}")
            bpy.context.view_layer.update()
            inside, out, over, top, z = set(), {}, 99.0, 0.0, {}
            for o in bpy.data.objects:
                if o.type != "MESH" or (not o.visible_camera and stop and not o.is_holdout):
                    continue                                    # 影だけの隣の駅の物は数えない
                co = [o.matrix_world @ v.co for v in o.data.vertices]
                if not co:
                    continue
                x0, x1 = min(v.x for v in co), max(v.x for v in co)
                y0, y1 = min(-v.y for v in co), max(-v.y for v in co)
                z0, z1 = min(v.z for v in co), max(v.z for v in co)
                name = o.name.split(".")[0]
                top = max(top, z1)
                ns = i % 2 == 0
                limx, limy = (T, T) if key != "house_large" else ((2 * T, T) if ns else (T, 2 * T))
                e = max(x1 - limx, -limx - x0, y1 - limy, -limy - y0)
                if e > 0.005:
                    out[name] = max(out.get(name, 0), round(e, 2))
                if name in ("slab", "apron", "roof", "canopy"):
                    z.setdefault(name, set()).add((round(z0, 2), round(z1, 2)))
                if not stop:
                    continue
                (a0, a1), (c0, c1) = ((y0, y1), (x0, x1)) if ns else ((x0, x1), (y0, y1))
                if key == "terminus":                           # 線路の終わりより先を除く
                    a0, a1 = (max(a0, -4.85), a1) if i < 2 else (a0, min(a1, 4.85))
                    if a0 >= a1:
                        continue
                if c0 < CAR and c1 > -CAR and z1 > 0.05:
                    if z0 < TOP:
                        inside.add(name)
                    over = min(over, z0)
            print(f"[check] {key} {i}{w}: 車両・架線の空間に入る物 {sorted(inside) or 'なし'}・線路の上の物の下端 {'なし' if over == 99 else round(over, 2)}・上端 {top:.2f}・升の外 {out or 'なし'}・{ {k: sorted(v) for k, v in z.items()} }", flush=True)
