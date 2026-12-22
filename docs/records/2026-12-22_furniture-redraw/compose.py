"""#887 の比べの絵を作る（Pillow だけ）。MIT License。

    python -X utf8 docs/records/2026-12-22_furniture-redraw/compose.py

コミットしたシート（objects/industry/wood_chain/）のセルを元の位置に組んで並べる。仮の絵は、案の記録が残した `current_*.png`。
- `compare_<物>_1x.png`・`_2x.png`: 今の仮の絵・新しい絵（夏）・新しい絵（雪）。2x は等倍の画素をそのまま 2 倍にした物。
- `details.png`: 荷台・看板・大きな椅子・荷さばき場の拡大（等倍の画素の 4 倍。左が夏、右が雪）。
- `lineup.png`: 製材所・家具工場・家具店の並び（等倍。上が夏、下が雪）。
敷地の外（透明色 #E7FFFF）は、草の緑か雪の色に替えている。
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WOOD = os.path.join(ROOT, "objects", "industry", "wood_chain")
IDEAS = os.path.join(HERE, "..", "2026-12-22_furniture-ideas")
CLEAR, GRASS, SNOW, BG = (231, 255, 255), (104, 124, 78), (213, 218, 224), (60, 62, 66)
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
W, H = 512, 384
NAMES = {"factory": "家具工場", "store": "家具店"}
DETAILS = (("factory", "荷台", (200, 226, 348, 322)), ("factory", "看板（ひさしの上）", (212, 212, 360, 308)),
           ("store", "大きな椅子の飾り", (40, 196, 188, 292)), ("store", "看板（入口・右の壁）", (180, 200, 380, 296)),
           ("store", "荷さばき場", (304, 226, 452, 322)))


def assemble(path, winter=False):
    """2x2 タイルのシートの、夏（上の 2 行）か雪（下の 2 行）を敷地の 1 枚に組む"""
    sheet = Image.open(path).convert("RGB")
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for tx, ty in ((0, 0), (1, 0), (0, 1), (1, 1)):
        y = (ty + 2 * winter) * 256
        cell = sheet.crop((tx * 256, y, tx * 256 + 256, y + 256))
        mask = Image.new("L", cell.size)
        mask.putdata([0 if p == CLEAR else 255 for p in cell.getdata()])
        out.paste(cell, (128 + (tx - ty) * 128, (tx + ty) * 64), mask)
    return out


def on_ground(img, winter=False):
    base = Image.new("RGBA", (W, H), (SNOW if winter else GRASS) + (255,))
    base.alpha_composite(img)
    return base.convert("RGB")


def label(img, xy, text, size):
    f = ImageFont.truetype(FONT, size)
    d = ImageDraw.Draw(img)
    b = d.textbbox(xy, text, font=f)
    d.rectangle((b[0] - 6, b[1] - 4, b[2] + 6, b[3] + 4), fill=(20, 20, 22))
    d.text(xy, text, font=f, fill=(255, 255, 255))


def main():
    art = {}
    for key, name in NAMES.items():
        path = os.path.join(WOOD, f"furniture_{key}.png")
        art[key] = on_ground(assemble(path)), on_ground(assemble(path, True), True)
        now = on_ground(Image.open(os.path.join(IDEAS, f"current_{key}.png")).convert("RGBA"))
        row = (("今の仮の絵", now), ("新しい絵（夏）", art[key][0]), ("新しい絵（雪）", art[key][1]))
        for k in (1, 2):
            out = Image.new("RGB", (W * 3 * k, H * k), BG)
            for i, (t, im) in enumerate(row):
                out.paste(im.resize((W * k, H * k), Image.NEAREST), (W * k * i, 0))
                label(out, (W * k * i + 10 * k, 8 * k), f"{name}  {t}  {'等倍' if k == 1 else '2 倍'}", 15 * k)
            out.save(os.path.join(HERE, f"compare_{key}_{k}x.png"), optimize=True)
    k, gap = 4, 6
    w = max(b[2] - b[0] for _, _, b in DETAILS) * k
    out = Image.new("RGB", (w * 2 + gap, sum((b[3] - b[1]) * k + gap for _, _, b in DETAILS)), BG)
    y = 0
    for key, t, b in DETAILS:
        for i, season in enumerate(("夏", "雪")):
            im = art[key][i].crop(b)
            out.paste(im.resize((im.width * k, im.height * k), Image.NEAREST), ((w + gap) * i, y))
            label(out, ((w + gap) * i + 10, y + 10), f"{NAMES[key]}  {t}  {season}  4 倍", 20)
        y += (b[3] - b[1]) * k + gap
    out.save(os.path.join(HERE, "details.png"), optimize=True)
    out = Image.new("RGB", (W * 3, H * 2), BG)
    saw = os.path.join(WOOD, "sawmill.png")
    for j, season in enumerate(("夏", "雪")):
        for i, (t, im) in enumerate((("製材所", on_ground(assemble(saw, bool(j)), bool(j))), ("家具工場", art["factory"][j]), ("家具店", art["store"][j]))):
            out.paste(im, (W * i, H * j))
            label(out, (W * i + 10, H * j + 8), f"{t}（{season}）", 16)
    out.save(os.path.join(HERE, "lineup.png"), optimize=True)


main()
