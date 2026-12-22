"""Blender で描く街の建物（役場・住宅・商業・工業の 11 種）の絵を書き出す（docs/blender-art.md・docs/buildings.md）。MIT License。

このフォルダの <名前>.py（Blender の中で動くモデル）を tools/blender で描かせ、夏・冬の 2 枚並び（512x256）を
`objects/city/town_buildings/<名前>.png` に書く。表（.yaml）は draw_buildings.py が書く（このスクリプトは書かない）。

使い方（Blender と Pillow・numpy が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/city/town_buildings/blender/render_buildings.py
    python -X utf8 objects/city/town_buildings/blender/render_buildings.py house_small --work build/my_work
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import post  # noqa: E402
from greys import level_greys  # noqa: E402
import render  # noqa: E402

OUT = os.path.dirname(HERE)  # objects/city/town_buildings/
KEYS = ("house_small", "office", "house_wide", "row_house", "workshop", "warehouse",
        "factory", "apartment", "shop", "store", "townhall")
SEASONS = ("summer", "winter")  # 左 = 夏、右 = 冬（dat の backimage の添字 0 と 2）
GREY_KEYS = ("house_small", "row_house", "factory", "apartment", "shop", "store", "townhall")  # 灰色の面の段をそろえる物（#949）
# 役場はクリーム色の壁の差が 13〜16 の画素だけが直って、壁と柱型に灰色の点が混ざるので、差を 12 にする
GREY_SPREAD = {"townhall": 12}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("names", nargs="*", help=f"描く物（{' '.join(KEYS)}。省くと全部）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "town_buildings"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    unknown = [n for n in a.names if n not in KEYS]
    if unknown:
        ap.error(f"知らない名前: {' '.join(unknown)}")
    for key in a.names or KEYS:
        cells = render.cells(os.path.join(HERE, f"{key}.py"), os.path.join(os.path.abspath(a.work), key), SEASONS, a.blender)
        img = post.sheet([cells[s] for s in SEASONS])
        if key in GREY_KEYS:
            level_greys(img, GREY_SPREAD.get(key, 16))
        img.save(os.path.join(OUT, f"{key}.png"))
        print(f"[buildings] {key}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
