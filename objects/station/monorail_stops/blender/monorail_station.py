"""地上のモノレールの駅（pak256_monorail_station）の Blender モデル（#848）。MIT License。

柱（a 3 か所 × c 2 列）の上の、高さ 2.4m のホーム（中心から 3.17〜12.14m）と、標準軌の旅客駅と同じ作りの、隣のマスとつながる屋根（#850）・ベンチ・風よけ・時計・駅名の板・街灯。
会社の色（案 B）: 屋根の縁の帯 = 色1、駅名の板の面 = 色2。文字・時計・灯りは会社の色にしない。
手前の向きの後ろの絵は、線路の側の柱だけ（車両の下に描く）。ホームから上と外の側の柱は前の絵。
変種は parts_rail.VARIANTS。寸法は ../layout.py。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts_monorail as P  # noqa: E402

D = P.D
VARIANTS = P.R.SN.with_snow(P.R.VARIANTS)
CELL = 256
ORIGIN_Y = 192


def build(variant):
    s = P.scene(variant)
    inner, outer = D.COLUMN_C
    s.back()
    for a in D.COLUMN_A:
        P.column(s, a, *inner)
    s.front()
    for a in D.COLUMN_A:
        P.column(s, a, *outer)
        P.cap_beam(s, a, inner[0] - 0.1, outer[1] + 0.1, D.COLUMN_HALF + 0.1)
    P.deck(s)
    P.furniture(s)
    return s.finish()
