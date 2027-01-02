"""架線の要らない電車（中の車体）（pak256_tram_battery_middle。#1807）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形は tools/blender/tram_gen4_parts.py 。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", "tools", "blender"))
import tram_gen4_parts  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）


def build(variant):
    return tram_gen4_parts.battery("middle", variant)
