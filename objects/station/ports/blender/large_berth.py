"""大型船の船着き場（pak256_large_berth。1 升・16 通り）の Blender モデル（#849）。MIT License。

形・高さ・向きは#849 の前の数式の絵と同じ（layout.py の berth_edges、床の作りは deck.py）。上屋は置かない（判断 347〜353）ので会社の色は案 A
（船が着く辺の縁の帯 = 色1、係船柱の頭 = 色2。ユーザーの決定、2026-12-22）。変種は向きの番号（0〜15）と、道具の絵の元の icon（向き 15。会社の色にしない）。雪の変種は `_snow` を足した名前（#1026）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import bpy  # noqa: E402
from deck import deck_tile  # noqa: E402
from layout import berth_edges  # noqa: E402
from parts_port import SN, materials, set_player  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = SN.with_snow(tuple(str(i) for i in range(16)) + ("icon",))


def build(variant):
    variant, on = SN.split(variant)
    P = bpy.data.objects.new("berth", None)
    bpy.context.scene.collection.objects.link(P)
    set_player(variant != "icon")
    edges, land = berth_edges(15 if variant == "icon" else int(variant))
    deck_tile(P, materials(), edges, land, snow=on)
    return P
