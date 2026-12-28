"""古い形の家具店の絵（2x2 タイルのシート。夏の 2 行の下に雪の 2 行、その下に夜の灯りの front の夏・雪）を Blender で描いて書き出す（#1332）。MIT License。

今の家具店（render_furniture_store.py）と違い、敷地の手前の 2 辺の空く画素を塗り（手前の歩道との間に芝が点線で見えないように）、
灰色の段は鉄鋼の産業と同じ後処理でそろえ、街灯の足元の淡い光を重ねる。動く部品は無い。

使い方（Blender と Pillow と numpy が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/industry/wood_chain/blender/render_furniture_store_b.py
途中の絵とログは build/blender/furniture_store_b/（git 無視）。全体の 1 枚（夏・雪）も、そこの full_summer.png・full_winter.png に書く。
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
import post  # noqa: E402
from PIL import Image  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from draw_wood_chain import FURNITURE_STORE_B  # noqa: E402

OUT = os.path.dirname(HERE)  # objects/industry/wood_chain/
SITE = (256, 288)            # 全体の絵の中の、敷地の中心の地面（モデルの CELL / 2 と ORIGIN_Y）


def fill_edge(full, parts):
    """敷地の下の 2 辺で 1 画素おきに空く画素を、すぐ上の画素の色で塗る（full と、その画素を持つセルの両方。
    街の大きな建物の render_large_buildings.py の fill_edge と同じ塗り方で、2x2 の産業の大きさ）"""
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "furniture_store_b"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    png = os.path.join(OUT, "furniture_store_b.png")
    blocks = [render_block(a, layout) for layout in range(FURNITURE_STORE_B["layouts"])]
    blocks[0] = lit.keep_block(blocks[0], png)
    out = Image.new("RGBA", (blocks[0].width, sum(b.height for b in blocks)), (0, 0, 0, 0))
    y = 0
    for block in blocks:
        out.paste(block, (0, y))
        y += block.height
    out.save(png, optimize=True)  # 配置ごとの塊（夏・雪の back の下に、夏・雪の front）
    print("[furniture_store_b] furniture_store_b.png を書いた", flush=True)


def render_block(a, layout):
    """配置 layout の塊（夏・雪の back の下に、夏・雪の front）"""
    seasons = []
    for name in ("summer", "winter"):
        season = name + (f"_{layout}" if layout else "")
        w = os.path.join(os.path.abspath(a.work), season)
        full, parts, _ = cells.render_site(os.path.join(HERE, "furniture_store_b.py"), w, season, 2, 2, SITE, a.blender)
        fill_edge(full, parts)
        # 灰色の段をそろえてから灯りを置く（昼の打ち消しを崩さないように）
        sheet.even_greys(full)
        greys.level_art(full, "industry/wood_chain/furniture_store_b")
        full.save(os.path.join(os.path.abspath(a.work), f"full_{season}.png"))
        glow = os.path.join(w, f"{season}_glow.png")
        seasons.append(lit.layers(full, parts, os.path.join(w, f"{season}_light.png"), 2, 2, SITE, glow if os.path.isfile(glow) else None))
    return lit.stack(seasons)


if __name__ == "__main__":
    main()
