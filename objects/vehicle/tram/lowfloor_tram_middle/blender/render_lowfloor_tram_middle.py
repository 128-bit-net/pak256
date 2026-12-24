"""Blender で描く低床の路面電車（中の車体）（pak256_lowfloor_tram_middle。#1089）の絵を書き出す（docs/blender-art.md・docs/vehicles.md）。MIT License。

このフォルダの lowfloor_tram_middle.py（Blender の中で動くモデル）を描き、物のフォルダの lowfloor_tram_middle.png（256 のセル・8 方向の RGBA）に書く。
表（.yaml）は draw_tram.py が書く。引数と書き方は tools/blender/render.py の vehicle()。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/tram/lowfloor_tram_middle/blender/render_lowfloor_tram_middle.py
    python -X utf8 objects/vehicle/tram/lowfloor_tram_middle/blender/render_lowfloor_tram_middle.py sw se     # 方向を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/tram/lowfloor_tram_middle/blender/render_lowfloor_tram_middle.py --assemble   # 分けて描いた後に、途中の絵からシートだけ組む
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("lowfloor_tram_middle",)


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], work_name="tram_lowfloor_tram_middle", argv=argv, cell=256)


if __name__ == "__main__":
    main()
