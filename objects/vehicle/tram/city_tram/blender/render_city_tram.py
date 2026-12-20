"""Blender で描く市電（pak256_city_tram。#764）の絵を書き出す（docs/blender-art.md・docs/vehicles.md の「路面電車」）。MIT License。

このフォルダの city_tram.py（Blender の中で動くモデル）を描き、物のフォルダの city_tram.png（256 のセル・8 方向の RGBA。2048x256）に
書く。表（.yaml）は objects/vehicle/tram/draw_tram.py が書く。引数と書き方は tools/blender/render.py の vehicle()。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/tram/city_tram/blender/render_city_tram.py
    python -X utf8 objects/vehicle/tram/city_tram/blender/render_city_tram.py sw se     # 方向を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/tram/city_tram/blender/render_city_tram.py --assemble   # 分けて描いた後に、途中の絵からシートだけ組む
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("city_tram",)


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], work_name="tram_city_tram", argv=argv, cell=256)


if __name__ == "__main__":
    main()
