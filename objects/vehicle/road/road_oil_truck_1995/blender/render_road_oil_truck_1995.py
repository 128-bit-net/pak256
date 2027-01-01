"""Blender で描くタンクローリー 2 形（pak256_road_oil_truck_1995）の絵を書き出す（docs/blender-art.md・docs/vehicles.md。#1775）。MIT License。

同じフォルダの road_oil_truck_1995.py（Blender の中で動くモデル）を 2 行（空・Oel）× 8 方向描かせ、`--out`（既定は objects/vehicle/road/road_oil_truck_1995/）の
road_oil_truck_1995.png（2048x512 の RGBA。向きの順は tools/vehicles.py の DIRECTIONS）に書く。表（road_oil_truck_1995.yaml）は
objects/vehicle/road/draw_vehicles.py が書く（このスクリプトは書かない）。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/vehicle/road/road_oil_truck_1995/blender/render_road_oil_truck_1995.py [--out <フォルダ>] [変種 ...]
CI では流さない（CI は Blender を持たない）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import render  # noqa: E402
from PIL import Image  # noqa: E402


ROWS = ("empty", "Oel")


def main(argv=None):
    render.road_vehicle(__file__, __doc__, "road_oil_truck_1995", ROWS, argv=argv)
    copy_empty_row(sys.argv[1:] if argv is None else argv)


def copy_empty_row(argv):
    """タンクの中は見えないので、積んだ行は空の行の写しにする（描画のむらで 2 行の画素がわずかに違わないように）。"""
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("variants", nargs="*")
    ap.add_argument("--out", default=os.path.dirname(HERE))
    ap.add_argument("--assemble", action="store_true")
    a, _ = ap.parse_known_args(argv)
    if a.variants:
        return
    path = os.path.join(a.out, "road_oil_truck_1995.png")
    with Image.open(path) as f:
        sheet = f.convert("RGBA")
    sheet.paste(sheet.crop((0, 0, sheet.width, 256)), (0, 256))
    sheet.save(path, optimize=True)


if __name__ == "__main__":
    main()
