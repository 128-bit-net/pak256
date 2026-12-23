"""大型船の突堤（pak256_large_jetty。1×5・4 通り）の Blender モデル（#849）。MIT License。

升ごとの床と壁（layout.py の jetty_edges、deck.py）。坂の升が 0 番目、先端が 4 番目。2・4 番目の升の中心に照明の柱。
上屋は置かないので会社の色は案 A（船が着く辺の縁の帯 = 色1、係船柱の頭 = 色2）。変種は `<向き>_<升>` と、道具の絵の元の `icon_<升>`（向き 0。会社の色にしない）。雪の変種は `<向き>_<升>_snow`（#1026）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import bpy  # noqa: E402
from deck import deck_tile  # noqa: E402
from layout import JETTY_TILES, WATER_DIRS, jetty_edges  # noqa: E402
from parts_port import SN, materials, set_player  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = SN.with_snow(tuple(f"{i}_{k}" for i in range(4) for k in range(JETTY_TILES)) + tuple(f"icon_{k}" for k in range(JETTY_TILES)))


def build(variant):
    variant, on = SN.split(variant)
    set_player(not variant.startswith("icon"))
    head, k = variant.split("_")
    layout, k = (0 if head == "icon" else int(head)), int(k)
    P = bpy.data.objects.new("jetty", None)
    bpy.context.scene.collection.objects.link(P)
    edges, land = jetty_edges(layout, k)
    ridge = (WATER_DIRS[layout], k) if k else None   # 真ん中に寄せた雪の山（坂の升は空ける）
    deck_tile(P, materials(), edges, land, lamp=k in (2, 4), snow=on, ridge=ridge)
    return P
