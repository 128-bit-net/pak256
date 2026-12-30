"""Blender で描くモノレールの石炭のホッパー車（#1174）の絵を書き出す（docs/blender-art.md）。MIT License。

このフォルダの hopper_wagon.py（Blender の中で動くモデル）を描き、物のフォルダの hopper_wagon.png（256 のセル・8 方向 × 4 行（0 行 = 空、1 行 = 石炭、2 行 = 鉄鉱石、3 行 = 穀物）の RGBA）に書く。
表（.yaml）は書かない（#1080）。引数と書き方は tools/blender/render.py の vehicle()。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/monorail/hopper_wagon/blender/render_hopper_wagon.py
    python -X utf8 objects/vehicle/monorail/hopper_wagon/blender/render_hopper_wagon.py empty_sw Kohle_sw   # 変種を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/monorail/hopper_wagon/blender/render_hopper_wagon.py --assemble   # 分けて描いた後に、途中の絵からシートだけ組む
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("hopper_wagon",)
ROWS = ("empty", "Kohle", "Eisenerz", "grain")


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], work_name="monorail_hopper_wagon", argv=argv, cell=256, rows=ROWS)


if __name__ == "__main__":
    main()
