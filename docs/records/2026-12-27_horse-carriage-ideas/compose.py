"""馬・馬車の見本（#1327）の、並べて見せる絵を作る（numpy と Pillow）。ゲームの画面ではなく、本体の組み立てをまねた絵。MIT License。

    python -X utf8 docs/records/2026-12-27_horse-carriage-ideas/compose.py [絵の種類 ...] [--sheets <フォルダ>]   種類は JOBS の名前（省くと全部）

- 描く順は、地面・歩道・道を先に敷き、あとは升ごと（奥の升から）に建物と車両。車両は基準点のある升で描く。
- 色はどの絵も、ゲームと同じ 8 段きざみ（各色を 8 の倍数へ切り捨て）。会社の色は最初の会社の青。
- 縮小（1/2・1/4）は、絵ごとに本体と同じ縮め方（tools/zoom_preview.py の rezoom）で縮めてから置く。
- 絵のファイル名は 10 文字まで（長い URL の画像は、クラウドから PR の本文に書くとリンクに書き換わる）。
- 夜は近似（普通の色に 0.75^n、青は 0.83^n を掛け、光る色だけを夜の色にする。n = 3）。
- 地面・道・建物・今の車両は、リポジトリの今の絵。地面と道の読み方は 2026-12-24_vehicle-variety-ideas/compose.py の部品を使う。
"""
import argparse
import functools
import importlib.util
import os

import numpy as np
from PIL import Image, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
_spec = importlib.util.spec_from_file_location("variety_compose", os.path.join(HERE, "..", "2026-12-24_vehicle-variety-ideas", "compose.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)
W, V, DIRS = C.W, C.V, C.V.DIRECTIONS
DARK, ROADGREY = (24, 24, 26), (64, 64, 64)
SHEETS = {"dir": os.path.join(HERE, "sheets")}
IDEAS = {"stand": ("horse", 0), "walk": ("horse", 1), "trot": ("horse", 2), "omnibus": ("omnibus", 0), "omnibus_stand": ("omnibus", 1), "omnibus_trot": ("omnibus", 2),
         "wagon": ("wagon", 0), "wagon_coal": ("wagon", 1)}
NOW = {"bus": "objects/vehicle/road/bus_1930/bus_1930.png", "sedan": "objects/citycar/citycars/sedan.png", "small": "objects/citycar/citycars/small.png",
       "large": "objects/citycar/citycars/large.png"}
POSE = {"stand": "立ち姿", "walk": "歩く姿勢（常歩）", "trot": "速歩の姿勢"}


@functools.lru_cache(maxsize=None)
def raw(path):
    v = np.asarray(Image.open(path).convert("RGBA")).copy()
    v[(v[..., :3] == (231, 255, 255)).all(-1), 3] = 0
    return v


@functools.lru_cache(maxsize=None)
def car(name, d):
    """車両のセル（256。RGBA）"""
    f, row = IDEAS.get(name, (None, 0))
    path = os.path.join(SHEETS["dir"], f + ".png") if f else os.path.join(ROOT, NOW[name])
    k = DIRS.index(d)
    return raw(path)[row * 256:row * 256 + 256, k * 256:k * 256 + 256]


@functools.lru_cache(maxsize=None)
def small(key, den):
    """key（_CELLS の鍵）の絵を 1/den に縮めた [(x, y, 色)] の配列"""
    got = C.zoom_preview.rezoom(Image.fromarray(_CELLS[key]), 1, den)
    n = _CELLS[key].shape[0] // den + 1
    out = np.zeros((n, n, 4), np.uint8)
    for (x, y), c in got.items():
        if 0 <= x < n and 0 <= y < n:
            out[y, x] = c
    return out


_CELLS = {}


class Scene:
    """axis = EW（道が画面の左上〜右下）か NS（右上〜左下）。a = 道に沿う升、c = 直交する升（0 = 道、負 = 奥）"""

    def __init__(self, axis, w, h, ox, oy, dark=False):
        self.axis, self.dark = axis, dark
        self.w, self.h, self.ox, self.oy = w, h, ox, oy
        self.floor, self.things = [], []

    def xy(self, a, c):
        return (a, c) if self.axis == "EW" else (c, a)

    def road(self, a, c=0):
        x, y = self.xy(a, c)
        self.floor.append((x + y - 0.5, W.sprite("objects/gui/sidewalk.png", 0, 0), x, y, 0, 0))
        col, row = C.way(C.ROAD)[("image", self.axis.lower(), 0)]
        self.floor.append((x + y, W.sprite(f"infra/{C.ROAD}/{os.path.basename(C.ROAD)}.png", col, row, 512), x, y, -128, -64))

    def put(self, im, x, y, tile, layer):
        if self.dark:
            im = C.night_cell(im)
        self.things.append(((tile[0] + tile[1], tile[0], layer), im, x, y, 0, 0))

    def drive(self, name, lane, a, c=0):
        """lane は near（手前の車線）か far（奥の車線）。a は基準点（車両の前の端）の升"""
        d = {("EW", "near"): "e", ("EW", "far"): "w", ("NS", "near"): "n", ("NS", "far"): "s"}[self.axis, lane]
        x, y = self.xy(a, c)
        self.put(car(name, d), x, y, (int(np.floor(x + 0.5)), int(np.floor(y + 0.5))), 3)

    def building(self, name, a, c):
        x, y = self.xy(a, c)
        self.put(W.sprite(f"objects/city/town_buildings/{name}.png", 0, 0), x, y, (x, y), 1)

    def image(self, den=1):
        out = np.zeros((self.h // den, self.w // den, 3), np.uint8)
        g = W.ground("new", "temperate")
        floor = [(-99, g, i, j, 0, 0) for i in range(-14, 16) for j in range(-14, 16)] + sorted(self.floor, key=lambda q: q[0])

        def draw(items, base):
            for _, im, x, y, dx, dy in items:
                n = im.shape[0]
                left, top = self.ox + round((x - y) * 128) - 128 + dx, self.oy + round((x + y) * 64) - 192 + dy
                if left > self.w or top > self.h or left + n < 0 or top + n < 0:
                    continue
                if den > 1:
                    key = (base, id(im))
                    _CELLS[key] = im
                    im, left, top = small(key, den), left // den, top // den
                    n = im.shape[0]
                x0, y0, x1, y1 = max(0, left), max(0, top), min(out.shape[1], left + n), min(out.shape[0], top + n)
                if x1 <= x0 or y1 <= y0:
                    continue
                s = im[y0 - top:y1 - top, x0 - left:x1 - left]
                a = s[..., 3:].astype(np.float32) / 255
                d = out[y0:y1, x0:x1]
                d[:] = np.where(s[..., 3:] >= 250, s[..., :3], (s[..., :3] * a + d * (1 - a)).astype(np.uint8))
        draw(floor, "f")
        if self.dark:
            out[:] = C.darken(out)
        draw(sorted(self.things, key=lambda q: q[0]), "t")
        return Image.fromarray(out & 0xF8)


def font(size):
    return ImageFont.truetype(W.FONT, size)


def title(im, s, size=15, at=(8, 6)):
    W.label(im, at, s, size)
    return im


def up(im, k):
    return im.resize((im.width * k, im.height * k), 0)


def grid(rows, gap=6):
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


def save(im, name, photo=False):
    if photo:
        path = os.path.join(HERE, name + ".jpg")
        im.convert("RGB").save(path, quality=90, subsampling=0)
    else:
        path = os.path.join(HERE, name + ".png")
        (W.indexed(im) if im.getcolors(256) else im).save(path, optimize=True)
    print(os.path.basename(path), im.size, os.path.getsize(path) // 1024, "KiB", flush=True)


# ---------------------------------------------------------------- 案の絵

def framed(name, bg=ROADGREY, dark=False, dirs=DIRS, like=()):
    """向きごとに、同じ枠で切り出した絵の並び（路面の灰の上）。like は枠の大きさをそろえる物"""
    cells = [car(name, d) for d in dirs]
    boxes = [C.trim(c) for c in cells]
    every = boxes + [C.trim(car(n, d)) for n in like for d in dirs]
    w, h = max(b[2] - b[0] for b in every) + 8, max(b[3] - b[1] for b in every) + 8
    out = []
    for c, b in zip(cells, boxes):
        c = C.night_cell(c) if dark else c
        im = np.empty((h, w, 3), np.uint8)
        im[:] = C.darken(np.array([[bg]], np.uint8))[0, 0] if dark else bg
        s = c[b[1]:b[3], b[0]:b[2]]
        x, y = (w - s.shape[1]) // 2, h - 4 - s.shape[0]
        m = s[..., 3] > 0
        im[y:y + s.shape[0], x:x + s.shape[1]][m] = s[m][:, :3]
        out.append(Image.fromarray(im & 0xF8))
    return out


def plate(names, texts, k, name):
    """物ごとに 1 段（向きは s w sw se n e ne nw の順）、k 倍"""
    rows = []
    for n, t in zip(names, texts):
        r = [up(i, k) for i in framed(n, like=names)]
        if k > 1:
            title(r[0], t, 14, (5, 3))
        rows.append(r if k > 1 else [label(t, r[0].height)] + r)
    save(grid(rows, 4), name)


def label(t, h, w=150):
    im = Image.new("RGB", (w, h), DARK)
    C.text(im, (6, h // 2), t, 14, "lm")
    return im


def job_plates():
    pose = [f"{POSE[p]}" for p in POSE]
    plate(list(POSE), pose, 1, "pose1")
    plate(list(POSE), pose, 3, "pose3")
    plate(["omnibus", "wagon", "wagon_coal", "bus"], ["乗合馬車", "荷馬車・空", "荷馬車・石炭", "1930 年のバス"], 1, "cars1")
    for name, n, t in (("omni3", "omnibus", "乗合馬車　3 倍"), ("wagon3", "wagon", "荷馬車・空　3 倍"), ("coal3", "wagon_coal", "荷馬車・石炭　3 倍")):
        r = [up(i, 3) for i in framed(n)]
        title(r[0], t, 16, (6, 5))
        save(grid([r[:4], r[4:]], 4), name)


# ---------------------------------------------------------------- 街

STREET = (("omnibus", "near", 1.55), ("small", "near", 0.35), ("wagon_coal", "near", -0.35), ("bus", "far", 0.10), ("sedan", "far", 1.05), ("omnibus", "far", -0.95), ("wagon", "near", 2.35))


def street(axis, w=900, h=470, dark=False, cars=STREET):
    sc = Scene(axis, w, h, w // 2 - 40 * (1 if axis == "EW" else -1), h // 2 - 10, dark)
    for a in range(-7, 9):
        sc.road(a)
    for (a, c), n in {(-3, -1): "shop", (-2, -1): "row_house", (-1, -1): "office_brick", (0, -1): "shop", (1, -1): "apartment_gable", (2, -1): "row_house", (3, -1): "shop",
                      (-4, -1): "house_wide", (-2, -2): "house_wide", (0, -2): "house_small", (2, -2): "house_wide", (3, -2): "row_house", (4, -1): "house_wide",
                      (-3, 2): "house_small", (0, 2): "house_wide", (2, 2): "house_small"}.items():
        sc.building(n, a, c)
    for q in cars:
        sc.drive(*q)
    return sc


def job_street():
    for axis, t in (("EW", "右下へ進む向き（手前）と左上へ進む向き（奥）"), ("NS", "右上へ進む向き（手前）と左下へ進む向き（奥）")):
        sc = street(axis)
        save(title(sc.image(), f"等倍　{t}", 16), "st_" + axis.lower())
    rows = []
    for axis in ("EW", "NS"):
        sc = street(axis)
        half, quarter = sc.image(2), sc.image(4)
        rows.append([title(half, "1/2", 13), title(quarter, "1/4", 11, (4, 3)), title(up(quarter.crop((40, 30, 190, 105)), 4), "1/4 を 4 倍に拡大", 14)])
    save(grid(rows), "zoom")


def job_night():
    rows = []
    for axis in ("EW", "NS"):
        sc = street(axis, dark=True)
        rows.append([title(sc.image().crop((130, 70, 850, 430)), f"夜（近似）　{axis}　等倍", 15)])
    save(grid(rows), "night")
    dirs = ("s", "e", "n", "w")
    rows = [[up(i, 3) for i in framed(n, dark=True, dirs=dirs, like=("omnibus",))] for n in ("omnibus", "wagon_coal")]
    title(rows[0][0], "乗合馬車　夜　3 倍", 15, (6, 5))
    title(rows[1][0], "荷馬車　夜　3 倍", 15, (6, 5))
    save(grid(rows, 4), "night3")


# ---------------------------------------------------------------- 進んでいるように見えるか

def lane(name, w=560, h=250, lanes="near", axis="EW", a=0.0, shift=0):
    sc = Scene(axis, w, h, w // 2 + shift, h // 2 - 6)
    for k in range(-6, 8):
        sc.road(k)
    for n in (name if isinstance(name, tuple) else (name,)):
        sc.drive(n, lanes, a)
    return sc


def job_frames():
    """1/8 升ずつ進めた 8 コマ"""
    for out, name, t in (("run_o", "omnibus", "乗合馬車（歩く姿勢）"), ("run_w", "wagon_coal", "荷馬車・石炭")):
        rows = [[], []]
        for k in range(8):
            im = lane(name, 300, 196, a=-0.10 + k / 8 - 0.18, shift=0).image()
            rows[k // 4].append(title(im, f"{k + 1}" + (f"　{t}" if k == 0 else ""), 14))
        save(grid(rows, 4), out)
    rows = []
    for name, t in (("omnibus_stand", "立ち姿"), ("omnibus", "歩く姿勢"), ("omnibus_trot", "速歩")):
        rows.append([title(up(lane(name, 196, 116, a=0.02 + k / 8, shift=0).image(), 2), t if k == 0 else f"+{k}/8 升", 15) for k in range(4)])
    save(grid(rows, 4), "run_p")


def animate(rows, name, steps=64, tiles=2.0, w=520, h=190, ms=30, axis="EW", lanes="near"):
    """道の上を tiles 升だけ進む動く絵（steps コマ）。rows = [(車両, 題)] を縦に並べる"""
    frames = []
    for k in range(steps):
        frames.append(grid([[title(lane(n, w, h, a=-tiles / 2 + 0.3 + tiles * k / steps, axis=axis, lanes=lanes).image(), t, 14)] for n, t in rows], 4))
    pal = frames[0].quantize(255, dither=0)
    big = Image.new("RGB", (frames[0].width, frames[0].height * 4))
    for i in range(4):
        big.paste(frames[i * steps // 4], (0, i * frames[0].height))
    pal = big.quantize(255, dither=0)
    q = [f.quantize(palette=pal, dither=0) for f in frames]
    path = os.path.join(HERE, name + ".gif")
    q[0].save(path, save_all=True, append_images=q[1:], duration=ms, loop=0, optimize=False, disposal=1)
    print(os.path.basename(path), frames[0].size, steps, os.path.getsize(path) // 1024, "KiB", flush=True)


def job_anime():
    animate([("omnibus_stand", "立ち姿"), ("omnibus", "歩く姿勢"), ("omnibus_trot", "速歩の姿勢")], "move_p", 48, 1.5)


def job_anime8():
    animate([("omnibus", "乗合馬車（歩く姿勢）。1 コマ 1/8 升"), ("wagon_coal", "荷馬車・石炭（歩く姿勢）")], "move_8", 8, 1.0, ms=140)


JOBS = {"plates": job_plates, "street": job_street, "night": job_night, "frames": job_frames, "anime": job_anime, "anime8": job_anime8}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("jobs", nargs="*")
    ap.add_argument("--sheets")
    ap.add_argument("--out", help="絵の置き場（下見用。省くとこのフォルダ）")
    a = ap.parse_args()
    SHEETS["dir"] = a.sheets or SHEETS["dir"]
    HERE = a.out or HERE
    for n in a.jobs or JOBS:
        JOBS[n]()
