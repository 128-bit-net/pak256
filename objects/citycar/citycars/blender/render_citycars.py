"""Blender で描く街の車 12 種の絵を書き出す（docs/blender-art.md・docs/vehicles.md の「街の車」・#939・#1203）。MIT License。

同じフォルダの <車>.py（KEYS。1930 年ごろの 3 種は street_car.py、1960・1990・2015 年ごろの 9 種は modern_car.py の形）を 8 方向描かせ、`--out`（既定は objects/citycar/citycars/）の
<車>.png（2048x256 の RGBA。向きの順は tools/vehicles.py の DIRECTIONS）に書く。表（.yaml）は draw_citycars.py が書く。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/citycar/citycars/blender/render_citycars.py [<車> ...] [--out <フォルダ>]
車の名前を書くと、その車だけを描く（省くと全部）。
CI では流さない（CI は Blender を持たない）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import render  # noqa: E402

KEYS = ("small", "sedan", "large",
        "compact_1960", "sedan_1960", "wagon_1960",
        "hatchback_1990", "sedan_1990", "minivan_1990",
        "tall_2015", "suv_2015", "electric_2015")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cars", nargs="*", help=f"描く車（{' '.join(KEYS)}。省くと全部）")
    ap.add_argument("--blender", help="Blender の実行ファイル")
    ap.add_argument("--out", help="シートの置き場（既定は物のフォルダ）")
    a = ap.parse_args(argv)
    unknown = [c for c in a.cars if c not in KEYS]
    if unknown:
        ap.error(f"知らない車: {' '.join(unknown)}")
    extra = (["--blender", a.blender] if a.blender else []) + (["--out", a.out] if a.out else [])
    for key in a.cars or KEYS:
        render.road_vehicle(__file__, __doc__, key, argv=extra)


if __name__ == "__main__":
    main()
