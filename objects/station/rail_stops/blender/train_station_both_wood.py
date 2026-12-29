"""1900〜1949 年の、両側にホームのある駅（pak256_train_station_both_wood。#1520）の Blender モデル。MIT License。

手前も奥も片側の駅（train_station_wood.py）と同じホームと上屋。手前には植え込みと掲示の板を足す。向きと層は今の駅（train_station_both.py）と同じ。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_variants as V  # noqa: E402
import parts_rail_old as W  # noqa: E402

VARIANTS = V.variants(8)
CELL, ORIGIN_Y = 256, 192


def build(variant):
    s = V.Stop(variant)
    k = W.RailKit(s)
    for far in (True, False):
        s.at(far, "b")
        W.platform(s, k)
        if not far:
            s.at(False, "f", 0.3)

        def fixtures():
            W.passenger_fixtures(s, k, s.foot if far else 0.0)
            if not far:
                s.planter(7.6, 11.4, 11.75, 12.95, W.Z)
                W.bills(k, -3.6, 12.6, 0.75, 1.2, 0.85)

        fixtures()
        s.neighbors(fixtures)
    return s.finish()
