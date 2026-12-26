"""大型船の船着き場の「荷役中」（pak256_large_berth_busy。1 升・16 通り。#1258）の Blender モデル。MIT License。

船着き場（large_berth.py）をそのまま作り、広い床の真ん中に荷だけを足す: 防水布を掛けた山・木枠の大きな箱・パレットの荷・ドラム缶。
位置は (a, b)（a = 船が着く辺からの距離、b = 辺に沿う位置。タイルの幅を 1）で、a 0.27〜0.80・b 0.18〜0.84 に収める。
縁の帯・係船柱・黄色い線・排水溝（a 〜0.206）と、陸の側（a 0.885〜）・脇の縁に寄せる雪の外。脇が開いていてもつながっていても同じ所に置く。変種は船着き場と同じ。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import large_berth  # noqa: E402
from deck import TOP, T, side_range  # noqa: E402
from layout import berth_layout  # noqa: E402
from parts_port import SN  # noqa: E402
from parts_busy import Kit, big_crate, cartons, drum, empty_pallets, sacks, tarp_pile  # noqa: E402

CELL, ORIGIN_Y, VARIANTS = large_berth.CELL, large_berth.ORIGIN_Y, large_berth.VARIANTS


def build(variant):
    P = large_berth.build(variant)
    name, on = SN.split(variant)
    side, _ = berth_layout(15 if name == "icon" else int(name))

    def place(u, v):                                     # u = b、v = a（m）
        x, _, y, _ = side_range(side, v / T, v / T, u / T, u / T)
        return x, y
    k = Kit(P, on, place, TOP)
    at = lambda a, b, turn=False: k.at(b * T, a * T, turn)
    tarp_pile(at(0.680, 0.335), 2.9, 1.9, 2.3)
    big_crate(at(0.650, 0.685), 1.7, 1.15, 2.1)
    sacks(at(0.375, 0.560))
    sacks(at(0.385, 0.635), 2)
    cartons(at(0.300, 0.725, True))
    empty_pallets(at(0.480, 0.800), 4)
    d = at(0.335, 0.265)
    for u, v, m in ((-0.68, -0.34, "drum"), (0.0, -0.30, "drum"), (0.68, -0.36, "drum2"), (-0.36, 0.34, "drum"), (0.34, 0.36, "drum")):
        drum(d, u, v, m)
    return P
