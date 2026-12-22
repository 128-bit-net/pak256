"""敷地を 90 度ずつ回したとき、256 のセルに高さが入るかを、モデルの頂点から計算する（描かない。Blender の中で動く）。MIT License。

    blender -b -P docs/records/2026-12-22_headquarters-ideas/check_turns.py -- <モデルの .py（絶対パス）> <変種> ...

升の中の位置 (u, v) と高さ h の点は、セルの上から 128 + (u + v) * 64 - h * 5.94 px（site/spec/building.md の「足元の位置」）。負なら入らない。
目安の計算: 見えない頂点も数え、升の境をまたぐ大きな面は頂点しか見ない（数 px ずれうる）。セルの幅（左右）は見ない。
"""
import importlib.util
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.abspath(os.path.join(HERE, "..", "..", "..", "tools", "blender"))]
import common  # noqa: E402

path, *variants = sys.argv[sys.argv.index("--") + 1:]
spec = importlib.util.spec_from_file_location("blender_model", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
for variant in variants:
    common.setup(mod.CELL, mod.ORIGIN_Y)
    mod.build(variant)
    bpy.context.view_layer.update()
    n = mod.TILES[2]
    pts = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == "MESH" for v in o.data.vertices]
    out = []
    for turn in range(4):
        low = (999.0, None)
        for p in pts:
            x, y = p.x, -p.y                             # 敷地の中心が原点
            for _ in range(turn):
                x, y = -y, x
            gx, gy = x / 26.4 + n / 2, y / 26.4 + n / 2
            u, v = gx - min(n - 1, max(0, math.floor(gx))), gy - min(n - 1, max(0, math.floor(gy)))
            low = min(low, (128 + (u + v) * 64 - p.z * 5.94, round(p.z, 1)))
        out.append(f"{turn * 90} 度 {low[0]:.0f}px（高さ {low[1]}m の点）")
    print(f"[turns] {os.path.basename(path)} {variant}: セルの上の余り " + "、".join(out), flush=True)
