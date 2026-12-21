"""市電（pak256_city_tram。路面電車の世代 2。1950 年代の路面電車）の Blender モデル（#764）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形は路面電車（tramcar/blender/tramcar.py）と共有する tramcar/blender/parts_tram.py の build_tram。窓の下が会社の色1・上は淡い灰の 2 色（#820）、
角を丸めた車体、縁を丸めた淡い灰の屋根、前面の窓 2 枚、両側面の両端に折り戸、細い柱の連続窓。大きさと位置は draw_tram.py の SPEC2。
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tramcar", "blender"))
from parts_tram import build_tram  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）


def build(variant):
    return build_tram(variant, "city")
