"""Blender で描くプロペラの旅客機（Constellation 級。pak256_airliner_constellation）の絵を書き出す（docs/blender-art.md・#766）。MIT License。

このフォルダの airliner_constellation.py（Blender の中で動くモデル）を描き、物のフォルダの airliner_constellation.png（512 のセル・8 方向の RGBA）に書く。
表（.yaml）は ../../draw_aircraft.py が書く。引数と書き方は tools/blender/render.py の vehicle()。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/air/airliner_constellation/blender/render_airliner_constellation.py
    python -X utf8 objects/vehicle/air/airliner_constellation/blender/render_airliner_constellation.py sw se     # 方向を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/air/airliner_constellation/blender/render_airliner_constellation.py --out build/airliner_constellation   # 別の場所へ書く
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("airliner_constellation",)


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], "air_airliner_constellation", argv=argv)


if __name__ == "__main__":
    main()
