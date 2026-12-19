"""気動車の付随車の世代 2（pak256_railcar_trailer_2。#713）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
気動車の世代 2（railcar_2/blender/railcar_2.py）と同じ車体・色・窓と戸の割りで、両端は運転室でなく貫通幕の面（暗い枠の中の平らな面）、
床下は機関の代わりに小さな水タンク。形は railcar_2/blender/parts_dmu.py の build_car を共有する（屋根・連結面の高さ・外接枠をそろえる）。
大きさと外接枠は世代 1 の付随車と同じ（tools/test_vehicle_rail.py の check_sheet）。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "railcar_2", "blender"))
from parts_dmu import build_car  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（世代 1 の付随車と同じ。docs/standards.md の 4 章の「気動車・付随車」の行。parts_dmu.py も同じ値で形を作る）
REAL_LENGTH_M = 20.0
WIDTH_M = 2.8
HEIGHT_M = 3.6
FLOOR_M = 0.9
BOGIE_WIDTH_M = 2.2


def build(variant):
    return build_car(variant, cab=False)
