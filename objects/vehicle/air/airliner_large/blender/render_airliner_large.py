"""Blender で描く大型旅客機（777-300ER 級。pak256_airliner_large）の絵を書き出す（docs/blender-art.md・#767）。MIT License。

このフォルダの airliner_large.py（Blender の中で動くモデル）を描き、物のフォルダの airliner_large.png（1024 のセル・8 方向の RGBA）に書く。
表（.yaml）は ../../draw_aircraft.py が書く。引数と書き方は tools/blender/render.py の vehicle()。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/air/airliner_large/blender/render_airliner_large.py
    python -X utf8 objects/vehicle/air/airliner_large/blender/render_airliner_large.py sw se     # 方向を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/air/airliner_large/blender/render_airliner_large.py --out build/airliner_large   # 別の場所へ書く
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("airliner_large",)


def main(argv=None):
    # 1024 のセル（大型機。位置合わせ -384,-384）。3 倍の絵は 3072px で、8 方向を 1 回の Blender で描くと 600 秒を超えうるので、待つ時間も延ばす
    render.vehicle(__file__, __doc__, KEYS[0], "air_airliner_large", argv=argv, cell=1024, timeout=3600)


if __name__ == "__main__":
    main()
