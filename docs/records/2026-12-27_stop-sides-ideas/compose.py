"""手前の待合室の案（#1315）の、並べて見せる絵を作る（numpy と Pillow）。ゲームの画面ではなく、本体の組み立てをまねた絵。MIT License。

    python -X utf8 docs/records/2026-12-27_stop-sides-ideas/compose.py [絵の種類 ...]   種類は JOBS の名前（省くと全部）

- 描く順は本体と同じく、地面と道を先に敷き、あとは升ごと（奥の升から）に「停留所の奥の絵 → 車両 → 手前の絵」。車両は基準点のある升で描く。
- 色はどの絵も、ゲームと同じ 8 段きざみ（各色を 8 の倍数へ切り捨て）。会社の色は最初の会社の青。
- 夜は近似（普通の色に 0.75^n、青は 0.83^n を掛け、標識の灯りだけをそのまま残す。n = 3）。
- 地面・道・建物・車両・今の停留所は、リポジトリの今の絵。地面と道の読み方は 2026-12-24_vehicle-variety-ideas/compose.py の部品を使う。
"""
import functools
import importlib.util
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
_spec = importlib.util.spec_from_file_location("variety_compose", os.path.join(HERE, "..", "2026-12-24_vehicle-variety-ideas", "compose.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)
W, V = C.W, C.V
DARK = (24, 24, 26)
LAMPS = (0xC9C9C9, 0xFF211D, 0x01DD01, 0xB3B3B3)      # 停留所の標識の灯り
REL = os.path.relpath(HERE, ROOT).replace(os.sep, "/")

# 停留所の形: 名前 → (奥の絵のシートと行, 手前の絵のシートと行)。行は (夏, 雪)
FAR_LOW = (f"{REL}/sheets/far_low.png", (0, 1))
BUS, TRAM = "objects/station/road_stops/bus_stop.png", "objects/station/tram_stops/tram_stop.png"
STOPS = {
    "bus_now": ((BUS, (0, 3)), (BUS, (1, 4))),
    "tram_now": ((TRAM, (0, 3)), (TRAM, (1, 4))),
    "tram_c": (FAR_LOW, (f"{REL}/sheets/tram_near_c.png", (0, 1))),
    "tram_both": ((TRAM, (0, 3)), (f"{REL}/sheets/tram_near_c.png", (0, 1))),
    "bus_both": ((BUS, (0, 3)), (f"{REL}/sheets/bus_near_c.png", (0, 1))),
}
for _k in "abc":
    STOPS[f"bus_{_k}"] = (FAR_LOW, (f"{REL}/sheets/bus_near_{_k}.png", (0, 1)))
NAMES = {"bus_now": "今のバス停", "bus_a": "案 A（今と対の形・ガラスの壁）", "bus_b": "案 B（低く浅い形）", "bus_c": "案 C（壁の無い形）", "bus_both": "両側（奥 = 今の物、手前 = 案 C）",
         "tram_now": "今の路面電車の停留所", "tram_c": "路面電車・手前（案 C の形）", "tram_both": "路面電車・両側（奥 = 今の物）"}
CARS = {"bus": "objects/vehicle/road/bus/bus.png", "city_bus": "objects/vehicle/road/city_bus/city_bus.png", "city_tram": "objects/vehicle/tram/city_tram/city_tram.png",
        "tramcar": "objects/vehicle/tram/tramcar/tramcar.png", "low_f": "objects/vehicle/tram/lowfloor_tram_front/lowfloor_tram_front.png",
        "low_m": "objects/vehicle/tram/lowfloor_tram_middle/lowfloor_tram_middle.png", "low_r": "objects/vehicle/tram/lowfloor_tram_rear/lowfloor_tram_rear.png",
        "sedan": "objects/citycar/citycars/sedan_1990.png", "suv": "objects/citycar/citycars/suv_2015.png", "small": "objects/citycar/citycars/compact_1960.png",
        "minivan": "objects/citycar/citycars/minivan_1990.png"}
LENGTH = {"bus": 9, "city_bus": 9, "city_tram": 7, "tramcar": 7, "low_f": 5, "low_m": 3, "low_r": 5}


def car(name, d):
    k = V.DIRECTIONS.index(d)
    return raw(CARS[name])[:256, k * 256:k * 256 + 256]


def stop(name, i, front, snow=False):
    """停留所の形 name の、向き i の奥か手前の絵（256 のセル）。"""
    path, rows = STOPS[name][1 if front else 0]
    return raw(path)[rows[snow] * 256:rows[snow] * 256 + 256, i * 256:i * 256 + 256]


@functools.lru_cache(maxsize=None)
def raw(path):
    """シートを RGBA の配列にする（透明色は α 0。色は元のまま。切り捨ては Scene.image でする）。"""
    v = np.asarray(Image.open(os.path.join(ROOT, path)).convert("RGBA")).copy()
    v[(v[..., :3] == (231, 255, 255)).all(-1), 3] = 0
    return v


def night(im):
    out = im.copy()
    out[..., :3] = C.darken(im[..., :3] & 0xF8)
    code = im[..., 0].astype(int) << 16 | im[..., 1].astype(int) << 8 | im[..., 2]
    for k in LAMPS:
        out[code == k, :3] = (k >> 16, k >> 8 & 255, k & 255)
    return out


class Scene:
    """軸 ew の升 (x, y)。x = 画面の右下、y = 左下。axis が NS なら、道に沿う a と横の c を入れ替えて置く。"""

    def __init__(self, axis, w, h, ox, oy, snow=False, dark=False):
        self.axis, self.snow, self.dark = axis, snow, dark
        self.w, self.h, self.ox, self.oy = w, h, ox, oy
        self.floor, self.things = [], []
        self.plain = False     # True なら、草を無地にする（案を並べた絵。記録の画像を軽くする）
        self.late = False      # True なら、手前の絵を、手前の隣の升の奥の絵より後に描く（job_inner）

    def xy(self, a, c):
        return (a, c) if self.axis == "EW" else (c, a)

    def road(self, a, c, *ways):
        x, y = self.xy(a, c)
        self.floor.append((x + y - 0.5, W.sprite("objects/gui/sidewalk.png", 0, int(self.snow)), x, y, 0, 0))
        for k, path in enumerate(ways):
            col, row = C.way(path)[("image", self.axis.lower(), int(self.snow))]
            self.floor.append((x + y + 0.01 * k, W.sprite(f"infra/{path}/{os.path.basename(path)}.png", col, row, 512), x, y, -128, -64))

    def put(self, im, x, y, tile, layer, dx=0, dy=0, lit=False):
        if self.dark:
            im = night(im) if lit else C.night_cell(im)
        key = (tile[0] + tile[1] + 1, tile[0] + 1, 1.5) if self.late and layer == 4 else (tile[0] + tile[1], tile[0], layer)
        self.things.append((key, im, x, y, dx, dy))

    def stop(self, name, a, c, i, back=True, front=True):
        x, y = self.xy(a, c)
        for on, f, layer in ((back, False, 1), (front, True, 4)):
            if on:
                self.put(stop(name, i, f, self.snow), x, y, (x, y), layer, lit=True)

    def row(self, name, a0, n, c):
        """n 升並べた停留所。端の向きの絵は本体と同じ選び方。"""
        ew = int(self.axis == "EW")
        for k in range(n):
            i = (6 if n == 1 else 4 if k == 0 else 2 if k == n - 1 else 0) + ew
            self.stop(name, a0 + k, c, i)

    def wire(self, a, c):
        x, y = self.xy(a, c)
        for key, layer in (("backimage", 2), ("frontimage", 5)):
            k = (key, self.axis.lower(), 0)
            if k in C.way(C.CAT_TRAM):
                col, row = C.way(C.CAT_TRAM)[k]
                self.put(W.sprite(f"infra/{C.CAT_TRAM}/{os.path.basename(C.CAT_TRAM)}.png", col, row, 512), x, y, (x, y), layer, -128, -64)

    def drive(self, name, lane, a, c):
        """車両。lane は near（手前の車線）か far（奥の車線）。路面電車はどちらでも升の真ん中を走る。"""
        d = {("EW", "near"): "e", ("EW", "far"): "w", ("NS", "near"): "n", ("NS", "far"): "s"}[self.axis, lane]
        h = V.HEADING[d]
        for k, n in enumerate(("low_f", "low_m", "low_r") if name == "lowfloor" else (name,)):
            back = (0, 5, 8)[k] / 16
            x, y = self.xy(a, c)
            x, y = x - h[0] * back, y - h[1] * back
            self.put(car(n, d), x, y, (int(np.floor(x + 0.5)), int(np.floor(y + 0.5))), 3)

    def building(self, name, a, c):
        x, y = self.xy(a, c)
        self.put(W.sprite(f"objects/city/town_buildings/{name}.png", int(self.snow), 0), x, y, (x, y), 1)

    def image(self):
        cv = W.Canvas(self.w, self.h, self.ox, self.oy)
        g = W.ground("new", "arctic" if self.snow else "temperate")
        if self.plain:
            g = g.copy()
            g[..., :3] = (88, 120, 56)
        for i in range(-16, 20):
            for j in range(-16, 20):
                cv.put(g, i, j)
        for _, im, x, y, dx, dy in sorted(self.floor, key=lambda q: q[0]):
            cv.put(im, x, y, dx=dx, dy=dy)
        if self.dark:
            cv.im[:] = C.darken(cv.im)
        for _, im, x, y, dx, dy in sorted(self.things, key=lambda q: q[0]):
            cv.put(im, x, y, dx=dx, dy=dy)
        return Image.fromarray(cv.im & 0xF8)


def font(size):
    return ImageFont.truetype(W.FONT, size)


def title(im, s, size=15):
    W.label(im, (10, 8), s, size)
    return im


def grid(rows, gap=6):
    """[[絵, ...], ...] を並べる。"""
    w = max(sum(i.width for i in r) + gap * (len(r) - 1) for r in rows)
    h = sum(max(i.height for i in r) for r in rows) + gap * (len(rows) - 1)
    out, y = Image.new("RGB", (w, h), DARK), 0
    for r in rows:
        x = 0
        for i in r:
            out.paste(i, (x, y))
            x += i.width + gap
        y += max(i.height for i in r) + gap
    return out


def save(im, name):
    if im.getcolors(256):
        im = W.indexed(im)
    im.save(os.path.join(HERE, name + ".png"), optimize=True)
    print(name, im.size, os.path.getsize(os.path.join(HERE, name + ".png")) // 1024, "KiB", flush=True)


# ---------------------------------------------------------------- 1 本の道

def one(name, axis, n, cars=(), snow=False, dark=False, scale=1, box=None, plain=False):
    """1 本の道に n 升の停留所。道は両側へ続ける。"""
    tram = name.startswith("tram")
    w, h = (n + 1) * 128 + (40 if n == 1 else 0), (n + 1) * 64 + 44
    if box:
        w, h = box
    mid = (n - 1) / 2
    ox = w // 2 - int(mid * 128) * (1 if axis == "EW" else -1)
    sc = Scene(axis, w, h, ox, h // 2 - 56 - int(mid * 64), snow, dark)
    sc.plain = plain
    for a in range(-4, n + 4):
        sc.road(a, 0, *((C.ROAD, C.TRACK) if tram else (C.ROAD,)))
        if tram:
            sc.wire(a, 0)
    sc.row(name, 0, n, 0)
    for c in cars:
        sc.drive(*c, 0)
    im = sc.image()
    return im.resize((im.width * scale, im.height * scale), 0) if scale > 1 else im


ALL = ("bus_a", "bus_b", "bus_c", "bus_both", "tram_c", "tram_both")


def job_ideas():
    """案の全部を等倍で。左から、EW の単独・3 升、NS の単独・3 升"""
    save(grid([[title(one(k, ax, n, box=(276, 220) if n == 1 else (512, 270), plain=True), (NAMES[k] if (ax, n) == ("EW", 1) else "3 升") if n == 3 or ax == "EW" else "単独", 13) for ax in ("EW", "NS") for n in (1, 3)] for k in ALL]), "ideas_1x")


def job_zoom():
    """案ごとの 3 倍（単独。左 EW、右 NS）"""
    for k in ALL:
        save(grid([[title(one(k, ax, 1, scale=3, box=(262, 176)), f"{NAMES[k]}　{t}　3 倍", 18) for ax, t in (("EW", "EW"), ("NS", "NS"))]]), {"bus_both": "both_bus", "tram_both": "both_tram"}.get(k, f"{k}_3x"))


# ---------------------------------------------------------------- 並べた道

def lanes(tram, far):
    """1 本の道に置く車両（両方の車線）。far は奥の道か。"""
    if tram:
        return [("lowfloor" if far else "city_tram", "far" if far else "near", 1.3), ("sedan", "near", 0.25), ("suv", "far", 1.9 if not far else 2.4), ("minivan", "near", 2.3)]
    return [("city_bus", "near", 1.25), ("bus", "far", 0.75), ("sedan", "near", 2.35), ("suv", "far", 1.95), ("small", "near", 0.1)]


def two(far, near, axis, cars, snow=False, dark=False, late=False):
    """2 本並べた道（奥 c = 0、手前 c = 1）に 3 升ずつ。"""
    tram = far.startswith("tram")
    sc = Scene(axis, 660, 372, 330 - 128 // 2 * (1 if axis == "EW" else -1), 26, snow, dark)
    sc.late, sc.plain = late, not snow and not dark
    for a in range(-4, 7):
        for c in (0, 1):
            sc.road(a, c, *((C.ROAD, C.TRACK) if tram else (C.ROAD,)))
            if tram:
                sc.wire(a, c)
    for c, k in ((0, far), (1, near)):
        sc.row(k, 0, 3, c)
        for q in lanes(tram, c == 0) if cars else ():
            sc.drive(*q, c)
    return sc.image()


def pair(far, near, text, name):
    save(grid([[title(two(far, near, ax, cars), f"{text}　{ax}{'　車両あり' if cars else ''}") for ax in ("EW", "NS")] for cars in (False, True)]), name)


def job_two():
    pair("bus_now", "bus_now", "今のバス停だけを 2 本に置いた形", "roads_now")
    for k in "abc":
        pair("bus_now", f"bus_{k}", f"外側に待合室（手前の道 = 案 {k.upper()}）", f"roads_{k}")
    rows = [("tram_now", True, "今の停留所だけを 2 本に置いた形"), ("tram_c", False, "外側に待合室"), ("tram_c", True, "外側に待合室")]
    save(grid([[title(two("tram_now", k, ax, cars), f"路面軌道 2 本・{t}　{ax}{'　車両あり' if cars else ''}") for ax in ("EW", "NS")] for k, cars, t in rows]), "two_trams")


def job_one():
    """1 本の道で両側（バス停と路面電車）。上の段は車両なし、下の段は車両あり"""
    for k, text in (("bus_both", "1 本の道・両側に待合室"), ("tram_both", "1 本の路面軌道・両側に待合室")):
        rows = []
        for cars in (False, True):
            q = lanes(k == "tram_both", False) if cars else ()
            rows.append([title(one(k, ax, 3, q, box=(660, 330), plain=True), f"{text}　{ax}{'　車両あり' if cars else ''}") for ax in ("EW", "NS")])
        save(grid(rows), "one_" + k.split("_")[0])


def job_season():
    """勧める案の雪と夜"""
    for name, kw, t in (("snow_c", dict(snow=True), "雪"), ("night_c", dict(dark=True), "夜（近似）")):
        rows = [[title(two("bus_now", "bus_c", ax, True, **kw), f"バス停 案 C・外側　{ax}　{t}") for ax in ("EW", "NS")],
                [title(two("tram_now", "tram_c", ax, True, **kw), f"路面電車・外側　{ax}　{t}") for ax in ("EW", "NS")],
                [title(one(k, "EW", 3, lanes(k == "tram_both", False), box=(660, 330), **kw), f"{NAMES[k]}　EW　{t}") for k in ("bus_both", "tram_both")]]
        save(grid(rows), name)


def job_inner():
    """待合室が内側どうしに来る形。左は升ごとに描く順、右は手前の絵が手前の隣の升の奥の絵より後に描かれるとき（#1160 で駅に出た重なり）"""
    rows = [[title(two(a, b, "EW", False, late=q).crop((60, 40, 600, 340)), f"{t}・内側どうし　{u}") for q, u in ((False, "升ごとの順"), (True, "手前の絵が後"))]
            for a, b, t in (("bus_c", "bus_now", "バス停"), ("tram_c", "tram_now", "路面電車"))]
    save(grid(rows), "inner")


def job_street():
    """街の中に置いた絵（等倍）: 手前の道 2 本に外側の待合室、奥の 1 本の軌道に両側の待合室"""
    sc = Scene("EW", 1500, 800, 940, 48)
    for a in range(-9, 14):
        sc.road(a, 1, C.ROAD, C.TRACK)
        sc.wire(a, 1)
        for c in (4, 5):
            sc.road(a, c, C.ROAD)
    for (a, c), n in {(-3, 0): "house_wide", (-2, 0): "office", (-1, 0): "shop", (0, 0): "house_wide", (1, 0): "store", (2, 0): "apartment", (3, 0): "row_house", (4, 0): "workshop", (5, 0): "office", (6, 0): "house_small",
                      (-3, 2): "shop", (-2, 2): "house_small", (-1, 2): "row_house", (1, 2): "house_small", (2, 2): "shop", (4, 2): "house_wide", (5, 2): "row_house", (6, 2): "shop", (7, 2): "house_small",
                      (-4, 3): "house_small", (-2, 3): "house_wide", (0, 3): "shop", (1, 3): "row_house", (3, 3): "house_small", (4, 3): "office", (6, 3): "house_wide", (7, 3): "store",
                      (-3, 6): "house_small", (-1, 6): "house_wide", (0, 6): "shop", (2, 6): "house_small", (3, 6): "row_house"}.items():
        sc.building(n, a, c)
    sc.row("tram_both", 1, 3, 1)
    sc.row("bus_now", 0, 3, 4)
    sc.row("bus_c", 0, 3, 5)
    for q in (("lowfloor", "near", 2.4, 1), ("city_tram", "far", 5.2, 1), ("suv", "near", 0.3, 1), ("minivan", "far", 3.6, 1),
              ("city_bus", "far", 0.7, 4), ("sedan", "near", 1.8, 4), ("small", "far", 2.9, 4), ("city_bus", "near", 1.3, 5), ("bus", "near", -1.4, 5), ("suv", "far", 2.3, 5), ("minivan", "far", 0.2, 5), ("sedan", "near", 3.6, 5)):
        sc.drive(*q)
    save(title(sc.image(), "街の中に置いた絵（等倍）　奥 = 路面軌道 1 本で両側、手前 = 道路 2 本で外側（案 C）", 17), "street")


JOBS = {"ideas": job_ideas, "zoom": job_zoom, "two": job_two, "one": job_one, "season": job_season, "inner": job_inner, "street": job_street}

if __name__ == "__main__":
    for _n in sys.argv[1:] or JOBS:
        JOBS[_n]()
