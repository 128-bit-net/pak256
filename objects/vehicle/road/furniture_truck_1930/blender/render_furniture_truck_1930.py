"""Blender で描くボンネット型の混載用のトラック（pak256_furniture_truck_1930）の絵を書き出す（docs/blender-art.md・docs/vehicles.md。#1290）。MIT License。

同じフォルダの furniture_truck_1930.py（Blender の中で動くモデル）を 3 行（空・Moebel・canned_food）× 8 方向描かせ、`--out`（既定は
objects/vehicle/road/furniture_truck_1930/）の furniture_truck_1930.png（2048x512 の RGBA。向きの順は tools/vehicles.py の DIRECTIONS）に書く。
表（furniture_truck_1930.yaml）は objects/vehicle/road/draw_vehicles.py が書く（このスクリプトは書かない）。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/vehicle/road/furniture_truck_1930/blender/render_furniture_truck_1930.py [--out <フォルダ>] [変種 ...]
CI では流さない（CI は Blender を持たない）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import render  # noqa: E402

ROWS = ("empty", "Moebel", "canned_food")


def main(argv=None):
    render.road_vehicle(__file__, __doc__, "furniture_truck_1930", ROWS, argv=argv)


if __name__ == "__main__":
    main()
