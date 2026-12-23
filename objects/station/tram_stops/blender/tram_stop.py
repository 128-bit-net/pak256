"""路面電車の停留所（pak256_tram_stop）の Blender モデル（#846）。MIT License。

バス停と同じ作り（奥の側の低い歩道・手前の側の低い歩道）に、屋根つきの待合 2 つ（a −9.5〜−2.9 と 2.9〜9.5。間に停留所の標識）。位置と大きさは前の絵
（tram_stops/draw_stops.py の ROOFS）と同じ。屋根は灰の折板で、縁の帯が会社の色（バス停と同じ作り）。標識は緑（バス停の赤と見分ける）。
変種は parts_station.VARIANTS と、その雪の変種（`_snow`。#1026）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import parts_station  # noqa: E402
from parts_station import RC1, WZ, Scene, far_walk, near_walk, shelter, sign_post  # noqa: E402,F401

parts_station.ICON_PAINT = (0.045, 0.22, 0.106)   # 道具の絵の屋根は元の緑（前の絵の ROOF_TRAM (62, 128, 92)）

VARIANTS = parts_station.SN.with_snow(parts_station.VARIANTS)
CELL = 256
ORIGIN_Y = 192

ROOFS = ((-9.504, -2.904), (2.904, 9.504))   # 屋根の沿う向きの範囲（draw_stops.py の ROOFS (0.14, 0.39)・(0.61, 0.86)）


def build(variant):
    s = Scene(variant)
    M = s.M
    if s.layer == "f":
        near_walk(s)
        return s.P
    far_walk(s)
    for a0, a1 in ROOFS:
        shelter(s, a0, a1, post_inset=0.53, rib_gap=0.9)
    sign_post(s, 0.1, RC1, WZ, M["green"], M["white"])
    return s.P
