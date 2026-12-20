"""電車の世代 2 の付随車（pak256_emu_trailer_2。#735。1970 年代の 20m 級・4 扉の通勤形の電車。手本 pak128 の SMC_XT-501_(car)）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形は電動車（emu_2/blender/emu_2.py）と共有する emu_2/blender/parts_emu_2.py の build_car。両端は妻で、動力と運転台は無い。
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "emu_2", "blender"))
from parts_emu_2 import build_car  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（parts_emu_2.py も同じ値で形を作る）。HEIGHT_M は屋根の頂
REAL_LENGTH_M = 20.0
WIDTH_M = 2.8
HEIGHT_M = 3.6
FLOOR_M = 0.9
BOGIE_WIDTH_M = 2.2


def build(variant):
    return build_car(variant, motor=False)
