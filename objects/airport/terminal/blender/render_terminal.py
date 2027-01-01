"""空港のターミナル 4 種の絵（本館・ウイング・前の広場は 4 つの向き、両側の搭乗棟は 2 つの向き × 夏・雪と、夜の灯り・道具の絵）を Blender で描いて書き出す（docs/airport.md・#1450）。MIT License。

敷地の全体を 1 枚に描き、升の番号の絵で升ごとのセルに切る（駅舎の render_houses.py と同じ組み方）。舗装には、空港の建物と同じ粒を入れる。
シートの並びは ../draw_terminal.py。表（.yaml）は書かない。
    python -X utf8 objects/airport/terminal/blender/render_terminal.py
    python -X utf8 objects/airport/terminal/blender/render_terminal.py air_terminal --only r0 r0_snow   # 途中の絵だけ
    python -X utf8 objects/airport/terminal/blender/render_terminal.py air_terminal --assemble          # 描かずに PNG を組む
途中の絵とログは build/blender/terminal/<名前>/（git 無視）。CI では流さない（Blender が要る）。
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)   # objects/airport/terminal/
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path[:0] = [OUT, os.path.join(ROOT, "objects", "airport"), os.path.join(ROOT, "objects", "industry", "blender"), os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
import cells  # noqa: E402
import iconsize  # noqa: E402
import lit  # noqa: E402
import pavement as pv  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
import shadow  # noqa: E402
import terminal_layout as D  # noqa: E402
import tool_art  # noqa: E402
from draw_terminal import BACK, FRONT, ICON  # noqa: E402
from greys import level_art, level_greys  # noqa: E402

CELL = 256
FULL = {1: 256, 2: 512}                       # 全体の絵の大きさ（モデルの CELL と同じ）
SITE_ORIGIN = {1: (128, 192), 2: (256, 320)}  # 全体の絵の中の、敷地の中心の地面
ICON_BG = (84, 104, 134)                      # 線路の駅の道具の絵と同じ地の色
VARIANTS = tuple(f"r{i}{w}" for w in ("", "_snow") for i in range(D.LAYOUTS)) + ("icon",)
GREY = (16, 5)                                # 灰色とみなす幅（tools/test_air.py の 16 ビットの色の検査と同じ。石の壁は幅が 13 ほどある）
CONCRETE = 1                                  # 地面のマスクの値（舗装）


def grained(img, path, origin):
    """舗装（駐機場と同じ灰）に、空港の建物と同じ粒を入れる。面は描くときに書いた地面のマスクで決める。"""
    with Image.open(path) as raw:
        mask = np.asarray(raw.convert("RGBA").getchannel("R"))
    ss = mask.shape[0] // img.height
    hit = (mask.reshape(img.height, ss, img.width, ss) == CONCRETE).sum((1, 3)) * 2 > ss * ss
    return Image.fromarray(pv.grain_concrete(np.asarray(img.convert("RGB")), hit, origin))


def variants(key):
    """物 key の描く変種（向きの数だけ。道具の絵は最後）。"""
    return tuple(v for v in VARIANTS if v == "icon" or int(v[1]) < D.LAYOUT_COUNT[key])


def sheet(key, work):
    """途中の絵から、物 key のシート（RGBA。透明は α 0）を組む。"""
    n = D.THINGS[key]
    out = Image.new("RGBA", (CELL * n * D.LAYOUT_COUNT[key], CELL * (ICON + 1)), (0, 0, 0, 0))
    for v in variants(key)[:-1]:
        i, season = int(v[1]), int(v.endswith("_snow"))
        nx, ny = D.size(key, i)
        full, parts, _ = cells.assemble(work, v, nx, ny, SITE_ORIGIN[n], player=os.path.isfile(os.path.join(work, f"{v}_mask.png")))   # 前の広場には会社の色が無い
        full = grained(level_greys(level_art(full, f"airport/terminal/{key}"), *GREY), os.path.join(work, f"{v}_ground.png"), cells.window(0, 0, nx, ny, SITE_ORIGIN[n]))
        full = level_greys(full, *GREY)   # 粒で 3 色がそろって動いた画素の、残りの段ずれ
        full.save(os.path.join(work, f"full_{v}.png"))
        glow = os.path.join(work, f"{v}_glow.png")   # 街灯の無い物（搭乗棟）には無い
        layers = lit.layers(full, parts, os.path.join(work, f"{v}_light.png"), nx, ny, SITE_ORIGIN[n], glow if os.path.isfile(glow) else None)
        layers = (level_greys(layers[0], *GREY), layers[1])   # 灯りの昼の打ち消しで下の色がずれる画素
        for row, img in zip((BACK, FRONT), layers):
            for y in range(ny):
                for x in range(nx):
                    cell = img.crop((x * CELL, y * CELL, (x + 1) * CELL, (y + 1) * CELL))
                    if row == BACK:   # 舗装の下の辺の空きを塞ぐ（#1494）
                        half = CELL // 2   # 内側の辺は隣の升の絵が覆う。外側の辺（左下 = y の端、右下 = x の端）だけ塞ぐ
                        done = shadow.fill_edge(cell)
                        if y != ny - 1:
                            done.paste(cell.crop((0, 0, half, CELL)), (0, 0))
                        if x != nx - 1:
                            done.paste(cell.crop((half, 0, CELL, CELL)), (half, 0))
                        cell = done
                    out.paste(cell, (D.cell(key, i, x, y) * CELL, (row + season) * CELL))
    size = FULL[n] * iconsize.scale("icon", FULL[n])
    mask = os.path.join(work, "icon_mask.png")
    art = post.cell(os.path.join(work, "icon_raw.png"), size, mask if os.path.isfile(mask) else None)
    icon = level_greys(tool_art.tool_icon(art, ICON_BG, key).convert("RGBA"), *GREY)
    out.paste(icon, (0, ICON * CELL), tool_art.mask(icon.convert("RGB")))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", help=f"描く物（既定は全部: {' '.join(D.THINGS)}）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "terminal"), help="途中の絵とログの置き場")
    ap.add_argument("--only", nargs="+", choices=VARIANTS, help="描く変種。途中の絵だけを描く")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵（全部の変種）からシートを組む")
    a = ap.parse_args(argv)
    unknown = [k for k in a.keys if k not in D.THINGS]
    if unknown:
        ap.error(f"知らない名前: {unknown}（{list(D.THINGS)}）")
    if a.only and a.assemble:
        ap.error("--only と --assemble は一緒に使わない")
    for key in a.keys or D.THINGS:
        work = os.path.join(os.path.abspath(a.work), key)
        os.makedirs(work, exist_ok=True)
        if not a.assemble:
            render.run_blender(render.command(render.find_blender(a.blender), os.path.join(HERE, f"{key}.py"), work, a.only or variants(key)),
                               os.path.join(work, "blender.log"))
        if a.only:
            print(f"[terminal] {key} の {' '.join(a.only)} を {work} に描いた（PNG は --assemble で組む）", flush=True)
            continue
        sheet(key, work).save(os.path.join(OUT, f"{key}.png"), optimize=True)
        print(f"[terminal] {key}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
