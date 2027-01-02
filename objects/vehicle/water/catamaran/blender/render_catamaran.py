"""Blender で描く高速の双胴の旅客船（pak256_ship_catamaran）の絵を書き出す（docs/blender-art.md・#1813）。MIT License。

このフォルダの catamaran.py（Blender の中で動くモデル）を 8 方向 描かせ、物のフォルダの catamaran.png（512 のセルの RGBA）に書く。
引数と書き方は tools/blender/render.py の vehicle()（cell・rows を渡す）。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/vehicle/water/catamaran/blender/render_catamaran.py
    python -X utf8 objects/vehicle/water/catamaran/blender/render_catamaran.py sw   # 変種を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/water/catamaran/blender/render_catamaran.py --out build/catamaran   # 別の場所へ書く
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("catamaran",)
CELL = 512
ROWS = None   # 空の 1 行だけ


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], "water_catamaran", argv=argv, cell=CELL, rows=ROWS)


if __name__ == "__main__":
    main()
