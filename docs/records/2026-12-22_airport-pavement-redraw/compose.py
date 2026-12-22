"""舗装の描き直し（#940）の前後を並べる（numpy と Pillow）。ゲームの画面ではない。MIT License。

    python -X utf8 docs/records/2026-12-22_airport-pavement-redraw/compose.py [small_summer|small_winter|large_summer|large_winter|strength|long|square|arrows|lights ...]

- 前の絵は、描き直す前のコミット（OLD）の PNG を git から読む。新しい絵は objects/ の PNG。建物・飛行機・地面は今の絵。
- 道のつながる向きは、隣の升の道と「つなぐ」と書いた組から決める。
- 絵の名前: sm = 小さい空港、lg = 大型の空港、s = 夏、w = 雪、rwy = 滑走路の端、fork = 誘導路の分かれ目、end = 過走帯。
- 地面 → 道 → （奥の升から）建物の後ろの絵 → 飛行機 → 前の絵、の順に重ねる（本体の順のまね）。
- 名前に 8step が付く絵は、R・G・B を 8 の倍数へ切り捨てた色（ゲームの 16 ビットの色のまね）。
"""
import functools
import io
import os
import subprocess
import sys

import yaml
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "airport"))
import draw_airport_large as large  # noqa: E402
import draw_airport_sign as sign  # noqa: E402

pv = large.pv
N, E, S, W = 1, 2, 4, 8
OLD = "93f981d"
A = os.path.join(ROOT, "objects", "airport")
STEP = {N: (0, -1), E: (1, 0), S: (0, 1), W: (-1, 0)}
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
DARK, CLEAR = (32, 34, 38), (231, 255, 255)
NAMES = {"now": "前の絵", "new": "新しい絵"}
SEASON = {"summer": "夏", "winter": "雪"}


def opened(path_or_file):
    """絵を RGBA にする（透明色の所を透明にする。元から透明な絵はそのまま）。"""
    px = pv.np.array(Image.open(path_or_file).convert("RGBA"))
    px[(px[..., :3] == pv.np.array(CLEAR)).all(-1)] = 0
    return Image.fromarray(px)


@functools.lru_cache(maxsize=None)
def old(path):
    rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
    return opened(io.BytesIO(subprocess.run(["git", "show", f"{OLD}:{rel}"], cwd=ROOT, check=True, capture_output=True).stdout))


@functools.lru_cache(maxsize=None)
def tile(key, r, which, season="summer"):
    """道か端の飾りの 1 升（RGBA）。r は、道はつながる向き、端の飾りは (向き, x, y)。"""
    folder = key if key in large.da.WAYS else large.FOLDER[key]
    path = os.path.join(A, folder, key + ".png")
    im = old(path) if which == "now" else sheet(path)
    if isinstance(r, tuple):
        rot, x, y = r
        w, h = large.BUILDINGS[key]["width"], large.BUILDINGS[key]["length"]
        col, row = (0, w, w + h, w * 2 + h)[rot] + x, y
    else:
        col, row = r % 4, r // 4
    if season == "winter" and which == "new" and im.height > 5 * 256:
        row += 5
    return im.crop((col * 256, row * 256, (col + 1) * 256, (row + 1) * 256))


@functools.lru_cache(maxsize=None)
def sheet(path):
    return opened(path)


def cell(path, row, col, size=256):
    return sheet(path).crop((col * size, row * size, (col + 1) * size, (row + 1) * size))


@functools.lru_cache(maxsize=None)
def building(folder, key, layer, layout, season, x=0, y=0):
    """表（.yaml）が指す絵。無ければ None。"""
    with open(os.path.join(A, folder, key + ".yaml"), encoding="utf-8") as f:
        rows = yaml.safe_load(f).get(layer)
    ref = rows and rows[layout].get(y, {}).get(x)
    if ref is None:
        return None
    ref = ref[0][0]
    if isinstance(ref, dict):
        ref = ref[2 if season == "winter" else 0]
    name, row, col = ref.split(".")
    return cell(os.path.join(A, folder, name + ".png"), int(row), int(col))


@functools.lru_cache(maxsize=None)
def plane(name, direction):
    path = os.path.join(ROOT, "objects", "vehicle", "air", name, name + ".png")
    size = sheet(path).width // 8
    return cell(path, 0, ("s", "w", "sw", "se", "n", "e", "ne", "nw").index(direction), size)


@functools.lru_cache(maxsize=None)
def ground(season):
    """平らな温帯の草か雪の 1 升。"""
    i = 7 if season == "winter" else 4
    im = Image.open(os.path.join(ROOT, "objects", "ground", "temperate", "texture-climate.png")).convert("RGBA").crop((i * 256, 0, i * 256 + 256, 256))
    out = Image.new("RGBA", (256, 256))
    out.paste(im.crop((0, 128, 256, 256)), (0, 128), tile("apron", 15, "now").getchannel("A").crop((0, 128, 256, 256)))
    return out


@functools.lru_cache(maxsize=None)
def lawn(season, box):
    """box の枠を埋める地面。"""
    out = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]), DARK + (255,))
    g = ground(season).crop((0, 128, 256, 256))
    for y in range(-14, 24):
        for x in range(-14, 24):
            px, py = (x - y) * 128 - 128 - box[0], (x + y) * 64 - 64 - box[1]
            if -256 < px < out.width and -128 < py < out.height:
                out.alpha_composite(g, (max(0, px), max(0, py)), (max(0, -px), max(0, -py)))
    return out


class Scene:
    """升の並び。ways: {(x, y): 物}、links: つなぐ升の組。"""

    def __init__(self):
        self.ways, self.ribi, self.things, self.planes = {}, {}, [], []

    def line(self, key, *points):
        """points を順に通る道。升に物を置き（置いてあれば残す）、隣とつなぐ。"""
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            n = max(abs(x1 - x0), abs(y1 - y0))
            dx, dy = (x1 - x0) // n, (y1 - y0) // n
            d = next(b for b, s in STEP.items() if s == (dx, dy))
            for k in range(n):
                a, b = (x0 + dx * k, y0 + dy * k), (x0 + dx * (k + 1), y0 + dy * (k + 1))
                for t, bit in ((a, d), (b, large.OPP[d])):
                    self.ways.setdefault(t, key)
                    self.ribi[t] = self.ribi.get(t, 0) | bit
        return self

    def block(self, key, x0, x1, y0, y1):
        """升のかたまり（全部が隣どうしつながる）。"""
        for y in range(y0, y1 + 1):
            self.line(key, (x0, y), (x1, y))
        for x in range(x0, x1 + 1):
            self.line(key, (x, y0), (x, y1))
        return self

    def draw(self, idea, season, box):
        """box = 画面の (左, 上, 右, 下)。升 (0, 0) の真ん中が原点。"""
        x0, y0, x1, y1 = box
        out = Image.new("RGBA", (x1 - x0, y1 - y0), DARK + (255,))

        def put(im, x, y, ax=128, ay=192):
            if im is None:
                return
            px, py = round((x - y) * 128 - ax - x0), round((x + y) * 64 - ay - y0)
            sx, sy = max(0, -px), max(0, -py)
            if sx < im.width and sy < im.height and px < out.width and py < out.height:
                out.alpha_composite(im, (px + sx, py + sy), (sx, sy))

        out.paste(lawn(season, box))
        stands = {(x, y) for f, k, l, x, y in self.things if f != "runway_end"}
        for t, key in self.ways.items():
            if t not in stands:
                put(tile(key, self.ribi[t], idea, season), *t)
        layers = []
        for folder, key, layout, x, y in self.things:
            if folder == "runway_end":
                for j in range(3):
                    for i in range(4):
                        layers.append(((x + i + y + j, x + i, 0), tile(key, (layout, i, j), idea, season), x + i, y + j, 128, 192))
                continue
            for order, layer in ((0, "backimage"), (2, "frontimage")):
                layers.append(((x + y, x, order), building(folder, key, layer, layout, season), x, y, 128, 192))
        for name, direction, x, y in self.planes:
            im = plane(name, direction)
            tx, ty = int((x + 0.5) // 1), int((y + 0.5) // 1)
            layers.append(((tx + ty, tx, 1), im, x, y, im.width // 2, im.width // 2 + 64))
        for _, im, x, y, ax, ay in sorted(layers, key=lambda i: i[0]):
            put(im, x, y, ax, ay)
        return out.convert("RGB")


def small_airport():
    s = Scene()
    s.line("runway", (-1, 4), (7, 4))                                   # 東西の滑走路（両端が見える）
    s.line("taxiway", (3, 4), (3, 1))
    s.line("taxiway", (3, 2), (5, 2), (5, 1))                           # 分かれ目と曲がり
    s.block("apron", 0, 3, 0, 1)                                        # エプロンの広い面
    s.ways[(3, 1)] = s.ways[(3, 0)] = "apron"
    s.line("taxiway", (5, 1), (5, 0))
    for x in (0, 2):                                                     # 駅 2 つ（エプロンに面する）
        s.line("apron", (x, 0), (x, -1))
        s.things.append(("air_stop", "air_stop", 0, x, -1))
    s.things.append(("air_depot", "air_depot", 0, 5, 0))
    s.planes += [("airliner_dc3", "n", 2, -1), ("airliner", "s", 5, 1.35), ("airliner_dc3", "e", 1.0, 4), ("airliner", "w", 1.4, 1)]
    return s


def large_airport():
    s = Scene()
    s.line("runway_large", (-4, 5), (6, 5))
    s.line("runway_shoulder_ew_n", (-4, 4), (1, 4)).line("runway_shoulder_ew_n", (3, 4), (6, 4))
    s.line("runway_shoulder_ew_s", (-4, 6), (6, 6))
    s.line("taxiway_large", (2, 5), (2, 1))                             # 滑走路から出る誘導路
    s.line("taxiway_shoulder_nw", (1, 4), (1, 1)).line("taxiway_shoulder_se", (3, 4), (3, 1))
    s.block("apron", 1, 3, -2, 0)                                       # 大型の駐機場
    s.line("apron", (2, 1), (2, 0))
    s.ribi[(1, 0)] = N | E
    s.things += [("air_stop_large", "air_stop_large", 0, 2, -1), ("runway_end", "runway_overrun", 3, 7, 4)]
    s.planes += [("airliner_large", "n", 2, -1), ("airliner_jet", "s", 2, 2.2), ("airliner_large", "w", 4.4, 5)]
    return s


def label(im, text, scale=1):
    im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    out = Image.new("RGB", (im.width, im.height + 30), DARK)
    out.paste(im, (0, 30))
    ImageDraw.Draw(out).text((10, 6), text, font=ImageFont.truetype(FONT, 18), fill=(244, 244, 240))
    return out


def stack(images, across=False, gap=6):
    w, h = [i.width for i in images], [i.height for i in images]
    out = Image.new("RGB", (sum(w) + gap * (len(w) - 1), max(h)) if across else (max(w), sum(h) + gap * (len(h) - 1)), DARK)
    at = 0
    for i in images:
        out.paste(i, (at, 0) if across else (0, at))
        at += (i.width if across else i.height) + gap
    return out


def steps(im):
    return im.point(lambda v: v & 248)


def save(im, name):
    im.save(os.path.join(HERE, name + ".png"), optimize=True)
    print("wrote", name, im.size, flush=True)


VIEWS = {
    # 名前: (場面, 等倍の枠, 2 倍で見る枠)
    "small": ("小さい空港", small_airport, (-790, -190, 700, 790), {"": (-330, -120, 470, 400), "rwy": (-790, 60, 10, 580)}),
    "large": ("大型の空港", large_airport, (-560, -270, 940, 1110), {"fork": (-430, 200, 370, 720), "end": (120, 600, 920, 1100)}),
}


SHORT = {"small": "sm", "large": "lg"}      # 絵のファイル名は短くする（PR の本文の画像は、URL が 150 文字を超えると出なかった）


def scenes(which, season):
    title, make, box, zooms = VIEWS[which]
    s = make()
    shots = {i: s.draw(i, season, box) for i in NAMES}
    text = {i: f"{title} {SEASON[season]}: {NAMES[i]}" for i in NAMES}
    tag = f"{SHORT[which]}_{season[0]}"
    for i in NAMES:
        save(label(shots[i], text[i] + "（等倍）"), f"{tag}_{i}_1x")
    for name, zoom in zooms.items():
        crop = tuple(zoom[k] - box[k % 2] for k in range(4))
        end = f"_{name}" if name else ""
        save(stack([label(shots[i].crop(crop), text[i] + "（2 倍）", 2) for i in NAMES]), f"{tag}{end}_2x")
        save(label(steps(shots["new"]).crop(crop), text["new"] + "（8 段きざみの色・2 倍）", 2), f"{tag}{end}_8step")


GRASS, SNOW = (88, 120, 56, 255), (187, 197, 212, 255)


def strip(tiles, count, back=GRASS):
    """tiles（{横の升: 絵}。0 = 中央の升）を、斜めに count 升続けて並べた絵。"""
    side = sorted(tiles)
    h = (count + len(side)) * 64 + 64
    out = Image.new("RGBA", (count * 128 + 128 * len(side) + 128, h), back)
    for c in side:
        for x in range(count):
            out.alpha_composite(tiles[c].crop((0, 128, 256, 256)), ((x - (c - side[0])) * 128 + 128 * (len(side) - 1), (x + (c - side[0])) * 64))
    return out.convert("RGB")


def worn_tile(key, r, step):
    """使い込みの強さ step で描いた 1 升。"""
    keep, pv.WORN = pv.WORN, pv.WORN_STEPS[step]
    try:
        look = large.da.way_look(key, r) if key in large.da.WAYS else large.way_look(key, r)
        im = pv.tiles(look)[0]
    finally:
        pv.WORN = keep
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return opened(buf)


STEPS = {"weak": "弱", "middle": "中", "strong": "強"}


def strength():
    """使い込みの強さの 3 段階。大型の滑走路 20 升と、エプロン 10 × 10 升。どれも 8 段きざみの色。"""
    lanes, fields = [], []
    for step, name in STEPS.items():
        t = worn_tile("runway_large", E | W, step)
        sides = {-1: tile("runway_shoulder_ew_n", E | W, "new"), 0: t, 1: tile("runway_shoulder_ew_s", E | W, "new")}
        im = steps(strip(sides, 20))
        lanes.append(label(im.resize((im.width // 2, im.height // 2), Image.BOX), f"大型の滑走路 20 升: {name}（8 段・1/2）"))
        fields.append(label(steps(square_of(worn_tile("apron", 15, step), 10)).resize((1280, 640), Image.BOX), f"エプロン 10 × 10 升: {name}（8 段・1/2）"))
        save(label(steps(square_of(worn_tile("apron", 15, step), 4)), f"エプロン 4 × 4 升: {name}（8 段・等倍）"), f"apron_{step}")
        save(label(steps(strip(sides, 5)), f"大型の滑走路 5 升: {name}（8 段・等倍）"), f"runway_{step}")
    save(stack(lanes), "strength_runway")
    save(stack(fields), "strength_apron")


def square_of(t, n):
    out = Image.new("RGBA", (256 * n, 128 * n), (88, 120, 56, 255))
    for i in range(n):
        for j in range(n):
            out.alpha_composite(t.crop((0, 128, 256, 256)), ((i - j) * 128 + 128 * (n - 1), (i + j) * 64))
    return out.convert("RGB")


def long():
    """20 升続く滑走路（小さい空港と大型）。等倍。"""
    for key, name in (("runway", "滑走路"), ("runway_large", "大型の滑走路")):
        for season in SEASON:
            c = {0: tile(key, E | W, "new", season)}
            if key == "runway_large":
                c |= {-1: tile("runway_shoulder_ew_n", E | W, "new", season), 1: tile("runway_shoulder_ew_s", E | W, "new", season)}
            save(label(steps(strip(c, 20, SNOW if season == "winter" else GRASS)), f"{name} 20 升 {SEASON[season]}（8 段・等倍）"), f"long_{'sm' if key == 'runway' else 'lg'}_{season[0]}")


def square():
    """10 × 10 升のエプロン。等倍。"""
    save(label(square_of(tile("apron", 15, "new"), 10), "エプロン 10 × 10 升（等倍）"), "square_apron")
    save(label(steps(square_of(tile("apron", 15, "new"), 10)), "エプロン 10 × 10 升（8 段・等倍）"), "square_apron_8step")


def lights():
    """端の飾りと、続けて並べる進入灯の、置く向き 4 通り（夏と雪）。"""
    for season in SEASON:
        row = []
        for rot, name in enumerate(("滑走路が南", "東", "北", "西")):
            w, h = (3, 4) if rot % 2 == 0 else (4, 3)
            im = Image.new("RGBA", ((w + h) * 128, (w + h) * 64 + 64), (88, 120, 56, 255) if season == "summer" else (187, 197, 212, 255))
            for y in range(h):
                for x in range(w):
                    im.alpha_composite(tile("runway_overrun", (rot, x, y), "new", season).crop((0, 64, 256, 256)), ((x - y) * 128 + (h - 1) * 128, (x + y) * 64))
            one = (1, 4) if rot % 2 == 0 else (4, 1)
            line = Image.new("RGBA", (5 * 128, 5 * 64 + 64), im.getpixel((0, 0)))
            for y in range(one[1]):
                for x in range(one[0]):
                    line.alpha_composite(tile("approach_lights", (rot, x, y), "new", season).crop((0, 64, 256, 256)), ((x - y) * 128 + (one[1] - 1) * 128, (x + y) * 64))
            row.append(label(stack([im.convert("RGB"), line.convert("RGB")]), f"端の飾りと進入灯 {SEASON[season]}: {name}（等倍）"))
        save(stack([stack(row[:2], True), stack(row[2:], True)]), f"ends_{season[0]}")


def arrows():
    """一方通行の矢印 4 向き。小さい誘導路と大型の誘導路の上（前と新しい絵、等倍と 2 倍）。"""
    path = os.path.join(A, "oneway_sign", "oneway_sign.png")
    for scale in (1, 2):
        rows = []
        for which in NAMES:
            for key in ("taxiway", "taxiway_large"):
                im = Image.new("RGBA", (256 * 4, 128), (88, 120, 56, 255))
                for i in range(4):
                    im.alpha_composite(tile(key, N | S if i < 2 else E | W, which).crop((0, 128, 256, 256)), (i * 256, 0))
                    im.alpha_composite((old(path) if which == "now" else sheet(path)).crop((i * 256, 128, i * 256 + 256, 256)), (i * 256, 0))
                rows.append(label(im.convert("RGB"), f"{'小さい' if key == 'taxiway' else '大型の'}誘導路: {NAMES[which]}（{'等倍' if scale == 1 else '2 倍'}）", scale))
        save(stack(rows), f"arrows_{scale}x")


if __name__ == "__main__":
    kinds = {f"{w}_{t}": functools.partial(scenes, w, t) for w in VIEWS for t in SEASON}
    kinds |= {"strength": strength, "long": long, "square": square, "lights": lights, "arrows": arrows}
    for k in sys.argv[1:] or kinds:
        kinds[k]()
