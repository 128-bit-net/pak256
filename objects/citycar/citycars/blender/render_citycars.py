"""Blender で描く街の車 3 種の絵を書き出す（docs/blender-art.md・docs/vehicles.md の「街の車」・#939）。MIT License。

同じフォルダの small.py・sedan.py・large.py を 8 方向描かせ、`--out`（既定は objects/citycar/citycars/）の
<車>.png（2048x256 の RGBA。向きの順は tools/vehicles.py の DIRECTIONS）に書く。表（.yaml）は draw_citycars.py が書く。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/citycar/citycars/blender/render_citycars.py [--out <フォルダ>]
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

KEYS = ("small", "sedan", "large")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル")
    ap.add_argument("--out", help="シートの置き場（既定は物のフォルダ）")
    a = ap.parse_args(argv)
    extra = (["--blender", a.blender] if a.blender else []) + (["--out", a.out] if a.out else [])
    for key in KEYS:
        render.road_vehicle(__file__, __doc__, key, argv=extra)


if __name__ == "__main__":
    main()
