"""Blender で描く客車（pak256_passenger_coach）の絵を書き出す（#761。docs/blender-art.md）。MIT License。

このフォルダの passenger_coach.py（Blender の中で動くモデル）を描き、物のフォルダの passenger_coach.png（512 のセル・8 方向の RGBA）に書く。
表（.yaml）は描く道具（Pillow）が書く。引数と書き方は tools/blender/render.py の vehicle()。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/vehicle/rail/passenger_coach/blender/render_passenger_coach.py
    python -X utf8 objects/vehicle/rail/passenger_coach/blender/render_passenger_coach.py sw se     # 方向を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/rail/passenger_coach/blender/render_passenger_coach.py --out <場所>   # 物のフォルダでなく別の場所に書く（見本）
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("passenger_coach",)


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], argv=argv)


if __name__ == "__main__":
    main()
