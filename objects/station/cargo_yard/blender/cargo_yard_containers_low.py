"""港の荷さばき場の部品 pak256_cargo_yard_containers_low（#1391）の Blender モデル。MIT License。値は ../yard_layout.py、形は parts_yard.py。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_yard as Y  # noqa: E402

VARIANTS, CELL, ORIGIN_Y = Y.VARIANTS, 256, 192


def build(variant):
    return Y.build("cargo_yard_containers_low", variant)
