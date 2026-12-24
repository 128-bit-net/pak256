"""Blender で描く旅客ヘリ（pak256_helicopter）の絵を書き出す（docs/blender-art.md・#1081）。MIT License。

このフォルダの helicopter.py（Blender の中で動くモデル）を描き、灰色の段をそろえ、回転翼の羽根（../../blender/rotor_blades.py）を重ねて、
物のフォルダの helicopter.png（256 のセル・8 方向の RGBA）に書く。羽根の位相は helicopter_layout.py。表（.yaml）はこのスクリプトは書かない。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/air/helicopter/blender/render_helicopter.py
    python -X utf8 objects/vehicle/air/helicopter/blender/render_helicopter.py sw se     # 方向を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/air/helicopter/blender/render_helicopter.py --out build/helicopter   # 別の場所へ書く
    python -X utf8 objects/vehicle/air/helicopter/blender/render_helicopter.py --assemble   # 位相だけを変えたとき（描かずに、途中の絵から組む）
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import helicopter_layout as H  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
import rotor_blades  # noqa: E402
import vehicles as V  # noqa: E402
from greys import level_greys  # noqa: E402

KEY = "helicopter"
CELL = 256
MAIN = rotor_blades.Rotor((H.LENGTH / 2 - H.MAST_A, 0.0, H.MAST_Z), H.RADIUS, 4, H.BLADE_HALF, H.HUB_R)


def finish(cells, work):
    """描いたセル {向き: RGBA} の灰色の段をそろえ、夜の窓・灯を光る色にし、羽根を重ねる。"""
    for img in cells.values():
        level_greys(img)
    render.light_vehicle(cells, work, CELL)
    for d, img in cells.items():
        rotor_blades.draw(img, d, [(MAIN, H.PHASES[d])])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("directions", nargs="*", help=f"描く向き（{' '.join(V.DIRECTIONS)}。省くと全部で、PNG を書く）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "air_helicopter"), help="途中の絵とログの置き場（git 無視）")
    ap.add_argument("--out", default=os.path.dirname(HERE), help="シートの置き場（既定は物のフォルダ）")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵（全部の向き）からシートだけ組む")
    a = ap.parse_args(argv)
    unknown = [d for d in a.directions if d not in V.DIRECTIONS]
    if unknown:
        ap.error(f"知らない向き: {' '.join(unknown)}")
    if a.assemble and a.directions:
        ap.error("--assemble は向きと一緒に使わない")
    work = os.path.abspath(a.work)
    picked = tuple(d for d in V.DIRECTIONS if d in a.directions) or V.DIRECTIONS
    if a.assemble:
        cells = {d: post.cell(os.path.join(work, f"{d}_raw.png"), CELL, os.path.join(work, f"{d}_mask.png"), rgba=True) for d in picked}
    else:
        cells = render.cells(os.path.join(HERE, "helicopter.py"), work, picked, a.blender, cell=CELL, rgba=True)
    finish(cells, work)
    if picked != V.DIRECTIONS:
        for d in picked:
            cells[d].save(os.path.join(work, f"{d}_cell.png"))
        print(f"[{KEY}] {' '.join(picked)} を {work} に描いた（PNG は全部の向きがそろったときだけ書く）", flush=True)
        return
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(os.path.abspath(a.out), "helicopter.png")
    post.sheet([cells[d] for d in V.DIRECTIONS]).save(path)
    print(f"[{KEY}] {path} を書いた", flush=True)


if __name__ == "__main__":
    main()
