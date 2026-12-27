"""両側にホームのある待合室のあるホームの駅（pak256_train_station_wait_both。#1303）の Blender モデル。MIT License。形は parts_platform.py。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_platform as P  # noqa: E402

VARIANTS = P.V.variants(8)
CELL, ORIGIN_Y = 256, 192


def build(variant):
    return P.build_both("wait", variant)
