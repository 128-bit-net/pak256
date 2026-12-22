"""温帯の草の元の絵（blender/grass_base.png）を Blender で描く（docs/ground.md）。MIT License。

このフォルダの grass.py（草の房のモデル）を描かせ、1/3 に縮めて、模様の 1 周期（256×128）だけを切り出す。
色と濃淡の仕上げは ground_art.py の temperate（草）と mediterran（枯れ草）がする。元の絵を描き直したら、続けて
draw_ground.py を流す（ClimateTexture の絵は、そちらが書く）。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/ground/temperate/blender/render_grass.py
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import render  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "ground"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    work = os.path.abspath(a.work)
    os.makedirs(work, exist_ok=True)
    render.run_blender(render.command(render.find_blender(a.blender), os.path.join(HERE, "grass.py"), work, ("grass",)),
                       os.path.join(work, "blender.log"))
    with Image.open(os.path.join(work, "grass_raw.png")) as raw:
        base = raw.convert("RGB").reduce(3).crop((0, 128, 256, 256))
    base.save(os.path.join(HERE, "grass_base.png"), optimize=True)
    print("[ground] grass_base.png を書いた。続けて draw_ground.py を流す", flush=True)


if __name__ == "__main__":
    main()
