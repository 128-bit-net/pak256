"""小型の蒸気機関車と初期の路面電車の見本（#1328）を描き、シート（sheets/<案>.png）に書く。Blender の外から呼ぶ。MIT License。

    python -X utf8 docs/records/2026-12-26_era-1900-rail-ideas/draw_ideas.py [案 ...] [--dirs sw e ...] [--fast]

案は MODELS の名前（省くと全部）。向きの順は tools/vehicles.py の DIRECTIONS（dat の emptyimage の順）。
--dirs（向きを絞る）と --fast（12 サンプルの下見）は、途中の絵 build/blender/era1900/<案>/<向き>_cell.png だけを書く。
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
import post  # noqa: E402
import render  # noqa: E402
import vehicles as V  # noqa: E402

MODELS = {"loco_a": 512, "loco_b": 512, "tram_a": 256, "tram_b": 256}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("models", nargs="*")
    ap.add_argument("--dirs", nargs="*", default=list(V.DIRECTIONS))
    ap.add_argument("--fast", action="store_true")
    a = ap.parse_args()
    if a.fast:
        render.RUN_PY = os.path.join(HERE, "run_fast.py")
    for name in a.models or MODELS:
        cell, t = MODELS[name], time.time()
        work = os.path.join(ROOT, "build", "blender", "era1900", name)
        got = render.cells(os.path.join(HERE, name + ".py"), work, a.dirs, cell=cell, rgba=True)
        render.light_vehicle(got, work, cell)
        for d, im in got.items():
            im.save(os.path.join(work, f"{d}_cell.png"))
        if not a.fast and a.dirs == list(V.DIRECTIONS):
            os.makedirs(os.path.join(HERE, "sheets"), exist_ok=True)
            post.sheet([got[d] for d in V.DIRECTIONS]).save(os.path.join(HERE, "sheets", name + ".png"), optimize=True)
        print(f"[{name}] {len(got)} 枚 {time.time() - t:.0f} 秒", flush=True)


if __name__ == "__main__":
    main()
