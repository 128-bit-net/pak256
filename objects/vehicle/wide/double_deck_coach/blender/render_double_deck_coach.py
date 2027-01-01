"""Blender で描く広軌の二階建て客車（pak256_wide_double_deck_coach。#1771）の絵を書き出す（docs/blender-art.md・docs/vehicles.md の「広軌の車両」）。MIT License。

このフォルダの double_deck_coach.py（Blender の中で動くモデル）を描き、物のフォルダの double_deck_coach.png に書く。表（.yaml）は draw_wide.py が書く。引数と書き方は tools/blender/render.py の vehicle()。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/wide/double_deck_coach/blender/render_double_deck_coach.py
    python -X utf8 objects/vehicle/wide/double_deck_coach/blender/render_double_deck_coach.py sw se     # 変種を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/wide/double_deck_coach/blender/render_double_deck_coach.py --assemble   # 分けて描いた後に、途中の絵からシートだけ組む
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("double_deck_coach",)


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], work_name="wide_double_deck_coach", argv=argv)


if __name__ == "__main__":
    main()
