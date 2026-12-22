"""炭鉱の絵（2x2 タイルのシート。夏の 2 行の下に雪の 2 行）を Blender で描いて書き出す（#866）。MIT License。

敷地の全体を 1 枚に描き、タイル番号の絵でタイルごとのセルに切る（tools/blender/cells.py）。
切ったセルを元の位置に戻した絵が全体の絵と同じであることも、描くたびに確かめる。

使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/industry/coal_chain/blender/render_coal_mine.py
途中の絵とログは build/blender/coal_mine/（git 無視）。全体の 1 枚（夏・雪）も、そこの full_summer.png・full_winter.png に書く。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import cells  # noqa: E402
from greys import level_greys  # noqa: E402
import post  # noqa: E402

OUT = os.path.dirname(HERE)  # objects/industry/coal_chain/
SITE_ORIGIN = (256, 256)     # 全体の絵の中の、敷地の中心の地面（モデルの CELL = 512・ORIGIN_Y = 256）
SEASONS = ("summer", "winter")
# 日陰の土は差 13〜16 の画素だけが直って灰緑の点が混ざるので、差を 12 にする（#949）
GREY_SPREAD = 12


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "coal_mine"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    sheets = []
    for season in SEASONS:
        full, _, sheet = cells.render_site(os.path.join(HERE, "coal_mine.py"), os.path.join(os.path.abspath(a.work), season),
                                           season, 2, 2, SITE_ORIGIN, a.blender)
        full.save(os.path.join(os.path.abspath(a.work), f"full_{season}.png"))
        sheets.append(sheet)
    out = post.Image.new("RGB", (sheets[0].width, sheets[0].height * len(sheets)), post.CLEAR)
    for i, s in enumerate(sheets):  # 夏の h 行の下に雪の h 行（industry_art.sheet と同じ並び）
        out.paste(s, (0, i * s.height))
    level_greys(out, GREY_SPREAD).save(os.path.join(OUT, "coal_mine.png"))
    print("[coal_mine] coal_mine.png を書いた", flush=True)


if __name__ == "__main__":
    main()
