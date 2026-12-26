"""上屋の無い岸壁の見本（plain_quay.py）を Blender で描き、cells/<変種>.png（RGBA・256 のセル）に書く。MIT License。

    python -X utf8 docs/records/2026-12-26_plain-quay-ideas/render_plain.py --work <途中の絵の置き場> [変種 ...]
縮め方・灰色の段・夜の灯りは、今の岸壁の render_ports.py と同じ部品で同じ順にかける。
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools"), os.path.join(ROOT, "objects", "station", "blender")]
import render  # noqa: E402
from greys import level_art  # noqa: E402
from stop_sheet import lit_sheet  # noqa: E402
from zoom_preview import cell  # noqa: E402

ALL = [f"{k}{i}" for k in "ab" for i in range(4)] + ["b0_snow", "b3_snow"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("variants", nargs="*", help=f"既定は {' '.join(ALL)}")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "plain_quay"))
    ap.add_argument("--out", help="セルの置き場（既定は --work の cells）")
    ap.add_argument("--blender")
    a = ap.parse_args()
    out = a.out or os.path.join(a.work, "cells")
    os.makedirs(out, exist_ok=True)
    for name, im in render.cells(os.path.join(HERE, "plain_quay.py"), a.work, a.variants or ALL, a.blender).items():
        im = lit_sheet(level_art(im.convert("RGB"), "station/ports/quay"), a.work, {name: (0, 0)})
        cell(im, 0, 0, 256).save(os.path.join(out, f"{name}.png"))
    print(f"[plain_quay] {out} に書いた", flush=True)


if __name__ == "__main__":
    main()
