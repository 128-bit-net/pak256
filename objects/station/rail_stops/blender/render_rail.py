"""線路・モノレール・狭軌・広軌の駅の絵を Blender で書き出す（docs/stations.md・#847・#848）。MIT License。

モデル（このフォルダか、monorail_stops/blender/）を描かせ、16 列（向き。行き止まりの駅は 4、両側ホーム・跨線橋は 8、片側ホームの跨線橋は 16。layouts()）× 5 行のシートを `objects/station/<置き場>/<物>.png` に書く（STOPS）。
狭軌・広軌は線路の駅と同じモデルで、道具の絵の地の色だけが違う。
0 行 = 後ろ（列 0〜7 は手前のホーム、8〜15 は奥のホームの全部。向きの番号は表で入れ替える。#1550）、1 行 = 前（0〜7 と、片側ホームの跨線橋の駅の 8〜15 の橋と柱。16 列でない駅は全部の列）、2 行 0 列 = 道具の絵、3・4 行 = 雪の後ろ・前。表（.yaml）は draw_stops.py が書く（このスクリプトは書かない）。

使い方（Blender と Pillow・numpy が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/station/rail_stops/blender/render_rail.py                    # 全部
    python -X utf8 objects/station/rail_stops/blender/render_rail.py train_station      # 名前を絞る
    python -X utf8 objects/station/rail_stops/blender/render_rail.py train_station --variants b0 f0   # 試し（シートは書かず、--work に <変種>.png を書く）
    python -X utf8 objects/station/rail_stops/blender/render_rail.py --assemble train_station_both   # 描かずに、分けて描いた途中の絵からシートを組む
CI では流さない。
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import stop_sheet as rc  # noqa: E402（tools/ と tools/blender/ の道も足す）
from greys import level_art  # noqa: E402

STATION = os.path.dirname(os.path.dirname(HERE))   # objects/station
ICON_RAIL = (84, 104, 134)
ICON_NARROW = (96, 124, 84)   # 狭軌の信号の道具の絵と同じ地の色
ICON_WIDE = (140, 74, 84)     # 広軌の信号の道具の絵と同じ地の色
BOTH_SIDES = {"train_station_terminus": 4, "train_station_both": 8, "train_station_bridge": 8}   # 1 枚の升に両側のホームがある駅の向きの数（#1086。draw_stops.py の VARIANTS と同じ）
SIDE_BRIDGE = "train_station_bridge_side"   # 片側ホームの跨線橋の駅（#1505）。橋は線路の上なので、16 の向き全部に前の絵がある
PLATFORMS = ("train_station_open", "train_station_open_both", "train_station_wait", "train_station_wait_both")   # 屋根の無い・待合室のあるホーム（#1303。狭軌・広軌は #1381）
OLD = {"train_station_wood": "train_station", "train_station_both_wood": "train_station_both",
       "train_station_terminus_wood": "train_station_terminus", "freight_station_brick": "freight_station",
       **{f"{k}_wood": k for k in PLATFORMS}}   # 1900〜1949 年の古い姿（#1520・#1524）→ 向きの数が同じ今の駅
HALTS = ("train_station_halt", "train_station_halt_plank")   # 小さい無人駅の低くて狭いホーム（土盛り・木の板。#1698。標準軌と狭軌）
_MONO = os.path.join(STATION, "monorail_stops", "blender")
# 名前 → (モデル, 書く置き場, 道具の絵の地の色)
STOPS = {
    **{k: (os.path.join(HERE, f"{k}.py"), "rail_stops", ICON_RAIL)
       for k in ("train_station", "freight_station", "train_station_elev", "freight_station_elev", *BOTH_SIDES, *PLATFORMS, SIDE_BRIDGE, *OLD, *HALTS)},
    **{f"{g}_{k}": (os.path.join(HERE, f"{k}.py"), f"{g}_stops", bg)
       for g, bg in (("narrow", ICON_NARROW), ("wide", ICON_WIDE))
       for k in ("train_station", "freight_station", *BOTH_SIDES, *PLATFORMS, SIDE_BRIDGE, *OLD, *(HALTS if g == "narrow" else ()))},
    **{k: (os.path.join(_MONO, f"{k}.py"), "monorail_stops", ICON_RAIL)
       for k in ("monorail_station", "monorail_station_elev")},
}
LAYOUTS = 16
GLOWS = tuple(k for k in STOPS if k not in ("train_station_elev", "freight_station_elev"))   # 床の灯りの絵（<物>_glow.png）を書く駅（#1288）。高架の駅には灯具が無い


def layouts(key):
    """(シートの列の数, 前の絵のある向きの数)。"""
    key = next((now for old, now in OLD.items() if key.endswith(old)), key)
    n = next((n for k, n in BOTH_SIDES.items() if key.endswith(k)), None)
    if key.endswith(PLATFORMS) and key.endswith("_both"):
        n = 8
    if n:
        return n, n
    return LAYOUTS, LAYOUTS if key.endswith(SIDE_BRIDGE) else 8


def places(key="train_station"):
    """{変種の名前: (列, 行)}。道具の絵は含めない。"""
    back, front = layouts(key)
    return {f"{k}{i}{suffix}": (i, row + top) for suffix, top in (("", 0), (rc.SNOW, rc.SNOW_ROW))
            for row, (k, n) in enumerate((("b", back), ("f", front))) for i in range(n)}


def sheet(cells, icon_bg, key):
    """変種の絵 {名前: 絵} をシートに組む。"""
    n = rc.CELL
    out = Image.new("RGB", (n * layouts(key)[0], n * (rc.SNOW_ROW + 2)), rc.tool_art.CLEAR)
    for name, (col, row) in places(key).items():
        out.paste(cells[name], (col * n, row * n))
    out.paste(rc.tool_art.tool_icon(cells["icon"], icon_bg, key), (0, n * 2))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", help=f"描く物（既定は全部: {' '.join(STOPS)}）")
    ap.add_argument("--blender", help="Blender の実行ファイル")
    ap.add_argument("--work", default=os.path.join(rc.ROOT, "build", "blender", "rail_stops"), help="途中の絵とログの置き場")
    ap.add_argument("--variants", nargs="+", help="試し: この変種だけを描き、シートは書かない")
    ap.add_argument("--assemble", action="store_true", help="描かずに、--work の途中の絵（全部の変種）からシートを組む")
    a = ap.parse_args(argv)
    unknown = [k for k in a.keys if k not in STOPS]
    if unknown:
        ap.error(f"知らない名前: {unknown}（{list(STOPS)}）")
    for key in a.keys or STOPS:
        model, folder, icon_bg = STOPS[key]
        work = os.path.join(os.path.abspath(a.work), key)
        names = a.variants or [*places(key), "icon"]
        if a.assemble:
            cells = {v: rc.post.cell(os.path.join(work, f"{v}_raw.png"), rc.CELL * rc.render.iconsize.scale(v, rc.CELL), os.path.join(work, f"{v}_mask.png")) for v in names}
        else:
            cells = rc.render.cells(model, work, names, a.blender)
        if a.variants:
            for name, im in cells.items():
                im.save(os.path.join(work, f"{name}.png"))
            print(f"[rail_stops] {key}: 試しの絵を {work} に書いた", flush=True)
            continue
        out = level_art(sheet(cells, icon_bg, key), f"station/{folder}/{key}")
        out = rc.lit_sheet(out, work, places(key))
        if key in GLOWS:
            out, glow = rc.glow_sheet(out, work, {n: p for n, p in places(key).items() if n.startswith("b")})
            glow.save(os.path.join(STATION, folder, f"{key}_glow.png"))
            if key.endswith((*PLATFORMS, *OLD, *HALTS)):   # 光の打ち消しで灰色の段がずれた画素をそろえ直す（ほかの駅の絵は変えない）
                out = level_art(out, f"station/{folder}/{key}")
        out.save(os.path.join(STATION, folder, f"{key}.png"))
        print(f"[rail_stops] {key}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
