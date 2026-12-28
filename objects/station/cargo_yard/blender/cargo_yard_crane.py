"""港の荷さばき場の部品 pak256_cargo_yard_crane（#1393）の Blender モデル。MIT License。値は ../yard_layout.py、形は parts_yard.py と parts_crane.py。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_crane as CR  # noqa: E402
import parts_yard as Y  # noqa: E402

VARIANTS, CELL, ORIGIN_Y = CR.with_upper(Y.VARIANTS), 256, 192      # _up は上の段（セルの真上の 256px）


def build(variant):
    return Y.build("cargo_yard_crane", CR.view(variant, CELL, ORIGIN_Y))
