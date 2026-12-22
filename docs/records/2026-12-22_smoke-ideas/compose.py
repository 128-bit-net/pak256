"""#913 の比べの絵を作る（numpy と Pillow）。ゲームの画面ではなく、本体の計算を engine.py でまねて重ねた絵。MIT License。

    python -X utf8 docs/records/2026-12-22_smoke-ideas/compose.py [絵の種類 ...]     種類は JOBS の名前（省くと全部）
"""
import functools
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import engine as E
from smoke_spec import KINDS

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "ground"))
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
IDEAS = (("now", "今の絵"), ("a", "案 A 柔らかい"), ("b", "案 B もくもく"))
CLIMATE = {"grass": 4, "snow": 7}


@functools.lru_cache(maxsize=None)
def load(*path):
    """絵を RGBA の配列にする（透明色 #E7FFFF は α 0）。"""
    v = np.asarray(Image.open(os.path.join(ROOT, *path)).convert("RGBA")).copy()
    v[(v[..., :3] == (231, 255, 255)).all(-1), 3] = 0
    return v


def cell(col, row, size, *path):
    return load(*path)[row * size:(row + 1) * size, col * size:(col + 1) * size]


@functools.lru_cache(maxsize=None)
def smoke(idea, kind):
    """コマごとの (色, 不透明度)。"""
    v = load("objects", "smoke", kind + ".png") if idea == "now" else np.asarray(Image.open(os.path.join(HERE, f"{idea}_{kind}.png")))
    return [E.pack(v[:, i * 256:(i + 1) * 256]) for i in range(v.shape[1] // 256)]


@functools.lru_cache(maxsize=None)
def tile(ground):
    """平らな地面の 1 マス（256 のセル）。海は深さ 1 の絵、ほかは模様を菱形に切った物（平らな所の光は掛けない）。"""
    if ground == "sea":
        return cell(0, 1, 256, "objects", "ground", "temperate", "water.png")
    out = np.zeros((256, 256, 4), np.uint8)
    i = CLIMATE[ground] * 256
    out[..., :3] = load("objects", "ground", "temperate", "texture-climate.png")[:256, i:i + 256, :3]
    x, y = np.meshgrid(np.arange(256) + 0.5, np.arange(256) + 0.5)
    out[..., 3] = (abs(x - 128) / 128 + abs(y - 192) / 64 <= 1.012) * 255
    return out


class View(E.Screen):
    """升 (i, j) の菱形の上の頂点を (ox + (i − j) × 128, oy + (i + j) × 64) に置く画面。i は右下、j は左下へ進む。"""

    def __init__(self, w, h, ox, oy, ground):
        super().__init__(np.zeros((h, w, 3), np.uint8))
        self.ox, self.oy = ox, oy
        n = w // 128 + h // 64
        for s in range(-2 * n, 2 * n):
            for i in range(-n, n):
                self.put(tile(ground), i, s - i)

    def at(self, i, j):
        """升のセル（256）の左上。"""
        return self.ox + round((i - j) * 128) - 128, self.oy + round((i + j) * 64) - 128

    def put(self, art, i, j, dx=0, dy=0):
        x, y = self.at(i, j)
        if -512 < x + dx < self.c.shape[1] and -512 < y + dy < self.c.shape[0]:
            self.blend(E.pack(art), x + dx, y + dy)


def label(img, xy, text, size=16):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, size)
    b = d.textbbox(xy, text, font=f)
    d.rectangle((b[0] - 5, b[1] - 3, b[2] + 5, b[3] + 3), fill=(20, 20, 22))
    d.text(xy, text, font=f, fill=(255, 255, 255))


def grid(rows, name, gap=6):
    """[[(名前, 配列), ...], ...] を並べて書く。"""
    h = sum(r[0][1].shape[0] + gap for r in rows) - gap
    w = max(sum(p.shape[1] + gap for _, p in r) - gap for r in rows)
    out, y = Image.new("RGB", (w, h), (20, 20, 22)), 0
    for r in rows:
        x = 0
        for text, p in r:
            out.paste(Image.fromarray(p), (x, y))
            if text:
                label(out, (x + 9, y + 7), text)
            x += p.shape[1] + gap
        y += r[0][1].shape[0] + gap
    out.save(os.path.join(HERE, name + ".png"), optimize=True)


# ---------------------------------------------------------------- 全コマ

def strip(idea, kind, ground="grass", half=50, n=6):
    """1 種の全コマを横に並べた配列。"""
    cx, cy = KINDS[kind]["center"]
    v = View(half * 2 * n, half * 2, 0, 0, ground)
    for i, p in enumerate(smoke(idea, kind)):
        v.blend(p, (2 * i + 1) * half - cx, half - cy)
    return v.rgb()


def job_frames():
    rows = [[(f"{k['title']}　{t}", strip(i, kind)) for i, t in IDEAS] for kind, k in KINDS.items()]
    grid(rows, "frames_1x")
    for kind, k in KINDS.items():
        grid([[(f"{k['title']}　{t}（3 倍）", strip(i, kind).repeat(3, 0).repeat(3, 1))] for i, t in IDEAS], f"frames_{kind}_3x")


# ---------------------------------------------------------------- 場面

def puff(v, idea, kind, x, y, age, life, uplift, seed):
    dx, dy, share = E.drift(age, life, uplift, random.Random(seed))
    fs = smoke(idea, kind)
    v.blend(fs[int(share * len(fs))], x + dx, y + dy)


def plant(idea, snow, clock):
    v = View(520, 470, 300, 150, "snow" if snow else "grass")
    for i, j in sorted(((i, j) for i in range(3) for j in range(3)), key=sum):
        v.put(cell(i, j + 3 * snow, 256, "objects", "industry", "coal_chain", "coal_power_plant.png"), i, j)
    x, y = v.at(1, 0)
    ages = [a for a in range(clock % 1024, 6000, 1024) if a < clock]      # 生産の回（1024 ミリ秒ごと）に 1 つ出る
    for a in ages:
        puff(v, idea, "chimney", x + 2 * 4, y - 26 * 4, a, 6000, 14, f"plant{(clock - a) // 1024}")
    return v.rgb()


def ride(idea, kind, clock, speed, cars, ground, w=520, h=330):
    """右下（東）へ走る車両。speed は (加速 km/h 毎秒, 最高 km/h)。clock は発車からのミリ秒。"""
    def where(t):
        """発車から t ミリ秒の間に進む升（1 升 = 81920 ÷ 時速 ミリ秒）"""
        acc, top = speed
        t1 = min(t, top / acc * 1000)
        return (acc * t1 * t1 / 2000 + top * (t - t1)) / 81920
    start = 2.35 - where(clock) if where(clock) < 60 else 0
    v = View(w, h, 70, -58, ground)
    if ground != "sea":
        for i in range(-6, 9):
            v.put(cell(3, 4 if ground == "snow" else 0, 512, "infra", "rail", "pak256_rail", "pak256_rail.png"), i, 0, -128, -64)
    pos = start + where(clock)
    for path, row, length in cars:
        v.put(cell(5, row, 512, *path), pos, 0, -128, -128)
        pos -= length / 16
    for born in range(500, clock + 1, 500):
        if clock - born < E.VEHICLE_LIFE:
            x, y = v.at(start + where(born), 0)
            puff(v, idea, kind, x // 4 * 4, y // 4 * 4 - 32, clock - born, E.VEHICLE_LIFE, E.VEHICLE_UPLIFT, f"{kind}{born}")
    return v.rgb()


def rail(name, length):
    return ("objects", "vehicle", "rail", name, name + ".png"), 0, length


SHIP = ("objects", "vehicle", "water", "cargo_ship", "cargo_ship.png"), 1, 22
DIESEL = [rail("diesel_loco", 8)] + [rail("passenger_coach", 12)] * 2
STEAM = [rail("steam_loco", 10)] + [rail("passenger_coach", 12)] * 2
RIDES = {
    "diesel": ("ディーゼル機関車", (12, 60), DIESEL, "grass", ((1700, "発車から 1.7 秒"), (4000, "4 秒"))),
    "steam": ("蒸気機関車", (12, 50), STEAM, "grass", ((2600, "発車から 2.6 秒"), (9000, "時速 50km"))),
    "ship": ("貨物船", (8, 20), [SHIP], "sea", ((1700, "発車から 1.7 秒"), (4000, "4 秒"))),
}


def job_scenes():
    grid([[(f"発電所　{t}　{n}", plant(i, 0, c)) for i, t in IDEAS] for c, n in ((2600, "出始め"), (20300, "続けて出た後"))], "scene_plant")
    for kind, (title, speed, cars, ground, times) in RIDES.items():
        grid([[(f"{title}　{t}　{n}", ride(i, kind, c, speed, cars, ground)) for i, t in IDEAS] for c, n in times], f"scene_{kind}")


def job_snow():
    rows = [[(f"雪　発電所　{t}", plant(i, 1, 20300)[:360]) for i, t in IDEAS]]
    for kind in ("diesel", "steam"):
        title, speed, cars, _, times = RIDES[kind]
        rows.append([(f"雪　{title}　{t}", ride(i, kind, times[1][0], speed, cars, "snow", h=290)) for i, t in IDEAS])
    rows.append([(f"雪　船の煙　{t}", strip(i, "ship", "snow", n=5)) for i, t in IDEAS])
    grid(rows, "scene_snow")


# ---------------------------------------------------------------- 地の色ごと

def ground_patch(name, w=290, h=120):
    if name == "建物":
        v = View(w, h, 100, 10, "grass")
        v.put(cell(0, 0, 256, "objects", "city", "town_buildings", "office.png"), 0, 0)
        v.put(cell(0, 0, 256, "objects", "city", "town_buildings", "factory.png"), 1, 0, 40, -60)
        return v
    v = View(w, h, 20, -30, {"草": "grass", "線路": "grass", "水": "sea", "雪": "snow"}[name])
    if name == "線路":
        for i in range(-3, 5):
            v.put(cell(3, 0, 512, "infra", "rail", "pak256_rail", "pak256_rail.png"), i, 0, -128, -64)
    return v


def job_grounds():
    """それぞれの地の上に、2 番目・真ん中・最後のコマを置く。"""
    for idea, t in IDEAS:
        rows = []
        for kind, k in KINDS.items():
            row = []
            for name in ("草", "線路", "建物", "水", "雪"):
                v, fs = ground_patch(name), smoke(idea, kind)
                for x, i in ((45, 1), (130, len(fs) // 2), (230, len(fs) - 1)):
                    v.blend(fs[i], x - k["center"][0], 66 - k["center"][1])
                row.append((f"{k['title']}　{name}", v.rgb()))
            rows.append(row)
        grid(rows, f"grounds_{idea}")


JOBS = {"frames": job_frames, "scenes": job_scenes, "snow": job_snow, "grounds": job_grounds}

if __name__ == "__main__":
    for name in sys.argv[1:] or JOBS:
        JOBS[name]()
        print("compose", name, flush=True)
