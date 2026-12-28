"""空港のターミナルの両側の搭乗棟（pak256_airport_terminal_pier。#1468。1×1）の Blender モデル。MIT License。run.py が読む。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_term as B  # noqa: E402

VARIANTS, CELL, ORIGIN_Y = tuple(v for v in B.VARIANTS if v == "icon" or int(v[1]) < 2), 256, 192
TILES = B.D.tiles("air_terminal_pier", "r0")


def build(variant):
    return B.pier(variant)
