"""本社の 3 段目（3x3 タイル）。形は headquarters.py。run.py・cells.py が読む入口。MIT License。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import headquarters as _hq  # noqa: E402

VARIANTS = _hq.VARIANTS
CELL, ORIGIN_Y, TILES = _hq.frame(3)


def build(variant):
    return _hq.build(3, variant)
