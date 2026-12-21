"""Blender で描く大型フェリー（pak256_large_ferry）の絵を書き出す（docs/blender-art.md・#765）。MIT License。

このフォルダの large_ferry.py（Blender の中で動くモデル）を 8 方向描かせ、物のフォルダの large_ferry.png
（768 のセル。6144x768 の RGBA）に書く。表（.yaml）は ../../draw_ships.py が書く。
引数と書き方は tools/blender/render.py の vehicle()（cell を渡す）。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/water/large_ferry/blender/render_large_ferry.py
    python -X utf8 objects/vehicle/water/large_ferry/blender/render_large_ferry.py sw se     # 方向を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/water/large_ferry/blender/render_large_ferry.py --out build/large_ferry   # 別の場所へ書く
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("large_ferry",)
CELL = 768   # モデルの CELL と同じ（大型船。draw_ships の cell）


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], "water_large_ferry", argv=argv, cell=CELL)


if __name__ == "__main__":
    main()
