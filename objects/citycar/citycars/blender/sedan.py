"""セダンの街の車（pak256_citycar_sedan）の Blender モデル（#939）。MIT License。"""
import vehicles as V
from street_car import build as build_car

VARIANTS = V.DIRECTIONS


def build(direction):
    return build_car("sedan", direction)
