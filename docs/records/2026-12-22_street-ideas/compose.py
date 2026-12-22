"""#929 の比べる絵を作る（numpy と Pillow）。ゲームの画面ではなく、本体の組み立てをまねた絵。MIT License。

    python -X utf8 docs/records/2026-12-22_street-ideas/compose.py

- `compare_cars_{1,4}x.png`・`compare_people_{1,4}x.png`: 今・案 A・案 B。向きは左から sw・s・ne（4x は画素をそのまま 4 倍）。
- `dirs_cars.png`・`dirs_people.png`: 案 A・B の 8 向き（2 倍・4 倍）。
- `backgrounds.png`: 道路・歩道・草・雪の上（2 倍・4 倍）。色はゲームと同じ 8 段きざみに切り捨てた物。
- `street_{now,a,b}_{summer,snow}.png`: 街の道路と歩道の上に、バス・街の建物と並べた絵（等倍。8 段きざみ）。
- `walk_frames.png`: 男性の歩く 4 コマ（等倍と 8 倍）。
地面・道路・建物・バスは main の絵。地面の組み立ては docs/records/2026-12-22_ground-river-redraw/compose.py の部品を読んで使う。
"""
import importlib.util
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))


def module(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, *path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


W = module("ground_compose", "docs", "records", "2026-12-22_ground-river-redraw", "compose.py")
P = module("draw_pedestrians", "objects", "pedestrian", "walkers", "draw_pedestrians.py")
V = P.V
DIRS = V.DIRECTIONS
CARS = (("small", "小型"), ("sedan", "セダン"), ("large", "大型"))
PEOPLE = (("man", "男性"), ("woman", "女性"), ("child", "子ども"))
LOOKS = (("now", "今の絵"), ("a", "案 A"), ("b", "案 B"))
ROAD, WALKWAY, GRASS, SNOW = (40, 40, 44), (168, 168, 160), (88, 120, 56), (232, 236, 244)
DARK = (20, 20, 22)


def car(look, name, d):
    """256 のセル（RGBA）。"""
    p = os.path.join(ROOT, "objects", "citycar", "citycars", f"{name}.png") if look == "now" else os.path.join(HERE, f"car_{name}_{look}.png")
    i = DIRS.index(d)
    return Image.open(p).convert("RGBA").crop((i * 256, 0, i * 256 + 256, 256))


def person(look, name, d):
    """足元を今の絵と同じ点に置いた 256 のセル。"""
    row, i = [k for k, _ in PEOPLE].index(name), DIRS.index(d)
    if look == "now":
        return Image.open(os.path.join(ROOT, "objects", "pedestrian", "walkers", "walkers.png")).convert("RGBA").crop((i * 256, row * 256, i * 256 + 256, row * 256 + 256))
    im = Image.open(os.path.join(HERE, f"person_{name}_{look}.png")).crop((i * 48, 0, i * 48 + 48, 48))
    fx, fy = P.foot_point(d, P.WALKERS[row]["offset"])
    out = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    out.paste(im, (fx - 24, fy - 36))
    return out


def on(cell, bg, size, game=False):
    """絵のある所を真ん中にして size に切り、bg に重ねる。game なら 8 段きざみに切り捨てる。"""
    b = cell.getbbox()
    x, y = (b[0] + b[2] - size[0]) // 2, (b[1] + b[3] - size[1]) // 2
    out = Image.new("RGBA", size, bg + (255,))
    out.alpha_composite(cell.crop((x, y, x + size[0], y + size[1])))
    out = out.convert("RGB")
    return out.point(lambda v: v & 248) if game else out


def text(img, xy, s, size=14, anchor="la"):
    ImageDraw.Draw(img).text(xy, s, font=ImageFont.truetype(W.FONT, size), fill=(240, 240, 240), anchor=anchor)


def compare(kinds, get, size, k, bg, name):
    """横 = 今・A・B（それぞれ sw・s・ne）、縦 = 種類。"""
    left, head, gap = 64, 40, 10
    w, h = size[0] * k, size[1] * k
    out = Image.new("RGB", (left + 3 * (3 * w + gap), head + len(kinds) * (h + 4)), DARK)
    for c, (look, t) in enumerate(LOOKS):
        x0 = left + c * (3 * w + gap)
        text(out, (x0 + 4, 3), t + ("（等倍）" if k == 1 else f"（{k} 倍）"), 15)
        for j, d in enumerate(("sw", "s", "ne")):
            text(out, (x0 + j * w + w // 2, 22), d, 13, "ma")
            for r, (key, _) in enumerate(kinds):
                out.paste(on(get(look, key, d), bg, size).resize((w, h), 0), (x0 + j * w, head + r * (h + 4)))
    for r, (_, t) in enumerate(kinds):
        text(out, (6, head + r * (h + 4) + h // 2), t, 15, "lm")
    out.save(os.path.join(HERE, name), optimize=True)


def directions(kinds, get, size, k, name):
    left, head = 100, 24
    w, h = size[0] * k, size[1] * k
    rows = [(key, look, f"{t} {n[-1]}") for key, t in kinds for look, n in LOOKS[1:]]
    out = Image.new("RGB", (left + 8 * w, head + len(rows) * (h + 4)), DARK)
    for j, d in enumerate(DIRS):
        text(out, (left + j * w + w // 2, 4), d, 14, "ma")
        for r, (key, look, _) in enumerate(rows):
            out.paste(on(get(look, key, d), WALKWAY if get is person else ROAD, size).resize((w, h), 0), (left + j * w, head + r * (h + 4)))
    for r, (_, _, t) in enumerate(rows):
        text(out, (8, head + r * (h + 4) + h // 2), t, 15, "lm")
    out.save(os.path.join(HERE, name), optimize=True)


def backgrounds():
    """4 つの地の色の上。行 = 地 × 案、列 = 車 3 種（s）と人 3 人（s・sw）。"""
    left, k = 130, 2
    grounds = (("道路", ROAD), ("歩道", WALKWAY), ("草", GRASS), ("雪", SNOW))
    h, wc, wp = 56 * k, 72 * k, 24 * 4
    out = Image.new("RGB", (left + 3 * wc + 6 * wp, 8 * h), DARK)
    for r, (t, bg) in enumerate(grounds):
        for q, look in enumerate("ab"):
            y = (r * 2 + q) * h
            text(out, (8, y + h // 2), f"{t}　案 {look.upper()}", 15, "lm")
            for i, (key, _) in enumerate(CARS):
                out.paste(on(car(look, key, "s"), bg, (72, 56), True).resize((wc, h), 0), (left + i * wc, y))
            for i, (key, _) in enumerate(PEOPLE):
                for j, d in enumerate(("s", "sw")):
                    out.paste(on(person(look, key, d), bg, (24, 28), True).resize((wp, h), 0), (left + 3 * wc + (i * 2 + j) * wp, y))
    out.save(os.path.join(HERE, "backgrounds.png"), optimize=True)


# ---------------------------------------------------------------- 街

def arr(img):
    v = np.asarray(img.convert("RGBA")).copy()
    v[..., :3] = W.eight(W.five(v[..., :3]))
    return v


def street(look, snow):
    """十字路と、その 4 方の街の道路。人は歩道の上。"""
    s = 1 if snow else 0
    city = "infra/road/pak256_road_city/pak256_road_city.png"
    c = W.Canvas(1240, 700, 610, 92)
    rng = range(-7, 9)
    for i in rng:
        for j in rng:
            road = i == 1 or j == 1
            c.put(W.sprite("objects/gui/sidewalk.png", 0, s) if road else W.ground("new", "arctic" if snow else "temperate"), i, j)
    for i in rng:
        for j in rng:
            if i == 1 or j == 1:
                row, col = (3, 9) if i == j else (0, 3) if j == 1 else (0, 2)
                c.put(W.sprite(city, col, row + 4 * s, 512), i, j, dx=-128, dy=-64)
    things = []

    def add(img, i, j, dx=0, dy=0, foot=0):
        things.append(((i + j) * 64 + dy + foot, img, i, j, dx, dy))
    for (i, j), n in {(0, 0): "office", (2, 0): "shop", (3, 0): "row_house", (4, 0): "house_small", (-1, 0): "apartment", (-2, 0): "house_wide", (0, 2): "store",
                      (0, 3): "house_small", (2, 2): "house_wide", (3, 2): "shop", (-1, 2): "house_wide", (2, 3): "house_small", (0, -1): "house_small",
                      (2, -1): "row_house", (4, 2): "house_small", (-2, 2): "shop"}.items():
        add(W.sprite(f"objects/city/town_buildings/{n}.png", s, 0), i, j)
    # (向き, 道の上の位置 t（十字路の中心から、升）)。東西の道は x、南北の道は y
    ways = {"e": (1, 0), "w": (1, 0), "s": (0, 1), "n": (0, 1)}

    def move(img, d, t, foot_xy):
        ax, ay = ways[d]
        dx, dy = int((ax - ay) * t * 128), int(t * 64)
        add(img, 1, 1, dx, dy, foot_xy)
    for n, d, t in (("small", "e", -1.95), ("sedan", "e", 1.45), ("large", "w", 1.0), ("small", "w", 2.35), ("large", "s", -0.6), ("sedan", "n", 1.1), ("small", "s", 1.6),
                    ("sedan", "w", -1.6)):
        move(arr(car(look, n, d)), d, t, V.lane_offset_px(d)[1])
    for d, t in (("e", 0.75), ("n", 2.3)):
        i = DIRS.index(d)
        move(arr(Image.open(os.path.join(ROOT, "objects/vehicle/road/city_bus/city_bus.png")).crop((i * 256, 0, i * 256 + 256, 256))), d, t, V.lane_offset_px(d)[1])
    who = [k for k, _ in PEOPLE]
    for k, (d, t) in enumerate((("e", 0.95), ("w", 1.3), ("e", 1.75), ("s", 0.85), ("n", 0.9), ("w", -1.0), ("e", -0.9), ("s", 1.25), ("n", 1.4), ("w", 2.0), ("e", 2.3), ("w", 0.7),
                                ("n", -0.8), ("e", 1.2), ("s", -1.0))):
        n = who[k % 3]
        move(arr(person(look, n, d)), d, t, P.foot_offset_px(d, P.WALKERS[k % 3]["offset"])[1])
    for _, im, i, j, dx, dy in sorted(things, key=lambda q: q[0]):
        c.put(im, i, j, dx=dx, dy=dy)
    img = Image.fromarray(c.im).point(lambda v: v & 248)
    W.label(img, (12, 10), f"{dict(LOOKS)[look]}　{'雪' if snow else '夏'}（等倍）", 18)
    img.save(os.path.join(HERE, f"street_{look}_{'snow' if snow else 'summer'}.png"), optimize=True)


def walk():
    k, w, h = 8, 24, 24
    out = Image.new("RGB", (150 + 4 * (w * k + 4), 26 + 2 * (h * k + 4)), DARK)
    for i in range(4):
        text(out, (150 + i * (w * k + 4) + w * k // 2, 5), f"コマ {i}", 14, "ma")
    for r, look in enumerate("ab"):
        y = 26 + r * (h * k + 4)
        text(out, (8, y + 14), f"案 {look.upper()}（8 倍）", 15)
        text(out, (8, y + 110), "等倍", 15)
        im = Image.open(os.path.join(HERE, f"walk_{look}.png"))
        for i in range(4):
            g = Image.new("RGBA", (w, h), WALKWAY + (255,))
            g.alpha_composite(im.crop((i * 48 + 12, 16, i * 48 + 36, 40)))
            g = g.convert("RGB")
            out.paste(g.resize((w * k, h * k), 0), (150 + i * (w * k + 4), y))
            out.paste(g, (8 + i * w, y + 134))
    out.save(os.path.join(HERE, "walk_frames.png"), optimize=True)


def main():
    for k in (1, 4):
        compare(CARS, car, (70, 44), k, ROAD, f"compare_cars_{k}x.png")
        compare(PEOPLE, person, (24, 24), k, WALKWAY, f"compare_people_{k}x.png")
    directions(CARS, car, (72, 56), 2, "dirs_cars.png")
    directions(PEOPLE, person, (24, 24), 4, "dirs_people.png")
    backgrounds()
    walk()
    for look, _ in LOOKS:
        for snow in (0, 1):
            street(look, snow)


if __name__ == "__main__":
    main()
