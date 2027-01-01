"""空に浮く物（飛行船・気球）の描くスクリプトの中身と、絵の後処理（#1714。元は render_airship.py の #1713）。MIT License。

呼ぶ側は tools/blender を import の場所に足しておく。
"""
import argparse
import os

import numpy as np
import post
import render
import vehicles as V
from greys import level_steps
from PIL import Image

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


def finish(cells, work, cell=CELL):
    """描いたセル {向き: RGBA} の灰色の段をそろえ、夜の窓・灯を光る色にする。"""
    for img in cells.values():
        a = np.array(img)
        a[..., :3] = np.where(a[..., 3:] > 0, even_cloth(level_steps(a[..., :3])), 0)
        img.paste(Image.fromarray(a, img.mode))
    render.light_vehicle(cells, work, cell)


def main(model, doc, argv=None, cell=CELL, timeout=None, loads=()):
    """render_<物>.py の中身。model（<物>/blender/<物>.py）を 8 方向描かせ、物のフォルダの <物>.png に書く。
    cell はモデルの CELL と同じ値、timeout は Blender の 1 回の呼び出しの待ち時間（秒。省くと render.TIMEOUT）。
    loads は積み荷の変種の印（例: ("e", "f")）。渡すと、モデルの変種は 印_向き で、シートは印ごとに 1 段。"""
    here, key = os.path.dirname(model), os.path.splitext(os.path.basename(model))[0]
    ap = argparse.ArgumentParser(description=doc.splitlines()[0])
    ap.add_argument("directions", nargs="*", help=f"描く向き（{' '.join(V.DIRECTIONS)}。省くと全部で、PNG を書く）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(render.ROOT, "build", "blender", f"air_{key}"), help="途中の絵とログの置き場（git 無視）")
    ap.add_argument("--out", default=os.path.dirname(here), help="シートの置き場（既定は物のフォルダ）")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵（全部の向き）からシートだけ組む")
    a = ap.parse_args(argv)
    unknown = [d for d in a.directions if d not in V.DIRECTIONS]
    if unknown:
        ap.error(f"知らない向き: {' '.join(unknown)}")
    if a.assemble and a.directions:
        ap.error("--assemble は向きと一緒に使わない")
    work = os.path.abspath(a.work)
    picked = tuple(d for d in V.DIRECTIONS if d in a.directions) or V.DIRECTIONS
    rows = [f"{load}_" for load in loads] or [""]
    variants = tuple(row + d for row in rows for d in picked)
    if a.assemble:
        cells = {d: post.cell(os.path.join(work, f"{d}_raw.png"), cell, os.path.join(work, f"{d}_mask.png"), rgba=True) for d in variants}
    else:
        cells = render.cells(model, work, variants, a.blender, cell=cell, rgba=True, timeout=timeout)
    finish(cells, work, cell)
    if picked != V.DIRECTIONS:
        for d in variants:
            cells[d].save(os.path.join(work, f"{d}_cell.png"))
        print(f"[{key}] {' '.join(picked)} を {work} に描いた（PNG は全部の向きがそろったときだけ書く）", flush=True)
        return
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(os.path.abspath(a.out), f"{key}.png")
    strips = [post.sheet([cells[row + d] for d in V.DIRECTIONS]) for row in rows]
    sheet = Image.new(strips[0].mode, (strips[0].width, strips[0].height * len(strips)))
    for i, strip in enumerate(strips):
        sheet.paste(strip, (0, i * strip.height))
    sheet.save(path)
    print(f"[{key}] {path} を書いた", flush=True)
