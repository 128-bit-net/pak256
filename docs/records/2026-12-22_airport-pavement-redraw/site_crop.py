"""#940: site_shoot.py（と spec-screens の shoot.py の airlarge）の画面を切り出して site/public/spec/ に書く。MIT License。

リポジトリの直下で:
    python -X utf8 docs/records/2026-12-22_airport-pavement-redraw/site_crop.py <撮影の出力フォルダ>
出力フォルダの直下に site_shoot.py の 3 組、airlarge/ に airlarge の出力を置く。
飛んでいる機の位置は撮るたびに変わるので、撮り直したときは使うコマと範囲を選び直す。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

SRC = sys.argv[1]
SITE = os.path.join("site", "public", "spec")
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)


def crop(name, box):
    return Image.open(os.path.join(SRC, name + ".png")).convert("RGB").crop(box)


def save(name, im):
    im.quantize(256).save(os.path.join(SITE, name + ".png"), optimize=True)
    print(name, im.size)


def pair(parts, name):
    out = Image.new("RGB", (sum(i.width for i, _ in parts) + 20, parts[0][0].height + 36), (250, 250, 248))
    d, x = ImageDraw.Draw(out), 0
    for im, label in parts:
        out.paste(im, (x, 36))
        d.text((x + im.width / 2, 6), label, font=FONT, fill=(30, 30, 30), anchor="ma")
        x += im.width + 20
    save(name, out)


save("air-airport", crop("airport", (180, 60, 1580, 840)))
pair([(crop("parked", (500, 440, 980, 760)), "駅に停まった旅客機"),
      (crop("fly_0", (810, 468, 1290, 788)), "離陸した直後（下の黒い形が影）")], "air-plane")
save("air-large", crop("airlarge/air_large", (0, 58, 1600, 870)))
save("air-apron", crop("apron", (0, 58, 1600, 878)))
save("air-large-airliner", crop("mixed", (0, 58, 1600, 878)))
