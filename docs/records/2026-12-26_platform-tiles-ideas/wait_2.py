"""待合室のあるホーム 2（張り出した長い囲いと、ガラスの屋根） の Blender モデル（#1341 の見本）。MIT License。形は tiles.py。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiles  # noqa: E402

VARIANTS, CELL, ORIGIN_Y = tiles.VARIANTS, 256, 192


def build(variant):
    return tiles.build("wait_2", variant)
