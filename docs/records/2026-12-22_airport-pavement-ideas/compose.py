"""舗装の案（#930）を今の絵と並べる（numpy と Pillow）。ゲームの画面ではない。MIT License。

    python -X utf8 docs/records/2026-12-22_airport-pavement-ideas/compose.py [small_summer|small_winter|large_summer|large_winter|field|wide|taxiway ...]

- 道のつながる向きは、隣の升の道と「つなぐ」と書いた組から決める。建物・飛行機は objects/ の今の絵。
- 絵の名前: sm = 小さい空港、lg = 大型の空港、s = 夏、w = 雪、rwy = 滑走路の端、fork = 誘導路の分かれ目、end = 過走帯。
- 地面 → 道 → （奥の升から）建物の後ろの絵 → 飛行機 → 前の絵、の順に重ねる（本体の順のまね）。
- 名前に 8step が付く絵（と field・wide）は、R・G・B を 8 の倍数へ切り捨てた色（ゲームの 16 ビットの色のまね）。
"""
import functools
import os
import sys

import yaml
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pavement as P  # noqa: E402
from pavement import E, N, ROOT, S, W  # noqa: E402

A = os.path.join(ROOT, "objects", "airport")
STEP = {N: (0, -1), E: (1, 0), S: (0, 1), W: (-1, 0)}
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
DARK, CLEAR = (32, 34, 38), (231, 255, 255)
NAMES = {"now": "今の絵", "a": "案 A 整ったコンクリート", "b": "案 B 使い込んだ舗装"}
SEASON = {"summer": "夏", "winter": "雪"}


@functools.lru_cache(maxsize=None)
def sheet(path):
    im = Image.open(path).convert("RGBA")
    im.putdata([(0, 0, 0, 0) if p[:3] == CLEAR else p for p in im.get_flattened_data()])
    return im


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
    mask = P.outline("apron", 15)
    out = Image.new("RGBA", (256, 256))
    out.paste(im.crop((0, 128, 256, 256)), (0, 128), Image.fromarray((mask * 255).astype("uint8")))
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
                for t, bit in ((a, d), (b, P.large.OPP[d])):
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
                put(P.tile(key, self.ribi[t], idea, season), *t)
        layers = []
        for folder, key, layout, x, y in self.things:
            if folder == "runway_end":
                for j in range(3):
                    for i in range(4):
                        layers.append(((x + i + y + j, x + i, 0), P.tile(key, (layout, i, j), idea, season), x + i, y + j, 128, 192))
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
        save(stack([label(steps(shots[i]).crop(crop), text[i] + "（8 段きざみの色・2 倍）", 2) for i in NAMES]), f"{tag}{end}_8step")


def field():
    """同じ升を 4 × 4 に並べた面（8 段きざみの色）。上から 小さい滑走路・大型の滑走路・大型の誘導路・エプロン。"""
    rows = []
    for key, r in (("runway", E | W), ("runway_large", E | W), ("taxiway_large", E | W), ("apron", 15)):
        row = []
        for idea in NAMES:
            im = Image.new("RGBA", (1024, 512), (88, 120, 56, 255))
            t = P.tile(key, r, idea).crop((0, 128, 256, 256))
            for i in range(4):
                for j in range(4):
                    im.alpha_composite(t, ((i - j) * 128 + 384, (i + j) * 64))
            row.append(label(steps(im.convert("RGB")).crop((192, 40, 832, 472)), f"{key} 4×4 升: {NAMES[idea]}（8 段・等倍）"))
        rows.append(stack(row, True))
    save(stack(rows), "field_4x4")


def wide():
    """遠目（1/2・1/4 に縮めた広い面）。"""
    rows = []
    for key, r in (("apron", 15), ("runway_large", E | W)):
        row = []
        for idea in NAMES:
            im = Image.new("RGBA", (2048, 1024))
            t = P.tile(key, r, idea).crop((0, 128, 256, 256))
            for i in range(-1, 17):
                for j in range(-9, 9):
                    x, y = (i - j) * 128 - 128, (i + j) * 64
                    if -256 < x < 2048 and -128 < y < 1024:
                        im.alpha_composite(t, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))
            im = steps(im.convert("RGB"))
            row.append(label(im.resize((512, 256), Image.BOX), f"{key}: {NAMES[idea]}（1/4）"))
        rows.append(stack(row, True))
    save(stack(rows), "wide_quarter")


def taxiway():
    """大型の誘導路の材料の比べ（案 A の夏）。左 = コンクリート（案のとおり）、右 = 滑走路と同じアスファルト。"""
    s, box = large_airport(), (-430, 60, 370, 720)
    save(stack([label(s.draw(i, "summer", box), f"大型の誘導路 案 A: {t}（等倍）") for i, t in (("a", "コンクリート"), ("a2", "アスファルトのまま"))], True), "taxi_mat_1x")


if __name__ == "__main__":
    kinds = {f"{w}_{t}": functools.partial(scenes, w, t) for w in VIEWS for t in SEASON} | {"field": field, "wide": wide, "taxiway": taxiway}
    for k in sys.argv[1:] or kinds:
        kinds[k]()
