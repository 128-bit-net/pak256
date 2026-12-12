"""#516: 直す前後の画面を切り抜き、ラベルを付けて並べる。MIT License。

    python -X utf8 docs/records/2026-12-12_store-window/compose.py <前の撮影フォルダ> <後の撮影フォルダ> <出力 PNG>
撮影は同じフォルダの shoot.py（4 月。拡大 3 = 等倍、4 = 縮小）。切り抜きは最近傍で 3 倍にする。
"""
import sys

from PIL import Image, ImageDraw, ImageFont

before, after, out = sys.argv[1:4]
# 飛んだ升の中心は、拡大 3 で (896, 576)、拡大 4 で (864, 528)（docs/game-check.md）
BOX3 = (736, 396, 1056, 656)
BOX4 = (704, 348, 1024, 608)
SC, HEAD, GAP = 3, 44, 10
ROWS = [("temperate_z3", BOX3, "温帯 (100,100)、等倍"), ("temperate_z4", BOX4, "温帯 (100,100)、縮小"),
        ("snow_z3", BOX3, "雪 (460,100)、等倍")]
COLS = [("直す前", before), ("直した後", after)]

w, h = (BOX3[2] - BOX3[0]) * SC, (BOX3[3] - BOX3[1]) * SC
sheet = Image.new("RGB", (w * 2 + GAP, (h + HEAD) * len(ROWS)), (255, 255, 255))
dr = ImageDraw.Draw(sheet)
font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 28)
for r, (key, box, place) in enumerate(ROWS):
    for c, (label, folder) in enumerate(COLS):
        x, y = c * (w + GAP), r * (h + HEAD)
        tile = Image.open(f"{folder}/{key}.png").convert("RGB").crop(box)
        sheet.paste(tile.resize((w, h), Image.NEAREST), (x, y + HEAD))
        dr.text((x + 8, y + 4), f"{label}: {place}（画像は 3 倍）", font=font, fill=(0, 0, 0))
sheet.save(out, optimize=True)
