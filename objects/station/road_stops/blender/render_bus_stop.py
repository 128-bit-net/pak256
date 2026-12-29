"""バス停（pak256_bus_stop と、1900〜1949 年の木造の pak256_bus_stop_wood。#1476）の絵を Blender で書き出す（docs/stations.md）。MIT License。

blender/<物>.py を描かせ、16 列 × 5 行（下の 2 行は雪の絵）のシートを `objects/station/road_stops/<物>.png` に、床の灯りのシートを `<物>_glow.png` に書く。表（.yaml）は draw_stops.py が書く（このスクリプトは書かない）。

使い方（Blender と Pillow・numpy が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/station/road_stops/blender/render_bus_stop.py                  # 2 種
    python -X utf8 objects/station/road_stops/blender/render_bus_stop.py bus_stop_wood    # 名前を絞る
    python -X utf8 objects/station/road_stops/blender/render_bus_stop.py --work build/my_work
    python -X utf8 objects/station/road_stops/blender/render_bus_stop.py bus_stop --variants b0 b0_snow   # 試し（シートは書かず、--work に <変種>.png を書く）
CI では流さない。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import stop_sheet as rc  # noqa: E402

KEYS = ("bus_stop", "bus_stop_wood")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", choices=KEYS, help="描く物（既定は 2 種）")
    ap.add_argument("--blender", help="Blender の実行ファイル")
    ap.add_argument("--work", default=os.path.join(rc.ROOT, "build", "blender", "road_stops"), help="途中の絵とログの置き場")
    ap.add_argument("--variants", nargs="+", help="試し: この変種だけを描き、シートは書かない")
    a = ap.parse_args(argv)
    for key in a.keys or KEYS:
        work = os.path.join(os.path.abspath(a.work), key)
        if a.variants:
            for name, im in rc.stop_sheet(os.path.join(HERE, f"{key}.py"), work, a.blender, variants=a.variants).items():
                im.save(os.path.join(work, f"{name}.png"))
            print(f"[road_stops] {key}: 試しの絵を {work} に書いた", flush=True)
            continue
        sheet = rc.stop_sheet(os.path.join(HERE, f"{key}.py"), work, a.blender, sign=True, layouts=16)
        sheet, glow = rc.side_glow_sheet(sheet, work)
        glow.save(os.path.join(os.path.dirname(HERE), f"{key}_glow.png"))
        sheet.save(os.path.join(os.path.dirname(HERE), f"{key}.png"))
        print(f"[road_stops] {key}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
