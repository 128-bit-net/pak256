"""港 5 種の絵（PNG）を Blender で描いて、シートに組む（docs/stations.md の「港」・#849）。MIT License。

`<物>.py`（このフォルダ）を描かせ、`objects/station/ports/<物>.png` に書く。表（.yaml）は draw_ports.py が書く（このスクリプトは書かない）。
シートの並びは draw_ports.py の先頭に書いた。道具の絵は、会社の色にせず描いた色で描いた `icon` の変種から作る。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/station/ports/blender/render_ports.py                 # 5 種
    python -X utf8 objects/station/ports/blender/render_ports.py pier quay       # 名前を絞る
CI では流さない。
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))   # blender/
PORTS_DIR = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, PORTS_DIR)
import render  # noqa: E402
import tool_art  # noqa: E402
from greys import level_greys  # noqa: E402
from draw_ports import PORTS, icon_row  # noqa: E402

CELL = 256
CLEAR = tool_art.CLEAR
ICON_BG = (84, 104, 134)   # 停留所の道具の絵と同じ（road_stops/draw_stops.py の ICON_BG）


def icon_art(key, cells):
    """道具の絵の元。長い港は、全部の升を画面の並びに重ねる。"""
    if key != "large_jetty":
        return cells["icon"]
    n = PORTS[key]["tiles"]
    art = Image.new("RGB", (CELL + (n - 1) * CELL // 2, CELL + (n - 1) * CELL // 4), CLEAR)
    for k in range(n):  # 奥の升から
        part = cells[f"icon_{k}"]
        art.paste(part, ((n - 1 - k) * CELL // 2, k * CELL // 4), tool_art.mask(part))
    return art


# 灰色とみなす RGB の差の上限（#949）。岸壁の倉庫の茶色の壁（差 15〜18）は、16 だと一部の画素だけが灰色に寄る。
# 桟橋の杭と運河の岸壁の板の側面は暗い木の茶色で、色を変えないように 4 にする
GREY_SPREAD = {"quay": 12, "pier": 4, "canal_wharf": 4}


def names(key, i, k=0):
    """向き i（升 k）の変種の名前（後ろ・前）。"""
    if key == "canal_wharf":
        return f"b{i}", f"f{i}"
    if key == "large_jetty":
        return f"{i}_{k}", None
    return str(i), None


def sheet(key, cells):
    o = PORTS[key]
    n = o["layouts"]
    rows = icon_row(o)
    out = Image.new("RGB", (CELL * n, CELL * (rows + 1)), CLEAR)
    for i in range(n):
        if o.get("tiles", 1) > 1:
            for k in range(o["tiles"]):
                out.paste(cells[names(key, i, k)[0]], (i * CELL, k * CELL))
        else:
            back, front = names(key, i)
            out.paste(cells[back], (i * CELL, 0))
            if front:
                out.paste(cells[front], (i * CELL, CELL))
    out.paste(tool_art.tool_icon(icon_art(key, cells), ICON_BG), (0, CELL * rows))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", choices=list(PORTS), help="描く物（既定は 5 種）")
    ap.add_argument("--blender", help="Blender の実行ファイル")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "ports"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    for key in a.keys or PORTS:
        cells = render.cells(os.path.join(HERE, f"{key}.py"), os.path.join(os.path.abspath(a.work), key), blender=a.blender)
        level_greys(sheet(key, cells), GREY_SPREAD.get(key, 16)).save(os.path.join(PORTS_DIR, f"{key}.png"))
        print(f"[ports] {key}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
