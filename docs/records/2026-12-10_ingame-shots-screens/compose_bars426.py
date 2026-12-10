"""shoot_bars2.py の画像から、メニューの並びと項目ごとのカーソルを 1 枚にまとめる（#426）。MIT License。

使い方: python -X utf8 compose_bars426.py <撮った画像のフォルダ> <出力のフォルダ>
"""
import glob
import os
import sys

from PIL import Image, ImageDraw

src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
CUR = (770, 430, 1050, 630)  # カーソルの升（中心の升の描く位置は (900, 530) の辺り）
COLS = 5
for tag, name in (("rail", "線路"), ("road", "道路"), ("mono", "モノレール")):
    wx, wy, ww = (int(v) for v in open(f"{src}/menu_{tag}.txt").read().split())
    menu = Image.open(f"{src}/menu_{tag}.png").convert("RGB").crop((wx, wy - 22, wx + ww, wy + 48))
    curs = sorted(glob.glob(f"{src}/{tag}_*_cur.png"))
    cw, ch = CUR[2] - CUR[0], CUR[3] - CUR[1]
    rows = (len(curs) + COLS - 1) // COLS
    sheet = Image.new("RGB", (cw * COLS, 100 + (ch + 4) * rows), (30, 30, 30))
    d = ImageDraw.Draw(sheet)
    sheet.paste(menu, (0, 0))
    for i in range(len(curs)):
        d.text((24 + 48 * i - 3, 74), str(i), fill=(255, 255, 0))
    for i, p in enumerate(curs):
        x, y = (i % COLS) * cw, 100 + (i // COLS) * (ch + 4)
        sheet.paste(Image.open(p).convert("RGB").crop(CUR), (x, y))
        d.rectangle((x, y, x + 22, y + 13), fill=(0, 0, 0))
        d.text((x + 4, y + 1), str(i), fill=(255, 255, 0))
    sheet.save(f"{dst}/bars_{tag}.png")
    print(name, len(curs))
