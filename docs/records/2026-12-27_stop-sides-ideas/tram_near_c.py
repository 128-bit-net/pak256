"""路面電車の停留所・待合室が手前の案 C（#1315）の Blender モデル。MIT License。形は near_parts.py の shelter_c。変種は f0〜f7（手前の絵）と雪。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import near_parts as N  # noqa: E402

VARIANTS = N.SN.with_snow(N.FRONTS)
CELL, ORIGIN_Y = 256, 192


def build(variant):
    return N.tram_front(variant, "c")
