"""Blender で描く気動車の付随車の世代 2（pak256_railcar_trailer_2。#713）の絵を書き出す（docs/blender-art.md・docs/vehicles.md の「線路の車両」）。MIT License。

このフォルダの railcar_trailer_2.py（Blender の中で動くモデル）を描き、物のフォルダの railcar_trailer_2.png（512 のセル・8 方向の RGBA）に書く。
表（.yaml）は draw_trains.py が書く。引数と書き方は tools/blender/render.py の vehicle()。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/rail/railcar_trailer_2/blender/render_railcar_trailer_2.py
    python -X utf8 objects/vehicle/rail/railcar_trailer_2/blender/render_railcar_trailer_2.py sw se     # 方向を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/rail/railcar_trailer_2/blender/render_railcar_trailer_2.py --assemble   # 分けて描いた後に、途中の絵からシートだけ組む
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("railcar_trailer_2",)


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], argv=argv)


if __name__ == "__main__":
    main()
