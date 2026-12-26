"""駅前広場の部品 pak256_station_plaza_flowerbed（#1302）の Blender モデル。MIT License。値は ../plaza_layout.py、形は parts_plaza.py。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_plaza as P  # noqa: E402

VARIANTS, CELL, ORIGIN_Y = P.VARIANTS, 256, 192


def build(variant):
    return P.build("station_plaza_flowerbed", variant)
