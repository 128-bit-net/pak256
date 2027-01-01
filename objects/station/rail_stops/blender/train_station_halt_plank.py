"""小さい無人駅の低くて狭いホーム: 板張り（杭と根太の上）（pak256_train_station_halt_plank。#1698）の Blender モデル。MIT License。形は parts_platform_halt.py。

会社の色: 駅名の板の上の縁 = 色1 だけ。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_platform_halt as H  # noqa: E402

VARIANTS = H.VARIANTS
CELL, ORIGIN_Y = 256, 192


def build(variant):
    return H.build_halt("c", variant)
