"""#1467: air-heliport を切り出してラベルを描く。MIT License。引数: 撮った heliport.png。撮り方は ../2026-12-28_taxiway-arcs.md。"""
import sys
from PIL import Image, ImageDraw, ImageFont
BOLD=ImageFont.truetype("C:/Windows/Fonts/meiryob.ttc",22)
im=Image.open(sys.argv[1]).convert("RGB").crop((240,186,1600,1006))
d = ImageDraw.Draw(im)
for x0, y0, x1, y1, text in ((142, 60, 427, 95, "格納庫つきの形（4×2）"), (52, 640, 337, 675, "格納庫なしの形（3×1）"),
                             (322, 760, 591, 795, "今の 3 升の形（3×2）"), (1003, 180, 1331, 214, "ヘリが飛び立つ前に向かう端"),
                             (1003, 216, 1283, 249, "枝はこの端の側から出す")):
    d.rectangle((x0, y0, x1, y1), fill=(255, 255, 255))
    d.text((x0 + 20, (y0 + y1) / 2), text, font=BOLD, fill=(0, 0, 0), anchor="lm")
d.line((1100, 250, 1060, 330), fill=(255, 255, 255), width=5)
d.polygon(((1048, 354), (1048, 322), (1077, 337)), fill=(255, 255, 255))
im.save("site/public/spec/air-heliport.png",optimize=True)
print(im.size)
