"""#896: サイトの木の画面（site/public/spec/tree-screen-*.png）を切り出す。MIT License。

リポジトリの直下で（Pillow が要る）:
    python -X utf8 docs/records/2026-12-01_spec-tree-ground-screens/shoot.py trees <検証環境> <ポート> <出力フォルダ>
    python -X utf8 docs/records/2026-12-22_tree-redraw/site_crop.py <出力フォルダ>
切り出す位置と大きさは 2026-12-01 の crop.py と同じ。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

src = os.path.abspath(sys.argv[1])
OUT = os.path.join("site", "public", "spec")
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)


def crop(name, w, h, center=(800, 470), label=None):
    im = Image.open(os.path.join(src, name + ".png")).convert("RGB")
    x, y = center[0] - w // 2, center[1] - h // 2
    im = im.crop((x, y, x + w, y + h))
    if label:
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


grid("tree-screen-climates.png",
     [crop(f"{n}_summer", 480, 360, label=t) for n, t in
      (("tropic", "熱帯"), ("desert", "砂漠"), ("mediterran", "地中海"),
       ("temperate", "温帯"), ("tundra", "ツンドラ"), ("arctic", "北極"))], 3)
grid("tree-screen-seasons.png",
     [crop(f"temperate_{s}", 640, 400, label=t) for s, t in
      (("summer", "夏（7 月）"), ("autumn", "秋（10 月）"), ("winter", "冬（1 月）"), ("spring", "春（4 月）"))], 2)
grid("tree-screen-snow.png", [crop("temperate_high_summer", 960, 540)], 1)
grid("tree-screen-grow.png",
     [crop(n, 800, 640, center=(460, 410), label=t) for n, t in
      (("grow_start", "樹齢 1 年（age 0）"), ("grow_6y", "6 年（age 1）"), ("grow_12y", "12 年（age 2）"), ("grow_17y", "17 年（age 3）"))], 2)
