"""建てた直後の工事中の敷地（objects/gui/blender/construction_site.png）を Blender で描く（docs/gui.md の「升に敷く絵」）。MIT License。

このフォルダの construction.py（モデル）を描かせて縮め、菱形の中は地面の絵、菱形の外は柵などの物だけの絵にする
（隣の升とのすき間も重なりも出ない）。描き直したら、続けて draw_gui.py を流す（construction.png の 0 番に入れるのは、そちら）。

使い方（Blender と numpy・Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/gui/blender/render_construction.py
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender construction`。
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.dirname(HERE))
import render  # noqa: E402
import tile_art  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "construction"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    imgs = render.cells(os.path.join(HERE, "construction.py"), a.work, ("site", "things"), a.blender, rgba=True)
    tile = tile_art.shape()
    out = np.where(tile[..., None], np.array(imgs["site"]), np.array(imgs["things"]))
    if (out[tile][:, 3] != 255).any():
        sys.exit("[construction] 菱形に穴がある")
    out[out[..., 3] == 0] = 0
    Image.fromarray(out).save(os.path.join(HERE, "construction_site.png"), optimize=True)
    print("[construction] construction_site.png を書いた。続けて draw_gui.py を流す", flush=True)


if __name__ == "__main__":
    main()
