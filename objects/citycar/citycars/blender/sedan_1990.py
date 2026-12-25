"""1990 年ごろのくさび形のセダンの街の車（pak256_citycar_sedan_1990）の Blender モデル（#1203）。MIT License。"""
import vehicles as V
from modern_car import build as build_car

VARIANTS = V.DIRECTIONS


def build(direction):
    return build_car("sedan_1990", direction)
