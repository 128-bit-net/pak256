"""穀物の農場の絵（2x2 タイルのシート。配置ごとに、夏・雪の back の下に、夜の灯りの front の夏・雪）を Blender で描いて書き出す（#1604）。MIT License。

敷地の全体を 1 枚に描き、灯りを置いてから、タイルごとのセルに切る（../../blender/lit.py）。

使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/industry/food_chain/blender/render_grain_farm.py
途中の絵とログは build/blender/grain_farm/（git 無視）。全体の 1 枚も、そこの full_<変種>.png に書く。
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
SITE_ORIGIN = (256, 256)     # 全体の絵の中の、敷地の中心の地面（モデルの CELL = 512・ORIGIN_Y = 256）


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "grain_farm"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    sheet = lit.render_layouts(os.path.join(HERE, "grain_farm.py"), a.work, 2, SITE_ORIGIN, a.blender, layouts=4,
                               level=lambda img: level_art(img, "industry/food_chain/grain_farm"))
    sheet.save(os.path.join(OUT, "grain_farm.png"), optimize=True)  # 配置ごとの塊（夏・雪の back の下に、夏・雪の front）
    print("[grain_farm] grain_farm.png を書いた", flush=True)


if __name__ == "__main__":
    main()
