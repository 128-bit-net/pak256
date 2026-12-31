"""Blender で描く狭軌の混載貨車（pak256_narrow_mixed_wagon。#762）の絵を書き出す（docs/blender-art.md・docs/vehicles.md）。MIT License。

このフォルダの mixed_wagon.py（Blender の中で動くモデル）を 3 行（空・Moebel・canned_food）× 8 方向描き、物のフォルダの mixed_wagon.png
（512 のセル・8 方向 × 3 行の RGBA）に書く。表（.yaml）は draw_narrow.py が書く。引数と書き方は tools/blender/render.py の vehicle()。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/narrow/mixed_wagon/blender/render_mixed_wagon.py
    python -X utf8 objects/vehicle/narrow/mixed_wagon/blender/render_mixed_wagon.py empty_sw Moebel_sw   # 変種を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/narrow/mixed_wagon/blender/render_mixed_wagon.py --assemble   # 分けて描いた後に、途中の絵からシートだけ組む
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("mixed_wagon",)
ROWS = ("empty", "Moebel", "canned_food")


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], work_name="narrow_mixed_wagon", argv=argv, rows=ROWS)


if __name__ == "__main__":
    main()
