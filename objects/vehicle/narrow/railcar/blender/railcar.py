"""狭軌の気動車の世代 1（pak256_narrow_railcar。#761）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形は旅客車の世代 1 の 5 両が共有する objects/vehicle/rail/railcar/blender/parts_gen1.py の build_car（kind = railcar）。
大きさは objects/vehicle/narrow/draw_narrow.py の pak256_narrow_railcar と同じ値。車体・戸は会社の色1、腰は淡い灰、屋根は灰（#815）。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "rail", "railcar", "blender"))
from parts_gen1 import Car, build_car  # noqa: E402
from palette_gen1 import ROOF  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（objects/vehicle/narrow/draw_narrow.py の pak256_narrow_railcar。長さ・幅・高さ・床の下面・台車の幅）
REAL_LENGTH_M = 10.0
WIDTH_M = 2.0
HEIGHT_M = 2.9
FLOOR_M = 0.6
BOGIE_WIDTH_M = 1.4
CAR = Car(REAL_LENGTH_M, WIDTH_M, HEIGHT_M, FLOOR_M, BOGIE_WIDTH_M, two_axle=True,
          waist_m=1.38,   # 腰の帯は今の絵（床 0.6〜1.5m の太い帯）に寄せて窓の下まで
          lights=True, lit_align=True)    # 夜の灯り（#963）。小さな窓なので、光る面を画素の境にそろえる
COLORS = {"roof": ROOF}   # 車体・戸は会社の色1、腰は淡い灰（#815。parts_gen1.py）


def build(variant):
    return build_car(variant, CAR, "railcar", COLORS)
