"""空港のターミナルの本館（pak256_airport_terminal。#1450。1×2）の Blender モデル。MIT License。run.py が読む。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_term as B  # noqa: E402

VARIANTS, CELL, ORIGIN_Y = B.VARIANTS, 512, 320
TILES = None                               # build が、向きごとに決める（run.py が build の後に読む）


def build(variant):
    global TILES
    TILES = B.D.tiles("air_terminal", variant)
    return B.main(variant)
