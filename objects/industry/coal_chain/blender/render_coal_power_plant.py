"""石炭火力発電所の絵（3x3 タイルのシート）を Blender で描いて書き出す（#831）。MIT License。

敷地の全体を 1 枚に描き、タイル番号の絵でタイルごとのセルに切る（tools/blender/cells.py）。
切ったセルを元の位置に戻した絵が全体の絵と同じであることも、描くたびに確かめる。

使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/industry/coal_chain/blender/render_coal_power_plant.py
シートは上 3 行が夏、下 3 行が雪（industry_art の季節の並び）。途中の絵とログは build/blender/coal_power_plant/<季節>/（git 無視）。全体の 1 枚も、そこの full.png に書く。
    --season winter で雪だけ描き直す（夏の行はコミットした絵のまま）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import cells  # noqa: E402
from greys import level_art  # noqa: E402
from PIL import Image  # noqa: E402

OUT = os.path.dirname(HERE)  # objects/industry/coal_chain/
SITE_ORIGIN = (384, 320)     # 全体の絵の中の、敷地の中心の地面（モデルの CELL = 768・ORIGIN_Y = 320）


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "coal_power_plant"), help="途中の絵とログの置き場")
    ap.add_argument("--season", choices=("summer", "winter", "both"), default="both",
                    help="描く季節。summer・winter は、もう一方をコミットした絵の行から引き継ぐ（GPU の描き直しは画素が少し揺れるので、片方だけ直すとき）")
    a = ap.parse_args(argv)
    png = os.path.join(OUT, "coal_power_plant.png")
    keep = Image.open(png).convert("RGB") if os.path.isfile(png) and a.season != "both" else None
    if keep is not None and keep.size != (768, 1536):
        sys.exit(f"今の PNG が 768x1536（夏 3 行 + 雪 3 行）でない（{keep.size}）。--season both で両方描く")
    rows = {}
    for season, row in (("summer", 0), ("winter", 1)):
        if a.season in (season, "both"):
            work = os.path.join(os.path.abspath(a.work), season)
            full, _, sheet = cells.render_site(os.path.join(HERE, "coal_power_plant.py"), work, season, 3, 3, SITE_ORIGIN, a.blender)
            full.save(os.path.join(work, "full.png"))
            rows[season] = sheet
        else:
            rows[season] = keep.crop((0, 768 * row, 768, 768 * (row + 1)))
    out = Image.new("RGB", (768, 1536), (0, 0, 0))
    out.paste(rows["summer"], (0, 0))
    out.paste(rows["winter"], (0, 768))
    level_art(out, "industry/coal_chain/coal_power_plant").save(png)
    print("[coal_power_plant] coal_power_plant.png を書いた（上 3 行 = 夏、下 3 行 = 雪）", flush=True)


if __name__ == "__main__":
    main()
