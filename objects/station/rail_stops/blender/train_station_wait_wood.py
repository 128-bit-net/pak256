"""1900〜1949 年の待合室のあるホーム（pak256_train_station_wait_wood。#1524）の Blender モデル。MIT License。形は parts_platform_old.py。

会社の色: 軒の帯・飾り板・破風板 = 色1、駅名の板の面 = 色2。狭軌・広軌の駅も同じモデル。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_platform_old as O  # noqa: E402

VARIANTS = O.SN.with_snow(O.R.VARIANTS)
CELL, ORIGIN_Y = 256, 192


def build(variant):
    return O.build_one("wait", variant)
