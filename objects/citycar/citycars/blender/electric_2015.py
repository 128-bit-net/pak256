"""2015 年ごろの電気自動車の街の車（pak256_citycar_electric_2015）の Blender モデル（#1203）。MIT License。"""
import vehicles as V
from modern_car import build as build_car

VARIANTS = V.DIRECTIONS


def build(direction):
    return build_car("electric_2015", direction)
