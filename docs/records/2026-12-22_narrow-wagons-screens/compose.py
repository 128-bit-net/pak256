"""狭軌の貨車（#826）の比べる絵を組む。コミットした PNG を並べるだけで、Blender もゲームも使わない。MIT License。

    python -X utf8 docs/records/2026-12-22_narrow-wagons-screens/compose.py   # Pillow と日本語のフォントが要る

- directions.jpg: 狭軌の混載貨車（今の絵）・石炭の貨車・木材の貨車の、行 × 8 方向（3 倍）。
- consist_<coal|log>_<1|2>.jpg: 小型ディーゼル機関車 + 貨車 3 両。空・積んだ絵 × 会社の色 3 組 × 8 方向（2 倍）。
会社の色の青は描いた 8 段、赤と緑は明るさの並びを合わせた見本の色（本体の色の表の値ではない）。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vehicles as V  # noqa: E402
from specialcolors import SPECIAL_COLORS  # noqa: E402

GROUND = (104, 124, 76)
FONTS = ("ipag.ttf", "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", "meiryo.ttc", "YuGothM.ttc", "msgothic.ttc")
BLUE = [((c >> 16) & 255, (c >> 8) & 255, c & 255) for c in SPECIAL_COLORS[:8]]
LIGHT = [68, 90, 110, 130, 150, 172, 194, 215]
SCHEMES = {
    "青": BLUE,
    "赤": [(min(255, v + 45), int(v * 0.35), int(v * 0.33)) for v in LIGHT],
    "緑": [(int(v * 0.42), min(255, v + 5), int(v * 0.40)) for v in LIGHT],
}
CELL, CX, CY = 512, 256, 320   # 線路の車両のセルと、その中の基準点


def font(size):
    for name in FONTS:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    sys.exit("日本語のフォントが無い")


def sheet(stem, scheme="青"):
    im = Image.open(os.path.join(ROOT, "objects", "vehicle", "narrow", stem, stem + ".png")).convert("RGBA")
    table = dict(zip(BLUE, SCHEMES[scheme]))
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            p = px[x, y]
            if p[3] and p[:3] in table:
                px[x, y] = table[p[:3]] + (255,)
    return im


def cell(im, row, d):
    i = V.DIRECTIONS.index(d)
    return im.crop((i * CELL, row * CELL, (i + 1) * CELL, (row + 1) * CELL))


def table_image(path, columns, rows, w, h, scale, draw_cell, left):
    f = font(26)
    out = Image.new("RGB", (left + w * scale * len(columns), 40 + h * scale * len(rows)), (255, 255, 255))
    dr = ImageDraw.Draw(out)
    for c, name in enumerate(columns):
        dr.text((left + c * w * scale + 10, 6), name, font=f, fill=(0, 0, 0))
    for r, (label, arg) in enumerate(rows):
        for k, line in enumerate(label.split("\n")):
            dr.text((8, 40 + r * h * scale + 12 + k * 32), line, font=f, fill=(0, 0, 0))
        for c, name in enumerate(columns):
            tile = Image.new("RGBA", (w, h), GROUND + (255,))
            draw_cell(tile, arg, name)
            out.paste(tile.convert("RGB").resize((w * scale, h * scale), Image.NEAREST), (left + c * w * scale, 40 + r * h * scale))
        y = 40 + r * h * scale
        dr.line((0, y, out.width, y), fill=(255, 255, 255), width=3)
    out.save(os.path.join(HERE, path), quality=93, subsampling=0)
    print(path, out.size)


def directions():
    sheets = {s: sheet(s) for s in ("mixed_wagon", "coal_wagon", "log_wagon")}
    rows = [("混載貨車（今）\n空", ("mixed_wagon", 0)), ("混載貨車（今）\n家具", ("mixed_wagon", 1)),
            ("石炭の貨車\n空", ("coal_wagon", 0)), ("石炭の貨車\n石炭", ("coal_wagon", 1)),
            ("木材の貨車\n空", ("log_wagon", 0)), ("木材の貨車\n丸太", ("log_wagon", 1)), ("木材の貨車\n板", ("log_wagon", 2))]
    w, h = 72, 62

    def one(tile, arg, d):
        c = cell(sheets[arg[0]], arg[1], d)
        x0, y0, x1, y1 = c.getbbox()
        part = c.crop((x0, y0, x1, y1))
        tile.alpha_composite(part, ((w - part.width) // 2, (h - part.height) // 2))

    table_image("directions.jpg", V.DIRECTIONS, rows, w, h, 3, one, 220)


def consist(tag, stem, loads, note):
    sheets = {(s, k): sheet(s, k) for s in ("diesel_loco", stem) for k in SCHEMES}
    rows = [(f"{k}・{'空' if not loaded else note}", (k, loaded)) for k in SCHEMES for loaded in (False, True)]
    w, h = 210, 135

    def one(tile, arg, d):
        scheme, loaded = arg
        hx, hy = V.HEADING[d]
        cars = [("diesel_loco", 0)] + [(stem, r if loaded else 0) for r in loads]
        placed = []
        for i, (s, row) in enumerate(cars):
            back = 4 * i / V.UNITS_PER_TILE   # どれも length 4。to_screen はタイルの単位
            sx, sy = V.to_screen(-hx * back, -hy * back)
            dx, dy = sx - V.ORIGIN[0], sy - V.ORIGIN[1]
            placed.append((round(dy), round(dx), cell(sheets[(s, scheme)], row, d)))
        layer = Image.new("RGBA", (1200, 1200), (0, 0, 0, 0))
        for dy, dx, c in sorted(placed, key=lambda t: t[0]):   # 奥から
            layer.alpha_composite(c, (600 - CX + dx, 600 - CY + dy))
        part = layer.crop(layer.getbbox())
        assert part.width <= w and part.height <= h, (d, part.size)
        tile.alpha_composite(part, ((w - part.width) // 2, (h - part.height) // 2))

    for n, dirs in enumerate((V.DIRECTIONS[:4], V.DIRECTIONS[4:]), 1):
        table_image(f"consist_{tag}_{n}.jpg", dirs, rows, w, h, 2, one, 240)


if __name__ == "__main__":
    directions()
    consist("coal", "coal_wagon", (1, 1, 1), "石炭")
    consist("log", "log_wagon", (1, 1, 2), "丸太 2・板 1")
