"""バス停（pak256_bus_stop）の絵を Blender で書き出す（docs/stations.md）。MIT License。

blender/bus_stop.py を描かせ、16 列 × 5 行（下の 2 行は雪の絵）のシートを `objects/station/road_stops/bus_stop.png` に書く。表（.yaml）は draw_stops.py が書く（このスクリプトは書かない）。

使い方（Blender と Pillow・numpy が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/station/road_stops/blender/render_bus_stop.py
    python -X utf8 objects/station/road_stops/blender/render_bus_stop.py --work build/my_work
    python -X utf8 objects/station/road_stops/blender/render_bus_stop.py --variants b0 b0_snow   # 試し（シートは書かず、--work に <変種>.png を書く）
CI では流さない。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import stop_sheet as rc  # noqa: E402

KEY = "bus_stop"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル")
    ap.add_argument("--work", default=os.path.join(rc.ROOT, "build", "blender", "road_stops"), help="途中の絵とログの置き場")
    ap.add_argument("--variants", nargs="+", help="試し: この変種だけを描き、シートは書かない")
    a = ap.parse_args(argv)
    work = os.path.join(os.path.abspath(a.work), KEY)
    if a.variants:
        for name, im in rc.stop_sheet(os.path.join(HERE, f"{KEY}.py"), work, a.blender, variants=a.variants).items():
            im.save(os.path.join(work, f"{name}.png"))
        print(f"[road_stops] {KEY}: 試しの絵を {work} に書いた", flush=True)
        return
    sheet = rc.stop_sheet(os.path.join(HERE, f"{KEY}.py"), work, a.blender, sign=True, layouts=16)
    # 床の灯り（#1288）。待合室が奥の向き 0〜7 は後ろの絵、手前の向き 8〜15 は前の絵の床（光の掛かる画素は後ろの絵へ移す）
    seasons = (("", 0), (rc.SNOW, rc.SNOW_ROW))
    places = {f"b{i}{suffix}": (i, top) for suffix, top in seasons for i in range(8)}
    under = {f"f{i}{suffix}": (i, top) for suffix, top in seasons for i in range(8, 16)}
    places.update({f"f{i}{suffix}": (i, top + 1) for suffix, top in seasons for i in range(8, 16)})
    sheet, glow = rc.glow_sheet(sheet, work, places, under)
    glow.save(os.path.join(os.path.dirname(HERE), f"{KEY}_glow.png"))
    sheet.save(os.path.join(os.path.dirname(HERE), f"{KEY}.png"))
    print(f"[road_stops] {KEY}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
