"""管制塔の無い小型の駐機場（pak256_airport_no_tower。#1692）のモデル。MIT License。

空港の駅（air_stop.py）から塔だけを除く。塔の跡は同じ舗装で、値・向き・年代は空港の駅と同じ。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import air_stop  # noqa: E402

CELL, ORIGIN_Y, VARIANTS = air_stop.CELL, air_stop.ORIGIN_Y, air_stop.VARIANTS


def build(variant):
    return air_stop.build(variant, tower=False)
