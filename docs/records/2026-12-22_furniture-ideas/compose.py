"""#868 の比べの絵を作る（Pillow だけ）。MIT License。

    python -X utf8 docs/records/2026-12-22_furniture-ideas/compose.py

- `current_<物>.png`: 今の絵（タイルごとのセル。夏）を敷地の全体の 1 枚に組んだ物（RGBA）。
- `compare_<物>_1x.png`・`_2x.png`: 今・案 A・案 B を並べた絵。2x は等倍の画素をそのまま 2 倍にした物（ゲームで拡大したときの見え方に近い）。
- `lineup.png`: 案 4 つと、コミット済みの発電所・製材所・街の工場・量販店を、同じ地面に等倍で並べた絵。
敷地の外（透明色 #E7FFFF）は見やすいように草の緑と灰に替えている。名前の書体は IPA ゴシック（無ければ Pillow の既定の書体で A・B だけ）。
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OBJ = os.path.join(ROOT, "objects")
CLEAR, GRASS, BG = (231, 255, 255), (104, 124, 78), (60, 62, 66)
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
NAMES = {"factory": "家具工場", "store": "家具店"}


def rgba(img):
    """透明色を α 0 にする"""
    img = img.convert("RGBA")
    img.putdata([(0, 0, 0, 0) if p[:3] == CLEAR else p for p in img.getdata()])
    return img


def assemble(path, n):
    """シートの上の n 行（夏）のセルを、敷地の 1 枚に組む（奥から順に重ねる）"""
    sheet = Image.open(path).convert("RGB")
    out = Image.new("RGBA", (n * 256, n * 128 + 128), (0, 0, 0, 0))
    for tx, ty in sorted(((x, y) for y in range(n) for x in range(n)), key=sum):
        cell = rgba(sheet.crop((tx * 256, ty * 256, tx * 256 + 256, ty * 256 + 256)))
        out.alpha_composite(cell, ((n - 1) * 128 + (tx - ty) * 128, (tx + ty) * 64))
    return out


def on_ground(img, n):
    base = Image.new("RGBA", img.size, BG + (255,))
    c = n * 128
    ImageDraw.Draw(base).polygon([(c, 128), (2 * c, 128 + c // 2), (c, 128 + c), (0, 128 + c // 2)], fill=GRASS)
    base.alpha_composite(img)
    return base.convert("RGB")


def label(img, xy, text, size):
    try:
        f = ImageFont.truetype(FONT, size)
    except OSError:
        f, text = ImageFont.load_default(), text.encode("ascii", "ignore").decode()
    d = ImageDraw.Draw(img)
    b = d.textbbox(xy, text, font=f)
    d.rectangle((b[0] - 6, b[1] - 4, b[2] + 6, b[3] + 4), fill=(20, 20, 22))
    d.text(xy, text, font=f, fill=(255, 255, 255))


def main():
    ideas = {}
    for key, name in NAMES.items():
        now = assemble(os.path.join(OBJ, "industry", "wood_chain", f"furniture_{key}.png"), 2)
        now.save(os.path.join(HERE, f"current_{key}.png"))
        row = [("今の絵", now)]
        for v in "ab":
            ideas[key, v] = rgba(Image.open(os.path.join(HERE, f"{key}_{v}.png")))
            row.append((f"案 {v.upper()}", ideas[key, v]))
        strip = Image.new("RGB", (512 * 3, 384), BG)
        for i, (_, im) in enumerate(row):
            strip.paste(on_ground(im, 2), (512 * i, 0))
        for k in (1, 2):
            out = strip.resize((strip.width * k, strip.height * k), Image.NEAREST)
            for i, (t, _) in enumerate(row):
                label(out, (512 * k * i + 10 * k, 8 * k), f"{name}  {t}", 16 * k)
            out.save(os.path.join(HERE, f"compare_{key}_{k}x.png"), optimize=True)
    town = os.path.join(OBJ, "city", "town_buildings")
    cell = [rgba(Image.open(os.path.join(town, f"{n}.png")).crop((0, 0, 256, 256))) for n in ("factory", "store")]
    rows = [[("発電所（今の絵）", assemble(os.path.join(OBJ, "industry", "coal_chain", "coal_power_plant.png"), 3), 3),
             ("製材所（今の絵）", assemble(os.path.join(OBJ, "industry", "wood_chain", "sawmill.png"), 2), 2),
             ("街の工場（今の絵）", cell[0], 1)],
            [("家具工場 案 A", ideas["factory", "a"], 2), ("家具工場 案 B", ideas["factory", "b"], 2), ("街の量販店（今の絵）", cell[1], 1)],
            [("家具店 案 A", ideas["store", "a"], 2), ("家具店 案 B", ideas["store", "b"], 2)]]
    heights = [max(im.height for _, im, _ in r) for r in rows]
    out = Image.new("RGB", (max(sum(im.width for _, im, _ in r) for r in rows), sum(heights)), BG)
    y = 0
    for r, h in zip(rows, heights):
        x = 0
        for t, im, n in r:
            out.paste(on_ground(im, n), (x, y + h - im.height))
            label(out, (x + 10, y + h - im.height + 8), t, 16)
            x += im.width
        y += h
    out.save(os.path.join(HERE, "lineup.png"), optimize=True)


main()
