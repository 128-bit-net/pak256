"""Blender で描く中型後部エンジンジェット旅客機（MD-90 級。pak256_airliner_md90）の絵を書き出す（docs/blender-art.md・#767）。MIT License。

このフォルダの airliner_md90.py（Blender の中で動くモデル）を描き、物のフォルダの airliner_md90.png（512 のセル・8 方向の RGBA）に書く。
表（.yaml）は ../../draw_aircraft.py が書く。引数と書き方は tools/blender/render.py の vehicle()。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/air/airliner_md90/blender/render_airliner_md90.py
    python -X utf8 objects/vehicle/air/airliner_md90/blender/render_airliner_md90.py sw se     # 方向を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/air/airliner_md90/blender/render_airliner_md90.py --out build/airliner_md90   # 別の場所へ書く
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("airliner_md90",)


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], "air_airliner_md90", argv=argv)


if __name__ == "__main__":
    main()
