"""絵のシート（objects/vehicle/rail/<名前>/<名前>.png）の 8 方向を、行ごと（空・積んだ）に並べた 1 枚を書く。MIT License。

リポジトリの直下で:
    python -X utf8 docs/records/2026-12-02_loco-wagons-screens/sprites.py <出力の PNG>
512 のセルの基準点（セルの (256, 320)）のまわりを 2 倍（最近傍）にして、地面の色の上に置く。
"""
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
NAMES = ("diesel_loco", "mail_van", "coal_wagon", "log_wagon", "mixed_wagon")
DIRS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")
BOX = (256 - 130, 320 - 120, 256 + 130, 320 + 40)
SC = 2


def main():
    rows = []
    for n in NAMES:
        im = Image.open(os.path.join(ROOT, "objects", "vehicle", "rail", n, n + ".png")).convert("RGBA")
        for r in range(im.height // 512):
            rows.append((n, r, im.crop((0, r * 512, im.width, (r + 1) * 512))))
    cw, ch = (BOX[2] - BOX[0]) * SC, (BOX[3] - BOX[1]) * SC
    sheet = Image.new("RGB", (cw * 8, ch * len(rows)), (96, 130, 70))
    d = ImageDraw.Draw(sheet)
    for ri, (n, r, row) in enumerate(rows):
        for i in range(8):
            cell = row.crop((i * 512, 0, (i + 1) * 512, 512)).crop(BOX).resize((cw, ch), Image.NEAREST)
            sheet.paste(cell, (i * cw, ri * ch), cell)
            d.text((i * cw + 4, ri * ch + 4), f"{n} 行{r} {DIRS[i]}", fill=(255, 255, 255))
    sheet.save(sys.argv[1])
    print(sheet.size)


main()
