"""旅客車の世代 2 ③ 電車の付随車（pak256_emu_trailer。#714。1950 年代の 20m 級の通勤形の電車）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形は電動車（emu/blender/emu.py）と共有する emu/blender/parts_emu.py の build_car。両端は妻（幌・貫通戸）で、動力と運転台は無い。
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "emu", "blender"))
from parts_emu import build_car  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（parts_emu.py も同じ値で形を作る）。HEIGHT_M は屋根の頂
REAL_LENGTH_M = 20.0
WIDTH_M = 2.8
HEIGHT_M = 3.6
FLOOR_M = 0.9
BOGIE_WIDTH_M = 2.2


def build(variant):
    return build_car(variant, motor=False)
