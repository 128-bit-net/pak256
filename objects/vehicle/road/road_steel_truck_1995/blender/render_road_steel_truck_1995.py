"""Blender で描く pak256_road_steel_truck_1995 の絵を書き出す（docs/blender-art.md・docs/vehicles.md。#1775）。MIT License。

同じフォルダの road_steel_truck_1995.py（Blender の中で動くモデル）を行（empty・Stahl）× 8 方向描かせ、`--out`（既定は
objects/vehicle/road/road_steel_truck_1995/）の road_steel_truck_1995.png（向きの順は tools/vehicles.py の DIRECTIONS の 256px のセル）に書く。
表（road_steel_truck_1995.yaml）は objects/vehicle/road/draw_vehicles.py が書く（このスクリプトは書かない）。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/vehicle/road/road_steel_truck_1995/blender/render_road_steel_truck_1995.py [--out <フォルダ>] [変種 ...]
CI では流さない（CI は Blender を持たない）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import render  # noqa: E402

ROWS = ("empty", "Stahl")


def main(argv=None):
    render.road_vehicle(__file__, __doc__, "road_steel_truck_1995", ROWS, argv=argv)


if __name__ == "__main__":
    main()
