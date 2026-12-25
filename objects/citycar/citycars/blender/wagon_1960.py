"""1960 年ごろのステーションワゴンの街の車（pak256_citycar_wagon_1960）の Blender モデル（#1203）。MIT License。"""
import vehicles as V
from modern_car import build as build_car

VARIANTS = V.DIRECTIONS


def build(direction):
    return build_car("wagon_1960", direction)
