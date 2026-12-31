"""雑貨の荷馬車（pak256_horse_goods_wagon）の Blender モデル（#1456）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Moebel・canned_food、向きは V.DIRECTIONS）。馬は歩く姿勢。
形は tools/blender/flat_wagon_parts.py（平らな荷台の荷馬車 3 種の共有の部品）の "goods"。
- 大きさと拡大は荷馬車（horse_wagon）と同じ: 実物 6.67m（馬を含む）、描く長さ 8.25m = `length` 5。
- 見分け: 低い柵（柱と横木 1 本）と明るい板の床。石炭の荷馬車（深い箱）と違い、柵のすき間から床が見える。積んだ絵は木箱・布の包み・袋・たる。
- 会社の色1: 荷台の縁の厚い板（左右と後ろ）。柵・床・積み荷は木の色。
- 夜: 腰掛けの両端のランタンと、後ろの赤い灯。
"""
import vehicles as V
from flat_wagon_parts import build_wagon
from road_vehicle_parts import split_variant

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Moebel", "canned_food")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)


def build(variant):
    return build_wagon("goods", *split_variant(variant))
