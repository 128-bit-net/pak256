"""食料品店の絵（2x2 タイルのシート。夏の 2 行の下に雪の 2 行、その下に夜の灯りの front の夏・雪）を Blender で描いて書き出す（#1606）。MIT License。

1960 年からの形（food_store.py）。1959 年までの形は render_food_store_1900.py が、ここの部品で描く。
敷地の手前の 2 辺の空く画素は塗り（歩道との間に芝が点線で見えないように）、灰色の段は鉄鋼の産業と同じ後処理でそろえる。動く部品は無い。

使い方（Blender と Pillow と numpy が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/industry/food_chain/blender/render_food_store.py
途中の絵とログは build/blender/food_store/（git 無視）。全体の 1 枚（夏・雪）も、そこの full_summer.png・full_winter.png に書く。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "steel_chain", "blender"))
import sheet  # noqa: E402  （道具の置き場も sys.path に足す）
import cells  # noqa: E402
import greys  # noqa: E402
import lit  # noqa: E402
from PIL import Image  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "wood_chain", "blender"))
from render_furniture_store_b import fill_edge  # noqa: E402
sys.path.insert(0, os.path.dirname(HERE))
from draw_food_chain import STORE_NEW  # noqa: E402

OUT = os.path.dirname(HERE)  # objects/industry/food_chain/
SITE = (256, 288)            # 全体の絵の中の、敷地の中心の地面（モデルの CELL / 2 と ORIGIN_Y）
# 灰色の段をそろえる絵の名前（tools/greys.py の登録。名前は test_greys.py の levelled_names が拾う）
LEVEL_NAMES = {"food_store": "industry/food_chain/food_store", "food_store_1900": "industry/food_chain/food_store_1900"}


def render_block(name, work, layout, blender):
    """配置 layout の塊（夏・雪の back の下に、夏・雪の front）"""
    seasons = []
    for season in ("summer", "winter"):
        variant = season + (f"_{layout}" if layout else "")
        w = os.path.join(os.path.abspath(work), variant)
        full, parts, _ = cells.render_site(os.path.join(HERE, f"{name}.py"), w, variant, 2, 2, SITE, blender)
        fill_edge(full, parts)
        # 灰色の段をそろえてから灯りを置く（昼の打ち消しを崩さないように）
        sheet.even_greys(full)
        greys.level_art(full, LEVEL_NAMES[name])
        full.save(os.path.join(os.path.abspath(work), f"full_{variant}.png"))
        glow = os.path.join(w, f"{variant}_glow.png")
        seasons.append(lit.layers(full, parts, os.path.join(w, f"{variant}_light.png"), 2, 2, SITE, glow if os.path.isfile(glow) else None))
    return lit.stack(seasons)


def main(obj=STORE_NEW, argv=None):
    name = obj["key"]
    ap = argparse.ArgumentParser(description=f"{name} の絵を描く")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", name), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    png = os.path.join(OUT, f"{name}.png")
    blocks = [render_block(name, a.work, layout, a.blender) for layout in range(obj["layouts"])]
    if os.path.isfile(png):
        blocks[0] = lit.keep_block(blocks[0], png)
    out = Image.new("RGBA", (blocks[0].width, sum(b.height for b in blocks)), (0, 0, 0, 0))
    y = 0
    for block in blocks:
        out.paste(block, (0, y))
        y += block.height
    out.save(png, optimize=True)  # 配置ごとの塊
    print(f"[{name}] {name}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
