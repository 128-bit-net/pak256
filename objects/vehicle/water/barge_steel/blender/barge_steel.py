"""鋼材はしけ（pak256_barge_steel。動力なし。#1277）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Stahl、向きは V.DIRECTIONS）。
浅い灰色の鉄の倉に、木のくさびを 2 列に並べる。積んだ絵は、横に寝かせたコイル（丸めた鋼板。貨車・トラックと同じ tools/blender/steel_loads.py）
が 6 × 2 本。船体と端の甲板は、はしけで共有の objects/vehicle/water/blender/parts_barge.py（積んだ絵は船体が沈む）。灯り・煙は無い。
"""
import os
import sys

import bpy
from common import G
from steel_loads import chocks, coil
from steel_loads import materials as coil_materials

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import parts_barge as B  # noqa: E402

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Stahl")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

HULL_Z = 1.4
HOLD = (0.14, 0.88, 0.78)    # 倉（船首からの始め・終わりの割合、幅の割合）
HOLD_TOP = HULL_Z + 0.4      # 倉の縁の上（ばら積みより低い）
FLOOR_Z = 1.0                # 倉の底（浅い）
COILS = 6
COIL_R = 0.98
COIL_HW = 1.05


def build(variant):
    row, _, P, m, _ = B.start(variant, "barge_steel", HOLD)
    x0, x1, hw = B.hold_rect(HOLD)
    B.coaming(x0, x1, hw, HOLD_TOP, m, P)
    x0, x1, hw = x0 + 0.28, x1 - 0.28, hw - 0.28
    mh = B.hold_materials("steel", (104, 110, 116), (150, 156, 160), (128, 134, 138))
    B.hold_box(x0, x1, hw, FLOOR_Z, HOLD_TOP - 0.05, mh, P, ribs=False)
    mc = coil_materials("st")
    for k in ("coil", "coil_end"):   # 2 列に並べると、つやの白い点が画面の縦の向きで格子に見えるので、つやを抑える
        shader = next(n for n in mc[k].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        shader.inputs["Roughness"].default_value = 0.6
        shader.inputs["Metallic"].default_value = 0.15
    pitch = (x1 - x0) / COILS
    xs = [x0 + pitch * (i + 0.5) for i in range(COILS)]
    for s in (-1, 1):       # 左右の列は、列の真ん中に置いた親の下に作る（部品は y = 0 を真ん中に作る）
        lane = bpy.data.objects.new(f"lane{s}", None)
        bpy.context.scene.collection.objects.link(lane)
        lane.location = G(0.0, s * hw * 0.48, 0.0)
        lane.parent = P
        chocks(lane, mc, xs, FLOOR_Z + 0.01, COIL_R, COIL_HW - 0.06)
        if row != "empty":
            for i, x in enumerate(xs):
                coil(lane, mc, f"{s}_{i}", x, FLOOR_Z + 0.02, COIL_R, COIL_HW, 1.0)
    return P
