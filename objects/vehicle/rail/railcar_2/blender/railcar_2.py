"""気動車の世代 2（pak256_railcar_2。#713。1953 年ごろの全金属の 2 軸ボギーの気動車）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
世代 1（draw_trains.py の pak256_railcar。クリームの箱に緑の帯）と 1 目で分けるため、形と色を替える:
前面が平らな 2 枚窓の湘南形の運転室を両端に持つ前後同形の車体、丸い肩の屋根と通風器 6 つ・真ん中の排気筒、大きな連続窓（クリームの縁と柱）、
片側 2 か所の客室の戸、床下の機関と燃料タンク、2 軸ボギー台車 2 つ。色は会社の色1 の車体に淡い灰の裾の帯、中くらいの灰の屋根（#816・#1029）。
形は付随車の世代 2（railcar_trailer_2.py）と共有する parts_dmu.py の build_car（屋根・連結面の高さ・外接枠をそろえる）。
大きさと外接枠は世代 1 と同じ（tools/test_vehicle_rail.py の check_sheet）。
"""
from parts_dmu import build_car

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（世代 1 の気動車と同じ。docs/standards.md の 4 章の「気動車・付随車」の行。parts_dmu.py も同じ値で形を作る）
REAL_LENGTH_M = 20.0
WIDTH_M = 2.8
HEIGHT_M = 3.6
FLOOR_M = 0.9
BOGIE_WIDTH_M = 2.2


def build(variant):
    return build_car(variant, cab=True)
