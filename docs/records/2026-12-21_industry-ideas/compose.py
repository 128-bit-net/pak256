"""#790 の案の比べの絵を作る（Pillow だけ）。MIT License。

- 今の絵（タイルごとのセル）を敷地の全体の 1 枚に組む（`current_<物>.png`）。
- 案の絵（render_ideas.py が書いた `<物>_<案>.png`）と今の絵を横に並べ、等倍と 2 倍の比べの絵にする（`compare_<物>_1x.png`・`_2x.png`）。
- 街の建物（工場・倉庫）と並べた絵（`town_lineup.png`）。

使い方（リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-21_industry-ideas/compose.py current
    python -X utf8 docs/records/2026-12-21_industry-ideas/compose.py compare
透明色 #E7FFFF は、見やすいように地面の色（草の緑）に替える（ゲームでは needs_ground で地面が下に出る）。
"""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CLEAR = (231, 255, 255)
GRASS = (104, 124, 78)
BG = (60, 62, 66)

# 物: (キー, 今のシート, タイル数, 季節の行が下に続くか)
OBJS = {
    "plant": (os.path.join(ROOT, "objects", "industry", "coal_chain", "coal_power_plant.png"), 3),
    "sawmill": (os.path.join(ROOT, "objects", "industry", "wood_chain", "sawmill.png"), 2),
}


def site_size(n):
    """n×n タイルの敷地の 1 枚の大きさ。北の角は (n*128, 128)。"""
    return n * 256, n * 128 + 128


def assemble(sheet, n, row0=0):
    """タイルのセルを敷地の 1 枚に組む（奥から手前の順に重ねる。セルの透明色は透かす）。"""
    w, h = site_size(n)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    order = sorted(((tx, ty) for ty in range(n) for tx in range(n)), key=lambda t: (t[0] + t[1], t[0]))
    for tx, ty in order:
        cell = sheet.crop((tx * 256, (row0 + ty) * 256, tx * 256 + 256, (row0 + ty) * 256 + 256)).convert("RGBA")
        px = cell.load()
        for y in range(256):
            for x in range(256):
                if px[x, y][:3] == CLEAR:
                    px[x, y] = (0, 0, 0, 0)
        ox = (n - 1) * 128 + (tx - ty) * 128
        oy = (tx + ty) * 64
        out.alpha_composite(cell, (ox, oy))
    return out


def to_rgba(img):
    """建物の絵（RGB・透明色）を RGBA にする。"""
    img = img.convert("RGBA")
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            if px[x, y][:3] == CLEAR:
                px[x, y] = (0, 0, 0, 0)
    return img


def on_ground(img, n):
    """敷地の菱形を草の色で塗った上に置く。"""
    w, h = img.size
    base = Image.new("RGBA", (w, h), BG + (255,))
    d = ImageDraw.Draw(base)
    cx, top = n * 128, 128
    d.polygon([(cx, top), (cx + n * 128, top + n * 64), (cx, top + n * 128), (cx - n * 128, top + n * 64)], fill=GRASS)
    base.alpha_composite(img)
    return base.convert("RGB")


def current():
    for key, (path, n) in OBJS.items():
        img = assemble(Image.open(path).convert("RGB"), n)
        img.save(os.path.join(HERE, f"current_{key}.png"))
        print("wrote", f"current_{key}.png")
    # 製材所の雪の絵（シートの下の 2 行）
    path, n = OBJS["sawmill"]
    assemble(Image.open(path).convert("RGB"), n, row0=n).save(os.path.join(HERE, "current_sawmill_winter.png"))
    print("wrote current_sawmill_winter.png")


def winter():
    """製材所の雪: 今の雪の絵・案 a の夏・案 a の雪を並べる（等倍と 2 倍）"""
    n = OBJS["sawmill"][1]
    tiles = [("now snow", Image.open(os.path.join(HERE, "current_sawmill_winter.png")).convert("RGBA")),
             ("A summer", to_rgba(Image.open(os.path.join(HERE, "sawmill_a.png")))),
             ("A snow", to_rgba(Image.open(os.path.join(HERE, "sawmill_a_winter.png"))))]
    w, h = site_size(n)
    strip = Image.new("RGB", (w * len(tiles), h), BG)
    for i, (name, im) in enumerate(tiles):
        g = on_ground(im, n)
        label(g, name)
        strip.paste(g, (i * w, 0))
    strip.save(os.path.join(HERE, "compare_sawmill_winter_1x.png"))
    strip.resize((strip.width * 2, strip.height * 2), Image.NEAREST).save(os.path.join(HERE, "compare_sawmill_winter_2x.png"))
    print("wrote compare_sawmill_winter_1x/2x.png")


def label(img, text):
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 8 * len(text) + 8, 14), fill=(0, 0, 0))
    d.text((4, 2), text, fill=(255, 255, 255))


def compare(names=("a", "b", "c")):
    for key, (_, n) in OBJS.items():
        tiles = [("now", Image.open(os.path.join(HERE, f"current_{key}.png")).convert("RGBA"))]
        for v in names:
            p = os.path.join(HERE, f"{key}_{v}.png")
            if os.path.isfile(p):
                tiles.append((v.upper(), to_rgba(Image.open(p))))
        w, h = site_size(n)
        strip = Image.new("RGB", (w * len(tiles), h), BG)
        for i, (name, im) in enumerate(tiles):
            g = on_ground(im, n)
            label(g, name)
            strip.paste(g, (i * w, 0))
        strip.save(os.path.join(HERE, f"compare_{key}_1x.png"))
        strip.resize((strip.width * 2, strip.height * 2), Image.NEAREST).save(os.path.join(HERE, f"compare_{key}_2x.png"))
        print("wrote", f"compare_{key}_1x/2x.png")


def lineup(plant="a", saw="a"):
    """街の工場・倉庫と、発電所・製材所の案を同じ地面の上に並べる（等倍）。"""
    tb = os.path.join(ROOT, "objects", "city", "town_buildings")
    items = [(to_rgba(Image.open(os.path.join(tb, "factory.png")).crop((0, 0, 256, 256))), 1),
             (to_rgba(Image.open(os.path.join(tb, "warehouse.png")).crop((0, 0, 256, 256))), 1)]
    for key, v in (("plant", plant), ("sawmill", saw)):
        p = os.path.join(HERE, f"{key}_{v}.png")
        items.append((to_rgba(Image.open(p)), OBJS[key][1]))
    widths = [n * 256 for _, n in items]
    H = 512
    out = Image.new("RGB", (sum(widths), H), BG)
    x = 0
    for im, n in items:
        g = on_ground(im, n)
        out.paste(g, (x, H - g.height))
        x += n * 256
    out.save(os.path.join(HERE, "town_lineup.png"))
    print("wrote town_lineup.png")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "current"
    if cmd == "current":
        current()
    elif cmd == "compare":
        compare()
    elif cmd == "winter":
        winter()
    elif cmd == "lineup":
        lineup(*sys.argv[2:4])
