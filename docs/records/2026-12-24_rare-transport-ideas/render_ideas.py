"""案（#1075）を Blender で描き、等倍のセルの絵を cells/ に書く。MIT License。

    python -X utf8 docs/records/2026-12-24_rare-transport-ideas/render_ideas.py [物 ...] [--only 変種 ...] [--fast]

- 途中の絵（3 倍の絵・会社の色と灯りのマスク）は build/blender/rare_ideas/<物>/（git 無視）。--fast は 10 サンプル（下見。cells/ には書かない）。
- 縮め方・会社の色・灯りは本番と同じ部品（tools/blender/render.py・post.py・tools/lights.py）。CI では流さない（Blender が要る）。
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

WORK = os.path.join(ROOT, "build", "blender", "rare_ideas")
CELLS = os.path.join(HERE, "cells")
THINGS = {
    "heli": ("s", "sw", "n"),
    "drone": tuple(f"{k}_{d}" for k in ("x10", "x15", "x20", "x25") for d in ("s", "sw")),
    "mono_cargo": tuple(f"{k}_{d}" for k in ("wagon_full", "wagon_empty", "motor_full", "auto_full", "auto_empty") for d in ("s", "sw", "e")),
    "heliport": tuple(f"{k}{w}" for k in ("padA", "padB", "stop") for w in ("", "_snow")),
    "mono_yard": tuple(f"{s}_{k}{w}" for s in ("near", "far") for k in "bf" for w in ("", "_snow")),
}


def draw(key, only=None, fast=False):
    work = os.path.join(WORK, key + ("_fast" if fast else ""))
    os.makedirs(work, exist_ok=True)
    os.makedirs(CELLS, exist_ok=True)
    names = tuple(only or THINGS[key])
    t = time.time()
    cmd = render.command(render.find_blender(), os.path.join(HERE, key + ".py"), work, names)
    if fast:
        cmd[cmd.index(render.RUN_PY)] = os.path.join(HERE, "run_fast.py")
    render.run_blender(cmd, os.path.join(work, "log.txt"))
    for v in names:
        im = post.cell(os.path.join(work, f"{v}_raw.png"), 256, os.path.join(work, f"{v}_mask.png"), rgba=True)
        im = level_greys(im)
        path = os.path.join(work, f"{v}_light.png")
        if os.path.isfile(path):
            mask = Image.open(path).convert("RGBA").getchannel("R")
            im = lights.apply(im, mask, mask.width // 256, front=False)[0]
        im.save(os.path.join(work if fast else CELLS, f"{key}_{v}.png"), optimize=True)
    print(f"[rare] {key}: {len(names)} 枚 {time.time() - t:.0f} 秒", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("keys", nargs="*")
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--fast", action="store_true")
    a = ap.parse_args()
    for k in a.keys or THINGS:
        draw(k, a.only, a.fast)
