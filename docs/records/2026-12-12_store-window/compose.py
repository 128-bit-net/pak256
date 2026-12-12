"""#516: 直す前後の画面を切り抜き、ラベルを付けて並べる。MIT License。

    python -X utf8 docs/records/2026-12-12_store-window/compose.py <前の撮影フォルダ> <後の撮影フォルダ> <出力 PNG>
撮影は同じフォルダの shoot.py（拡大 3 = 等倍）。切り抜きは最近傍で 3 倍にする。
"""
import sys

from PIL import Image, ImageDraw, ImageFont

before, after, out = sys.argv[1:4]
BOX = (736, 396, 1056, 656)  # 拡大 3 で、飛んだ升（中心は (896, 576)）の周り
SC, HEAD, GAP = 3, 44, 10
ROWS = [("temperate", "温帯 (100,100)"), ("snow", "雪 (460,100)")]
COLS = [("直す前", before), ("直した後", after)]

w, h = (BOX[2] - BOX[0]) * SC, (BOX[3] - BOX[1]) * SC
sheet = Image.new("RGB", (w * 2 + GAP, (h + HEAD) * len(ROWS)), (255, 255, 255))
dr = ImageDraw.Draw(sheet)
font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 28)
for r, (key, place) in enumerate(ROWS):
    for c, (label, folder) in enumerate(COLS):
        x, y = c * (w + GAP), r * (h + HEAD)
        tile = Image.open(f"{folder}/{key}_z3.png").convert("RGB").crop(BOX)
        sheet.paste(tile.resize((w, h), Image.NEAREST), (x, y + HEAD))
        dr.text((x + 8, y + 4), f"{label}: {place}、等倍の 3 倍", font=font, fill=(0, 0, 0))
sheet.save(out, optimize=True)
