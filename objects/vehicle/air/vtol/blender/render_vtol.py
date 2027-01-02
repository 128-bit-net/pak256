"""Blender で描く垂直離着陸の旅客機（2035 年。#1814 の見本の案 A）の絵を書き出す（docs/blender-art.md）。MIT License。

このフォルダの vtol.py（Blender の中で動くモデル）を描き、灰色の段をそろえ、回転翼の羽根（../../blender/rotor_blades.py。置き方は vtol_layout.py）を重ねて、
vtol.png（256 のセル・8 方向の RGBA）に書く。見本なので --out で物のフォルダの外へ書く:
    python -X utf8 objects/vehicle/air/vtol/blender/render_vtol.py --out build/vtol
案 B は render_vtol_b.py（このファイルの main を、別のモデルと置き方で呼ぶ）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
for folder in (os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools"), os.path.join(HERE, "..", "..", "blender")):
    sys.path.insert(0, folder)
import post  # noqa: E402
import render  # noqa: E402
import rotor_blades  # noqa: E402
import vehicles as V  # noqa: E402
import vtol_layout as T  # noqa: E402
from greys import level_greys  # noqa: E402

CELL = 256


def main(argv=None, key="vtol", centres=T.CENTRES_A, doc=__doc__):
    ap = argparse.ArgumentParser(description=doc.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", f"air_{key}"), help="途中の絵とログの置き場（git 無視）")
    ap.add_argument("--out", default=os.path.dirname(HERE), help="シートの置き場（既定は物のフォルダ）")
    a = ap.parse_args(argv)
    work = os.path.abspath(a.work)
    cells = render.cells(os.path.join(HERE, f"{key}.py"), work, V.DIRECTIONS, a.blender, cell=CELL, rgba=True)
    for img in cells.values():
        level_greys(img)
    render.light_vehicle(cells, work, CELL)
    rotors = [rotor_blades.Rotor(c, T.RADIUS, T.BLADES, T.BLADE_HALF, T.HUB_R) for c in centres]
    for d, img in cells.items():
        rotor_blades.draw(img, d, [(r, T.phase(d, k)) for k, r in enumerate(rotors)])
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(os.path.abspath(a.out), f"{key}.png")
    post.sheet([cells[d] for d in V.DIRECTIONS]).save(path)
    print(f"[{key}] {path} を書いた", flush=True)


if __name__ == "__main__":
    main()
