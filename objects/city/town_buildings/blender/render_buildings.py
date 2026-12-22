"""Blender で描く街の建物（役場・住宅・商業・工業の 11 種）の絵を書き出す（docs/blender-art.md・docs/buildings.md）。MIT License。

このフォルダの <名前>.py（Blender の中で動くモデル）を tools/blender で描かせ、夏・冬の 2 枚並び（512x256。灯りのある物 LIT は、下に front の行を足す）を
`objects/city/town_buildings/<名前>.png` に書く。表（.yaml）は draw_buildings.py が書く（このスクリプトは書かない）。

使い方（Blender と Pillow・numpy が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/city/town_buildings/blender/render_buildings.py
    python -X utf8 objects/city/town_buildings/blender/render_buildings.py house_small --work build/my_work
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import argparse
import os
import sys

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import post  # noqa: E402
from greys import level_art  # noqa: E402
import render  # noqa: E402

OUT = os.path.dirname(HERE)  # objects/city/town_buildings/
KEYS = ("house_small", "office", "house_wide", "row_house", "workshop", "warehouse",
        "factory", "apartment", "shop", "store", "townhall")
SEASONS = ("summer", "winter")  # 左 = 夏、右 = 冬（dat の backimage の添字 0 と 2）
GREY_KEYS = ("house_small", "office", "row_house", "factory", "apartment", "shop", "store", "townhall")  # 灰色の面の段をそろえる物（#949）
# 夜の灯りのある物: {名前: コマ数}。シートは一番上が back（コマ 0）、下の行が front のコマ（save_lit）
LIT = {"office": 4, "shop": 1, "store": 1, "apartment": 1, "house_small": 1, "house_wide": 1, "row_house": 1,
       "townhall": 1, "factory": 1, "workshop": 1, "warehouse": 1}


# コマの間で、これより色が違う画素だけを動いた部品とする（それ以下は描画のノイズ。実測で 16 以下。2026-12-23）
MOVED = 16


def _moved(base, frame):
    """コマ 0 と frame の RGB の絵で、動いた画素の L のマスク。"""
    diff = ImageChops.difference(base, frame).split()
    return ImageChops.lighter(ImageChops.lighter(diff[0], diff[1]), diff[2]).point(lambda v: 255 if v > MOVED else 0)


def save_lit(model, work, out, phases, blender, level=None):
    """灯りと動きのある物のシートを書く。一番上が back（コマ 0 だけ。本体は無いコマを 1 コマ目で代える）、下の行が front のコマ。
    front は灯りと、動く所（どのコマかで画素が変わる所）の絵。動く所を back の上に重ねて描き直すので、pak が太らない。"""
    def name(s, p):   # 動く部品の無い物（phases = 1）は、モデルの変種が季節の名前だけ
        return f"{s}_p{p}" if phases > 1 else s

    names = [name(s, p) for p in range(phases) for s in SEASONS]
    got = render.lit_cells(model, work, names, blender, level=level)
    back, fronts = [], [[] for _ in range(phases)]
    for s in SEASONS:
        back0, over = got[name(s, 0)]
        plain = [post.cell(os.path.join(work, f"{name(s, p)}_raw.png"), 256) for p in range(phases)]
        moved = Image.new("L", back0.size, 0)
        for p in range(1, phases):
            moved = ImageChops.lighter(moved, _moved(plain[0], plain[p]))
        if ImageChops.multiply(moved, over.getchannel("A").point(lambda a: 255 if a else 0)).getbbox():
            sys.exit(f"[buildings] 灯りが動く部品に重なっている: {s}")
        back.append(back0)
        for p in range(phases):
            front = over.copy()
            if p:   # コマ 0 は back の絵のまま
                front.paste(got[name(s, p)][0], (0, 0), moved)
            fronts[p].append(front)
    rows = [post.sheet(back)] + [post.sheet(f) for f in fronts]
    sheet = Image.new("RGBA", (rows[0].width, sum(r.height for r in rows)), (0, 0, 0, 0))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height
    sheet.save(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("names", nargs="*", help=f"描く物（{' '.join(KEYS)}。省くと全部）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "town_buildings"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    unknown = [n for n in a.names if n not in KEYS]
    if unknown:
        ap.error(f"知らない名前: {' '.join(unknown)}")
    for key in a.names or KEYS:
        model, work = os.path.join(HERE, f"{key}.py"), os.path.join(os.path.abspath(a.work), key)
        out = os.path.join(OUT, f"{key}.png")
        level = (lambda img: level_art(img, f"city/town_buildings/{key}")) if key in GREY_KEYS else None
        if key in LIT:
            save_lit(model, work, out, LIT[key], a.blender, level)
        else:
            cells = render.cells(model, work, SEASONS, a.blender)
            img = post.sheet([cells[s] for s in SEASONS])
            (level(img) if level else img).save(out)
        print(f"[buildings] {key}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
