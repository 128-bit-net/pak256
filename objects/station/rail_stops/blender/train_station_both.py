"""両側にホームのある駅（pak256_train_station_both。#1086）の Blender モデル。MIT License。

手前も奥も、片側の駅と同じホームと屋根（layout.ROOF_C）。隣が片側の駅でも、屋根がひと続きになる（#1160）。手前には植え込みと案内の板を足す。
向きは片側の駅の 0〜7。変種は parts_variants.variants。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_variants as V  # noqa: E402

VARIANTS = V.variants(8)
CELL, ORIGIN_Y = 256, 192


def build(variant):
    s = V.Stop(variant)

    def extra():
        s.planter(7.6, 11.4, 11.75, 12.95, V.Z)
        s.map_board(-3.6, 12.6, V.Z)

    V.roofed_platform(s, True)
    V.roofed_platform(s, False, extra=extra)
    return s.finish()
