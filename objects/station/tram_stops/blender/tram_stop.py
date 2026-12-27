"""路面電車の停留所（pak256_tram_stop）の Blender モデル（#846）。MIT License。

バス停と同じ作り（奥の側の低い歩道・手前の側の低い歩道）に、屋根つきの待合 2 つ（a −9.5〜−2.9 と 2.9〜9.5。間に停留所の標識）。位置と大きさは前の絵
（tram_stops/draw_stops.py の ROOFS）と同じ。屋根は灰の折板で、縁の帯が会社の色（バス停と同じ作り）。標識は緑（バス停の赤と見分ける）。
向き 8〜15 は、同じ並びの 0〜7 で待合室が手前の側にある（奥の絵は低い歩道だけ、前の絵が待合室。parts_near。#1320）。本体は向きの 8 を「反対の側」に使う。
変種は b0〜b15（後ろ）・f0〜f15（前）・icon（道具の絵の元）と、その雪の変種（`_snow`。#1026）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import parts_near  # noqa: E402
import parts_station  # noqa: E402
from common import light_mat, mat  # noqa: E402
from parts_station import RC1, RZ0, WZ, Scene, far_walk, near_walk, shelter, sign_post  # noqa: E402,F401

LAYOUTS = 16
VARIANTS = parts_station.SN.with_snow(tuple(f"{k}{i}" for k in "bf" for i in range(LAYOUTS)) + ("icon",))
CELL = 256
ORIGIN_Y = 192

ROOFS = ((-9.504, -2.904), (2.904, 9.504))   # 屋根の沿う向きの範囲（draw_stops.py の ROOFS (0.14, 0.39)・(0.61, 0.86)）


def build(variant):
    base, snow = parts_station.SN.split(variant)
    if base != "icon" and int(base[1:]) >= 8:  # 待合室が手前の向き
        v = f"{base[0]}{int(base[1:]) - 8}" + (parts_station.SN.SUFFIX if snow else "")
        return parts_near.far_walk_only(v) if base[0] == "b" else parts_near.tram_near(v)
    s = Scene(variant)
    M = s.M
    if s.layer == "f":
        near_walk(s)
        return s.P
    far_walk(s)
    for a0, a1 in ROOFS:
        shelter(s, a0, a1, post_inset=0.53)
        # 上屋の灯り（#1359。バス停と同じ灯を、待合室ごとに 1 つ）。屋根の道路の側の軒の下に下げ、下の歩道に光を落とす
        mid = (a0 + a1) / 2
        s.B(mid - 0.45, mid + 0.45, RC1 - 0.12, RC1 + 0.02, RZ0 - 0.32, RZ0 - 0.14, light_mat(mat("lamp", (0.72, 0.69, 0.58), rough=0.5), "lamp"), name="lamphead")
        s.glow(mid, -9.5, WZ)
    sign_post(s, 0.1, RC1, WZ, M["green"], M["white"])
    return s.P
