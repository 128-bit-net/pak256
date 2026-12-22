"""#906 の比べの絵を作る（Pillow だけ）。MIT License。

    python -X utf8 docs/records/2026-12-22_headquarters-ideas/compose.py

- `stages_<案>_1x.png`・`_2x.png`: 案ごとに 3 段を並べた絵。2x は等倍の画素をそのまま 2 倍にした物（ゲームで拡大したときの見え方に近い）。
- `town_<案>.png`: 道路・戸建て・オフィス・役場などの街の建物（今の絵）と、升目に合わせて並べた絵（等倍）。
- `colors_<案>.png`: 会社の色を替えた 1 段目と 3 段目（等倍）。
地面は草の緑の無地（ゲームの地面ではない）。名前の書体は IPA ゴシック。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import playercolor  # noqa: E402

CLEAR, GRASS, BG = (231, 255, 255), (104, 124, 78), (60, 62, 66)
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
SIZE = {"a1": 2, "a2": 2, "a3": 2, "b1": 1, "b2": 2, "b3": 3}
TITLE = {"a": "案 A 同じ敷地で育つ", "b": "案 B 敷地ごと大きくなる"}
STAGE = {"a1": "1 段目 煉瓦の事務所", "a2": "2 段目 社屋を足す", "a3": "3 段目 高い本社",
         "b1": "1 段目 1×1", "b2": "2 段目 2×2", "b3": "3 段目 3×3"}
# 会社の色の組（8 段）。青・黄は道具の値（本体の既定）。赤橙・緑は、本体の special_pal の値の覚え書きで、本体のコードとは照らしていない
ORANGE = ((86, 32, 14), (110, 40, 16), (134, 48, 18), (158, 57, 20), (182, 65, 22), (206, 74, 24), (230, 82, 26), (255, 91, 28))
GREEN = ((34, 59, 10), (44, 80, 14), (53, 101, 18), (63, 122, 22), (77, 143, 29), (92, 164, 37), (106, 185, 44), (121, 207, 52))
SCHEMES = (("青 + 黄（既定）", playercolor.PC1, playercolor.PC2), ("緑 + 赤橙", GREEN, ORANGE), ("赤橙 + 青", ORANGE, playercolor.PC1))


def rgba(img, scheme=None):
    """透明色を α 0 にする。scheme を渡すと、会社の色の段を別の組に替える"""
    table = {CLEAR: (0, 0, 0, 0)}
    if scheme:
        table.update({a: b + (255,) for a, b in zip(playercolor.PALETTE, tuple(scheme[1]) + tuple(scheme[2]))})
    img = img.convert("RGBA")
    img.putdata([table.get(p[:3], p) for p in img.get_flattened_data()])
    return img


def load(key, scheme=None):
    return rgba(Image.open(os.path.join(HERE, f"{key}.png")), scheme)


def grid(n, w, h, y):
    """敷地 n x n の草の菱形。敷地の下の角を (w / 2, y) に置く"""
    base = Image.new("RGBA", (w, h), BG + (255,))
    c, r = w // 2, n * 128
    ImageDraw.Draw(base).polygon([(c, y - r), (c + r, y - r // 2), (c, y), (c - r, y - r // 2)], fill=GRASS)
    return base


def label(img, xy, text, size):
    f = ImageFont.truetype(FONT, size)
    d = ImageDraw.Draw(img)
    b = d.textbbox(xy, text, font=f)
    d.rectangle((b[0] - 6, b[1] - 4, b[2] + 6, b[3] + 4), fill=(20, 20, 22))
    d.text(xy, text, font=f, fill=(255, 255, 255))


def row(keys, scheme=None):
    """敷地の下の角の高さをそろえて横に並べた絵と、それぞれの左端"""
    ims = [load(k, scheme) for k in keys]
    h, pad = max(i.height for i in ims) + 44, 16
    out = Image.new("RGB", (sum(i.width for i in ims) + pad * (len(ims) + 1), h), BG)
    x, xs = pad, []
    for k, im in zip(keys, ims):
        t = grid(SIZE[k], im.width, im.height, im.height)
        t.alpha_composite(im)
        out.paste(t.convert("RGB"), (x, h - 8 - im.height))
        xs.append(x)
        x += im.width + pad
    return out, xs


def stages(p):
    keys = [p + n for n in "123"]
    strip, xs = row(keys)
    for k in (1, 2):
        out = strip.resize((strip.width * k, strip.height * k), Image.NEAREST)
        for key, x in zip(keys, xs):
            label(out, (x * k + 8, 8 * k), ("" if key != keys[0] or p == "b" else TITLE[p] + "  ") + STAGE[key], 16 * k)
        if p == "b":
            label(out, (xs[0] * k + 8, 34 * k), TITLE[p], 16 * k)
        out.save(os.path.join(HERE, f"stages_{p}_{k}x.png"), optimize=True)


def colors(p):
    keys = [p + "1", p + "3"]
    rows = [row(keys, s) for s in SCHEMES]
    out = Image.new("RGB", (rows[0][0].width, rows[0][0].height * 3), BG)
    for i, ((im, xs), s) in enumerate(zip(rows, SCHEMES)):
        at = (0, im.height * i)
        out.paste(im, at)
        label(out, (at[0] + xs[0] + 8, at[1] + 8), f"{TITLE[p][:3]}  色1 + 色2: {s[0]}", 16)
    out.save(os.path.join(HERE, f"colors_{p}.png"), optimize=True)


def town(p):
    """升目に置いた街。道は x の向き 1 本（本社の前）と、y の向き 1 本ずつ"""
    road = Image.open(os.path.join(ROOT, "infra", "road", "pak256_road_city", "pak256_road_city.png"))
    ew = rgba(road.crop((3 * 512, 0, 4 * 512, 512)))
    place = {"a": ([("a1", 1, 1), ("a2", 4, 1), ("a3", 7, 1)],
                   [("house_small", 0, 1), ("house_wide", 0, 2), ("office", 0, 0), ("house_small", 1, 0), ("office", 2, 0), ("house_small", 3, 1), ("shop", 3, 2),
                    ("apartment", 4, 0), ("house_wide", 5, 0), ("office", 6, 0), ("house_wide", 6, 1), ("house_small", 6, 2), ("office", 7, 0), ("townhall", 8, 0),
                    ("office", 9, 0), ("store", 9, 1), ("house_small", 9, 2),
                    ("house_small", 0, 4), ("house_wide", 1, 4), ("shop", 3, 4), ("house_small", 5, 4), ("office", 6, 4), ("house_small", 8, 4), ("office", 9, 4)]),
             "b": ([("b1", 1, 3), ("b2", 3, 2), ("b3", 6, 1)],
                   [("house_small", 0, 3), ("house_wide", 0, 2), ("office", 1, 2), ("house_small", 2, 3), ("shop", 2, 2), ("apartment", 2, 1), ("house_small", 1, 1), ("office", 3, 1),
                    ("house_wide", 4, 1), ("house_small", 5, 3), ("shop", 5, 2), ("office", 5, 1), ("house_small", 4, 0), ("store", 5, 0), ("office", 7, 0), ("apartment", 8, 0),
                    ("office", 9, 1), ("house_wide", 9, 2), ("townhall", 9, 0), ("house_small", 9, 3),
                    ("house_small", 0, 5), ("office", 2, 5), ("house_wide", 4, 5), ("shop", 5, 5), ("house_small", 7, 5), ("office", 9, 5)])}[p]
    nx, ny, ry = (10, 5, 3) if p == "a" else (10, 6, 4)
    ox, oy = ny * 128, 250                               # 升 (0, 0) の菱形の上の頂点
    out = Image.new("RGBA", ((nx + ny) * 128, (nx + ny) * 64 + oy), BG + (255,))
    d = ImageDraw.Draw(out)
    d.polygon([(ox, oy), (ox + nx * 128, oy + nx * 64), (ox + (nx - ny) * 128, oy + (nx + ny) * 64), (ox - ny * 128, oy + ny * 64)], fill=GRASS)

    def top(x, y):
        return ox + (x - y) * 128, oy + (x + y) * 64

    def paste(im, x, y):
        """画面の外へ出る分を切って重ねる"""
        l, t = max(0, -x), max(0, -y)
        out.alpha_composite(im.crop((l, t, im.width, im.height)), (max(0, x), max(0, y)))
    for x in range(nx):
        tx, ty = top(x, ry)
        paste(ew, tx - 256, ty - 192)                    # 512 のセルの (256, 256) が菱形の中心
    items = [(x, y, "town", n) for n, x, y in place[1]]
    for k, x, y in place[0]:
        items.append((x, y, "hq", k))
    # 重なる順: 奥の物から。敷地の範囲が x か y で分かれる 2 つは、値の小さい方が奥
    def behind(a, b):
        na, nb = SIZE.get(a[3], 1), SIZE.get(b[3], 1)
        lo = a[0] + na <= b[0] or a[1] + na <= b[1]
        hi = b[0] + nb <= a[0] or b[1] + nb <= a[1]
        return lo and not hi
    left, items = items, []
    while left:
        t = next(t for t in left if not any(behind(o, t) for o in left if o is not t))
        left.remove(t)
        items.append(t)
    for x, y, kind, name in items:
        if kind == "town":
            tx, ty = top(x, y)
            paste(rgba(Image.open(os.path.join(ROOT, "objects", "city", "town_buildings", f"{name}.png")).crop((0, 0, 256, 256))), tx - 128, ty - 128)
        else:
            im, n = load(name), SIZE[name]
            tx, ty = top(x + n, y + n)                   # 敷地の下の角
            paste(im, tx - im.width // 2, ty - im.height)
    res = out.convert("RGB")
    for k, x, y in place[0]:
        n = SIZE[k]
        tx, ty = top(x + n, y + n)
        label(res, (tx - 60, ty + 24), STAGE[k], 16)
    label(res, (12, 12), TITLE[p] + "（街の建物・道路は今の絵。等倍）", 18)
    res.save(os.path.join(HERE, f"town_{p}.png"), optimize=True)


for plan in sys.argv[1:] or "ab":
    stages(plan)
    colors(plan)
    town(plan)
