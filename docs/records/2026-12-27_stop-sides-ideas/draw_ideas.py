"""手前の待合室の案（#1315）を Blender で描き、案ごとのシートを書く。MIT License。

    python -X utf8 docs/records/2026-12-27_stop-sides-ideas/draw_ideas.py [案 ...] [--snow 案 ...] [--fast] [--only 変種 ...]

- 案の名前はモデルのファイル名（MODELS）。シートは `sheets/<案>.png`（8 列 = 向き 0〜7。0 行 = 夏、1 行 = 雪。雪を描かない案は 1 行だけ）。
- 縮め方・会社の色・標識の灯りの置き方は、今の停留所の道具（tools/blender/ と objects/station/blender/stop_sheet.py）のまま。
- 途中の絵は build/blender/stop_sides/<案>/（git 無視）。--fast は 12 サンプルの下見で、シートは書かずに途中の置き場に `<変種>.png` を書く。--only は、その変種だけ。
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "station", "blender"))
import stop_sheet as S  # noqa: E402
from PIL import Image  # noqa: E402

MODELS = ("far_low", "bus_near_a", "bus_near_b", "bus_near_c", "tram_near_c")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("models", nargs="*")
    ap.add_argument("--snow", nargs="*", default=["far_low", "bus_near_c", "tram_near_c"], help="雪も描く案")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--only", nargs="+")
    a = ap.parse_args()
    for key in a.models or MODELS:
        work = os.path.join(ROOT, "build", "blender", "stop_sides" + ("_fast" if a.fast else ""), key)
        k = "b" if key == "far_low" else "f"
        rows = [""] + (["_snow"] if key in a.snow else [])
        names = a.only or [f"{k}{i}{s}" for s in rows for i in range(8)]
        if a.fast:
            S.render.RUN_PY = os.path.join(HERE, "run_fast.py")
        t = time.time()
        cells = S.render.cells(os.path.join(HERE, key + ".py"), work, names)
        print(f"{key}: {len(names)} 枚 {time.time() - t:.0f} 秒", flush=True)
        if a.fast or a.only:
            for n, im in cells.items():
                im.save(os.path.join(work, n + ".png"))
            continue
        out = Image.new("RGB", (256 * 8, 256 * len(rows)), S.tool_art.CLEAR)
        places = {}
        for r, s in enumerate(rows):
            for i in range(8):
                out.paste(cells[f"{k}{i}{s}"], (256 * i, 256 * r))
                places[f"{k}{i}{s}"] = (i, r)
        os.makedirs(os.path.join(HERE, "sheets"), exist_ok=True)
        S.lit_sheet(out, work, places, sign=True).save(os.path.join(HERE, "sheets", key + ".png"), optimize=True)


if __name__ == "__main__":
    main()
