"""空港の建物の本番の絵（#901）を、シートと表から並べて比べる絵を作る（Pillow だけ）。確かめの数も出す。MIT License。

    python -X utf8 docs/records/2026-12-22_airport-building-redraw/compose.py [check|compare|winter|colors|planes|icons|tail ...] [物 ...]

- 絵は表（.yaml）の参照をたどって読む（ゲームが読む物と同じ）。「今」は比べる版（BEFORE）の表と PNG を git から読む。
- 道（エプロン・誘導路）を先に全部描き、その上に、奥の升から 後ろの絵 → その升の飛行機 → 前の絵 の順に重ねる（同じ段は左から。本体の順のまね）。
- 会社の色の「赤 + 灰」は、本体の special_pal の 16 番と 1 番（案の比べと同じ組）。2 倍の絵は等倍の画素をそのまま拡大した物。
"""
import functools
import io
import os
import subprocess
import sys

import yaml
from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools")]
from playercolor import PC1, PC2  # noqa: E402
from specialcolors import PLAYER1, PLAYER2, SPECIAL, TRANSPARENT  # noqa: E402

BEFORE = "c89666e"
CLEAR, GRASS, SNOWY, DARK = (231, 255, 255), (92, 134, 62), (206, 214, 224), (32, 34, 38)
RED = ((64, 0, 0), (96, 0, 0), (128, 0, 0), (192, 0, 0), (255, 0, 0), (255, 64, 64), (255, 96, 96), (255, 128, 128))
GREY = ((88, 88, 88), (107, 107, 107), (125, 125, 125), (144, 144, 144), (162, 162, 162), (181, 181, 181), (200, 200, 200), (219, 219, 219))
RECOLOR = dict(zip(PC1 + PC2, RED + GREY))
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
A = "objects/airport/"
THINGS = {"air_stop": "空港の駅", "air_depot": "格納庫", "air_stop_large": "大型の駐機場", "hangar_3x3": "3×3 の格納庫"}
SIDES = ("南（左下）", "東（右下）", "北（右上）", "西（左上）")     # 誘導路がつながる辺（格納庫は口）
MOUTH = ((1, 2), (2, 1), (1, 0), (0, 1))
OUT = ((0, 1), (1, 0), (0, -1), (-1, 0))                            # つながる辺の向き
HEAD_IN = ("n", "w", "s", "e")                                      # 入る機体の向き
HEAD_OUT = ("s", "e", "n", "w")


@functools.lru_cache(None)
def data(path, rev=None):
    if rev:
        return subprocess.run(["git", "-C", ROOT, "show", f"{rev}:{path}"], capture_output=True, check=True).stdout
    with open(os.path.join(ROOT, path), "rb") as f:
        return f.read()


@functools.lru_cache(None)
def sheet(path, rev=None):
    im = Image.open(io.BytesIO(data(path, rev)))
    if im.mode == "RGBA":
        return im
    rgb = im.convert("RGB")
    r, g, b = ImageChops.difference(rgb, Image.new("RGB", rgb.size, CLEAR)).split()
    out = rgb.convert("RGBA")
    out.putalpha(ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v else 0))
    return out


def cell(path, row, col, size=256, rev=None):
    return sheet(path, rev).crop((col * size, row * size, (col + 1) * size, (row + 1) * size))


@functools.lru_cache(None)
def table(folder, key, rev=None):
    return yaml.safe_load(data(f"{A}{folder}/{key}.yaml", rev))


def image(folder, key, layer, layout, x=0, y=0, season=0, rev=None):
    """表が指す絵。無ければ None。"""
    rows = table(folder, key, rev).get(layer)
    ref = rows and rows[layout].get(y, {}).get(x)
    if ref is None:
        return None
    ref = ref[0][0]
    if isinstance(ref, dict):
        ref = ref[season]
    name, row, col = ref.split(".")
    return cell(f"{A}{folder}/{name}.png", int(row), int(col), rev=rev)


def parts(thing, layout, season=0, rev=None):
    """物の升ごとの (x, y, 後ろの絵, 前の絵)。x・y は真ん中の升からの升の数。3×3 は口の升の車庫も入れる。"""
    if thing != "hangar_3x3":
        return [(0, 0, *(image(thing, thing, k, layout, season=season, rev=rev) for k in ("backimage", "frontimage")))]
    out = []
    for y in range(3):
        for x in range(3):
            key, at = ("hangar_3x3_bay", (0, 0)) if (x, y) == MOUTH[layout] else ("hangar_3x3", (x, y))
            out.append((x - 1, y - 1, *(image("hangar_3x3", key, k, layout, *at, season, rev) for k in ("backimage", "frontimage"))))
    return out


@functools.lru_cache(None)
def plane(name, direction):
    path = f"objects/vehicle/air/{name}/{name}.png"
    size = sheet(path).width // 8
    i = ("s", "w", "sw", "se", "n", "e", "ne", "nw").index(direction)
    return cell(path, 0, i, size)


class View:
    """升の座標（真ん中の升の中心が 0, 0）で物を集め、本体の順に重ねる画面。"""

    def __init__(self, w, h, ox, oy, ground=GRASS):
        self.im, self.o, self.items = Image.new("RGBA", (w, h), ground + (255,)), (ox, oy), []

    def add(self, tile, order, art, anchor, x=None, y=None):
        """tile = 描く升（重ねる順）、order = 升の中の順（0 後ろ・1 飛行機・2 前）、x・y = 置く位置（省くと tile）。"""
        if art is not None:
            self.items.append(((tile[0] + tile[1], tile[0], order), art, anchor, tile[0] if x is None else x, tile[1] if y is None else y))

    def thing(self, thing, layout, season=0, rev=None):
        for x, y, back, front in parts(thing, layout, season, rev):
            self.add((x, y), 0, back, (128, 192))
            self.add((x, y), 2, front, (128, 192))

    def way(self, name, ribi, x, y):
        self.add((-99, 0), 0, cell(f"{A}{name}.png", ribi // 4, ribi % 4), (128, 192), x, y)

    def plane(self, name, direction, x, y, tile):
        art = plane(name, direction)
        self.add(tile, 1, art, (art.width // 2, art.width // 2 + 64), x, y)

    def draw(self):
        for _, im, (ax, ay), x, y in sorted(self.items, key=lambda i: i[0]):
            px, py = round(self.o[0] + (x - y) * 128 - ax), round(self.o[1] + (x + y) * 64 - ay)
            sx, sy = max(0, -px), max(0, -py)
            if sx < im.width and sy < im.height and px < self.im.width and py < self.im.height:
                self.im.alpha_composite(im, (px + sx, py + sy), (sx, sy))
        return self.im


def recolor(im):
    im = im.copy()
    im.putdata([RECOLOR.get(p[:3], p[:3]) + (p[3],) for p in im.getdata()])
    return im


def label(im, text, scale=1):
    im = im.convert("RGB").resize((im.width * scale, im.height * scale), Image.NEAREST)
    out = Image.new("RGB", (im.width, im.height + 26), DARK)
    out.paste(im, (0, 26))
    ImageDraw.Draw(out).text((8, 5), text, font=ImageFont.truetype(FONT, 16), fill=(244, 244, 240))
    return out


def grid(rows, gap=6):
    w = max(sum(i.width for i in r) + gap * (len(r) - 1) for r in rows)
    out = Image.new("RGB", (w, sum(max(i.height for i in r) for r in rows) + gap * (len(rows) - 1)), DARK)
    y = 0
    for r in rows:
        x = 0
        for i in r:
            out.paste(i, (x, y))
            x += i.width + gap
        y += max(i.height for i in r) + gap
    return out


def save(im, name):
    im.save(os.path.join(HERE, name), optimize=True)
    print("wrote", name, im.size, flush=True)


def shot(thing, layout, season=0, rev=None, ground=GRASS):
    v = View(768, 480, 384, 282, ground) if thing == "hangar_3x3" else View(256, 214, 128, 144, ground)
    v.thing(thing, layout, season, rev)
    return v.draw()


def compare(thing):
    """今と新しい絵を、4 つの向きで（等倍と 2 倍）。"""
    for s in (1, 2):
        rows = [[label(shot(thing, i, rev=rev), f"{THINGS[thing]} {t}: {SIDES[i]}", s) for i in range(4)] for t, rev in (("今", BEFORE), ("新", None))]
        if thing == "hangar_3x3":
            rows = [r[k:k + 2] for r in rows for k in (0, 2)] if s == 1 else [[r[0]] for r in rows]
        save(grid(rows), f"compare_{thing}_{s}x.png")


def winter(thing):
    cells = [label(shot(thing, i, 2, ground=SNOWY), f"{THINGS[thing]} 雪: {SIDES[i]}", 1 if thing == "hangar_3x3" else 2) for i in range(4)]
    save(grid([cells[:2], cells[2:]]), f"winter_{thing}.png")


def colors(thing):
    rows = []
    for i in (0, 2):
        im = shot(thing, i)
        rows.append([label(a, f"{THINGS[thing]} {SIDES[i]}（{t}）", 1 if thing == "hangar_3x3" else 2) for a, t in ((im, "青 + 黄"), (recolor(im), "赤 + 灰"))])
    save(grid(rows), f"colors_{thing}.png")


def near(at):
    """物の座標の位置を、いる升（四捨五入）にする。"""
    return tuple(int(c // 1) for c in (at[0] + 0.5, at[1] + 0.5))


def planes(thing):
    rows = []
    for i in range(4):
        dx, dy = OUT[i]
        ref = 0.0 if i < 2 else -0.5         # 止まる所（つながる辺の向きに、升の真ん中から）。本体は南・東へ向かう機体を出口の辺で止める
        cells = []
        if thing == "air_stop":
            for name, t in (("airliner", "18.9m"), ("airliner_prop", "32.2m")):
                v = View(400, 330, 200, 180)
                v.way("taxiway/taxiway", 5 if i % 2 == 0 else 10, dx, dy)
                v.thing(thing, i)
                v.plane(name, HEAD_IN[i], dx * ref, dy * ref, (0, 0))
                cells.append(label(v.draw(), f"{THINGS[thing]} {SIDES[i]}: {t}", 1))
        elif thing == "air_stop_large":
            for name, t in ((None, "機体なし"), ("airliner_jet", "44.1m"), ("airliner_large", "73.9m")):
                v = View(620, 440, 310, 230)
                for y in (-1, 0, 1):
                    for x in (-1, 0, 1):
                        if (x, y) != (0, 0):
                            v.way("apron/apron", (5 if i % 2 == 0 else 10) if (x, y) == (dx, dy) else 0, x, y)
                v.thing(thing, i)
                if name:
                    v.plane(name, HEAD_IN[i], dx * ref, dy * ref, (0, 0))
                cells.append(label(v.draw(), f"{THINGS[thing]} {SIDES[i]}: {t}"))
        elif thing == "air_depot":
            for d, a, t in ((HEAD_IN, 0.0, "中"), (HEAD_OUT, 0.4, "出る所（同じ升）"), (HEAD_OUT, 0.9, "出た後（隣の升）")):
                v = View(400, 330, 200, 180)
                v.way("taxiway/taxiway", 5 if i % 2 == 0 else 10, dx, dy)
                v.thing(thing, i)
                at = (dx * a, dy * a)
                v.plane("airliner", d[i], *at, (0, 0) if a < 0.5 else (dx, dy))
                cells.append(label(v.draw(), f"{THINGS[thing]} {SIDES[i]}: {t}"))
        else:
            for a, t in ((1.0, "口の升の中"), (1.4, "出る所（口の升）"), (2.6, "出た後")):
                v = View(1000, 720, 500, 372)
                for k in (2, 3):
                    v.way("taxiway_large/taxiway_large", 5 if i % 2 == 0 else 10, dx * k, dy * k)
                v.thing(thing, i)
                at = (dx * a, dy * a)
                v.plane("airliner_large", HEAD_OUT[i], *at, (dx, dy) if a < 1.5 else near(at))
                cells.append(label(v.draw(), f"{THINGS[thing]} {SIDES[i]}: {t}"))
        rows.append(cells)
    if thing == "hangar_3x3":
        for n, r in enumerate((rows[:2], rows[2:])):
            g = grid(r)
            save(g.resize((g.width * 2 // 3, g.height * 2 // 3), Image.LANCZOS), f"planes_{thing}_{n + 1}.png")
    else:
        save(grid(rows), f"planes_{thing}.png")


def tail(_=None):
    """3×3 の格納庫の口の升にいる機体の尾が、屋根の上に描かれる所の、今と新しい絵の比べ。"""
    rows = []
    for t, rev in (("今", BEFORE), ("新", None)):
        cells = []
        for i in (0, 1):
            v = View(1000, 720, 500, 372)
            v.thing("hangar_3x3", i, 0, rev)
            v.plane("airliner_large", HEAD_OUT[i], *OUT[i], OUT[i])
            cells.append(label(v.draw(), f"3×3 の格納庫 {t}: 口の升の中にいる大型旅客機"))
        rows.append(cells)
    g = grid(rows)
    save(g.resize((g.width * 2 // 3, g.height * 2 // 3), Image.LANCZOS), "tail_hangar_3x3.png")


def icons(_=None):
    """道具の絵（今と新しい絵。左は 2 倍、右は本体が縮めた大きさ）。"""
    rows = []
    for t, rev in (("今", BEFORE), ("新", None)):
        cells, small = [], Image.new("RGB", (5 * 56, 384), (150, 150, 150))
        for i, (folder, key) in enumerate((("air_stop",) * 2, ("air_depot",) * 2, ("air_stop_large",) * 2, ("hangar_3x3",) * 2, ("hangar_3x3", "hangar_3x3_bay"))):
            _, row, col = table(folder, key, rev)["icon"].replace("> ", "").split(".")
            im = cell(f"{A}{folder}/{key}.png", int(row), int(col), rev=rev).crop((0, 0, 192, 192))
            cells.append(label(im, f"{t}: {key}", 2))
            s = im.resize((48, 48), Image.BOX)
            small.paste(s, (4 + i * 56, 160), s)
        rows.append(cells + [label(small, "画面の大きさ")])
    save(grid(rows), "icons.png")


def check(thing):
    """会社の色の画素と、ほかの特別な色を数える。"""
    for key in (thing, thing + "_bay") if thing == "hangar_3x3" else (thing,):
        im = sheet(f"{A}{thing}/{key}.png")
        n = {}
        for c, (r, g, b, a) in im.getcolors(1 << 24):
            if a:
                n[r << 16 | g << 8 | b] = n.get(r << 16 | g << 8 | b, 0) + c
        other = {hex(c): k for c, k in n.items() if c in SPECIAL and c not in PLAYER1 | PLAYER2 | {TRANSPARENT}}
        print(f"{key}: 色1 {sum(n.get(c, 0) for c in PLAYER1)}px・色2 {sum(n.get(c, 0) for c in PLAYER2)}px・ほかの特別な色 {other or 'なし'}")


if __name__ == "__main__":
    kinds = {"check": check, "compare": compare, "winter": winter, "colors": colors, "planes": planes, "icons": icons, "tail": tail}
    args = sys.argv[1:]
    for kind in [a for a in args if a in kinds] or kinds:
        for th in ("",) if kind in ("icons", "tail") else [a for a in args if a in THINGS] or THINGS:
            kinds[kind](th)
