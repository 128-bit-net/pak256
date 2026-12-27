"""ホームの見本（#1341）を Blender で描き、1 升の絵を書く。MIT License。ゲームに入る絵は変えない。

    python -X utf8 docs/records/2026-12-26_platform-tiles-ideas/render_tiles.py [open_a open_b wait_1 wait_2] [--variants near_b0 near_f0 ...]

途中の絵は build/blender/platform_tiles/<案>/、できた升の絵は build/blender/platform_tiles/cells/<案>/<変種>.png（どちらも git に入れない）。
後処理は今の駅と同じ（会社の色 → 灰色の段をそろえる level_art → 夜の灯りの置き換え lit_sheet）。
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "station", "blender"))
import stop_sheet as rc  # noqa: E402
from greys import level_art  # noqa: E402

KINDS = ("open_a", "open_b", "wait_1", "wait_2")
WORK = os.path.join(ROOT, "build", "blender", "platform_tiles")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("kinds", nargs="*", help=f"描く案（既定は全部: {' '.join(KINDS)}）")
    ap.add_argument("--variants", nargs="+", help="描く変種（既定は全部）")
    a = ap.parse_args()
    layers = [(s, i) for i in range(8) for s in ("near_b", "near_f", "far_b")]
    names = a.variants or [f"{s}{i}{x}" for x in ("", rc.SNOW) for s, i in layers]
    for kind in a.kinds or KINDS:
        work, out = os.path.join(WORK, kind), os.path.join(WORK, "cells", kind)
        os.makedirs(out, exist_ok=True)
        t = time.time()
        cells = rc.render.cells(os.path.join(HERE, f"{kind}.py"), work, names)
        for n, im in cells.items():
            rc.lit_sheet(level_art(im.convert("RGB"), f"station/rail_stops/{kind}"), work, {n: (0, 0)}).save(os.path.join(out, f"{n}.png"))
        print(f"[platform_tiles] {kind}: {len(cells)} 枚 {time.time() - t:.0f} 秒", flush=True)


if __name__ == "__main__":
    main()
