"""進捗管理に見せる図（#1088）: 1 代目と 2 代目を並べた 8 方向（夏・雪、積み荷あり・なし、等倍と 3 倍）と夜。

絵はシートから並べた物（ゲームの画面ではない）。使い方: python -X utf8 1088-figs.py <出力フォルダ> [A のシートのフォルダ]
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "tools")

OUT = sys.argv[1]
ALT = sys.argv[2] if len(sys.argv) > 2 else None
ROOT = "objects/vehicle/road"
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 14)
DIRS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")
BOX = (40, 90, 216, 256)  # セルの中で車体がある範囲
W, H = BOX[2] - BOX[0], BOX[3] - BOX[1]
LABEL = 190
SUMMER, SNOW, NIGHT = (96, 128, 64), (228, 232, 238), (24, 30, 40)


def cell(name, row, i, folder=None):
    path = f"{folder}/{name}.png" if folder else f"{ROOT}/{name}/{name}.png"
    im = Image.open(path).convert("RGBA")
    return im.crop((i * 256, row * 256, (i + 1) * 256, (row + 1) * 256))


def night(im):
    """本体の夜の色の近似: 灯りの色は夜の色に、ほかは暗くする。"""
    lit = {(0x57, 0x65, 0x6F): (0xD3, 0xC3, 0x80), (0x4D, 0x4D, 0x4D): (0xD3, 0xC3, 0x80),
           (0xC9, 0xC9, 0xC9): (0xFF, 0xF4, 0xC0), (0xFF, 0x21, 0x1D): (0xFF, 0x21, 0x1D)}
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a:
                px[x, y] = lit.get((r, g, b), (r * 2 // 7, g * 2 // 7, int(b * 0.4))) + (a,)
    return im


def sheet(path, rows, bg, scale, dark=False):
    """rows = [(見出し, 車両, 行, シートのフォルダ)]。"""
    out = Image.new("RGB", (LABEL + W * 8 * scale, 20 + H * len(rows) * scale), bg)
    d = ImageDraw.Draw(out)
    ink = (0, 0, 0) if sum(bg) > 500 else (255, 255, 255)
    for i, name in enumerate(DIRS):
        d.text((LABEL + W * scale * i + 4, 2), name, font=FONT, fill=ink)
    for k, (title, veh, row, folder) in enumerate(rows):
        d.text((4, 20 + H * scale * k + H * scale // 2 - 8), title, font=FONT, fill=ink)
        for i in range(8):
            c = cell(veh, row, i, folder).crop(BOX)
            if dark:
                c = night(c)
            c = c.resize((W * scale, H * scale), Image.NEAREST)
            out.paste(c, (LABEL + W * scale * i, 20 + H * scale * k), c)
    out.save(path, optimize=True)


PAIRS = (
    ("石炭", "coal_truck", 1, ("Kohle",)),
    ("長物", "log_truck", 2, ("Holz", "Bretter")),
    ("混載", "furniture_truck", 1, ("Moebel",)),
)


def rows(folder=None):
    empty, full = [], []
    for jp, key, _, goods in PAIRS:
        empty += [(f"{jp} 1代目 空", key, 0, None), (f"{jp} 2代目 空", key + "_2", 0, folder)]
        for r, g in enumerate(goods, 1):
            full += [(f"{jp} 1代目 {g}", key, r, None), (f"{jp} 2代目 {g}", key + "_2", r, folder)]
    return empty, full


os.makedirs(OUT, exist_ok=True)
empty, full = rows()
for bg, label in ((SUMMER, "summer"), (SNOW, "snow")):
    for scale in (1, 3):
        sheet(f"{OUT}/{label}_empty_{scale}x.png", empty, bg, scale)
        sheet(f"{OUT}/{label}_full_{scale}x.png", full, bg, scale)
sheet(f"{OUT}/night_full_3x.png", full, NIGHT, 3, dark=True)
if ALT:
    # 屋根の帯なし（A）と帯あり（B）の nw・ne・n を比べる
    items = []
    for jp, key, _, goods in PAIRS:
        items += [(f"{jp} {goods[-1]} 帯なし", key + "_2", len(goods), ALT), (f"{jp} {goods[-1]} 帯あり", key + "_2", len(goods), None)]
    sheet(f"{OUT}/roofband_compare_3x.png", items, SUMMER, 3)
