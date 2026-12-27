"""岸壁の「荷役中」（pak256_quay_busy。#1258）の Blender モデル。MIT License。

岸壁（quay.py）をそのまま作り、部品だけを足す。床・縁・上屋・木箱・係船柱・灯りは岸壁と同じなので、岸壁の列に 3〜4 マスおきに混ぜて置ける。
足す物（s = 陸の端 0 → 水の端 1、t = 岸に沿う。タイルの幅を 1）: フォークリフト 1 台（岸に沿って走る）・荷を積んだパレット 2 つ・空のパレットの積み重ね。
どれも木箱（s 0.52〜0.70）より水の側か岸の端に寄せ、縁の手前の黄色の線（s 0.872〜）と、雪を寄せる帯（s 0.826〜）にかけない。変種は岸壁と同じ。
道具の絵（icon）だけは、48px で岸壁と見分けられるように、上屋の前に大きいフォークリフトと荷を置く（#1391）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import quay  # noqa: E402
from common import G  # noqa: E402
from parts_port import SN, TILE, xy  # noqa: E402
from parts_busy import Kit, cartons, empty_pallets, forklift, sacks  # noqa: E402

CELL, ORIGIN_Y, VARIANTS = quay.CELL, quay.ORIGIN_Y, quay.VARIANTS


def grown(P, x, y, z, k):
    """(x, y, z) を足元にして k 倍に広げる親。"""
    e = bpy.data.objects.new("grown", None)
    bpy.context.scene.collection.objects.link(e)
    e.parent, e.location, e.scale = P, G(x, y, z), (k, k, k)
    return e


def icon():
    """道具の絵: 橙のフォークリフトを 3.3 倍、爪の上に箱の荷。後ろの上屋は岸壁と同じ組の目印に残す。"""
    P = quay.build("icon", cargo=False)
    x, y = xy(quay.WATER[0], 0.70, 0.57)
    forklift(Kit(grown(P, x, y, quay.Z, 3.3), False, lambda u, v: (u, v), 0.0), cartons)
    return P


def build(variant):
    if variant == "icon":
        return icon()
    P = quay.build(variant)
    name, on = SN.split(variant)
    water = quay.WATER[0 if name == "icon" else int(name)]
    k = Kit(P, on, lambda u, v: xy(water, v / TILE, u / TILE), quay.Z)      # u = t、v = s（m）
    at = lambda s, t: k.at(t * TILE, s * TILE)
    forklift(at(0.765, 0.475))
    sacks(at(0.735, 0.140))
    sacks(at(0.750, 0.078), 2)
    empty_pallets(at(0.640, 0.835))
    return P
