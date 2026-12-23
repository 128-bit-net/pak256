"""広軌の気動車の世代 1（pak256_wide_railcar。#761）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形は旅客車の世代 1 の 5 両が共有する objects/vehicle/rail/railcar/blender/parts_gen1.py の build_car（kind = railcar）。
大きさは objects/vehicle/wide/draw_wide.py の pak256_wide_railcar と同じ値。車体・戸は会社の色1、腰は淡い灰、屋根は灰（#815）。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "rail", "railcar", "blender"))
from parts_gen1 import Car, build_car  # noqa: E402
from palette_gen1 import ROOF  # noqa: E402

import vehicles as V

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（objects/vehicle/wide/draw_wide.py の pak256_wide_railcar。長さ・幅・高さ・床の下面・台車の幅）
REAL_LENGTH_M = 24.75
WIDTH_M = 2.78
HEIGHT_M = 4.4
FLOOR_M = 1.1
BOGIE_WIDTH_M = 2.4
CAR = Car(REAL_LENGTH_M, WIDTH_M, HEIGHT_M, FLOOR_M, BOGIE_WIDTH_M, max_half_m=1.95 / V.RAIL_WIDTH_SCALE,
          waist_m=1.62,   # 腰の帯は今の絵（床 1.1〜1.5m の細い帯）に寄せて細く（約 0.5m）
          end_out=0.01,   # 0.03 では sw の後ろの端が画素の半ばに乗り、1px のまばらな出っ張りが出た（parts_gen1.Car）
          lights=True, lit_grow=0.047)   # 夜の灯り（#963）。光る窓の上下の端を画素の境にそろえる（parts_gen1.Car）
COLORS = {"roof": ROOF}   # 車体・戸は会社の色1、腰は淡い灰（#815。parts_gen1.py）


def build(variant):
    return build_car(variant, CAR, "railcar", COLORS)
