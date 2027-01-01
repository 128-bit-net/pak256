"""電車の世代 3 の付随車（pak256_rail_emu_trailer_2005。#1791）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。形は電動車と共有する emu_2005/blender/parts_emu_2005.py の build_car。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "emu_2005", "blender"))
from parts_emu_2005 import build_car  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（parts_emu_2005.py も同じ値で形を作る）。HEIGHT_M は屋根の頂
REAL_LENGTH_M = 20.0
WIDTH_M = 2.8
HEIGHT_M = 3.6
FLOOR_M = 0.9
BOGIE_WIDTH_M = 2.2


def build(variant):
    return build_car(variant, motor=False)
