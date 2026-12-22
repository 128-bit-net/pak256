"""#868 の案を Blender で描き、敷地の全体の 1 枚にする。MIT License。

使い方（リポジトリの直下で。PATH の blender と Pillow が要る。1 案ずつ流す）:
    python -X utf8 docs/records/2026-12-22_furniture-ideas/render_ideas.py factory a
書く物: `<物>_<案>.png`（等倍 512x384。透明色 #E7FFFF。縮め方は本番と同じ tools/blender/post.py）と、
`<物>_<案>_2x.png`（1024x768 の RGBA。3 倍の絵から縮めた、細かい所を見るための物。ゲームの絵ではない）。
途中の絵（3 倍）とログは build/furniture_ideas/（git 無視）。
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
from PIL import Image  # noqa: E402

import post  # noqa: E402
import render  # noqa: E402

CELL, HEIGHT = 512, 384


def main(key, *variants):
    work = os.path.join(ROOT, "build", "furniture_ideas", key)
    for v in variants or ("a", "b"):
        t = time.time()
        img = render.cells(os.path.join(HERE, f"furniture_{key}.py"), work, (v,), cell=CELL)[v]
        assert img.crop((0, HEIGHT, CELL, CELL)).getcolors() == [(CELL * (CELL - HEIGHT), post.CLEAR)], "敷地の下にはみ出した"
        img.crop((0, 0, CELL, HEIGHT)).save(os.path.join(HERE, f"{key}_{v}.png"))
        raw = Image.open(os.path.join(work, f"{v}_raw.png")).convert("RGBa").resize((CELL * 2, CELL * 2), Image.BOX).convert("RGBA")
        raw.crop((0, 0, CELL * 2, HEIGHT * 2)).save(os.path.join(HERE, f"{key}_{v}_2x.png"), optimize=True)
        print(f"{key}_{v}.png {time.time() - t:.0f} 秒", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
