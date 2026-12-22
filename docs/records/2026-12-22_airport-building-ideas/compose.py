"""空港の駅・格納庫の案（#885）を並べた絵を作る（Pillow だけ）。draw_ideas.py で描いた後に流す。MIT License。

    python -X utf8 docs/records/2026-12-22_airport-building-ideas/compose.py [compare|colors|planes|lineup ...]

- 2 倍の絵は、等倍の画素をそのまま拡大した物。会社の色の「赤 + 灰」は、本体の special_pal の 16 番と 1 番（#822 の見本と同じ組）。
- 飛行機を重ねた絵の格納庫は、後ろの絵 → 飛行機 → 前の絵の順に重ねる。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.join(ROOT, "build", "blender", "airport_ideas")
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "objects", "airport")]
import draw_airport_large as large  # noqa: E402
from playercolor import PC1, PC2  # noqa: E402

CLEAR = (231, 255, 255)
GRASS = (92, 134, 62)
RED = ((64, 0, 0), (96, 0, 0), (128, 0, 0), (192, 0, 0), (255, 0, 0), (255, 64, 64), (255, 96, 96), (255, 128, 128))       # special_pal 16
GREY = ((88, 88, 88), (107, 107, 107), (125, 125, 125), (144, 144, 144), (162, 162, 162), (181, 181, 181), (200, 200, 200), (219, 219, 219))   # 1
RECOLOR = dict(zip(PC1 + PC2, RED + GREY))
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
THINGS = {"station": "空港（駅）", "hangar": "格納庫", "hangar3": "3×3 の格納庫", "stand": "大型の駐機場"}
ORIGIN = {"hangar3_a": (384, 520), "hangar3_b": (384, 540)}


def rgba(im):
    im = im.convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if px[x, y][:3] == CLEAR:
                px[x, y] = (0, 0, 0, 0)
    return im


def sheet(path, col, row, cell=256):
    im = Image.open(os.path.join(ROOT, path))
    return rgba(im.crop((col * cell, row * cell, (col + 1) * cell, (row + 1) * cell)))


def now(thing):
    """今の絵（向き 0）と、その原点。"""
    a = "objects/airport/"
    if thing == "station":
        return sheet(a + "air_stop/air_stop.png", 0, 0), (128, 192)
    if thing == "stand":
        return sheet(a + "air_stop_large/air_stop_large.png", 0, 0), (128, 192)
    if thing == "hangar":
        im = sheet(a + "air_depot/air_depot.png", 0, 0)
        im.alpha_composite(sheet(a + "air_depot/air_depot.png", 0, 1))
        return im, (128, 192)
    return rgba(large.wide_whole(0)), (384, 384)     # 真ん中の升 (1, 1) の左上が (256, 192)


def idea(key, layer="all"):
    path = os.path.join(HERE, key + ".png") if layer == "all" else os.path.join(WORK, key, layer + ".png")
    return rgba(Image.open(path)), ORIGIN.get(key, (128, 192))


def recolor(im):
    im = im.copy()
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            c = RECOLOR.get(px[x, y][:3])
            if c and px[x, y][3]:
                px[x, y] = c + (255,)
    return im


def plane(name, direction="n", cell=512):
    i = ("s", "w", "sw", "se", "n", "e", "ne", "nw").index(direction)
    im = Image.open(os.path.join(ROOT, f"objects/vehicle/air/{name}/{name}.png")).crop((i * cell, 0, (i + 1) * cell, cell))
    return im, (cell // 2, cell // 2 + 64)


class View:
    """升の座標（真ん中の升の中心が 0, 0。x = 東・y = 南）で絵を置く画面。"""

    def __init__(self, w, h, ox, oy):
        self.im, self.o = Image.new("RGBA", (w, h), GRASS + (255,)), (ox, oy)

    def put(self, art, x=0.0, y=0.0):
        im, (ax, ay) = art
        px, py = round(self.o[0] + (x - y) * 128 - ax), round(self.o[1] + (x + y) * 64 - ay)
        sx, sy = max(0, -px), max(0, -py)
        if sx < im.width and sy < im.height and px < self.im.width and py < self.im.height:
            self.im.alpha_composite(im, (px + sx, py + sy), (sx, sy))

    def way(self, name, ribi, x, y):
        self.put((sheet(f"objects/airport/{name}.png", ribi % 4, ribi // 4), (128, 192)), x, y)


def label(im, text, scale=1, h=26, size=17):
    im = im.convert("RGB")
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    out = Image.new("RGB", (im.width, im.height + h), (32, 34, 38))
    out.paste(im, (0, h))
    ImageDraw.Draw(out).text((8, (h - size) // 2), text, font=ImageFont.truetype(FONT, size), fill=(244, 244, 240))
    return out


def row(ims, gap=6):
    out = Image.new("RGB", (sum(i.width for i in ims) + gap * (len(ims) - 1), max(i.height for i in ims)), (32, 34, 38))
    x = 0
    for i in ims:
        out.paste(i, (x, 0))
        x += i.width + gap
    return out


def column(ims, gap=6):
    out = Image.new("RGB", (max(i.width for i in ims), sum(i.height for i in ims) + gap * (len(ims) - 1)), (32, 34, 38))
    y = 0
    for i in ims:
        out.paste(i, (0, y))
        y += i.height + gap
    return out


def save(im, name):
    im.save(os.path.join(HERE, name), optimize=True)
    print("wrote", name, im.size)


def view(thing):
    return View(768, 536, 384, 334) if thing == "hangar3" else View(256, 214, 128, 144)


def shot(thing, art):
    v = view(thing)
    v.put(art)
    return v.im


def compare(thing):
    arts = [("今", now(thing)), ("案 A", idea(thing + "_a")), ("案 B", idea(thing + "_b"))]
    for s in (1, 2):
        save(row([label(shot(thing, a), f"{THINGS[thing]} {t}" if s == 2 or thing == "hangar3" else f"{THINGS[thing]} {t}", s) for t, a in arts]), f"compare_{thing}_{s}x.png")


def colors(thing):
    s = 1 if thing == "hangar3" else 2
    rows = []
    for k, t in (("a", "案 A"), ("b", "案 B")):
        im, o = idea(f"{thing}_{k}")
        rows.append(row([label(shot(thing, (im, o)), f"{THINGS[thing]} {t}（会社の色: 青 + 黄）", s),
                         label(shot(thing, (recolor(im), o)), f"{THINGS[thing]} {t}（会社の色: 赤 + 灰）", s)]))
    save(column(rows), f"colors_{thing}.png")


def planes(thing):
    rows = []
    for k, t in (("a", "案 A"), ("b", "案 B")):
        key, cells = f"{thing}_{k}", []
        if thing == "station":
            for name, jp in (("airliner", "旅客機 18.9m"), ("airliner_prop", "中型プロペラ 32.2m")):
                v = View(400, 330, 215, 190)
                v.way("taxiway/taxiway", 5, 0, 1)
                v.put(idea(key))
                v.put(plane(name))
                cells.append(label(v.im, f"{t}: {jp}", 2))
        elif thing == "hangar":
            for d, y, name, jp in (("n", 0.0, "airliner", "中にいる所"), ("s", 0.45, "airliner", "出る所（同じ升）"), ("s", 1.0, "airliner", "出た後（手前の升）")):
                v = View(400, 330, 235, 170)
                v.way("taxiway/taxiway", 5, 0, 1)
                v.put(idea(key, "back"))
                if y < 0.5:
                    v.put(plane(name, d), 0, y)
                v.put(idea(key, "front"))
                if y >= 0.5:
                    v.put(plane(name, d), 0, y)
                cells.append(label(v.im, f"{t}: {jp}", 1 if False else 2))
        elif thing == "hangar3":
            for d, y, name, c, jp in (("s", 1.45, "airliner_large", 1024, "大型旅客機が出る所（口の升）"), ("s", 2.6, "airliner_large", 1024, "出た後")):
                v = View(900, 720, 540, 334)
                for i in range(2, 5):
                    v.way("taxiway_large/taxiway_large", 5, 0, i)
                v.put(idea(key, "back"))
                if y < 1.5:
                    v.put(plane(name, d, c), 0, y)
                v.put(idea(key, "front"))
                if y >= 1.5:
                    v.put(plane(name, d, c), 0, y)
                cells.append(label(v.im, f"{THINGS[thing]} {t}: {jp}"))
        else:
            for name, c, jp in ((None, 0, "機体なし"), ("airliner_jet", 512, "中型ジェット 44.1m"), ("airliner_large", 1024, "大型旅客機 73.9m")):
                v = View(620, 420, 300, 215)
                for y in (-1, 0, 1):
                    for x in (-1, 0, 1):
                        if (x, y) != (0, 0):
                            v.way("apron/apron", 5 if (x, y) == (0, 1) else 0, x, y)
                v.put(idea(key))
                if name:
                    v.put(plane(name, "n", c))
                cells.append(label(v.im, f"{THINGS[thing]} {t}: {jp}"))
        rows.append(row(cells))
    save(column(rows), f"planes_{thing}.png")


def lineup():
    """標準軌の駅・街の建物・車庫と、同じ画面に並べる（等倍）。"""
    town = "objects/city/town_buildings/"
    rail = "objects/station/rail_stops/train_station.png"
    depot = [rgba(Image.open(os.path.join(ROOT, "infra/rail/pak256_rail_depot/pak256_rail_depot.png")).crop((0, r * 512, 512, r * 512 + 512))) for r in (0, 1)]
    depot[0].alpha_composite(depot[1])
    st = sheet(rail, 0, 0)
    st.alpha_composite(sheet(rail, 0, 1))
    c = (128, 192)
    rows = []
    for k, t in (("a", "案 A"), ("b", "案 B")):
        v = View(1500, 250, 0, 0)
        arts = [(st, c), idea("station_" + k), idea("hangar_" + k), (depot[0], (256, 384)), (sheet(town + "warehouse.png", 0, 0), c), (sheet(town + "office.png", 0, 0), c)]
        for i, a in enumerate(arts):
            v.o = (130 + i * 248, 180)
            v.put(a)
        rows.append(label(v.im, f"{t}（左から: 標準軌の駅・空港・格納庫・鉄道の車庫・倉庫・オフィス）"))
    save(column(rows), "lineup.png")


if __name__ == "__main__":
    args = sys.argv[1:]
    kinds = [a for a in args if a in ("compare", "colors", "planes", "lineup")] or ["compare", "colors", "planes", "lineup"]
    things = [a for a in args if a in THINGS] or list(THINGS)
    for kind in kinds:
        if kind == "lineup":
            lineup()
            continue
        for th in things:
            {"compare": compare, "colors": colors, "planes": planes}[kind](th)
