"""Blender で描く標準軌のコンテナ貨車（#1791。1985 年）の絵を書き出す（docs/blender-art.md・docs/vehicles.md）。MIT License。

このフォルダの container_wagon.py（Blender の中で動くモデル）を描く。引数と書き方は tools/blender/render.py の vehicle()。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/vehicle/rail/container_wagon/blender/render_container_wagon.py Moebel_sw empty_se   # 変種を絞った試し（PNG は書かない）
CI では流さない（CI は Blender を持たない）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("container_wagon",)
ROWS = ("empty", "Moebel", "canned_food")


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], argv=argv, rows=ROWS)


if __name__ == "__main__":
    main()
