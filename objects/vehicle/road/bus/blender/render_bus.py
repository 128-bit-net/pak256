"""Blender で描くバス（pak256_bus）の絵を書き出す（docs/blender-art.md・docs/vehicles.md）。MIT License。

同じフォルダの bus.py（Blender の中で動くモデル）を tools/blender で 8 方向描かせ、`objects/vehicle/road/bus/bus.png`
（2048x256、8 方向を横に並べた RGBA。向きの順は tools/vehicles.py の DIRECTIONS）に書く。表（bus.yaml）は
objects/vehicle/road/draw_vehicles.py が書く（このスクリプトは書かない）。会社の色の面（帯）は `tools/blender/post.py` が
会社の色1 の段にする（docs/player-color.md）。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/road/bus/blender/render_bus.py
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import post  # noqa: E402
import render  # noqa: E402
import vehicles as V  # noqa: E402

OUT = os.path.dirname(HERE)  # objects/vehicle/road/bus/


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "bus"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    work = os.path.abspath(a.work)
    cells = render.cells(os.path.join(HERE, "bus.py"), work, V.DIRECTIONS, a.blender, rgba=True)
    render.light_vehicle(cells, work, V.CELL)   # 夜の窓・前照灯・尾灯（tools/lights.py。#963）
    post.sheet([cells[d] for d in V.DIRECTIONS]).save(os.path.join(OUT, "bus.png"))
    print("[bus] bus.png を書いた", flush=True)


if __name__ == "__main__":
    main()
