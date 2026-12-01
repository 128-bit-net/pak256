"""#232: shoot.py の直した後の画面から、サイトの「地面」の丘と台地の画像を作り直す。MIT License。

リポジトリの直下で（Pillow が要る。フォントを指定するので Windows 用）:
    python -X utf8 docs/records/2026-12-01_hill-corner-screens/site_images.py <後の出力>
切り出しの大きさは 2026-12-01_spec-tree-ground-screens/crop.py と同じで、中心は shoot.py の撮る中心に合わせた。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

after = os.path.abspath(sys.argv[1])
OUT = os.path.join("site", "public", "spec")
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)


def crop(name, w, h, center):
    x, y = center[0] - w // 2, center[1] - h // 2
    return Image.open(os.path.join(after, name + ".png")).convert("RGB").crop((x, y, x + w, y + h))


def labelled(im, label):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, d.textlength(label, font=FONT) + 14, 28], fill=(0, 0, 0))
    d.text((7, 2), label, font=FONT, fill=(255, 255, 255))
    return im


cells = [labelled(crop(name, 1320, 680, center).resize((792, 408), Image.LANCZOS), text)
         for name, center, text in (("temp_hill1", (896, 448), "1 段の坂"), ("temp_hill2", (768, 400), "2 段の坂"))]
out = Image.new("RGB", (792 * 2 + 4, 408), (255, 255, 255))
for i, c in enumerate(cells):
    out.paste(c, (i * 796, 0))
out.save(os.path.join(OUT, "ground-screen-slopes.png"), optimize=True)
crop("plateau", 1100, 560, (800, 528)).save(os.path.join(OUT, "ground-screen-snowline.png"), optimize=True)
print("OK")
