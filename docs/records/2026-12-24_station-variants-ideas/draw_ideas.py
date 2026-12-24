"""駅の種類の案（#1072）を Blender で描き、案ごとのシートを書く。MIT License。

    python -X utf8 docs/records/2026-12-24_station-variants-ideas/draw_ideas.py [案 ...] [--only 変種 ...] [--fast]

- 線路の駅（terminus・both_a・both_b・bridge）は `<案>_<季節>.png`（列 = 向き、上の段 = 奥の絵、下の段 = 手前の絵）。灰色の段をそろえ、灯り（不透明の光る色）を置いた絵。
- 駅舎（house_small・house_large）は `<案>_<季節>.png`（列 = 向き。1 棟を 1 枚に描いた物。升には切っていない）と、灯りを置いた `<案>_lit.png`。
- 途中の絵は build/blender/station_variants/<案>/（git 無視）。--fast は 12 サンプル（下見用。シートは書かない）。--only は、その変種だけを描き直して、描けている物でシートを組む。
"""
import argparse
import os
import sys
import time

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
import lights  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
from greys import level_greys  # noqa: E402

WORK = os.path.join(ROOT, "build", "blender", "station_variants")
STOPS = {"terminus": 4, "both_a": 8, "both_b": 8, "bridge": 8}
HOUSES = {"house_small": 256, "house_large": 512}


def names(key):
    if key in STOPS:
        return [f"{k}{i}{w}" for w in ("", "_snow") for i in range(STOPS[key]) for k in "bf"]
    return [f"r{i}{w}" for w in ("", "_snow") for i in range(4)]


def lit(im, work, v, cell):
    path = os.path.join(work, f"{v}_light.png")
    if not os.path.isfile(path):
        return im
    mask = Image.open(path).convert("RGBA").getchannel("R")
    got = lights.apply(im, mask, mask.width // cell, front=False)[0]
    flat = Image.new("RGB", im.size, post.CLEAR)
    flat.paste(got.convert("RGB"), mask=got.getchannel("A").point(lambda a: 255 if a else 0))
    return flat


def draw(key, only=None, fast=False, sheets_only=False):
    cell = HOUSES.get(key, 256)
    work = os.path.join(WORK, key + ("_fast" if fast else ""))
    os.makedirs(work, exist_ok=True)
    todo = list(only or names(key))
    t = time.time()
    if not sheets_only:
        cmd = render.command(render.find_blender(), os.path.join(HERE, key + ".py"), work, todo)
        if fast:
            cmd[cmd.index(render.RUN_PY)] = os.path.join(HERE, "run_fast.py")
        render.run_blender(cmd, os.path.join(work, "log.txt"))
    for v in todo:
        im = level_greys(post.cell(os.path.join(work, f"{v}_raw.png"), cell, os.path.join(work, f"{v}_mask.png")))
        im.save(os.path.join(work, f"{v}.png"))
        lit(im, work, v, cell).save(os.path.join(work, f"{v}_lit.png"))
    print(f"[ideas] {key}: {len(todo)} 枚 {time.time() - t:.0f} 秒", flush=True)
    if fast or not all(os.path.isfile(os.path.join(work, f"{v}.png")) for v in names(key)):
        return

    def sheet(cells, rows, name):
        out = Image.new("RGB", (cell * (len(cells) // rows), cell * rows), post.CLEAR)
        for n, p in enumerate(cells):
            out.paste(Image.open(os.path.join(work, p)), (cell * (n // rows), cell * (n % rows)))
        out.save(os.path.join(HERE, name), optimize=True)

    for w, season in (("", "summer"), ("_snow", "snow")):
        if key in STOPS:
            sheet([f"{k}{i}{w}_lit.png" for i in range(STOPS[key]) for k in "bf"], 2, f"{key}_{season}.png")
        else:
            sheet([f"r{i}{w}.png" for i in range(4)], 1, f"{key}_{season}.png")
            if not w:
                sheet([f"r{i}_lit.png" for i in range(4)], 1, f"{key}_lit.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("keys", nargs="*")
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--sheets", action="store_true", help="描かずに、途中の絵からシートだけ組む")
    a = ap.parse_args()
    for k in a.keys or [*STOPS, *HOUSES]:
        draw(k, a.only, a.fast, a.sheets)
