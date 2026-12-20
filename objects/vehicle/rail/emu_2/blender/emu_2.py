"""電車の世代 2 の電動車（pak256_emu_2。#735。1970 年代の 20m 級・4 扉の通勤形の電車。手本 pak128 の SMC_XT-500_Hot_Duck）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形は付随車（emu_trailer_2.py）と共有する parts_emu_2.py の build_car。両端に運転台、屋根の真ん中にパンタグラフ。
"""

from parts_emu_2 import build_car

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（parts_emu_2.py も同じ値で形を作る）。HEIGHT_M は外接枠の上（集電舟の上。屋根の頂は 3.6m）
REAL_LENGTH_M = 20.0
WIDTH_M = 2.8
HEIGHT_M = 5.08
FLOOR_M = 0.9
BOGIE_WIDTH_M = 2.2


def build(variant):
    return build_car(variant, motor=True)
