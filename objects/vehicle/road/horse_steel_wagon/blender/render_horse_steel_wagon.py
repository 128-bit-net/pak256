"""Blender で描く鋼材の荷馬車（pak256_horse_steel_wagon）の絵を書き出す（docs/blender-art.md・docs/vehicles.md。#1456）。MIT License。

同じフォルダの horse_steel_wagon.py（Blender の中で動くモデル）を 2 行（空・鋼材）× 8 方向描かせ、`--out`（既定は
objects/vehicle/road/horse_steel_wagon/）の horse_steel_wagon.png（2048x512 の RGBA。向きの順は tools/vehicles.py の DIRECTIONS）に書く。
表（horse_steel_wagon.yaml）は objects/vehicle/road/draw_vehicles.py が書く（このスクリプトは書かない）。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/vehicle/road/horse_steel_wagon/blender/render_horse_steel_wagon.py [--out <フォルダ>] [変種 ...]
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
    render.road_vehicle(__file__, __doc__, "horse_steel_wagon", ROWS, argv=argv)


if __name__ == "__main__":
    main()
