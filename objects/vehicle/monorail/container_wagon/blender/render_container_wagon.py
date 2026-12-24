"""Blender で描くモノレールのコンテナの貨車（#1114）の絵を書き出す（docs/blender-art.md）。MIT License。

このフォルダの container_wagon.py（Blender の中で動くモデル）を描き、物のフォルダの container_wagon.png（256 のセル・8 方向 × 2 行（0 行 = 空、1 行 = 積んだ絵）の RGBA）に書く。
表（.yaml）は書かない（#1080）。引数と書き方は tools/blender/render.py の vehicle()。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/monorail/container_wagon/blender/render_container_wagon.py
    python -X utf8 objects/vehicle/monorail/container_wagon/blender/render_container_wagon.py empty_sw Moebel_sw   # 変種を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/monorail/container_wagon/blender/render_container_wagon.py --assemble   # 分けて描いた後に、途中の絵からシートだけ組む
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("container_wagon",)
ROWS = ("empty", "Moebel")


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], work_name="monorail_container_wagon", argv=argv, cell=256, rows=ROWS)


if __name__ == "__main__":
    main()
