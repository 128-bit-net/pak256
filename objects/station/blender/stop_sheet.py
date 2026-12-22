"""停留所のシート（8 列 × 3 行）を Blender で描いて組む共通の部分（#846）。MIT License。Blender の外（Pillow）で動く。

models は 1 つの物のモデル（blender/<物>.py）。変種は b0〜b7（後ろ）・f0〜f7（前）・icon（道具の絵の元。会社の色にしない）。
シートは 8 列（向き）× 3 行（0 行 = 後ろ、1 行 = 前、2 行 = 道具の絵が 2 行 0 列）。draw_stops.py が書く PIL の絵と同じ並び（docs/stations.md の「向きの絵」）。
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lights  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
import tool_art  # noqa: E402

CELL = 256
LAYOUTS = 8


def lit_sheet(sheet, work, places):
    """組んだシートに、夜の灯り（tools/lights.py。不透明の置き換え）を置く。places は {変種: (列, 行)}。灯りのマスク（<変種>_light.png）の無い変種はそのまま。
    灰色の段をそろえる後処理（tools/greys.py）は、光る灰色をずらさないように、この前にかける。道具の絵の元は昼の色のまま（places に入れない）。#964"""
    out = sheet.copy()
    for name, (col, row) in places.items():
        path = os.path.join(work, f"{name}_light.png")
        if not os.path.isfile(path):
            continue
        box = (col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL)
        mask = Image.open(path).convert("RGBA").getchannel("R")
        got = lights.apply(out.crop(box), mask, mask.width // CELL, front=False)[0]
        flat = Image.new("RGB", (CELL, CELL), tool_art.CLEAR)
        flat.paste(got.convert("RGB"), mask=got.getchannel("A").point(lambda a: 255 if a else 0))
        out.paste(flat, box[:2])
    return out


def stop_sheet(model_path, work, blender=None, icon_bg=(84, 104, 134), variants=None):
    """モデルを描かせて、シート（RGB・透明色）を返す。variants を絞ると、描いた分だけの cells を返す（試し）。"""
    names = variants or [f"{k}{i}" for k in "bf" for i in range(LAYOUTS)] + ["icon"]
    cells = render.cells(model_path, work, names, blender)
    if variants:
        return cells
    out = Image.new("RGB", (CELL * LAYOUTS, CELL * 3), tool_art.CLEAR)
    for i in range(LAYOUTS):
        out.paste(cells[f"b{i}"], (i * CELL, 0))
        out.paste(cells[f"f{i}"], (i * CELL, CELL))
    out.paste(tool_art.tool_icon(cells["icon"], icon_bg, os.path.splitext(os.path.basename(model_path))[0]), (0, CELL * 2))
    places = {f"{k}{i}": (i, r) for r, k in enumerate("bf") for i in range(LAYOUTS)}
    return lit_sheet(out, work, places)
