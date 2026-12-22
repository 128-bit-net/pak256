"""#884 の比べの絵を作る（Pillow だけ）。MIT License。

使い方（リポジトリの直下で。先に render_ideas.py で cells/ を描く）:
    python -X utf8 docs/records/2026-12-22_tree-ideas/compose.py
- compare_<種>_1x.png・_2x.png: 今・案 A・案 B（2 倍は、今の絵は等倍を広げた物、案は 3 倍の描画を 2 倍に縮めた物）。
- forest_<種>.png: 同じ絵を 22 本ずらして重ねた林と、街の建物 1 つ（今・案 A・案 B。等倍）。
- forest_mixed.png: ケヤキとスギを混ぜた林。forest_ages.png: 育ち 5 段を混ぜた林（ケヤキ。今と勧める案）。
- ages_zelkova.png: ケヤキの育ち 5 段（今と勧める案。等倍と 2 倍）。
地面は、今の芝の絵（objects/ground/temperate/texture-climate.png の温帯・熱帯）を、ゲームと同じ格子（(128, 64) ごと）で敷いた物。
"""
import argparse
import os
import random

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CLEAR = (231, 255, 255)
FONTS = ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", "meiryo.ttc", "ipag.ttf")
NAMES = {"zelkova": "ケヤキ", "cedar": "スギ", "palm": "ヤシ"}
BEST = {"zelkova": "a", "cedar": "a", "palm": "a"}       # 勧める案
LOOK = ("now", "a", "b")
TITLE = {"now": "今", "a": "案 A 葉の房", "b": "案 B 大きな塊"}
CELLS = os.path.join(HERE, "cells")


def to_rgba(img):
    img = img.convert("RGBA")
    img.putdata([(0, 0, 0, 0) if p[:3] == CLEAR else p for p in img.get_flattened_data()])
    return img


def tree(sp, look, age=4, scale=1):
    if look == "now":
        im = Image.open(os.path.join(ROOT, "objects", "scenery", "trees", f"{sp}.png")).convert("RGB").crop((age * 256, 0, age * 256 + 256, 256))
        im = to_rgba(im)
        return im if scale == 1 else im.resize((256 * scale, 256 * scale), Image.NEAREST)
    im = to_rgba(Image.open(os.path.join(CELLS, f"{sp}_{look}_{age}{'_2x' if scale == 2 else ''}.png")))
    return im


def grass(w, h, scale=1, climate=4):
    t = Image.open(os.path.join(ROOT, "objects", "ground", "temperate", "texture-climate.png")).convert("RGB").crop((climate * 256, 0, climate * 256 + 256, 256))
    if scale != 1:
        t = t.resize((256 * scale, 256 * scale), Image.NEAREST)
    out = Image.new("RGB", (w, h))
    for y in range(0, h, t.height):
        for x in range(0, w, t.width):
            out.paste(t, (x, y))
    return out


def label(img, text, size=16):
    font = next((ImageFont.truetype(f, size) for f in FONTS if os.path.isfile(f) or not f.startswith("/")), None)
    d = ImageDraw.Draw(img)
    box = d.textbbox((6, 4), text, font=font)
    d.rectangle((0, 0, box[2] + 6, box[3] + 5), fill=(0, 0, 0))
    d.text((6, 4), text, fill=(255, 255, 255), font=font)
    return img


def join(tiles, gap=6, down=False):
    w = [t.width for t in tiles]
    h = [t.height for t in tiles]
    n = gap * (len(tiles) - 1)
    out = Image.new("RGB", (max(w), sum(h) + n) if down else (sum(w) + n, max(h)), (24, 25, 27))
    p = 0
    for t in tiles:
        out.paste(t, (0, p) if down else (p, 0))
        p += (t.height if down else t.width) + gap
    return out


def put(base, img, x, y, scale=1):
    """根元（セルの (128, 192)）を (x, y) に置く"""
    base.paste(img, (x - 128 * scale, y - 192 * scale), img)


def single(sp, scale, climate):
    top = {"zelkova": 128, "cedar": 164, "palm": 104}[sp]
    out = []
    for lk in LOOK:
        g = grass(200 * scale, (top + 40) * scale, scale, climate)
        put(g, tree(sp, lk, 4, scale), 100 * scale, (top + 24) * scale, scale)
        out.append(label(g, f"{NAMES[sp]} {TITLE[lk]}", 14 * scale))
    return join(out, 4 * scale)


def spots(n, w, h, seed, top):
    """木の根元の並び。32px の格子から、ゲームのようにずらす"""
    r = random.Random(seed)
    out = []
    while len(out) < n:
        x, y = r.randint(56, w - 56), r.randint(top, h - 14)
        if all((x - a) ** 2 / 900 + (y - b) ** 2 / 180 > 1 for a, b in out):
            out.append((x, y))
    return sorted(out, key=lambda p: p[1])


def forest(kinds, look, climate=4, w=470, h=350, ages=(4,), n=22, building="shop"):
    """左に林、右に街の建物"""
    g = grass(w + 210, h, 1, climate)
    r = random.Random(5)
    items = [(x, y, tree(r.choice(kinds), look, r.choice(ages))) for x, y in spots(n, w - 40, h, 884, 170)]
    b = to_rgba(Image.open(os.path.join(ROOT, "objects", "city", "town_buildings", f"{building}.png")).convert("RGB").crop((0, 0, 256, 256)))
    items.append((w + 80, h - 90, b))
    items.append((w + 175, h - 30, tree(kinds[0], look, 4)))
    for x, y, im in sorted(items, key=lambda t: t[1]):
        put(g, im, x, y)
    return g


def main():
    global CELLS
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cells", default=CELLS)
    ap.add_argument("--out", default=HERE)
    ap.add_argument("--only", nargs="*", default=list(NAMES))
    ap.add_argument("--draft", action="store_true", help="種類ごとの比べと林だけ")
    a = ap.parse_args()
    CELLS = a.cells

    def save(img, name):
        img.save(os.path.join(a.out, name), optimize=True)
    for sp in a.only:
        cl = 2 if sp == "palm" else 4
        save(single(sp, 1, cl), f"compare_{sp}_1x.png")
        save(single(sp, 2, cl), f"compare_{sp}_2x.png")
        save(join([label(forest([sp], lk, cl), f"{NAMES[sp]}の林 {TITLE[lk]}（等倍）") for lk in LOOK], down=True), f"forest_{sp}.png")
    if a.draft:
        return
    save(join([label(forest(["zelkova", "cedar"], lk), f"ケヤキとスギの林 {TITLE[lk]}（等倍）") for lk in LOOK], down=True), "forest_mixed.png")
    best = BEST["zelkova"]
    save(join([label(forest(["zelkova"], lk, ages=(1, 2, 3, 3, 3, 4)), f"ケヤキの林 育ち混ぜ {TITLE[lk]}（等倍）") for lk in ("now", best)], down=True), "forest_ages.png")
    rows = []
    for scale in (1, 2):
        for lk in ("now", best):
            g = grass(620 * scale, 150 * scale, scale)
            for i, x in enumerate((50, 140, 250, 380, 530)):
                im = tree("zelkova", lk, i, 1)
                if scale == 2:
                    im = im.resize((512, 512), Image.NEAREST)
                put(g, im, x * scale, 136 * scale, scale)
            rows.append(label(g, f"ケヤキの育ち age 0〜4 {TITLE[lk]}（{'等倍' if scale == 1 else '等倍を 2 倍に広げた絵'}）", 14 * scale))
    save(join(rows, down=True), "ages_zelkova.png")


if __name__ == "__main__":
    main()
