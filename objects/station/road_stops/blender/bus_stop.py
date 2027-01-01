"""バス停（pak256_bus_stop）の Blender モデル（#846）。MIT License。

道路の奥の側（c < 0）に、低い歩道（高さ 0.15m、タイルの端〜車道の縁石の線（中心から 9.0m））と屋根つきの待合（屋根の下 2.6m、c は −12.7〜−9.7m、沿う向きに
±5.3m）。手前の側（c > 0）には何も置かない（#1697）。大きさと位置は前の絵（draw_stops.py の bus_back・near_walk）と同じ。
屋根は線路の駅と同じ灰の折板で、縁の帯が会社の色1（parts_station.player_roof）。
停留所の標識の赤は色に意味があるので会社の色にしない（例外）。
向き 8〜15 は、同じ並びの 0〜7 で待合室が手前の側にある（奥の絵は空、前の絵が待合室。parts_near。#1319・#1697）。本体は向きの 8 を「反対の側」に使う。
変種は b0〜b15（後ろ）・f0〜f15（前）・icon（道具の絵の元）と、その雪の変種（`_snow`。#1026）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import parts_near  # noqa: E402
import parts_station  # noqa: E402
from common import light_mat, mat  # noqa: E402
from parts_station import (FAR0, RC1, RZ0, WZ, Scene, far_walk, shelter, sign_post)  # noqa: E402,F401

LAYOUTS = 16
VARIANTS = parts_station.SN.with_snow(tuple(f"{k}{i}" for k in "bf" for i in range(LAYOUTS)) + ("icon",))
CELL = 256
ORIGIN_Y = 192

RA = 5.3                       # 屋根の沿う向きの半長


def build(variant):
    base, snow = parts_station.SN.split(variant)
    if base != "icon" and int(base[1:]) >= 8:  # 待合室が手前の向き
        v = f"{base[0]}{int(base[1:]) - 8}" + (parts_station.SN.SUFFIX if snow else "")
        if base[0] == "b":
            return Scene(v).P  # 反対の側には何も置かない（#1697）
        return parts_near.bus_near(v)
    s = Scene(variant)
    M = s.M
    if s.layer == "f":
        return s.P
    far_walk(s)
    shelter(s, -RA, RA, post_inset=1.1)
    # 上屋の灯り（#1288）。屋根の道路の側の軒の下に下げ、下の歩道に光を落とす（屋根の下の中ほどは屋根に隠れて見えない）
    for a in (-2.2, 2.2):
        s.B(a - 0.45, a + 0.45, RC1 - 0.12, RC1 + 0.02, RZ0 - 0.32, RZ0 - 0.14, light_mat(mat("lamp", (0.72, 0.69, 0.58), rough=0.5), "lamp"), name="lamphead")
    s.glow(0.0, -9.5, WZ)
    s.B(6.4, 6.9, RC1 - 0.4, RC1 - 0.05, WZ, WZ + 0.9, M["steel_lt"], bevel=0.03, name="bin")   # ごみ箱（屋根の外。縁石の外 c < −9.0 に収める）
    s.cap(6.4, 6.9, RC1 - 0.4, RC1 - 0.05, WZ + 0.9)
    # 時刻表の板は、屋根の外の柱に立てる（影に入らない）。停留所の標識（赤）はその手前
    ta = -RA - 1.6
    s.B(ta - 0.05, ta + 0.05, RC1 - 0.3, RC1 - 0.2, WZ, WZ + 2.2, M["steel"], name="ttpost")
    s.B(ta - 0.05, ta + 0.05, RC1 - 1.3, RC1 - 0.2, WZ + 1.0, WZ + 2.1, M["white"], name="timetable")
    sign_post(s, -RA - 3.4, RC1, WZ, M["red"], M["white"])
    return s.P
