"""#1239: site_shots.py の画面を site/public/spec/ に切り出す（使い捨て）。MIT License。

python -X utf8 work/1239/site_crop.py <使う鉄鋼のコマの番号>
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

SRC, SPEC = "work/1239/shots", "site/public/spec"
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
BOLD = ImageFont.truetype("C:/Windows/Fonts/meiryob.ttc", 22)


def load(name, box):
    return Image.open(os.path.join(SRC, name + ".png")).convert("RGB").crop(box)


def save(name, im):
    im.save(os.path.join(SPEC, name + ".png"), optimize=True)
    print(name, im.size)


save("industry-steel-chain", load(f"steel_{sys.argv[1]}", (97, 130, 1697, 1060)))


def labelled(im, label):
    out = Image.new("RGB", (im.width, im.height + 28), (0, 0, 0))
    out.paste(im, (0, 28))
    ImageDraw.Draw(out).text((7, 2), label, font=FONT, fill=(255, 255, 255))
    return out


top = labelled(load("toolbar", (0, 0, 1152, 48)), "上のツールバー（左の部分）")
rail = labelled(load("toolbar", (0, 58, 768, 176)), "線路のツールバー")
sheet = Image.new("RGB", (top.width, top.height + rail.height + 6), (255, 255, 255))
sheet.paste(top, (0, 0))
sheet.paste(rail, (0, top.height + 6))
save("gui-screen-toolbar", sheet)

im = load("heliport", (240, 186, 1600, 1006))
d = ImageDraw.Draw(im)
for x0, y0, x1, y1, text in ((142, 60, 427, 95, "格納庫つきの形（4×2）"), (52, 640, 337, 675, "格納庫なしの形（3×1）"),
                             (322, 760, 591, 795, "今の 3 升の形（3×2）"), (1003, 180, 1331, 214, "ヘリが飛び立つ前に向かう端"),
                             (1003, 216, 1283, 249, "枝はこの端の側から出す")):
    d.rectangle((x0, y0, x1, y1), fill=(255, 255, 255))
    d.text((x0 + 20, (y0 + y1) / 2), text, font=BOLD, fill=(0, 0, 0), anchor="lm")
d.line((1100, 250, 1060, 330), fill=(255, 255, 255), width=5)
d.polygon(((1048, 354), (1048, 322), (1077, 337)), fill=(255, 255, 255))
save("air-heliport", im)
