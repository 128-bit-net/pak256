"""空港のターミナルの車寄せの端（右）（pak256_airport_terminal_end_right。#1692。1×1）の Blender モデル。MIT License。run.py が読む。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_term as B  # noqa: E402
import term_end  # noqa: E402

VARIANTS, CELL, ORIGIN_Y = B.VARIANTS, 256, 192
TILES = B.D.tiles("air_terminal_end_right", "r0")


def build(variant):
    return term_end.piece(variant, -1)
