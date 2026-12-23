"""客車の世代 1（pak256_passenger_coach。#761）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形は旅客車の世代 1 の 5 両が共有する objects/vehicle/rail/railcar/blender/parts_gen1.py の build_car（kind = coach）。
大きさは objects/vehicle/rail/draw_trains.py の pak256_passenger_coach と同じ値。車体・戸は会社の色1、腰は淡い灰、屋根は灰（#815）。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "railcar", "blender"))
from parts_gen1 import Car, build_car  # noqa: E402
from palette_gen1 import COACH_ROOF  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（objects/vehicle/rail/draw_trains.py の pak256_passenger_coach。長さ・幅・高さ・床の下面・台車の幅）
REAL_LENGTH_M = 20.0
WIDTH_M = 2.8
HEIGHT_M = 3.6
FLOOR_M = 0.9
BOGIE_WIDTH_M = 2.2
CAR = Car(REAL_LENGTH_M, WIDTH_M, HEIGHT_M, FLOOR_M, BOGIE_WIDTH_M, clerestory=True, lights=True)   # 二重屋根（付随車と見分ける。#815）・夜の灯り（#963）
COLORS = {"roof": COACH_ROOF}   # 車体・戸は会社の色1、腰は淡い灰（#815。parts_gen1.py）


def build(variant):
    return build_car(variant, CAR, "coach", COLORS)
