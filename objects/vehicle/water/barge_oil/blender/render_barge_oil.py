"""Blender で描く油槽はしけ（pak256_barge_oil）の絵を書き出す（docs/blender-art.md・#1277）。MIT License。

このフォルダの barge_oil.py（Blender の中で動くモデル）を 2 行（空・石油とガソリン）× 8 方向描かせ、物のフォルダの barge_oil.png
（512 のセル。4096x1024 の RGBA。0 行 = 空、1 行から = 積んだ絵（freightimage））に書く。
表（.yaml）は ../../draw_ships.py が書く。引数と書き方は tools/blender/render.py の vehicle()（cell・rows を渡す）。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/water/barge_oil/blender/render_barge_oil.py
    python -X utf8 objects/vehicle/water/barge_oil/blender/render_barge_oil.py empty_sw Oel_sw   # 変種を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/water/barge_oil/blender/render_barge_oil.py --out build/barge_oil   # 別の場所へ書く
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("barge_oil",)
CELL = 512
ROWS = ("empty", "Oel")   # モデルの ROWS と同じ


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], "water_barge_oil", argv=argv, cell=CELL, rows=ROWS)


if __name__ == "__main__":
    main()
