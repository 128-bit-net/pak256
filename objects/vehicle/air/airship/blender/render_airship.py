"""Blender で描く小型の旅客飛行船（pak256_airship）の絵を書き出す（docs/blender-art.md・#1713）。MIT License。

このフォルダの airship.py（Blender の中で動くモデル）を描き、灰色と布の色の段をそろえて、物のフォルダの airship.png（512 のセル・8 方向の RGBA）に書く。
表（.yaml）はこのスクリプトは書かない。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/vehicle/air/airship/blender/render_airship.py
    python -X utf8 objects/vehicle/air/airship/blender/render_airship.py sw se     # 方向を絞った試し（PNG は書かない）
    python -X utf8 objects/vehicle/air/airship/blender/render_airship.py --out build/airship   # 別の場所へ書く
    python -X utf8 objects/vehicle/air/airship/blender/render_airship.py --assemble   # 描かずに、途中の絵から組む
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import post  # noqa: E402
import render  # noqa: E402
import vehicles as V  # noqa: E402
from greys import level_steps  # noqa: E402

KEY = "airship"
CELL = 512


def even_cloth(rgb):
    """生成りの布の画素の色味を、明るさの段（緑）ごとに 1 つにそろえる。本体は R・G・B を別々に 8 段きざみに切り捨てるので、
    そのままだと丸みの濃淡の中に、桃色と緑がかった帯が混ざる（greys.level_steps は灰色だけをそろえる）。値は描いた布の平均の比"""
    v = rgb.astype(np.int32)
    r, g, b = v[..., 0], v[..., 1], v[..., 2]
    cloth = (g >= 80) & (r * 100 > g * 104) & (r * 100 < g * 120) & (b * 100 > g * 73) & (b * 100 < g * 88)
    level, low = g >> 3, g & 7
    even = np.stack([(level + (level * 115 + 500) // 1000) * 8 + low, g, (level - (level * 197 + 500) // 1000) * 8 + low], axis=-1)
    return np.where(cloth[..., None], np.clip(even, 0, 255), v).astype(np.uint8)


def finish(cells, work):
    """描いたセル {向き: RGBA} の灰色の段をそろえ、夜の窓・灯を光る色にする。"""
    for img in cells.values():
        a = np.array(img)
        a[..., :3] = np.where(a[..., 3:] > 0, even_cloth(level_steps(a[..., :3])), 0)
        img.paste(Image.fromarray(a, img.mode))
    render.light_vehicle(cells, work, CELL)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("directions", nargs="*", help=f"描く向き（{' '.join(V.DIRECTIONS)}。省くと全部で、PNG を書く）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "air_airship"), help="途中の絵とログの置き場（git 無視）")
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
        cells = render.cells(os.path.join(HERE, "airship.py"), work, picked, a.blender, cell=CELL, rgba=True)
    finish(cells, work)
    if picked != V.DIRECTIONS:
        for d in picked:
            cells[d].save(os.path.join(work, f"{d}_cell.png"))
        print(f"[{KEY}] {' '.join(picked)} を {work} に描いた（PNG は全部の向きがそろったときだけ書く）", flush=True)
        return
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(os.path.abspath(a.out), "airship.png")
    post.sheet([cells[d] for d in V.DIRECTIONS]).save(path)
    print(f"[{KEY}] {path} を書いた", flush=True)


if __name__ == "__main__":
    main()
