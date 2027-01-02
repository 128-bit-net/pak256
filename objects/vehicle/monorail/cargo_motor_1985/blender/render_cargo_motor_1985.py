"""Blender で描くモノレールの貨物の動力車の 2 代目（1985 年。#1808）の絵を書き出す（docs/blender-art.md）。MIT License。

このフォルダの cargo_motor_1985.py（Blender の中で動くモデル）を描き、物のフォルダの cargo_motor_1985.png（256 のセル・8 方向の RGBA）に書く。
引数と書き方は tools/blender/render.py の vehicle()。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/vehicle/monorail/cargo_motor_1985/blender/render_cargo_motor_1985.py
    python -X utf8 objects/vehicle/monorail/cargo_motor_1985/blender/render_cargo_motor_1985.py sw se     # 方向を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/monorail/cargo_motor_1985/blender/render_cargo_motor_1985.py --assemble   # 分けて描いた後に、途中の絵からシートだけ組む
CI では流さない（CI は Blender を持たない）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "tools", "blender"))
import render  # noqa: E402

KEYS = ("cargo_motor_1985",)


def main(argv=None):
    render.vehicle(__file__, __doc__, KEYS[0], "monorail_cargo_motor_1985", argv=argv, cell=256)


if __name__ == "__main__":
    main()
