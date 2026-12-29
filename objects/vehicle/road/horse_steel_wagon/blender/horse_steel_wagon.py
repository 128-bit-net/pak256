"""鋼材の荷馬車（pak256_horse_steel_wagon）の Blender モデル（#1456）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Stahl、向きは V.DIRECTIONS）。馬は歩く姿勢。
形は tools/blender/flat_wagon_parts.py（平らな荷台の荷馬車 3 種の共有の部品）の "steel"。
- 大きさと拡大は荷馬車（horse_wagon）と同じ: 実物 6.67m（馬を含む）、描く長さ 8.25m = `length` 5。
- 見分け: 車輪の間に落とした低い鉄の床・前の守りの枠・木の枕 3 本。積んだ絵はコイル 2 本（床の縁の内に収める）。
- 会社の色1: 床の横の梁（左右と後ろ）。床・枠は鉄の色。
- 夜: 腰掛けの両端のランタンと、後ろの赤い灯。
"""
import vehicles as V
from flat_wagon_parts import build_wagon
from road_vehicle_parts import split_variant

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Stahl")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)


def build(variant):
    return build_wagon("steel", *split_variant(variant))
