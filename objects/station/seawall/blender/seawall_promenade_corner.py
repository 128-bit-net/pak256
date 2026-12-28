"""港の護岸の部品 pak256_seawall_promenade_corner（#1392）の Blender モデル。MIT License。値は ../seawall_layout.py、形は parts_seawall.py。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_seawall as S  # noqa: E402

VARIANTS, CELL, ORIGIN_Y = S.VARIANTS, 256, 192


def build(variant):
    return S.build("seawall_promenade_corner", variant)
