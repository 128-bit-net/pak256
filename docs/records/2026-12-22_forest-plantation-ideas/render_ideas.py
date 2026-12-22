"""#867 の案を Blender で描き、敷地の全体の 1 枚にする（等倍と 2 倍）。MIT License。

使い方（リポジトリの直下で。PATH の blender と Pillow が要る）:
    python -X utf8 docs/records/2026-12-22_forest-plantation-ideas/render_ideas.py a b
途中の絵（3 倍）とログは build/forest_ideas/（git 無視）。縮め方は tools/blender/post.py（BOX・α 0.5 以上を不透明・特別な色を避ける）。
2 倍の絵は、同じ 3 倍の描画を 2 倍の大きさに縮めた物（描き直していない）。--draft は荒い下見（build の中だけに書く）。
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
from PIL import Image  # noqa: E402

import cells  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402

CELL, HEIGHT = 768, 512
MODEL = os.path.join(HERE, "forest_plantation.py")


def double(raw):
    """3 倍の描画（RGBA）を 2 倍の絵（RGB・透明色）にする"""
    big = raw.convert("RGBa").resize((CELL * 2, CELL * 2), Image.BOX).convert("RGBA")
    out = Image.new("RGB", big.size, post.CLEAR)
    out.paste(post.avoid_special(big.convert("RGB")), mask=big.getchannel("A").point(lambda a: 255 if a >= 128 else 0))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("variants", nargs="+", choices=("a", "b"))
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "forest_ideas"))
    a = ap.parse_args()
    for v in a.variants:
        t = time.time()
        work = os.path.join(os.path.abspath(a.work), v)
        # タイルのセルに切れるか（窓からはみ出さないか）も、ここで一緒に確かめる。切った絵は残さない
        full, _, _ = cells.render_site(MODEL, work, v, 3, 3, (CELL // 2, 320))
        full.crop((0, 0, CELL, HEIGHT)).save(os.path.join(HERE, f"forest_{v}.png"))
        double(Image.open(os.path.join(work, f"{v}_raw.png"))).crop((0, 0, CELL * 2, HEIGHT * 2)).save(os.path.join(HERE, f"forest_{v}_2x.png"))
        print(f"forest_{v}.png {time.time() - t:.0f} 秒", flush=True)


if __name__ == "__main__":
    main()
