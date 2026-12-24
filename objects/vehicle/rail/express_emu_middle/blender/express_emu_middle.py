"""高速の電車の中間車（pak256_express_emu_middle。#1089）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形は tools/blender/express_emu_parts.py の build。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", "tools", "blender"))
import express_emu_parts  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）
# 大きさは draw_trains.py の表と同じ（tools/test_blender_art.py が見比べる）
REAL_LENGTH_M = 20.0
WIDTH_M = 2.8
HEIGHT_M = 3.72
FLOOR_M = 0.42
BOGIE_WIDTH_M = 2.2


def build(variant):
    return express_emu_parts.build("middle", variant)
