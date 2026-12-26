"""待合室が手前の停留所の、奥の低い歩道（#1315）の Blender モデル。MIT License。バス停と路面電車の停留所で同じ絵。変種は b0〜b7（奥の絵）と雪。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import near_parts as N  # noqa: E402

VARIANTS = N.SN.with_snow(N.BACKS)
CELL, ORIGIN_Y = 256, 192


def build(variant):
    return N.far_low_back(variant)
