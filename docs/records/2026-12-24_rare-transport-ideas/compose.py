"""案（#1075）の比べの絵を作る（numpy と Pillow。render_ideas.py の後に流す）。MIT License。

    python -X utf8 docs/records/2026-12-24_rare-transport-ideas/compose.py [仕事 ...]

- どの絵も、本体と同じ色の落とし方で重ねる: 不透明は各色を 8 の倍数へ切り捨て、半透明は赤 3・緑 4・青 3 ビットに落として (段 + 1) / 32 の重みで混ぜる
  （docs/player-color.md・tools/lights.py）。夜は tools/art_history.py の夜の色。ゲームの画面ではなく、本体の組み立てをまねた絵。
- 重ねる順は 奥の升から、道 → 後ろの絵 → 乗り物 → 前の絵。地面・道・駅・建物・ほかの車両は、リポジトリの今の絵。3 倍は等倍の画素をそのまま拡大した物。
"""
import functools
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools")]
import art_history  # noqa: E402
import lights  # noqa: E402
import rotor  # noqa: E402
import zoom_preview  # noqa: E402
from playercolor import PC1, PC2  # noqa: E402
from specialcolors import SPECIAL  # noqa: E402

CLEAR, BG = (231, 255, 255), (32, 34, 38)
FONT = next(p for p in ("/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc") if os.path.isfile(p))
DIRS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")
RED = ((64, 0, 0), (96, 0, 0), (128, 0, 0), (192, 0, 0), (255, 0, 0), (255, 64, 64), (255, 96, 96), (255, 128, 128))
GREY = ((88, 88, 88), (107, 107, 107), (125, 125, 125), (144, 144, 144), (162, 162, 162), (181, 181, 181), (200, 200, 200), (219, 219, 219))
SPECIALS = np.array(sorted(SPECIAL))


@functools.lru_cache(maxsize=None)
def cell(path, col=0, row=0, size=256, origin=(128, 192)):
    im = Image.open(os.path.join(ROOT, path)).crop((col * size, row * size, (col + 1) * size, (row + 1) * size)).convert("RGBA")
    a = np.asarray(im).copy()
    a[(a[..., :3] == CLEAR).all(-1)] = 0
    return a, origin


def idea(name):
    return cell(os.path.relpath(os.path.join(HERE, "cells", name + ".png"), ROOT))


def car(name, direction, row=0):
    path = f"objects/vehicle/{name}/{name.split('/')[-1]}.png"
    size = Image.open(os.path.join(ROOT, path)).width // 8
    return cell(path, DIRS.index(direction), row, size, {256: (128, 192), 512: (256, 320), 1024: (512, 576)}[size])


def mono_way(col, snow=False, elev=False, row=0):
    n = "pak256_monorail_track" + ("_elev" if elev else "")
    return cell(f"infra/monorail/{n}/{n}.png", col, row + (4 if snow else 0), 512, (256, 256))


def heli(direction, kind):
    im = rotor.heli(Image.fromarray(idea(f"heli_{direction}")[0], "RGBA"), direction, kind) if kind else Image.fromarray(idea(f"heli_{direction}")[0], "RGBA")
    return np.asarray(im), (128, 192)


def drone(size, direction, kind="a"):
    im = rotor.drone(Image.fromarray(idea(f"drone_x{size}_{direction}")[0], "RGBA"), direction, int(size) / 10, kind)
    return np.asarray(im), (128, 192)


@functools.lru_cache(maxsize=None)
def ground(snow):
    """平らな地面 1 升（気候の模様 × 平らな面の光。art_history.scene と同じ式）。"""
    folder = os.path.join(ROOT, "objects", "ground", "temperate")
    c = 7 if snow else 4
    tex = np.asarray(Image.open(os.path.join(folder, "texture-climate.png")).convert("RGB").crop((c * 256, 0, c * 256 + 256, 256))).astype(int)
    lm = cell("objects/ground/temperate/texture-lightmap.png")[0]
    k = (lm[..., 1].astype(int) >> 3) / 16
    rgb = np.minimum(255, (tex * k[..., None]).astype(int)).astype(np.uint8)
    return np.dstack([rgb, lm[..., 3]]), (128, 192)


def recolor(a, pairs):
    out = a.copy()
    for old, new in pairs:
        out[(a[..., :3] == old).all(-1), :3] = new
    return out


def game_colors(a, night):
    """(RGB の画面の色, 重み 0〜32)。"""
    rgb, al = a[..., :3].astype(int), a[..., 3].astype(int)
    code = rgb[..., 0] << 16 | rgb[..., 1] << 8 | rgb[..., 2]
    special = np.isin(code, SPECIALS)
    semi = (al > 7) & (al < 255)
    out = np.where(special[..., None], rgb, np.where(semi[..., None], rgb & np.array([0xE0, 0xF0, 0xE0]), rgb & 0xF8))
    if night:
        dark = (out * np.array([art_history.NIGHT_RG, art_history.NIGHT_RG, art_history.NIGHT_B])).astype(int)
        for old, new in art_history.NIGHT_LIGHTS.items():
            dark[(rgb == old).all(-1)] = new
        out = dark
    weight = np.where(al == 255, 32, np.where(semi, 31 - (255 - al) // 8, 0))
    return out, weight


class View:
    """升の座標（x = 東・y = 南。升の中心が整数）で絵を置く画面。"""

    def __init__(self, w, h, ox, oy, snow=False, night=False, table=None, tiles=None):
        self.a = np.zeros((h, w, 3), int) + BG
        self.o, self.snow, self.night, self.table = (ox, oy), snow, night, table
        n = 14
        for s in range(-n, n * 2):
            for x in range(-n, n):
                y = s - x
                if tiles is None or (x, y) in tiles:
                    self.put(ground(snow), x, y)

    def put(self, art, x=0.0, y=0.0, z=0.0):
        a, (ax, ay) = art
        px, py = round(self.o[0] + (x - y) * 128 - ax), round(self.o[1] + (x + y) * 64 - ay - z)
        l, t = max(0, -px), max(0, -py)
        r, b = min(a.shape[1], self.a.shape[1] - px), min(a.shape[0], self.a.shape[0] - py)
        if l >= r or t >= b:
            return self
        a = a[t:b, l:r]
        if self.table:
            a = recolor(a, self.table)
        c, w = game_colors(a, self.night)
        dst = self.a[py + t:py + b, px + l:px + r]
        dst += ((c - dst) * w[..., None]) >> 5
        return self

    def image(self):
        return Image.fromarray(np.clip(self.a, 0, 255).astype(np.uint8), "RGB")


def label(im, text, scale=1, size=16, h=26):
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    font = ImageFont.truetype(FONT, size)
    out = Image.new("RGB", (max(im.width, int(font.getlength(text)) + 16), im.height + h), BG)
    out.paste(im, (0, h))
    ImageDraw.Draw(out).text((8, (h - size) // 2 - 1), text, font=font, fill=(244, 244, 240))
    return out


def grid(rows, gap=6):
    w = max(sum(i.width for i in r) + gap * (len(r) - 1) for r in rows)
    h = sum(max(i.height for i in r) for r in rows) + gap * (len(rows) - 1)
    out, y = Image.new("RGB", (w, h), BG), 0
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


def lab3(im, text):
    return label(im, text, 3, 26, 40)


# ---------- ヘリポート ----------
def heliport_view(plan, snow=False, night=False, helis=True, w=400, h=290, table=None, rotor_kind="a"):
    """離着陸場（南）と乗り場（北）。"""
    s = "_snow" if snow else ""
    v = View(w, h, w // 2 + 58, 126, snow, night, table)
    v.put(idea(f"heliport_stop{s}"), 0, 0)
    if helis:
        v.put(heli("n", rotor_kind), 0, 0)
    v.put(idea(f"heliport_pad{plan}{s}"), 0, 1)
    if helis:
        v.put(heli("s", rotor_kind), 0, 1.05, 34)
    return v.image()


def heliport():
    for scale in (1, 3):
        f = lab3 if scale == 3 else label
        save(grid([[f(heliport_view(p, s, helis=False), f"案 {p} {'アスファルト' if p == 'A' else '明るい舗装と青緑の円'}（{'雪' if s else '夏'}）") for p in "AB"] for s in (False, True)]), f"heliport_{scale}x.png")
    save(grid([[lab3(heliport_view("A", n, n2), t) for n, n2, t in ((False, False, "案 A にヘリを置いた絵（夏）"), (True, False, "雪"))]]), "heliport_heli_3x.png")


# ---------- 旅客ヘリ ----------
def one(art, w, h, ox, oy, snow=False, night=False, under=None, z=0, table=None):
    v = View(w, h, ox, oy, snow, night, table)
    if under:
        v.put(under)
    return v.put(art, 0, 0, z).image()


RUNWAY = "objects/airport/runway/runway.png"


def helicopter():
    rows1, rows3 = [], []
    names = {None: "羽根なし（機体だけ）", "a": "案 A 半透明の円", "b": "案 B 不透明の点"}
    for kind in (None, "a", "b"):
        for d in ("s", "sw"):
            r1, r3 = [], []
            for snow, under, t in ((False, None, "草"), (True, None, "雪"), (False, cell(RUNWAY, 1, 1), "滑走路")):
                im = one(heli(d, kind), 150, 116, 75, 78, snow, False, under)
                if not (kind is None and t != "草"):
                    r1.append(label(im, f"{names[kind] if t == '草' else t} {d if t == '草' else ''}"))
                    r3.append(lab3(im, f"{names[kind] + '・' if t == '草' else ''}{t}（{'斜め s' if d == 's' else '真横 sw'}）"))
            rows1.append(r1)
            rows3.append(r3)
    save(grid([[*rows1[0], *rows1[1]], *[a + b for a, b in ((rows1[2], rows1[3]), (rows1[4], rows1[5]))]]), "heli_1x.png")
    save(grid([[rows3[0][0], rows3[1][0]], *rows3[2:4]]), "heli_a_3x.png")
    save(grid(rows3[4:6]), "heli_b_3x.png")


def rotor_zoom():
    """縮小の表示の下見（tools/zoom_preview.py の rezoom）。どの倍率も等倍の 3 倍の大きさに拡大して並べる。"""
    rows = []
    for kind, t in (("a", "案 A 半透明の円"), ("b", "案 B 不透明の点")):
        r = []
        for num, den in ((1, 1), (1, 2), (1, 4)):
            im = Image.fromarray(heli("s", kind)[0], "RGBA")
            back = np.asarray(View(256, 256, 128, 192).image().resize((256 * num // den, 256 * num // den), Image.BOX)).astype(int).copy()
            for (x, y), c in zoom_preview.rezoom(im, num, den).items():
                if 0 <= y < back.shape[0] and 0 <= x < back.shape[1]:
                    rgb, w = game_colors(np.array([[c]], np.uint8), False)
                    back[y, x] += ((rgb[0, 0] - back[y, x]) * w[0, 0]) >> 5
            k = 3 * den // num
            box = tuple(v * num // den for v in (52, 112, 204, 228))
            r.append(label(Image.fromarray(back.astype(np.uint8), "RGB").crop(box).resize(((box[2] - box[0]) * k, (box[3] - box[1]) * k), Image.NEAREST), f"{t}・{num}/{den} の表示", 1, 26, 40))
        rows.append(r)
    save(grid(rows), "rotor_zoom_3x.png")


# ---------- 貨物ドローン ----------
SIZES = (("10", "実物の大きさ（差し渡し 4.2m）"), ("15", "1.5 倍"), ("20", "2 倍"), ("25", "2.5 倍"))


def drones():
    for scale in (1, 3):
        f = lab3 if scale == 3 else label
        save(grid([[f(one(drone(k, d, "a"), 96, 84, 48, 68, z=0), f"{t if scale == 3 or k != '10' else '実物大'}") for k, t in SIZES] for d in ("s", "sw")]), f"drone_{scale}x.png")
    save(grid([[lab3(one(drone(k, "s", p), 96, 84, 48, 68, snow), f"{t}・{'半透明の円' if p == 'a' else '不透明の点'}（{'雪' if snow else '草'}）") for k, t in SIZES[1:3]] for p, snow in (("a", True), ("b", False))]), "drone_rotor_3x.png")
    # 今ある物の横: 混載用のトラック・バス・戸建て・ヘリ
    row = []
    for k, t in SIZES:
        v = View(420, 270, 190, 110)
        for x in range(-3, 4):
            v.put(cell("infra/road/pak256_road_city/pak256_road_city.png", 3, 0, 512, (256, 256)), x, 1)
        v.put(cell("objects/city/town_buildings/house_small.png"), 0, 0)
        v.put(car("road/furniture_truck", "e", 1), 0.55, 1)
        v.put(car("road/bus", "e"), 1.35, 1)
        v.put(drone(k, "s"), 1.05, -0.1, 22)
        row.append(label(v.image(), t))
    save(grid([row[:2], row[2:]]), "drone_scene_1x.png")


# ---------- モノレール ----------
def train(v, cars, y, x=0.0):
    """南へ向かう編成。cars = [(絵を返す関数, 長さの単位)]。y は先頭の前の端。奥（後ろの車両）から描く。"""
    at = []
    for art, n in cars:
        at.append((art, y))
        y -= n / 16
    for art, p in reversed(at):
        v.put(art("s"), x, p)


def mc(kind):
    return lambda d: idea(f"mono_cargo_{kind}_{d}")


PASSENGER = (lambda d: car("monorail/monorail", d), 9)
TRAIN_A = [(mc("motor_full"), 6), (mc("wagon_full"), 9), (mc("wagon_empty"), 9)]
TRAIN_B = [(mc("auto_full"), 9), (mc("auto_full"), 9), (mc("auto_empty"), 9)]


def beam_ns(v, y0, y1, snow=False, x=0):
    for y in range(y0, y1 + 1):
        v.put(mono_way(2, snow), x, y)


def mono():
    for scale in (1, 3):
        f = lab3 if scale == 3 else label
        rows = []
        for kinds in (("motor_full", "wagon_full", "wagon_empty"), ("auto_full", "auto_empty")):
            for d in ("s", "sw"):
                r = []
                for k in kinds:
                    v = View(160, 120, 80 - (38 if d == "s" else 52), 84 if d == "s" else 100)
                    if d == "s":
                        beam_ns(v, -2, 2)
                    else:                              # 真横（画面で左へ）は、斜めの升が続く線
                        for i in range(-2, 3):
                            v.put(mono_way(1, row=2), -i, i)                # 北と西をつなぐ升
                            v.put(mono_way(3, row=2), -i - 1, i)            # 東と南をつなぐ升
                    v.put(mc(k)(d), *((0, 0) if d == "s" else (-0.25, -0.25)))
                    name = {"motor_full": "案 A 動力車", "wagon_full": "案 A 貨車（積）", "wagon_empty": "案 A 貨車（空）", "auto_full": "案 B 自走（積）", "auto_empty": "案 B 自走（空）"}[k]
                    r.append(f(v.image(), name if scale == 1 else f"{name}・{'斜め' if d == 's' else '真横'}"))
                rows.append(r)
        save(grid([rows[0] + rows[2], rows[1] + rows[3]]) if scale == 1 else grid(rows), f"mono_cars_{scale}x.png")
    # 今の旅客のモノレールの横に、編成で並べる
    rows = []
    for snow in (False, True):
        r = []
        for cars, t in (([PASSENGER] * 3, "今の旅客のモノレール"), (TRAIN_A, "案 A 動力車 + 貨車"), (TRAIN_B, "案 B 自走の貨車")):
            v = View(330, 220, 88, 160, snow)
            beam_ns(v, -4, 3, snow)
            train(v, cars, 0.25)
            r.append(label(v.image(), f"{t}（{'雪' if snow else '夏'}）"))
        rows.append(r)
    save(grid(rows), "mono_trains_1x.png")
    r = []
    for cars, t in ((TRAIN_A, "案 A 動力車 + 貨車（積・空）"), (TRAIN_B, "案 B 自走の貨車（積・積・空）")):
        v = View(300, 200, 72, 150)
        beam_ns(v, -4, 3)
        train(v, cars, 0.25)
        r.append(lab3(v.image(), t))
    save(grid([r]), "mono_trains_3x.png")


# ---------- 貨物の駅 ----------
def yard_view(side, snow=False, night=False, cars=TRAIN_B, w=330, h=250, ox=165, oy=150, at=0.42, table=None):
    s = "_snow" if snow else ""
    v = View(w, h, ox, oy, snow, night, table)
    beam_ns(v, -3, -1, snow)
    if cars:
        behind = [(a, n, p) for a, n, p in place(cars, at) if p < -0.5]
        for a, _, p in reversed(behind):
            v.put(a("s"), 0, p)
    v.put(mono_way(2, snow), 0, 0)
    v.put(idea(f"mono_yard_{side}_b{s}"))
    if cars:
        for a, _, p in reversed([q for q in place(cars, at) if q[2] >= -0.5]):
            v.put(a("s"), 0, p)
    v.put(idea(f"mono_yard_{side}_f{s}"))
    beam_ns(v, 1, 2, snow)
    return v.image()


def place(cars, y):
    out = []
    for a, n in cars:
        out.append((a, n, y))
        y -= n / 16
    return out


def yard():
    for scale in (1, 3):
        f = lab3 if scale == 3 else label
        save(grid([[f(yard_view(side, snow, cars=c), f"{'置き場が手前' if side == 'near' else '置き場が奥'}{'・列車あり' if c else ''}（{'雪' if snow else '夏'}）") for side in ("near", "far") for c in ((None, TRAIN_B) if scale == 1 else (TRAIN_B,))]
                   for snow in (False, True)]), f"yard_{scale}x.png")


def yard_scene():
    """今の旅客の駅（2 升）の横に並べる。"""
    rows = []
    for snow in (False, True):
        v = View(1080, 470, 520, 160, snow)
        s = 1 if snow else 0
        st = "objects/station/monorail_stops/monorail_station.png"
        cars1 = place([PASSENGER] * 3, 1.3)
        cars2 = place(TRAIN_A, 1.42)
        cars3 = place(TRAIN_B, 1.42)
        lines = ((-2, cars1, "pax"), (0, cars2, "near"), (2, cars3, "far"))
        for q in range(-8, 12):
            for x, cars, kind in lines:
                y = q - x
                if not -4 <= y <= 5:
                    continue
                v.put(mono_way(2, snow), x, y)
                here = y in (0, 1)
                if here and kind == "pax":
                    v.put(cell(st, 4 if y == 0 else 2, 0), x, y)
                if here and kind != "pax":
                    v.put(idea(f"mono_yard_{kind}_b{'_snow' if snow else ''}"), x, y)
                for a, _, p in reversed(cars):
                    if round(p) == y:
                        v.put(a("s"), x, p)
                if here and kind == "pax":
                    v.put(cell(st, 4 if y == 0 else 2, 4 if s else 1), x, y)
                if here and kind != "pax":
                    v.put(idea(f"mono_yard_{kind}_f{'_snow' if snow else ''}"), x, y)
        rows.append([label(v.image(), f"左から 今の旅客の駅・貨物の駅（置き場が手前、案 A の編成）・貨物の駅（置き場が奥、案 B の編成）（等倍・{'雪' if snow else '夏'}）", 1, 20, 34)])
    save(rows[0][0], "yard_scene_summer_1x.png")
    save(rows[1][0], "yard_scene_snow_1x.png")


# ---------- 今の空港の横 ----------
def air_scene():
    for snow in (False, True):
        v = View(1120, 640, 500, 170, snow)
        w = 5 if snow else 0
        run, taxi = RUNWAY, "objects/airport/taxiway/taxiway.png"
        s = "_snow" if snow else ""
        arts = {}
        for x in range(-3, 6):
            arts[x, 3] = [cell(run, 2, 2 + w)]                       # 滑走路（東西）
        arts[0, 3] = [cell(run, 3, 2 + w)]                           # 北へ枝の出る升
        arts[0, 2] = [cell(taxi, 1, 1 + w)]
        arts[0, 1] = [cell("objects/airport/air_stop/air_stop.png", 0, 1 if snow else 0), car("air/airliner_dc3", "n")]
        arts[2, 0] = [idea(f"heliport_stop{s}"), heli("n", "a")]
        arts[2, 1] = [idea(f"heliport_padA{s}")]
        arts[4, 0] = [idea(f"heliport_stop{s}")]
        arts[4, 1] = [idea(f"heliport_padB{s}")]
        late = {(4, 1): [(heli("s", "a"), 4, 1.0, 40)], (2, 1): [(drone("20", "s"), 1.9, 1.1, 44)]}
        house = 1 if snow else 0
        for (x, y), n in {(-2, 0): "house_small", (-3, 1): "house_wide", (-2, -1): "shop", (0, -1): "apartment", (6, 0): "house_small", (6, 1): "house_wide", (2, -1): "house_small", (4, -1): "workshop"}.items():
            arts[x, y] = [cell(f"objects/city/town_buildings/{n}.png", house)]
        for q in range(-6, 14):
            for x in range(-5, 9):
                y = q - x
                for a in arts.get((x, y), ()):
                    v.put(a, x, y)
        for items in late.values():
            for a, x, y, z in items:
                v.put(a, x, y, z)
        save(label(v.image(), f"左から 今の空港と DC-3 級・ヘリポート案 A（上に 2 倍の貨物ドローン）・ヘリポート案 B（上を飛ぶヘリ）。手前は今の滑走路（等倍・{'雪' if snow else '夏'}）", 1, 20, 34),
             f"air_scene_{'snow' if snow else 'summer'}_1x.png")


# ---------- 夜の灯り・会社の色 ----------
def night():
    save(grid([[lab3(heliport_view("A", False, n), t) for n, t in ((False, "ヘリポート（昼）"), (True, "夜: 小屋の窓と戸・照明・縁の灯・赤い灯・客室の窓"))],
               [lab3(yard_view("near", False, n, TRAIN_A, 400, 290, 200, 170), t) for n, t in ((False, "貨物の駅（昼）"), (True, "夜: 運転室の窓・梁の下の作業灯・動力車の前照灯"))]]), "night_3x.png")
    r = []
    for n in (False, True):
        r.append(lab3(one(heli("sw", "a"), 150, 116, 75, 78, night=n), "ヘリ" + ("（夜）" if n else "（昼）")))
        r.append(lab3(one(drone("20", "s"), 96, 116, 48, 90, night=n), "ドローン" + ("（夜）" if n else "（昼）")))
    save(grid([r]), "night_air_3x.png")


def colors():
    table = [*zip(PC1, RED), *zip(PC2, GREY)]
    rows = []
    for t, name in ((None, "青 + 黄"), (table, "赤 + 灰")):
        rows.append([label(heliport_view("A", table=t), f"ヘリポート・ヘリ（{name}）", 2, 18, 28), label(yard_view("near", cars=TRAIN_A, w=400, h=290, ox=200, oy=170, table=t), f"貨物の駅・案 A の編成（{name}）", 2, 18, 28)])
    save(grid(rows), "colors_2x.png")


JOBS = {f.__name__: f for f in (heliport, helicopter, rotor_zoom, drones, mono, yard, yard_scene, air_scene, night, colors)}
if __name__ == "__main__":
    for n in sys.argv[1:] or JOBS:
        JOBS[n]()
