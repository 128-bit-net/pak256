"""トラックの荷役所（pak256_truck_stop と、1900〜1949 年のれんがの pak256_truck_stop_brick。#1476）の絵を Blender で書き出す（docs/stations.md）。MIT License。

blender/<物>.py を描かせ、8 列 × 5 行（下の 2 行は雪の絵）のシートを `objects/station/road_stops/<物>.png` に書く。表（.yaml）は draw_stops.py が書く（このスクリプトは書かない）。

使い方（Blender と Pillow・numpy が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/station/road_stops/blender/render_truck_stop.py                    # 2 種
    python -X utf8 objects/station/road_stops/blender/render_truck_stop.py truck_stop_brick   # 名前を絞る
    python -X utf8 objects/station/road_stops/blender/render_truck_stop.py --work build/my_work
CI では流さない。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import stop_sheet as rc  # noqa: E402

KEYS = ("truck_stop", "truck_stop_brick")
SIGN_KEYS = ("truck_stop_brick",)   # 標識が夜に灯る物（今の荷役所の標識は灯さない）


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", choices=KEYS, help="描く物（既定は 2 種）")
    ap.add_argument("--blender", help="Blender の実行ファイル")
    ap.add_argument("--work", default=os.path.join(rc.ROOT, "build", "blender", "road_stops"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    for key in a.keys or KEYS:
        sheet = rc.stop_sheet(os.path.join(HERE, f"{key}.py"), os.path.join(os.path.abspath(a.work), key), a.blender, sign=key in SIGN_KEYS)
        sheet.save(os.path.join(os.path.dirname(HERE), f"{key}.png"))
        print(f"[road_stops] {key}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
