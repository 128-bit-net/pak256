"""Blender で描く小型の旅客飛行船（pak256_airship）の絵を書き出す（docs/blender-art.md・#1713）。MIT License。

このフォルダの airship.py（Blender の中で動くモデル）を描き、灰色と布の色の段をそろえて、物のフォルダの airship.png（512 のセル・8 方向の RGBA）に書く。
表（.yaml）はこのスクリプトは書かない。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/air/airship/blender/render_airship.py
    python -X utf8 objects/vehicle/air/airship/blender/render_airship.py sw se     # 方向を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/air/airship/blender/render_airship.py --out build/airship   # 別の場所へ書く
    python -X utf8 objects/vehicle/air/airship/blender/render_airship.py --assemble   # 描かずに、途中の絵から組む
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import lta_post  # noqa: E402

if __name__ == "__main__":
    lta_post.main(os.path.join(HERE, "airship.py"), __doc__)
