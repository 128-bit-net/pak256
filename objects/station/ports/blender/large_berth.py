"""大型船の船着き場（pak256_large_berth。1 升・16 通り）の Blender モデル（#849）。MIT License。

形・高さ・向きは#849 の前の数式の絵と同じ（layout.py の berth_edges、床の作りは deck.py）。上屋は置かない（判断 347〜353）ので会社の色は案 A
（船が着く辺の縁の帯 = 色1、係船柱の頭 = 色2。ユーザーの決定、2026-12-22）。変種は向きの番号（0〜15）と、道具の絵の元の icon（向き 15）。雪の変種は `_snow` を足した名前（#1026）。
床の排水溝は、このファイルで足す（#1244）。突堤（large_jetty.py）と共有する deck.py は変えない。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import bpy  # noqa: E402
from common import mat  # noqa: E402
from deck import TOP, T, deck_tile, ends, sbox  # noqa: E402
from layout import berth_edges  # noqa: E402
from parts_port import SN, materials  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = SN.with_snow(tuple(str(i) for i in range(16)) + ("icon",))


def build(variant):
    variant, on = SN.split(variant)
    P = bpy.data.objects.new("berth", None)
    bpy.context.scene.collection.objects.link(P)
    edges, land = berth_edges(15 if variant == "icon" else int(variant))
    deck_tile(P, materials(), edges, land, snow=on)
    drain(P, edges)
    return P


def drain(P, edges):
    """黄色い線の内側の排水溝 1 本（幅 0.42m ≒ 2px。床の色の 0.75 倍）。油染みは、並べると点の列に見えるので描かない。"""
    side = next(s for s, kind in edges.items() if kind == "berth")
    lo, hi = (0.05 if edges[e] == "open" else 0.0 for e in ends(side))      # 隣の無い脇は、縁の帯の手前まで。続く脇は隣とつなぐ
    m = mat("deck_drain", (0.30, 0.295, 0.275), rough=0.95, spec=0.1)
    sbox(P, side, 0.190, 0.190 + 0.42 / T, lo, 1 - hi, TOP + 0.001, TOP + 0.022, m, "drain")
