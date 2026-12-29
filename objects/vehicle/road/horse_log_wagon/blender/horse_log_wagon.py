"""長物の荷馬車（pak256_horse_log_wagon）の Blender モデル（#1456）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Holz・Bretter、向きは V.DIRECTIONS）。馬は歩く姿勢。
形は tools/blender/flat_wagon_parts.py（平らな荷台の荷馬車 3 種の共有の部品）の "log"。
- 大きさと拡大は荷馬車（horse_wagon）と同じ: 実物 6.67m（馬を含む）、描く長さ 8.25m = `length` 5。
- 見分け: 荷台の両側の高い支柱 4 本ずつ（空でも立つ）。積んだ絵は丸太の俵積み（木口が見える）と、暗い帯で締めた淡い製材の束。
- 会社の色1: 荷台の縁の厚い板（左右と後ろ）。支柱・床・積み荷は木の色。
- 夜: 腰掛けの両端のランタンと、後ろの赤い灯。
"""
import vehicles as V
from flat_wagon_parts import build_wagon
from road_vehicle_parts import split_variant

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Holz", "Bretter")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)


def build(variant):
    return build_wagon("log", *split_variant(variant))
