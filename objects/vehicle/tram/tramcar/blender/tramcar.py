"""路面電車（pak256_tram。1930 年代の 2 軸ボギーの路面電車）の Blender モデル（#764）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形は市電（city_tram/blender/city_tram.py）と共有する parts_tram.py の build_tram。窓の下が会社の色1・窓の上は淡い灰の車体（#820）、浅い丸屋根、
両端の運転台に 3 枚の前面の窓、両側面の両端に扉、屋根の真ん中に集電装置。大きさと位置は objects/vehicle/tram/draw_tram.py の SPEC。
"""

from parts_tram import build_tram

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）


def build(variant):
    return build_tram(variant, "tram")
