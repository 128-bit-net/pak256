"""製材所の絵（2x2 タイルのシート。夏の 2 行の下に雪の 2 行、その下に夜の灯りの front の夏・雪。これを配置 0〜3 の 4 つ、縦に並べる）を Blender で描いて書き出す（#832）。MIT License。

敷地の全体を 1 枚に描き、タイル番号の絵でタイルごとのセルに切る（tools/blender/cells.py）。
切ったセルを元の位置に戻した絵が全体の絵と同じであることも、描くたびに確かめる。

使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/industry/wood_chain/blender/render_sawmill.py
途中の絵とログは build/blender/sawmill/（git 無視）。全体の 1 枚（夏・雪）も、そこの full_summer.png・full_winter.png に書く。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "blender"))
import lit  # noqa: E402
sys.path.insert(0, os.path.dirname(HERE))
from draw_wood_chain import SAWMILL  # noqa: E402

OUT = os.path.dirname(HERE)  # objects/industry/wood_chain/
SITE_ORIGIN = (256, 256)     # 全体の絵の中の、敷地の中心の地面（モデルの CELL = 512・ORIGIN_Y = 256）


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "sawmill"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    png = os.path.join(OUT, "sawmill.png")
    sheet = lit.render_layouts(os.path.join(HERE, "sawmill.py"), a.work, 2, SITE_ORIGIN, a.blender, layouts=SAWMILL["layouts"], keep=png)
    sheet.save(png, optimize=True)  # 配置ごとの塊（夏・雪の back の下に、夏・雪の front）
    print("[sawmill] sawmill.png を書いた", flush=True)


if __name__ == "__main__":
    main()
