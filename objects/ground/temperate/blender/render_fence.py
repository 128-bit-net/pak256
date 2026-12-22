"""崖の縁の柵（objects/ground/temperate/fences.png）を Blender で描く（docs/ground.md の「柵」）。MIT License。

このフォルダの fence.py（モデル）を描かせて縮め、升の列で切って 3 列 2 行のシートに並べる（上の行が 0〜2 番、下の行が 3〜5 番）。
柵は隣の升の分まで続けて描いてから切るので、隣の升の柵とつなぎ目が合う。dat は draw_ground.py が書く。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/ground/temperate/blender/render_fence.py
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender fence`。
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import render  # noqa: E402

KINDS = ("natural", "built")
EDGES = {"left": (0, 128), "back": (128, 256), "both": (0, 256)}      # 置く辺と、絵を残す列


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "fence"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    names = [f"{k}_{e}" for k in KINDS for e in EDGES]
    imgs = render.cells(os.path.join(HERE, "fence.py"), a.work, names, a.blender, rgba=True)
    sheet = Image.new("RGBA", (256 * len(EDGES), 256 * len(KINDS)), (0, 0, 0, 0))
    for row, kind in enumerate(KINDS):
        for col, (edge, (lo, hi)) in enumerate(EDGES.items()):
            sheet.paste(imgs[f"{kind}_{edge}"].crop((lo, 0, hi, 256)), (col * 256 + lo, row * 256))
    sheet.save(os.path.join(os.path.dirname(HERE), "fences.png"), optimize=True)
    print("[fence] fences.png を書いた", flush=True)


if __name__ == "__main__":
    main()
