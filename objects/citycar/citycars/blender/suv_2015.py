"""2015 年ごろのSUVの街の車（pak256_citycar_suv_2015）の Blender モデル（#1203）。MIT License。"""
import vehicles as V
from modern_car import build as build_car

VARIANTS = V.DIRECTIONS


def build(direction):
    return build_car("suv_2015", direction)
