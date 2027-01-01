"""Blender で描く郵便バン 2 形（pak256_post_truck_2）の絵を書き出す（docs/blender-art.md・docs/vehicles.md。#1775）。MIT License。

同じフォルダの post_truck_2.py（Blender の中で動くモデル）を 8 方向描かせ、`--out`（既定は
objects/vehicle/road/post_truck_2/）の post_truck_2.png（2048x256 の RGBA。向きの順は tools/vehicles.py の DIRECTIONS）に書く。
表（post_truck_2.yaml）は objects/vehicle/road/draw_vehicles.py が書く（このスクリプトは書かない）。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/vehicle/road/post_truck_2/blender/render_post_truck_2.py [--out <フォルダ>] [変種 ...]
CI では流さない（CI は Blender を持たない）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import render  # noqa: E402

ROWS = None  # 積み荷の絵は無い（1 行）


def main(argv=None):
    render.road_vehicle(__file__, __doc__, "post_truck_2", ROWS, argv=argv)


if __name__ == "__main__":
    main()
