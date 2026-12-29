"""240km/h の高速の列車の中間車（pak256_super_express_emu_middle。#1522）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形は tools/blender/super_express_emu_parts.py の build。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", "tools", "blender"))
import super_express_emu_parts  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）
REAL_LENGTH_M = 20.0
WIDTH_M = 2.8
HEIGHT_M = 3.53
FLOOR_M = 0.34
BOGIE_WIDTH_M = 2.2


def build(variant):
    return super_express_emu_parts.build("middle", variant)
