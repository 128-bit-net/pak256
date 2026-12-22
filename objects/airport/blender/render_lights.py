"""進入灯の灯の列（approach_lights.py）を Blender で描き、approach_lights.png（このフォルダ）に並べる（docs/airport.md・#940）。MIT License。

    python -X utf8 objects/airport/blender/render_lights.py             # 40 枚（CPU 4 コアで約 2 分）
    python -X utf8 objects/airport/blender/render_lights.py --assemble  # 描かずに、途中の絵から並べる

approach_lights.png は pak に直接は入らない。../draw_airport_large.py が読み、端の飾りの舗装に重ねてシートにする（Blender の無い CI でも描き直せる）。
並び（1 升 = 256px）: 列 = 置く向き 0〜3、行 = 列の種類 n・l・m・r・s の夏、続けて同じ 5 行の雪。途中の絵とログは build/blender/airport/lights/。
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import post  # noqa: E402
import render  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "tools"))
from greys import level_greys  # noqa: E402

CELL = 256
KINDS = "nlmrs"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "airport", "lights"), help="途中の絵とログの置き場")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵から並べる")
    a = ap.parse_args(argv)
    work = os.path.abspath(a.work)
    os.makedirs(work, exist_ok=True)
    names = [f"{k}{rot}{w}" for w in ("", "w") for k in KINDS for rot in range(4)]
    if not a.assemble:
        render.run_blender(render.command(render.find_blender(a.blender), os.path.join(HERE, "approach_lights.py"), work, names),
                           os.path.join(work, "blender.log"))
    out = Image.new("RGB", (CELL * 4, CELL * len(KINDS) * 2), post.CLEAR)
    for i, name in enumerate(names):
        out.paste(post.cell(os.path.join(work, f"{name}_raw.png"), CELL), (i % 4 * CELL, i // 4 * CELL))
    level_greys(out).save(os.path.join(HERE, "approach_lights.png"), optimize=True)    # 土台の灰色の赤紫のまだらを取る（建物と同じ。#949）
    print(f"[lights] approach_lights.png を書いた {out.size}")


if __name__ == "__main__":
    main()
