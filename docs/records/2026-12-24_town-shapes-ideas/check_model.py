"""案のモデルの、カメラから見える同じ平面の重なり・浮いた部品・範囲を確かめる（Blender の中で動く）。MIT License。

    blender -b -P docs/records/2026-12-24_town-shapes-ideas/check_model.py -- <モデルの .py（絶対パス）> <変種> ...

本社の案（2026-12-22_headquarters-ideas/check_model.py）をそのまま流す。見えるかの光線だけは、2m 先でなく敷地の外から飛ばす
（大きな建物の裏の面が、壁の中から始まる光線で「見える」と数えられるため）。
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import bpy  # noqa: E402
import coplanar  # noqa: E402
from mathutils import Vector  # noqa: E402


def visible(point, toward, tol=0.03):
    t = Vector(toward)
    hit, loc, *_ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector(point) + t * 200.0, -t, distance=400.0)
    return bool(hit) and (loc - Vector(point)).length <= tol


coplanar.visible = visible
runpy.run_path(os.path.join(HERE, "..", "2026-12-22_headquarters-ideas", "check_model.py"), run_name="__main__")
