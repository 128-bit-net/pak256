"""木 8 種の描き直し（#896）の比べの絵を作る（Pillow だけ）。MIT License。

使い方（リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-22_tree-redraw/compose.py [--cells build/blender/trees]
- compare_1x.png・compare_2x.png: 8 種の成木の夏の「今・新しい絵」。今の絵は now_summer.png（描き直す前のシートから切った成木の夏）。
  2 倍は、今の絵は等倍を広げた絵、新しい絵は 3 倍の描画（--cells の <種>/<変種>_raw.png）を 2 倍に縮めた絵（new_2x.png に残す。無ければそれを使う）。
- sheet_<種>.png: 見た目（季節）× 育ち 5 段（等倍）。
- forest_<場面>.png: 気候ごとの林（等倍。育ちを混ぜ、age 3 を多くする）と街の建物。forest_old_<場面>.png: 描き直す前の絵（--old にシートのフォルダを渡したときだけ）。
地面は今の地面の絵（texture-climate.png）を、ゲームと同じ格子で敷いた物。雪は雪の気候の地面。
"""
import argparse
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TREES = os.path.join(ROOT, "objects", "scenery", "trees")
sys.path[:0] = [TREES, os.path.join(ROOT, "tools", "blender")]
import post  # noqa: E402
from draw_trees import SPECIES  # noqa: E402

FONTS = ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", "meiryo.ttc", "ipag.ttf")
NAMES = {"zelkova": "ケヤキ", "cedar": "スギ", "birch": "シラカバ", "pine": "カサマツ", "palm": "ヤシ", "kapok": "パンヤ", "acacia": "アカシア", "spruce": "トウヒ"}
LOOKS = {"summer": "夏", "autumn": "秋", "winter": "冬", "spring": "春", "snow": "雪"}
GROUND = {"desert": 1, "tropic": 2, "mediterran": 3, "temperate": 4, "tundra": 5, "arctic": 7}
CLIMATE = {k: v["climates"].split(",")[0] for k, v in SPECIES.items()}
TRIO = ("zelkova", "zelkova", "cedar", "cedar", "birch")      # 重み 2:2:1
SCENES = (  # (名前, 題, 木, 見た目, 地面)
    ("temperate_summer", "温帯の夏", TRIO, "summer", "temperate"), ("temperate_autumn", "温帯の秋", TRIO, "autumn", "temperate"),
    ("temperate_winter", "温帯の冬", TRIO, "winter", "temperate"), ("temperate_spring", "温帯の春", TRIO, "spring", "temperate"),
    ("temperate_snow", "温帯の雪（雪線の上）", TRIO, "snow", "arctic"), ("mediterran", "地中海", ("pine",), "summer", "mediterran"),
    ("tropic", "熱帯", ("palm", "kapok"), "summer", "tropic"), ("desert", "砂漠", ("acacia",), "summer", "desert"),
    ("tundra", "ツンドラ", ("spruce",), "summer", "tundra"), ("tundra_winter", "ツンドラの冬", ("spruce",), "winter", "tundra"),
)
AGES = (0, 1, 2, 3, 3, 3, 3, 3, 4)


def to_rgba(img):
    img = img.convert("RGBA")
    img.putdata([(0, 0, 0, 0) if p[:3] == post.CLEAR else p for p in img.get_flattened_data()])
    return img


def row_of(sp, look):
    """見た目の行（無い見た目は、season_map のとおり夏の行）"""
    looks = SPECIES[sp]["looks"]
    return looks.index(look) if look in looks else 0


def cell(sp, look, age, folder=TREES):
    r = row_of(sp, look)
    with Image.open(os.path.join(folder, f"{sp}.png")) as im:
        return to_rgba(im.convert("RGB").crop((age * 256, r * 256, age * 256 + 256, r * 256 + 256)))


def ground(w, h, climate, scale=1):
    i = GROUND[climate]
    t = Image.open(os.path.join(ROOT, "objects", "ground", "temperate", "texture-climate.png")).convert("RGB").crop((i * 256, 0, i * 256 + 256, 256))
    t = t.resize((256 * scale, 256 * scale), Image.NEAREST)
    out = Image.new("RGB", (w, h))
    for y in range(0, h, t.height):
        for x in range(0, w, t.width):
            out.paste(t, (x, y))
    return out


def label(img, text, size=16, at=(0, 0)):
    font = next(ImageFont.truetype(f, size) for f in FONTS if os.path.isfile(f) or not f.startswith("/"))
    d = ImageDraw.Draw(img)
    box = d.textbbox((at[0] + 5, at[1] + 3), text, font=font)
    d.rectangle((at[0], at[1], box[2] + 5, box[3] + 4), fill=(0, 0, 0))
    d.text((at[0] + 5, at[1] + 3), text, fill=(255, 255, 255), font=font)
    return img


def join(tiles, gap=4, down=False):
    n = gap * (len(tiles) - 1)
    w, h = [t.width for t in tiles], [t.height for t in tiles]
    out = Image.new("RGB", (max(w), sum(h) + n) if down else (sum(w) + n, max(h)), (24, 25, 27))
    p = 0
    for t in tiles:
        out.paste(t, (0, p) if down else (p, 0))
        p += (t.height if down else t.width) + gap
    return out


def put(base, img, x, y, scale=1):
    """根元（セルの (128, 192)）を (x, y) に置く"""
    base.paste(img, (x - 128 * scale, y - 192 * scale), img)


def double(raw):
    """3 倍の描画を 2 倍の絵（透明色つき RGB）にする"""
    big = raw.convert("RGBa").resize((512, 512), Image.BOX).convert("RGBA")
    out = Image.new("RGB", big.size, post.CLEAR)
    out.paste(post.avoid_special(big.convert("RGB")), mask=big.getchannel("A").point(lambda a: 255 if a >= 128 else 0))
    return out


def compare(cells):
    now = Image.open(os.path.join(HERE, "now_summer.png")).convert("RGB")
    path2 = os.path.join(HERE, "new_2x.png")
    raws = [os.path.join(cells, s, f"{s}_summer_4_raw.png") for s in NAMES]
    if all(os.path.isfile(p) for p in raws):
        strip = Image.new("RGB", (512 * len(raws), 512), post.CLEAR)
        for i, p in enumerate(raws):
            strip.paste(double(Image.open(p)), (i * 512, 0))
        strip.save(path2, optimize=True)
    two = Image.open(path2).convert("RGB")
    for scale in (1, 2):
        rows = []
        for part in (list(NAMES)[:4], list(NAMES)[4:]):
            tiles = []
            for sp in part:
                i = list(NAMES).index(sp)
                old = to_rgba(now.crop((i * 256, 0, i * 256 + 256, 256))).resize((256 * scale, 256 * scale), Image.NEAREST)
                new = cell(sp, "summer", 4) if scale == 1 else to_rgba(two.crop((i * 512, 0, i * 512 + 512, 512)))
                g = ground(220 * scale, 190 * scale, CLIMATE[sp], scale)
                for im, x, t in ((old, 56, "今"), (new, 164, "新")):
                    put(g, im, x * scale, 180 * scale, scale)
                    label(g, t, 12 * scale, ((x - 8) * scale, 20 * scale))
                tiles.append(label(g, f"{NAMES[sp]} 今・新しい絵", 12 * scale))
            rows.append(join(tiles, 3 * scale))
        join(rows, 3 * scale, down=True).save(os.path.join(HERE, f"compare_{scale}x.png"), optimize=True)


def sheets():
    for sp in NAMES:
        top = round(SPECIES[sp]["height"] * 5.94) + 26
        half = [max(28, round(SPECIES[sp]["width"] * 6.86 * k / 5 / 2) + 10) for k in range(1, 6)]
        rows = []
        for look in SPECIES[sp]["looks"]:
            g = ground(sum(half) * 2 + 40, top + 14, "arctic" if look == "snow" else CLIMATE[sp])
            x = 40
            for age, h in enumerate(half):
                put(g, cell(sp, look, age), x + h, top)
                x += 2 * h
            rows.append(label(g, f"{NAMES[sp]} {LOOKS[look]} age 0〜4", 13))
        join(rows, down=True).save(os.path.join(HERE, f"sheet_{sp}.png"), optimize=True)


def forest(kinds, look, climate, folder, w=470, h=350, n=22):
    """左に林、右に街の商店と 1 本立ちの木（#884 の案の林と同じ並び）"""
    r = random.Random(884)
    spots = []
    while len(spots) < n:
        x, y = r.randint(56, w - 96), r.randint(170, h - 14)
        if all((x - a) ** 2 / 900 + (y - b) ** 2 / 180 > 1 for a, b in spots):
            spots.append((x, y))
    r = random.Random(12)
    items = [(x, y, cell(r.choice(kinds), look, r.choice(AGES), folder)) for x, y in sorted(spots, key=lambda p: p[1])]
    s = 256 if climate == "arctic" else 0
    shop = to_rgba(Image.open(os.path.join(ROOT, "objects", "city", "town_buildings", "shop.png")).convert("RGB").crop((s, 0, s + 256, 256)))
    items += [(w + 80, h - 90, shop), (w + 175, h - 30, cell(kinds[0], look, 4, folder))]
    g = ground(w + 230, h, climate)
    for x, y, im in sorted(items, key=lambda t: t[1]):
        put(g, im, x, y)
    return g


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cells", default=os.path.join(ROOT, "build", "blender", "trees"))
    ap.add_argument("--old", help="描き直す前のシートのフォルダ（渡すと、今の絵の林も作る）")
    a = ap.parse_args()
    compare(a.cells)
    sheets()
    for name, title, kinds, look, climate in SCENES:
        label(forest(kinds, look, climate, TREES), f"{title}（等倍）").save(os.path.join(HERE, f"forest_{name}.png"), optimize=True)
        if a.old:
            label(forest(kinds, look, climate, a.old), f"{title} 今の絵（等倍）").save(os.path.join(HERE, f"forest_old_{name}.png"), optimize=True)


if __name__ == "__main__":
    main()
