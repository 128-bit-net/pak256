"""給油所（1930 年代の形）のモデル。形は gas_station.py。MIT License。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gas_station as G  # noqa: E402

CELL, ORIGIN_Y, TILES = G.CELL, G.ORIGIN_Y, G.TILES
VARIANTS = ("summer", "winter")


def build(variant):
    return G.build("old_" + variant)
