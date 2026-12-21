"""石炭火力発電所の絵（3x3 タイルのシート）を Blender で描いて書き出す（#831）。MIT License。

敷地の全体を 1 枚に描き、タイル番号の絵でタイルごとのセルに切る（tools/blender/cells.py）。
切ったセルを元の位置に戻した絵が全体の絵と同じであることも、描くたびに確かめる。

使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/industry/coal_chain/blender/render_coal_power_plant.py
途中の絵とログは build/blender/coal_power_plant/（git 無視）。全体の 1 枚も、そこの full.png に書く。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import cells  # noqa: E402

OUT = os.path.dirname(HERE)  # objects/industry/coal_chain/
SITE_ORIGIN = (384, 320)     # 全体の絵の中の、敷地の中心の地面（モデルの CELL = 768・ORIGIN_Y = 320）


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "coal_power_plant"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    full, _, sheet = cells.render_site(os.path.join(HERE, "coal_power_plant.py"), a.work, "summer", 3, 3, SITE_ORIGIN, a.blender)
    full.save(os.path.join(os.path.abspath(a.work), "full.png"))
    sheet.save(os.path.join(OUT, "coal_power_plant.png"))
    print("[coal_power_plant] coal_power_plant.png を書いた", flush=True)


if __name__ == "__main__":
    main()
