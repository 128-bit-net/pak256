"""空港のターミナル（前の広場）（pak256_airport_terminal_plaza。#1692・#1778。1×1）の Blender モデル。MIT License。run.py が読む。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_term as B  # noqa: E402
import term_plaza  # noqa: E402

VARIANTS, CELL, ORIGIN_Y = B.VARIANTS, 256, 192
TILES = B.D.tiles("air_terminal_plaza", "r0")


def build(variant):
    return term_plaza.piece(variant)
