"""#1071 の比べの絵を、render_ideas.py が書いた cells/ から作る（Pillow だけ）。MIT License。

    python -X utf8 docs/records/2026-12-24_town-shapes-ideas/compose.py [案 ...]

- `<案>_1x.png`: 等倍。左が配置 0（正面が画面の左下）、右が配置 1（右下）。上が夏、下が雪。
- `<案>_3x_summer.png`・`<案>_3x_winter.png`: 配置 0 の 3 倍（画素をそのまま 3 倍）。
- `<案>_night.png`: 夜の灯りを入れる場所（夜の見た目の近似。等倍、2 つの向き）。
- `<案>_back.png`: 裏の側（配置 2、夏、等倍）。
- `<案>_town.png`: 道路・歩道・今の街の建物と、升目に合わせて並べた街（等倍、夏）。
- `steps8.png`: 夏の絵の各色を 8 の倍数へ切り捨てた絵（ゲームの 8 段きざみの色の近似）。
地面は草のテクスチャの見本で、ゲームの画面ではない。
"""
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CELLS = os.path.join(HERE, "cells")
GRASS, SNOW, NIGHT, BG = (92, 122, 58), (196, 204, 214), (28, 36, 26), (60, 62, 66)
IDEAS = {"row_shops": (3, 1, 512, 320), "slab_flats": (3, 1, 512, 340), "corner_l": (2, 2, 512, 320), "twin_towers": (3, 3, 768, 520), "stadium": (4, 4, 1024, 640)}
TOWN = os.path.join(ROOT, "objects", "city", "town_buildings")
# 街の並び: (升の数 x・y, 道の行 y, 道の列 x, [(配置, 升 x, 升 y)])。残りの升は今の街の建物で埋める
SCENES = {"row_shops": (9, 7, 4, 5, ((0, 1, 3), (1, 4, 0))), "slab_flats": (9, 7, 4, 5, ((0, 1, 3), (1, 4, 0))), "corner_l": (9, 8, 4, 5, ((0, 1, 2), (1, 3, 5))),
          "twin_towers": (9, 9, 4, 5, ((0, 1, 1), (1, 2, 5))), "stadium": (9, 8, 5, 6, ((0, 1, 1),))}
FILL = {"row_shops": ("house_small", "house_wide", "shop", "row_house", "store", "house_small", "apartment_gable", "house_wide", "store_terrace"),
        "slab_flats": ("house_small", "apartment", "house_wide", "store", "apartment_tile", "shop", "office", "row_house", "apartment_gable"),
        "corner_l": ("office_stone", "store", "office_brick", "shop", "store_round", "row_house", "townhall", "apartment", "store_terrace"),
        "twin_towers": ("office", "store_round", "office_stone", "apartment_tile", "store_terrace", "office_brick", "store", "office", "apartment"),
        "stadium": ("house_small", "store", "apartment_tile", "row_house", "shop", "office", "house_wide", "apartment", "store_round")}


def load(key, name):
    return Image.open(os.path.join(CELLS, f"{key}_{name}.png")).convert("RGBA")


def on(img, colour, box):
    out = Image.new("RGBA", img.size, colour + (255,))
    out.alpha_composite(img)
    return out.crop(box).convert("RGB")


def bounds(imgs, pad=10):
    b = [i.getchannel("A").getbbox() for i in imgs]
    w, h = imgs[0].size
    return max(0, min(q[0] for q in b) - pad), max(0, min(q[1] for q in b) - pad), min(w, max(q[2] for q in b) + pad), min(h, max(q[3] for q in b) + pad)


def grid(rows):
    w, h = max(sum(i.width for i in r) for r in rows), sum(max(i.height for i in r) for r in rows)
    out = Image.new("RGB", (w, h), BG)
    y = 0
    for r in rows:
        x = 0
        for i in r:
            out.paste(i, (x, y))
            x += i.width
        y += max(i.height for i in r)
    return out


def save(img, name):
    img.save(os.path.join(HERE, name), optimize=True)


def sheets(key):
    pic = {n: load(key, n) for n in ("0_summer", "1_summer", "0_winter", "1_winter", "0_night", "1_night", "2_summer")}
    box = {d: bounds([pic[f"{d}_summer"], pic[f"{d}_winter"]]) for d in "01"}
    top, bottom = min(b[1] for b in box.values()), max(b[3] for b in box.values())
    box = {d: (b[0], top, b[2], bottom) for d, b in box.items()}
    save(grid([[on(pic[f"{d}_{s}"], g, box[d]) for d in "01"] for s, g in (("summer", GRASS), ("winter", SNOW))]), f"{key}_1x.png")
    save(grid([[on(pic[f"{d}_night"], NIGHT, box[d]) for d in "01"]]), f"{key}_night.png")
    save(on(pic["2_summer"], GRASS, bounds([pic["2_summer"]])), f"{key}_back.png")
    for s, g in (("summer", GRASS), ("winter", SNOW)):
        i = on(pic[f"0_{s}"], g, bounds([pic[f"0_{s}"]], 4))
        save(i.resize((i.width * 3, i.height * 3), Image.NEAREST), f"{key}_3x_{s}.png")


def town_cell(name):
    """今の街の建物の 1 セル（夏。back に front の灯りを重ねた、昼の見た目）"""
    s = Image.open(os.path.join(TOWN, f"{name}.png")).convert("RGBA")
    out = s.crop((0, 0, 256, 256))
    if s.height >= 512:
        out.alpha_composite(s.crop((0, 256, 256, 512)))
    return out


def town(key):
    nx, ny, ry, cx, place = SCENES[key]
    sx, sy, size, oy0 = IDEAS[key]
    ox, oy = ny * 128 + 16, 300                           # 升 (0, 0) の菱形の上の頂点
    out = Image.new("RGBA", ((nx + ny) * 128 + 32, (nx + ny) * 64 + oy + 16), BG + (255,))
    tex = Image.open(os.path.join(ROOT, "objects", "ground", "temperate", "texture-climate.png")).convert("RGBA").crop((1024, 0, 1280, 256))
    fill = Image.new("RGBA", out.size)
    for y in range(0, out.height, 256):
        for x in range(0, out.width, 256):
            fill.paste(tex, (x, y))
    mask = Image.new("L", out.size, 0)
    ImageDraw.Draw(mask).polygon([(ox, oy), (ox + nx * 128, oy + nx * 64), (ox + (nx - ny) * 128, oy + (nx + ny) * 64), (ox - ny * 128, oy + ny * 64)], fill=255)
    out.paste(fill, (0, 0), mask)

    def top(x, y):
        return ox + (x - y) * 128, oy + (x + y) * 64

    def paste(im, x, y):
        a, b = max(0, -x), max(0, -y)
        if a < im.width and b < im.height:
            out.alpha_composite(im.crop((a, b, im.width, im.height)), (max(0, x), max(0, y)))
    road = Image.open(os.path.join(ROOT, "infra", "road", "pak256_road_city", "pak256_road_city.png")).convert("RGB")

    def road_cell(row, col):
        c = road.crop((col * 512, row * 512, col * 512 + 512, row * 512 + 512)).convert("RGBA")
        c.putdata([(0, 0, 0, 0) if p[:3] == (231, 255, 255) else p for p in c.getdata()])
        return c
    ns, ew, cross = road_cell(0, 2), road_cell(0, 3), road_cell(3, 9)
    for x in range(nx):
        for y in range(ny):
            if x == cx or y == ry:
                tx, ty = top(x, y)
                paste(cross if x == cx and y == ry else ns if x == cx else ew, tx - 256, ty - 192)
    items, used = [], {(x, y) for x in range(nx) for y in range(ny) if x == cx or y == ry}
    for d, x, y in place:
        w, h = (sx, sy) if d == 0 else (sy, sx)
        items.append((x, y, w, h, load(key, f"{d}_summer")))
        used |= {(x + i, y + j) for i in range(w) for j in range(h)}
    rnd, i = random.Random(7), 0
    for y in range(ny):
        for x in range(nx):
            if (x, y) in used:
                continue
            near = abs(x - cx) == 1 or abs(y - ry) == 1
            if near or rnd.random() < 0.72:
                items.append((x, y, 1, 1, town_cell(FILL[key][i % 9])))
                i += 1

    def behind(a, b):                                    # a が b より奥か（敷地の範囲が x か y で分かれる）
        lo = a[0] + a[2] <= b[0] or a[1] + a[3] <= b[1]
        hi = b[0] + b[2] <= a[0] or b[1] + b[3] <= a[1]
        return lo and not hi
    while items:
        a = next(a for a in items if not any(behind(b, a) for b in items if b is not a))
        items.remove(a)
        x, y, w, h, im = a
        tx, ty = top(x, y)
        px, py = tx + (w - h) * 64, ty + (w + h) * 32     # 敷地の中心
        paste(im, px - 128, py - 192) if im.width == 256 else paste(im, px - size // 2, py - oy0)
    drawn = out.convert("RGB")
    y0 = next(y for y in range(out.height) if len(drawn.crop((0, y, out.width, y + 1)).getcolors(out.width)) > 1)
    save(drawn.crop((0, max(0, y0 - 16), out.width, out.height)), f"{key}_town.png")


def steps8():
    rows = []
    for keys in (("row_shops", "slab_flats"), ("corner_l", "twin_towers"), ("stadium",)):
        r = [load(k, "0_summer") for k in keys]
        r = [on(i, GRASS, bounds([i])) for i in r]
        rows.append([i.point(lambda v: v & 0xF8) for i in r])
    save(grid(rows), "steps8.png")


if __name__ == "__main__":
    for key in sys.argv[1:] or IDEAS:
        sheets(key)
        town(key)
    if all(os.path.isfile(os.path.join(CELLS, f"{k}_0_summer.png")) for k in IDEAS):
        steps8()
