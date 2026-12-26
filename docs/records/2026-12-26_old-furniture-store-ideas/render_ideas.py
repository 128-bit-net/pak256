"""#1330 の見本を Blender で描き、夜の灯りを足して、本番と同じ並びのシートにする。MIT License。

使い方（リポジトリの直下で。PATH の blender と Pillow・numpy が要る。1 案ずつ流す）:
    python -X utf8 docs/records/2026-12-26_old-furniture-store-ideas/render_ideas.py a [summer winter]
`sheets/old_store_<案>.png`（512x2048。夏の back・雪の back・夏の front・雪の front。1 マス 256px の 2x2 タイル。
表の行の並びは industry_art.table の lit と同じ）を書く。描かなかった季節の行は、前のシートのまま（無ければ空）。
灰色の後処理は鉄鋼の産業（steel_chain/blender/sheet.py の finish）と同じ。途中の絵とログは build/old_furniture_store/（git 無視）。
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "steel_chain", "blender"))
import sheet  # noqa: E402,F401  （道具の置き場を sys.path に足す）
import cells  # noqa: E402
import lit  # noqa: E402
import post  # noqa: E402
from PIL import Image  # noqa: E402

SEASONS = ("summer", "winter")
SITE = (256, 288)      # モデルの CELL / 2 と ORIGIN_Y


def fill_edge(full, parts):
    """敷地の下の 2 辺で 1 画素おきに空く画素を、すぐ上の画素の色で塗る（手前の歩道との間に、芝が点線で見えないように）。
    2x2 の街の建物の fill_edge（objects/city/large_buildings/blender/render_large_buildings.py）と同じ。今の産業の絵には掛かっていない"""
    px = full.load()
    for x in range(512):
        at = (SITE[0] - 256 + x, SITE[1] + min(x, 511 - x) // 2)
        up, side = (at[0], at[1] - 1), (SITE[0] - 256 + (x ^ 1), at[1])
        if px[at] != post.CLEAR or post.CLEAR in (px[up], px[side]):
            continue
        for (tx, ty), part in parts.items():
            wx, wy = cells.window(tx, ty, 2, 2, SITE)
            q = (up[0] - wx, up[1] - wy)
            if 0 <= q[0] < 256 and 0 <= q[1] < 255 and part.getpixel(q) != post.CLEAR:
                part.putpixel((q[0], q[1] + 1), px[up])
                px[at] = px[up]
                break


def main(key, *seasons):
    name = f"old_store_{key}"
    out = os.path.join(HERE, "sheets", f"{name}.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img = Image.open(out).convert("RGBA") if os.path.isfile(out) else Image.new("RGBA", (512, 2048), (0, 0, 0, 0))
    for season in seasons or SEASONS:
        t = time.time()
        w = os.path.join(ROOT, "build", "old_furniture_store", name, season)
        full, parts, _ = cells.render_site(os.path.join(HERE, f"{name}.py"), w, season, 2, 2, SITE)
        fill_edge(full, parts)
        sheet.finish(full, name)
        glow = os.path.join(w, f"{season}_glow.png")
        back, front = lit.layers(full, parts, os.path.join(w, f"{season}_light.png"), 2, 2, SITE, glow if os.path.isfile(glow) else None)
        i = SEASONS.index(season)
        for row, layer in ((i, back), (i + 2, front)):
            img.paste(layer, (0, 512 * row))
        print(f"{name} {season} {time.time() - t:.0f} 秒", flush=True)
    img.save(out, optimize=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
