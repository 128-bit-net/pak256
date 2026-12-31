"""食品工場の絵（3x3 タイルのシート。配置ごとに、夏・雪の back の下に、夜の灯りの front の夏・雪）を Blender で描いて書き出す（#1605）。MIT License。

敷地の全体を 1 枚に描き、灯りを置いてから、タイルごとのセルに切る（../../blender/lit.py）。

使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/industry/food_chain/blender/render_food_factory.py
途中の絵とログは build/blender/food_factory/（git 無視）。全体の 1 枚も、そこの full_<変種>.png に書く。
配置 0 は今の PNG の画素を残す。モデルの配置 0 を変えたときは、PNG を消してから流す。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from greys import level_art  # noqa: E402
import lit  # noqa: E402

OUT = os.path.dirname(HERE)  # objects/industry/food_chain/
SITE_ORIGIN = (384, 320)     # 全体の絵の中の、敷地の中心の地面（モデルの CELL = 768・ORIGIN_Y = 320）


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "food_factory"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    png = os.path.join(OUT, "food_factory.png")
    sheet = lit.render_layouts(os.path.join(HERE, "food_factory.py"), a.work, 3, SITE_ORIGIN, a.blender, layouts=4,
                               keep=png if os.path.isfile(png) else None,
                               level=lambda img: level_art(img, "industry/food_chain/food_factory"))
    sheet.save(png, optimize=True)  # 配置ごとの塊（夏・雪の back の下に、夏・雪の front）
    print("[food_factory] food_factory.png を書いた", flush=True)


if __name__ == "__main__":
    main()
