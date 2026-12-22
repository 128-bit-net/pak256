"""線路の駅の絵を Blender で書き出す（docs/stations.md・#847）。MIT License。

`<物>.py`（このフォルダ）を描かせ、16 列（向き）× 3 行のシートを `objects/station/rail_stops/<物>.png` に書く。
0 行 = 後ろ（0〜7 はホーム、8〜15 は奥のホームの全部）、1 行 = 前（0〜7 だけ）、2 行 0 列 = 道具の絵。表（.yaml）は draw_stops.py が書く（このスクリプトは書かない）。

使い方（Blender と Pillow・numpy が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/station/rail_stops/blender/render_rail.py                    # 全部
    python -X utf8 objects/station/rail_stops/blender/render_rail.py train_station      # 名前を絞る
    python -X utf8 objects/station/rail_stops/blender/render_rail.py train_station --variants b0 f0   # 試し（シートは書かず、--work に <変種>.png を書く）
CI では流さない。
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import stop_sheet as rc  # noqa: E402（tools/ と tools/blender/ の道も足す）

KEYS = ("train_station", "freight_station", "train_station_elev", "freight_station_elev")
LAYOUTS = 16
ICON_BG = (84, 104, 134)   # draw_stops.py の ICON_BG と同じ


def sheet(cells):
    """変種の絵 {名前: 絵} をシートに組む。"""
    n = rc.CELL
    out = Image.new("RGB", (n * LAYOUTS, n * 3), rc.tool_art.CLEAR)
    for i in range(LAYOUTS):
        out.paste(cells[f"b{i}"], (i * n, 0))
        if i < 8:
            out.paste(cells[f"f{i}"], (i * n, n))
    out.paste(rc.tool_art.tool_icon(cells["icon"], ICON_BG), (0, n * 2))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", help=f"描く物（既定は全部: {' '.join(KEYS)}）")
    ap.add_argument("--blender", help="Blender の実行ファイル")
    ap.add_argument("--work", default=os.path.join(rc.ROOT, "build", "blender", "rail_stops"), help="途中の絵とログの置き場")
    ap.add_argument("--variants", nargs="+", help="試し: この変種だけを描き、シートは書かない")
    a = ap.parse_args(argv)
    unknown = [k for k in a.keys if k not in KEYS]
    if unknown:
        ap.error(f"知らない名前: {unknown}（{list(KEYS)}）")
    names = [f"b{i}" for i in range(LAYOUTS)] + [f"f{i}" for i in range(8)] + ["icon"]
    for key in a.keys or KEYS:
        work = os.path.join(os.path.abspath(a.work), key)
        cells = rc.render.cells(os.path.join(HERE, f"{key}.py"), work, a.variants or names, a.blender)
        if a.variants:
            for name, im in cells.items():
                im.save(os.path.join(work, f"{name}.png"))
            print(f"[rail_stops] {key}: 試しの絵を {work} に書いた", flush=True)
            continue
        sheet(cells).save(os.path.join(os.path.dirname(HERE), f"{key}.png"))
        print(f"[rail_stops] {key}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
