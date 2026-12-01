"""#208: shoot.py の出力から、サイトに載せる画像を切り出す。MIT License。

リポジトリの直下で `python -X utf8 docs/records/2026-12-01_spec-buildings-screens/crop.py <shoot.py の出力フォルダ>`（Pillow が要る）。
"""
import os
import sys

from PIL import Image

src = sys.argv[1]
OUT = "site/public/spec"
for name, source, box in (
    ("building-town.png", "summer_town.png", (300, 60, 1540, 855)),
    ("building-winter.png", "winter_town.png", (300, 60, 1540, 855)),
    ("industry-chain.png", "summer_industry.png", (110, 62, 1520, 850)),
):
    Image.open(os.path.join(src, source)).convert("RGB").crop(box).save(os.path.join(OUT, name), optimize=True)
    print(name, os.path.getsize(os.path.join(OUT, name)))
