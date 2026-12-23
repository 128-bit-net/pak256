"""木 8 種の絵（種類ごとのシート <種>.png）を Blender で描いて書き出す（#896。docs/trees.md）。MIT License。

シートは 256 のセルを横に育ち（age 0〜4）、縦に見た目（../draw_trees.py の SPECIES の looks）の順に並べた RGBA。木は不透明、根元の影は半透明の黒（tools/blender/shadow.py の tree。#1010）。
縮めた後、根元につながらない画素の塊は消す（宙に浮く小枝の先を残さない）。表（.yaml）は書かない（draw_trees.py が書く）。

使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/scenery/trees/blender/render_trees.py              # 8 種
    python -X utf8 objects/scenery/trees/blender/render_trees.py birch palm   # 種類を絞る
    python -X utf8 objects/scenery/trees/blender/render_trees.py birch --only summer_4 snow_1   # 途中の絵（<変種>_cell.png）だけ。シートは書かない
    python -X utf8 objects/scenery/trees/blender/render_trees.py --shadow-only                # 木は今のシートのまま、影だけを付け直す（Blender は要らない）
途中の絵とログは build/blender/trees/<種>/（git 無視）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)  # objects/scenery/trees/
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools", "blender"), OUT]
import post  # noqa: E402
import render  # noqa: E402
import shadow  # noqa: E402
from draw_trees import AGES, BASE, CELL, PX_W, SPECIES  # noqa: E402


def keep_root(img, root=(BASE[0], BASE[1] - 1)):
    """根元（幹の下の端の画素）を含む塊（斜めもつながりに数える）だけを残し、消した画素の数を返す"""
    px = img.load()
    left = {(x, y) for y in range(img.height) for x in range(img.width) if px[x, y] != post.CLEAR}
    if root not in left:
        sys.exit(f"[trees] 根元 {root} に画素が無い")
    seen = [root]
    left.remove(root)
    for x, y in seen:  # 見つけた画素を後ろに足しながら、周りの 8 画素をたどる
        for p in ((x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
            if p in left:
                left.remove(p)
                seen.append(p)
    for p in left:
        px[p] = post.CLEAR
    return len(left)


def add_shadow(img, species, look, age):
    """木だけのセル（RGB か RGBA。不透明の画素が木）に、根元の影を付けた RGBA を返す。影の大きさは樹冠の幅と育ちに比例する"""
    s = SPECIES[species]
    if img.mode == "RGB":
        clear = [p == post.CLEAR for p in img.get_flattened_data()]
        img = img.convert("RGBA")
        img.putdata([(0, 0, 0, 0) if c else p for c, p in zip(clear, img.get_flattened_data())])
    bare = s["deciduous"] and look in ("winter", "snow")
    ground = shadow.picture(shadow.tree(s["width"] * PX_W * (age + 1) / AGES, BASE, bare))
    ground.paste(img, (0, 0), img.getchannel("A").point(lambda a: 255 if a == 255 else 0))
    return ground


def write_sheet(species, cells, out):
    """cells（見た目の順 × age の順のセル）に影を付けて、シートを書く"""
    looks = SPECIES[species]["looks"]
    sheet = post.Image.new("RGBA", (CELL * AGES, CELL * len(looks)), (0, 0, 0, 0))
    for i, img in enumerate(cells):
        sheet.paste(add_shadow(img, species, looks[i // AGES], i % AGES), (CELL * (i % AGES), CELL * (i // AGES)))
    sheet.save(os.path.join(out, f"{species}.png"))
    print(f"[trees] {species}.png を書いた", flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("species", nargs="*", help=f"描く種類（{' '.join(SPECIES)}。省くと全部）")
    ap.add_argument("--only", nargs="+", metavar="見た目_age", help="描く変種を絞る（summer_4 など。途中の絵だけを描く）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "trees"), help="途中の絵とログの置き場")
    ap.add_argument("--out", default=OUT, help="シートの置き場")
    ap.add_argument("--shadow-only", action="store_true", help="木は描かず、今のシートの木に影だけを付け直す")
    a = ap.parse_args(argv)
    unknown = [s for s in a.species if s not in SPECIES]
    if unknown:
        ap.error(f"知らない種類: {' '.join(unknown)}")
    ages = [f"{look}_{age}" for s in a.species or SPECIES for look in SPECIES[s]["looks"] for age in range(AGES)]
    wrong = [v for v in a.only or [] if v not in ages]
    if wrong:
        ap.error(f"知らない見た目_age: {' '.join(wrong)}")
    for s in a.species or SPECIES:
        looks = SPECIES[s]["looks"]
        if a.shadow_only:
            with post.Image.open(os.path.join(OUT, f"{s}.png")) as sheet:
                cells = [sheet.crop((CELL * age, CELL * row, CELL * (age + 1), CELL * (row + 1))) for row in range(len(looks)) for age in range(AGES)]
            write_sheet(s, cells, a.out)
            continue
        names = [v for v in (f"{s}_{look}_{age}" for look in looks for age in range(AGES)) if not a.only or v.split("_", 1)[1] in a.only]
        if not names:  # --only の指定がこの種類に無い（run.py は空を全部の変種に置き換えるので、呼ばない）
            continue
        work = os.path.join(os.path.abspath(a.work), s)
        got = render.cells(os.path.join(HERE, "trees.py"), work, names, a.blender)
        lost = {v: n for v, img in got.items() if (n := keep_root(img))}
        print(f"[trees] {s}: {len(got)} 枚。根元につながらない画素を消した絵: {lost or '無し'}", flush=True)
        for v, img in got.items():
            img.save(os.path.join(work, f"{v}_cell.png"))
        if a.only:
            continue
        write_sheet(s, [got[v] for v in names], a.out)


if __name__ == "__main__":
    main()
