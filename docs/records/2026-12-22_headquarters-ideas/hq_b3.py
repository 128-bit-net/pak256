"""本社の案 B の 3 段目（3x3 タイル）。形は hq_b.py。run.py・cells.py が読む入口。MIT License。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hq_b import build, frame  # noqa: E402,F401

VARIANTS = ("3",)
CELL, ORIGIN_Y, TILES = frame(3)
