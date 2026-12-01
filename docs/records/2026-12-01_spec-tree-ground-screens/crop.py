"""#209: shoot.py の画面から、サイトに載せる画像を切り出して並べる。MIT License。

リポジトリの直下で（Pillow が要る）:
    python -X utf8 docs/records/2026-12-01_spec-tree-ground-screens/crop.py <trees の出力> <ground の出力> <hills の出力>
出力は site/public/spec/ の tree-screen-*.png と ground-screen-*.png。画面の上の道具の帯（y < 60）と下の帯は切る。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

trees, ground, hills = (os.path.abspath(a) for a in sys.argv[1:4])
OUT = os.path.join("site", "public", "spec")
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
CENTER = (800, 470)


def crop(folder, name, w, h, center=CENTER, label=None):
    im = Image.open(os.path.join(folder, name + ".png")).convert("RGB")
    x, y = center[0] - w // 2, center[1] - h // 2
    im = im.crop((x, y, x + w, y + h))
    if label:
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, d.textlength(label, font=FONT) + 14, 28], fill=(0, 0, 0))
        d.text((7, 2), label, font=FONT, fill=(255, 255, 255))
    return im


def labelled(im, label):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, d.textlength(label, font=FONT) + 14, 28], fill=(0, 0, 0))
    d.text((7, 2), label, font=FONT, fill=(255, 255, 255))
    return im


def grid(name, cells, cols):
    w, h = cells[0].size
    rows = (len(cells) + cols - 1) // cols
    out = Image.new("RGB", (w * cols + 4 * (cols - 1), h * rows + 4 * (rows - 1)), (255, 255, 255))
    for i, c in enumerate(cells):
        out.paste(c, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
    out.save(os.path.join(OUT, name), optimize=True)


climates = (("tropic", "熱帯"), ("desert", "砂漠"), ("mediterran", "地中海"),
            ("temperate", "温帯"), ("tundra", "ツンドラ"), ("arctic", "北極"))
grid("tree-screen-climates.png", [crop(trees, f"{n}_summer", 480, 360, label=t) for n, t in climates], 3)
grid("tree-screen-seasons.png",
     [crop(trees, f"temperate_{s}", 640, 400, label=t) for s, t in
      (("summer", "夏（7 月）"), ("autumn", "秋（10 月）"), ("winter", "冬（1 月）"), ("spring", "春（4 月）"))], 2)
grid("tree-screen-snow.png", [crop(trees, "temperate_high_summer", 960, 540)], 1)
grid("tree-screen-grow.png",
     [crop(trees, n, 800, 640, center=(460, 410), label=t) for n, t in
      (("grow_start", "樹齢 1 年（age 0）"), ("grow_6y", "6 年（age 1）"), ("grow_12y", "12 年（age 2）"), ("grow_17y", "17 年（age 3）"))], 2)

flats = (("desert", "砂漠"), ("tropic", "熱帯"), ("mediterran", "地中海"), ("temperate", "温帯"),
         ("tundra", "ツンドラ"), ("rocky", "岩"), ("arctic", "雪（北極）"))
grid("ground-screen-climates.png",
     [crop(ground, f"flat_{n}", 320, 240, center=(896, 575), label=t) for n, t in flats]
     + [crop(ground, "flat_border", 320, 240, center=(260, 250), label="気候の境")], 4)
grid("ground-screen-slopes.png",
     [labelled(crop(hills, n, 1320, 680, center=(896, 510)).resize((792, 408), Image.LANCZOS), t)
      for n, t in (("hill_single", "1 段の坂"), ("hill_double", "2 段の坂"))], 2)
grid("ground-screen-coast.png",
     [crop(ground, "coast_temperate", 790, 600, label="温帯の湖"), crop(ground, "coast_desert", 790, 600, label="砂漠の湖")], 2)
grid("ground-screen-snowline.png", [crop(hills, "snow_zoom8", 1100, 520, center=(800, 618))], 1)
grid("ground-screen-walls.png", [crop(ground, "walls", 1120, 640, center=(896, 480))], 1)
print("OK")
