"""#929 の案（街の車・立体の歩行者）を Blender で描き、向きごとのシートにする。MIT License。

使い方（リポジトリの直下で。PATH の blender と Pillow が要る）:
    python -X utf8 docs/records/2026-12-22_street-ideas/render_ideas.py cars [sedan_a ...] [--dirs s,sw,ne]
    python -X utf8 docs/records/2026-12-22_street-ideas/render_ideas.py people [man ...]
書く物:
- cars: `car_<車>_<案>.png`（2048x256 の RGBA。向きの順は tools/vehicles.py の DIRECTIONS。本番のシートと同じ形）
- people: `person_<人>_a.png`（48x48 の小さいセルを向きの順に並べた RGBA。足元はセルの (24, 36)）と、男性の歩く 4 コマ `walk_a.png`
縮め方は本番と同じ（tools/blender/post.py）。途中の絵（3 倍）とログは build/street_ideas/（git 無視）。
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from PIL import Image  # noqa: E402

import render  # noqa: E402
import vehicles as V  # noqa: E402

CAR_CELL, CAR_ORIGIN = 160, (80, 112)   # street_cars.py の CELL・ORIGIN_Y


def cars(names, dirs):
    names = names or [f"{c}_{i}" for c in ("small", "sedan", "large") for i in "ab"]
    work = os.path.join(ROOT, "build", "street_ideas", "cars")
    for n in names:
        t = time.time()
        got = render.cells(os.path.join(HERE, "street_cars.py"), os.path.join(work, n), [f"{n}_{d}" for d in dirs], cell=CAR_CELL, rgba=True)
        path = os.path.join(HERE, f"car_{n}.png")
        out = Image.new("RGBA", (256 * len(V.DIRECTIONS), 256), (0, 0, 0, 0))
        for d in dirs:
            out.paste(got[f"{n}_{d}"], (256 * V.DIRECTIONS.index(d) + V.ORIGIN[0] - CAR_ORIGIN[0], V.ORIGIN[1] - CAR_ORIGIN[1]))
        out.save(path, optimize=True)
        print(f"{n}: {len(dirs)} 向き {time.time() - t:.0f} 秒", flush=True)


PERSON_CELL, PERSON_FOOT = 48, (24, 36)   # street_people.py の CELL・ORIGIN_Y
WALK = [f"walk{k}_sw" for k in range(4)]


def people(names):
    names = names or ["man", "woman", "child", "walk"]
    work = os.path.join(ROOT, "build", "street_ideas", "people")
    t = time.time()
    want = [v for n in names for v in (WALK if n == "walk" else [f"{n}_{d}" for d in V.DIRECTIONS])]
    got = render.cells(os.path.join(HERE, "street_people.py"), work, want, cell=PERSON_CELL, rgba=True)
    for n in names:
        vs = WALK if n == "walk" else [f"{n}_{d}" for d in V.DIRECTIONS]
        out = Image.new("RGBA", (PERSON_CELL * len(vs), PERSON_CELL), (0, 0, 0, 0))
        for i, v in enumerate(vs):
            out.paste(got[v], (PERSON_CELL * i, 0))
        out.save(os.path.join(HERE, "walk_a.png" if n == "walk" else f"person_{n}_a.png"), optimize=True)
    print(f"{' '.join(names)}: {len(want)} 枚 {time.time() - t:.0f} 秒", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("cars", "people"))
    ap.add_argument("names", nargs="*")
    ap.add_argument("--dirs", default=",".join(V.DIRECTIONS))
    a = ap.parse_args()
    if a.what == "cars":
        cars(a.names, a.dirs.split(","))
    else:
        people(a.names)
