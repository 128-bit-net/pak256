"""跨線橋のある駅（片側ホーム。pak256_train_station_bridge_side。#1505）の Blender モデル。MIT License。

跨線橋の駅（train_station_bridge.py）の橋・柱・階段を、片側にだけホームと階段がある形で使う。向き 0〜7 はホームが手前、8〜15 は線路の奥（train_station.py と同じ）。
橋はホームの無い側の升の端（c = ±13.2m）まで通すので、隣の線路の跨線橋とつながる。ホームの無い側は、同じ緑の柱を地面から立てる（1 列。layout.py の BRIDGE_END_COLUMN_C）。土台をつなぎ、方杖で橋げたを受ける門形に組む。
奥の側の物は奥の絵、手前の側の物と橋は手前の絵に入れる。寸法は layout.py の BRIDGE_*・STAIR_*。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import train_station_bridge as BR  # noqa: E402

V, D = BR.V, BR.D
VARIANTS = V.variants(16)
CELL, ORIGIN_Y = BR.CELL, BR.ORIGIN_Y


def build(variant):
    s = V.Stop(variant)
    far = s.side_far

    def extra():
        s.map_board(-3.4, 12.7, V.Z, 0.75)
        s.planter(-10.4, -8.7, 10.9, 12.1, V.Z)

    V.roofed_platform(s, far, bridge=True, extra=None if far else extra)      # 案内の板と植え込みは手前のホームだけ（両側の跨線橋の駅と同じ。奥では屋根に隠れる）
    BR.columns(s, far)
    BR.stairs(s, far)
    BR.columns(s, not far, D.BRIDGE_END_COLUMN_C, ground=True)
    BR.deck(s, (-1,) if far else (1,), barge=True)
    return s.finish()
