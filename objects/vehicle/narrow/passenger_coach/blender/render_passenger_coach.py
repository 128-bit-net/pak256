"""Blender で描く狭軌の客車（pak256_narrow_passenger_coach。#1742）の絵を書き出す（docs/blender-art.md・docs/vehicles.md の「狭軌の車両」）。MIT License。

このフォルダの passenger_coach.py（Blender の中で動くモデル）を描き、物のフォルダの passenger_coach.png（512 のセル・8 方向の RGBA）に書く。
表（.yaml）は draw_narrow.py が書く。引数と書き方は tools/blender/render.py の vehicle()。
途中の絵の置き場は build/blender/narrow_passenger_coach（標準軌の物と分ける）。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/narrow/passenger_coach/blender/render_passenger_coach.py
    python -X utf8 objects/vehicle/narrow/passenger_coach/blender/render_passenger_coach.py sw se     # 方向を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/narrow/passenger_coach/blender/render_passenger_coach.py --assemble   # 分けて描いた後に、途中の絵からシートだけ組む
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("passenger_coach",)


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], "narrow_passenger_coach", argv=argv)


if __name__ == "__main__":
    main()
