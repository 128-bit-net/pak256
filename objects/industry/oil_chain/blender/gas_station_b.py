"""給油所（1970 年代以降の形）のモデル。形は gas_station.py。MIT License。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gas_station as G  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
from parts_industry import split_layout, turn_site, turned_variants  # noqa: E402

CELL, ORIGIN_Y, TILES = G.CELL, G.ORIGIN_Y, G.TILES
VARIANTS = turned_variants(("summer", "winter"))   # 配置 1〜3 は末尾に _1〜_3


def build(variant):
    variant, layout = split_layout(variant)
    return turn_site(G.build("new_" + variant, back=layout != 0), layout)
