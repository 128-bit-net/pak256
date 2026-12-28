"""石炭火力発電所の絵（3x3 タイルのシート）を Blender で描いて書き出す（#831）。MIT License。

敷地の全体を 1 枚に描き、タイル番号の絵でタイルごとのセルに切る（tools/blender/cells.py）。
切ったセルを元の位置に戻した絵が全体の絵と同じであることも、描くたびに確かめる。

使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/industry/coal_chain/blender/render_coal_power_plant.py
シートは配置 0〜3 の塊を縦に並べる（塊の中は上 3 行が夏、次の 3 行が雪（industry_art の季節の並び）、その下の 6 行が夜の灯りの front（夏・雪））。途中の絵とログは build/blender/coal_power_plant/<季節>/（git 無視）。全体の 1 枚も、そこの full.png に書く。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "blender"))
import lit  # noqa: E402
from greys import level_art  # noqa: E402
sys.path.insert(0, os.path.dirname(HERE))
from draw_industry import PLANT  # noqa: E402

OUT = os.path.dirname(HERE)  # objects/industry/coal_chain/
SITE_ORIGIN = (384, 320)     # 全体の絵の中の、敷地の中心の地面（モデルの CELL = 768・ORIGIN_Y = 320）


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "coal_power_plant"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    png = os.path.join(OUT, "coal_power_plant.png")
    sheet = lit.render_layouts(os.path.join(HERE, "coal_power_plant.py"), a.work, 3, SITE_ORIGIN, a.blender,
                               level=lambda img: level_art(img, "industry/coal_chain/coal_power_plant"), layouts=PLANT["layouts"], keep=png)
    sheet.save(png, optimize=True)
    print("[coal_power_plant] coal_power_plant.png を書いた", flush=True)


if __name__ == "__main__":
    main()
