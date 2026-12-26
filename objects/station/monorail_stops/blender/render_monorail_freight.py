"""地上のモノレールの貨物の駅（#1114）の絵を Blender で書き出す（docs/stations.md の「モノレールの貨物」）。MIT License。

モデル monorail_freight_station.py を描かせ、8 列 × 5 行のシートを objects/station/monorail_stops/monorail_freight_station.png に書く。
列は layout.py の FREIGHT_COLUMNS（置き場が手前・奥 × クレーンのある升・無い升 × 桁が南北・東西）。
行は、停留所のシート（stop_sheet.py）と同じ並び: 0 行 = 後ろ、1 行 = 前、2 行 0 列 = 道具の絵、3・4 行 = 雪の後ろ・前。
線路の駅（render_rail.py）と違い、奥の向きの列にも前の絵がある（クレーンの桁の側の脚と主げた）。奥の向きの置き場だけの升の前の絵は、レールの土台も後ろの絵なので空。
夜の灯りは、シートの画素を不透明の光る色に置き換える（tools/lights.py の opaque）。街灯の下の床の光だけは別の絵（_glow.png。#1288）。表（.yaml）は書かない（#1080）。

使い方（Blender と Pillow・numpy が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/station/monorail_stops/blender/render_monorail_freight.py
    python -X utf8 objects/station/monorail_stops/blender/render_monorail_freight.py --variants b0 f0   # 試し・分けて描くとき（シートは書かない）
    python -X utf8 objects/station/monorail_stops/blender/render_monorail_freight.py --assemble         # 描かずに、途中の絵からシートを組む
CI では流さない。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import stop_sheet as rc  # noqa: E402（tools/ と tools/blender/ の道も足す）
from greys import level_art  # noqa: E402

KEY = "monorail_freight_station"
MODEL = os.path.join(HERE, "monorail_freight_station.py")
OUT = os.path.join(HERE, "..", "monorail_freight_station.png")
ICON_BG = (84, 104, 134)     # 道具の絵の地の色（モノレールの旅客の駅と同じ）


def places():
    """{変種の名前: (列, 行)}。道具の絵は含めない。"""
    return {f"{k}{i}{suffix}": (i, row + top) for suffix, top in (("", 0), (rc.SNOW, rc.SNOW_ROW)) for row, k in enumerate("bf") for i in range(rc.LAYOUTS)}


def sheet(cells):
    """変種の絵 {名前: 絵} をシートに組む。"""
    n = rc.CELL
    out = rc.Image.new("RGB", (n * rc.LAYOUTS, n * (rc.SNOW_ROW + 2)), rc.tool_art.CLEAR)
    for name, (col, row) in places().items():
        out.paste(cells[name], (col * n, row * n))
    out.paste(rc.tool_art.tool_icon(cells["icon"], ICON_BG, KEY), (0, n * 2))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル")
    ap.add_argument("--work", default=os.path.join(rc.ROOT, "build", "blender", KEY), help="途中の絵とログの置き場")
    ap.add_argument("--variants", nargs="+", help="この変種だけを描き、シートは書かない（--work に <変種>.png も書く）")
    ap.add_argument("--assemble", action="store_true", help="描かずに、--work の途中の絵（全部の変種）からシートを組む")
    a = ap.parse_args(argv)
    work = os.path.abspath(a.work)
    names = a.variants or [*places(), "icon"]
    if a.assemble:
        cells = {v: rc.post.cell(os.path.join(work, f"{v}_raw.png"), rc.CELL * rc.render.iconsize.scale(v, rc.CELL), os.path.join(work, f"{v}_mask.png")) for v in names}
    else:
        cells = rc.render.cells(MODEL, work, names, a.blender, timeout=3600)
    if a.variants:
        for name, im in cells.items():
            im.save(os.path.join(work, f"{name}.png"))
        print(f"[{KEY}] 試しの絵を {work} に書いた", flush=True)
        return
    out = rc.lit_sheet(level_art(sheet(cells), "station/monorail_stops/monorail_freight_station"), work, places())
    out, glow = rc.glow_sheet(out, work, {n: p for n, p in places().items() if n.startswith("b")})   # 床の灯り（#1288）
    glow.save(OUT.replace(".png", "_glow.png"))
    out.save(OUT)
    print(f"[{KEY}] {KEY}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
