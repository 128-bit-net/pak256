"""Blender で描くコンテナ船（pak256_container_ship）の絵を書き出す（docs/blender-art.md・#1813）。MIT License。

このフォルダの container_ship.py（Blender の中で動くモデル）を 2 行（空・コンテナ）× 8 方向 描かせ、物のフォルダの container_ship.png（512 のセルの RGBA）に書く。
引数と書き方は tools/blender/render.py の vehicle()（cell・rows を渡す）。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/vehicle/water/container_ship/blender/render_container_ship.py
    python -X utf8 objects/vehicle/water/container_ship/blender/render_container_ship.py empty_sw   # 変種を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/water/container_ship/blender/render_container_ship.py --out build/container_ship   # 別の場所へ書く
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("container_ship",)
CELL = 512
ROWS = ("empty", "Moebel")   # モデルの ROWS と同じ


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], "water_container_ship", argv=argv, cell=CELL, rows=ROWS)


if __name__ == "__main__":
    main()
