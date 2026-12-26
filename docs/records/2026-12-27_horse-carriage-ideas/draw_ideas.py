"""馬・乗合馬車・荷馬車の見本（#1327）を Blender で描き、シートを書く。MIT License。

    python -X utf8 docs/records/2026-12-27_horse-carriage-ideas/draw_ideas.py [物 ...] [--fast] [--only 変種 ...]

- 物はモデルのファイル名（SHEETS）。シートは `sheets/<物>.png`（8 列 = 向き。dat の emptyimage の順。行は SHEETS の並び）。
- 縮め方・会社の色・灯りの置き方は、今の道路の車両の道具（tools/blender/render.py）のまま。
- 途中の絵は build/blender/horse_ideas/<物>/（git 無視）。--fast は 12 サンプルの下見（build/blender/horse_ideas_fast/）で、シートも下見の置き場に書く。--only はその変種だけ。
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import render  # noqa: E402
import vehicles as V  # noqa: E402
from PIL import Image  # noqa: E402

SHEETS = {"horse": ("stand", "walk", "trot"), "omnibus": ("walk", "stand", "trot"), "wagon": ("empty", "coal")}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("models", nargs="*")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--only", nargs="+")
    a = ap.parse_args()
    if a.fast:
        render.RUN_PY = os.path.join(HERE, "run_fast.py")
    for key in a.models or SHEETS:
        work = os.path.join(ROOT, "build", "blender", "horse_ideas" + ("_fast" if a.fast else ""), key)
        names = a.only or [f"{r}_{d}" for r in SHEETS[key] for d in V.DIRECTIONS]
        t = time.time()
        got = render.cells(os.path.join(HERE, key + ".py"), work, names, rgba=True)
        render.light_vehicle(got, work, 256)
        print(f"{key}: {len(names)} 枚 {time.time() - t:.0f} 秒", flush=True)
        if a.only:
            for n, im in got.items():
                im.save(os.path.join(work, n + ".png"))
            continue
        out = Image.new("RGBA", (256 * 8, 256 * len(SHEETS[key])), (0, 0, 0, 0))
        for r, row in enumerate(SHEETS[key]):
            for i, d in enumerate(V.DIRECTIONS):
                out.paste(got[f"{row}_{d}"], (256 * i, 256 * r))
        place = os.path.join(os.path.dirname(work) if a.fast else HERE, "sheets")
        os.makedirs(place, exist_ok=True)
        out.save(os.path.join(place, key + ".png"), optimize=True)


if __name__ == "__main__":
    main()
