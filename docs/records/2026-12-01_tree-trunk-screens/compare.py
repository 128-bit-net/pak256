"""#234: 直す前と後の画面を並べる。サイトの木の画面（tree-screen-*.png）も、後の画面から切り出す。MIT License。

リポジトリの直下で（Pillow が要る）。<前> <後> は、../2026-12-01_spec-tree-ground-screens/shoot.py の trees の出力。
    python -X utf8 docs/records/2026-12-01_tree-trunk-screens/compare.py <前> <後>
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

before, after = (os.path.abspath(a) for a in sys.argv[1:3])
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join("site", "public", "spec")
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
CENTER = (800, 470)  # 2026-12-01_spec-tree-ground-screens/crop.py と同じ切り出し


def crop(folder, name, w, h, center=CENTER, label=None):
    im = Image.open(os.path.join(folder, name + ".png")).convert("RGB")
    x, y = center[0] - w // 2, center[1] - h // 2
    im = im.crop((x, y, x + w, y + h))
    if label:
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, d.textlength(label, font=FONT) + 14, 28], fill=(0, 0, 0))
        d.text((7, 2), label, font=FONT, fill=(255, 255, 255))
    return im


def grid(path, cells, cols):
    w, h = cells[0].size
    rows = (len(cells) + cols - 1) // cols
    out = Image.new("RGB", (w * cols + 4 * (cols - 1), h * rows + 4 * (rows - 1)), (255, 255, 255))
    for i, c in enumerate(cells):
        out.paste(c, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
    out.save(path, optimize=True)


GROW = (("grow_start", "樹齢 1 年（age 0）"), ("grow_6y", "6 年（age 1）"),
        ("grow_12y", "12 年（age 2）"), ("grow_17y", "17 年（age 3）"))
CLIMATES = (("tropic", "熱帯"), ("desert", "砂漠"), ("mediterran", "地中海"),
            ("temperate", "温帯"), ("tundra", "ツンドラ"), ("arctic", "北極"))
SEASONS = (("summer", "夏（7 月）"), ("autumn", "秋（10 月）"), ("winter", "冬（1 月）"), ("spring", "春（4 月）"))

# PR と記録の比較。育ちの並びは、同じ升に同じ月に植えるので、木の位置が前後でそろう
for n, t in GROW:  # カサマツ・ヤシ・パンヤが入る範囲（サイトの切り出しより右下。道具の枠が出る所は避ける）
    grid(os.path.join(HERE, f"pair_{n}.png"),
         [crop(f, n, 480, 650, center=(1268, 520), label=f"{s} {t}") for f, s in ((before, "前"), (after, "後"))], 2)
# パンヤとカサマツの 1 本を最近傍で 3 倍に拡大（17 年、age 3）
for n, center in (("kapok", (1436, 644)), ("pine", (1158, 273))):
    cells = []
    for f, s in ((before, "前"), (after, "後")):
        im = crop(f, "grow_17y", 100, 130, center=center).resize((300, 390), Image.NEAREST)
        ImageDraw.Draw(im).text((6, 2), s, font=FONT, fill=(255, 255, 255))
        cells.append(im)
    grid(os.path.join(HERE, f"zoom_{n}_17y.png"), cells, 2)
# 森は起動ごとに並びが変わるので、同じ見方で並べるだけ
for n, t in CLIMATES[:3]:
    grid(os.path.join(HERE, f"pair_{n}.png"),
         [crop(f, f"{n}_summer", 640, 480, label=f"{s} {t}") for f, s in ((before, "前"), (after, "後"))], 2)
for n, season, t in (("temperate", "winter", "温帯の冬"), ("temperate_high", "summer", "雪線の上の温帯")):
    grid(os.path.join(HERE, f"pair_{n}_{season}.png"),
         [crop(f, f"{n}_{season}", 640, 480, label=f"{s} {t}") for f, s in ((before, "前"), (after, "後"))], 2)

# アカシアの age 4（樹冠の幅が約 69px の木）を 3 倍に拡大。森は並びが起動ごとに違うので、前後で別の木
cells = []
for f, s, center in ((before, "前", (645, 578)), (after, "後", (720, 368))):
    im = crop(f, "desert_summer", 100, 80, center=center).resize((300, 240), Image.NEAREST)
    ImageDraw.Draw(im).text((6, 2), s, font=FONT, fill=(0, 0, 0))
    cells.append(im)
grid(os.path.join(HERE, "zoom_acacia_age4.png"), cells, 2)

# サイトの画面（切り出し方は 2026-12-01_spec-tree-ground-screens/crop.py と同じ）
grid(os.path.join(SITE, "tree-screen-climates.png"), [crop(after, f"{n}_summer", 480, 360, label=t) for n, t in CLIMATES], 3)
grid(os.path.join(SITE, "tree-screen-seasons.png"), [crop(after, f"temperate_{s}", 640, 400, label=t) for s, t in SEASONS], 2)
grid(os.path.join(SITE, "tree-screen-snow.png"), [crop(after, "temperate_high_summer", 960, 540)], 1)
grid(os.path.join(SITE, "tree-screen-grow.png"), [crop(after, n, 800, 640, center=(460, 410), label=t) for n, t in GROW], 2)
print("OK")
