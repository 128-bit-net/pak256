"""車庫の案（#944）を Blender で描き、`<案>_<季節>.png`（向きを横、奥・手前を縦に並べた等倍のシート）を書く。MIT License。

    python -X utf8 docs/records/2026-12-22_depot-ideas/draw_ideas.py [案 ...] [--only 変種 ...] [--fast]

- 変種の名前は parts_depot.py（b0 = 奥の絵・向き 0 の夏、f2w = 手前の絵・向き 2 の雪）。--only はその変種だけを描き直して、描けている物でシートを組む。
- 途中の絵（3 倍の絵・会社の色のマスク）は build/blender/depot_ideas/<案>/（git 無視）。--fast は 12 サンプル（下見用。シートは書かない）。
- 灰色の面は、空港の建物と同じ `level_greys` で 8 段の境目をそろえる。CI では流さない（Blender が要る）。
"""
import argparse
import importlib.util
import os
import sys
import time

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
import post  # noqa: E402
import render  # noqa: E402

_spec = importlib.util.spec_from_file_location("render_airport", os.path.join(ROOT, "objects", "airport", "blender", "render_airport.py"))
_air = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_air)
level_greys = _air.level_greys

WORK = os.path.join(ROOT, "build", "blender", "depot_ideas")
FULL = tuple(f"{k}{i}{w}" for w in ("", "w") for i in range(4) for k in "bf")
ONE = ("b0", "f0")
KEYS = {"rail_a": FULL, "rail_b": FULL, "road_a": FULL, "road_b": FULL,
        "canal": ONE, "tram": ONE, "narrow": ONE, "wide": ONE, "monorail": ONE}
CELL = 256


def draw(key, only=None, fast=False):
    work = os.path.join(WORK, key + ("_fast" if fast else ""))
    os.makedirs(work, exist_ok=True)
    names = tuple(only or KEYS[key])
    t = time.time()
    cmd = render.command(render.find_blender(), os.path.join(HERE, key + ".py"), work, names)
    if fast:
        cmd[cmd.index(render.RUN_PY)] = os.path.join(HERE, "run_fast.py")
    render.run_blender(cmd, os.path.join(work, "log.txt"))
    for v in names:
        im = post.cell(os.path.join(work, f"{v}_raw.png"), CELL, os.path.join(work, f"{v}_mask.png"))
        level_greys(im).save(os.path.join(work, f"{v}.png"))
    print(f"[ideas] {key}: {len(names)} 枚 {time.time() - t:.0f} 秒", flush=True)
    if fast:
        return
    for w, season in (("", "summer"), ("w", "snow")):
        layouts = [i for i in range(4) if f"b{i}{w}" in KEYS[key]]
        cells = {(i, k): os.path.join(work, f"{k}{i}{w}.png") for i in layouts for k in "bf"}
        if not layouts or not all(os.path.isfile(p) for p in cells.values()):
            continue
        out = Image.new("RGB", (CELL * len(layouts), CELL * 2), post.CLEAR)
        for (i, k), p in cells.items():
            out.paste(Image.open(p), (CELL * layouts.index(i), CELL * "bf".index(k)))
        out.save(os.path.join(HERE, f"{key}_{season}.png"), optimize=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("keys", nargs="*")
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--fast", action="store_true")
    a = ap.parse_args()
    for k in a.keys or KEYS:
        draw(k, a.only, a.fast)
