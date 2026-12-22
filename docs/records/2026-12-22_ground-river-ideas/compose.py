"""#905 の比べの絵を作る（numpy と Pillow）。ゲームの画面ではなく、ground_game.py で本体の組み立てをまねた絵。MIT License。

使い方: python -X utf8 docs/records/2026-12-22_ground-river-ideas/compose.py [絵の種類 ...]   種類は JOBS の名前（省くと全部）
"""
import functools
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import ground_game as G
import walls
from field import HERE
from ground_game import OBJ, ROOT, Canvas

import draw_ground as gr  # noqa: E402
import draw_river as dr  # noqa: E402

IDEAS = (("now", "今の絵"), ("a", "案 A"), ("b", "案 B"))
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"


def label(img, xy, text, size=16):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, size)
    b = d.textbbox(xy, text, font=f)
    d.rectangle((b[0] - 6, b[1] - 4, b[2] + 6, b[3] + 4), fill=(20, 20, 22))
    d.text(xy, text, font=f, fill=(255, 255, 255))


def strip(panels, name, scale=1, out=None, gap=6, column=False):
    """名前を焼き込んで並べる。panels は [(名前, 配列)]。scale は画素をそのまま広げる倍率。"""
    ims = [(t, Image.fromarray(p).resize((p.shape[1] * scale, p.shape[0] * scale), 0)) for t, p in panels]
    w = max(i.width for _, i in ims) if column else sum(i.width + gap for _, i in ims) - gap
    h = sum(i.height + gap for _, i in ims) - gap if column else max(i.height for _, i in ims)
    sheet = Image.new("RGB", (w, h), (20, 20, 22))
    x = y = 0
    for t, i in ims:
        sheet.paste(i, (x, y))
        label(sheet, (x + 10, y + 8), t, 16 * scale)
        x, y = (x, y + i.height + gap) if column else (x + i.width + gap, y)
    write(sheet, name)


def write(img, name):
    """256 色以下なら色の表を使い、軽くする（画素の色は変わらない）。"""
    colours = img.getcolors(256)
    if colours:
        pal = [c for _, c in colours]
        lut = {c: i for i, c in enumerate(pal)}
        v = np.asarray(img).astype(np.int32)
        code = v[..., 0] << 16 | v[..., 1] << 8 | v[..., 2]
        keys = np.array(sorted((r << 16 | g << 8 | b, lut[r, g, b]) for r, g, b in pal))
        idx = keys[np.searchsorted(keys[:, 0], code), 1].astype(np.uint8)
        p = Image.fromarray(idx)
        p.putpalette([c for q in pal for c in q])
        img = p
    img.save(os.path.join(HERE, name + ".png"), optimize=True)


# ---------------------------------------------------------------- 地図の部品

@functools.lru_cache(maxsize=None)
def river_cell(idea, ribi, slope=0):
    if idea == "now":
        sheet = G.load(OBJ, "river", "pak256_river_20.png")
    else:
        sheet = G.load(HERE, f"river_{idea}.png")
    r, c = (2, list(dr.SLOPES).index(slope)) if slope else divmod(ribi, 8)
    return sheet[r * 256:r * 256 + 256, c * 256:c * 256 + 256]


@functools.lru_cache(maxsize=None)
def wall_cell(idea, kind, h1, h2):
    v = np.asarray(gr.wall(kind, h1, h2, False)) if idea == "now" else walls.wall(idea, kind, h1, h2)
    v = v.copy()
    v[..., :3] = G.eight(G.five(v[..., :3]))
    return v


def terrain(c, idea, kind, height, size, water=None, rivers=None, frame=0):
    """height(x, y) は格子の点の高さ（段）。water(i, j) は海の升なら深さ、でなければ None。rivers は {(i, j): ribi}。"""
    water = water or (lambda i, j: None)
    for i, j in sorted(((i, j) for i in range(size[0], size[1]) for j in range(size[2], size[3])), key=sum):
        depth = water(i, j)
        if depth is not None:
            c.put(G.water(idea, depth, frame), i, j)
            continue
        hs = [height(i, j + 1), height(i + 1, j + 1), height(i + 1, j), height(i, j)]     # sw se ne nw
        z = min(hs)
        corners = tuple(h - z for h in hs)
        c.put(G.ground(idea, kind, corners), i, j, z)
        if z == 0 and any(corners):
            touch = [any(water(i + a, j + b) is not None for a, b in n) for n in
                     (((-1, 0), (0, 1), (-1, 1)), ((1, 0), (0, 1), (1, 1)), ((1, 0), (0, -1), (1, -1)), ((-1, 0), (0, -1), (-1, -1)))]
            land = tuple(0 if h == 0 and t else 1 for h, t in zip(corners, touch))
            if 0 in land:
                c.put(G.shore(idea, corners, land, frame), i, j, z)
        if rivers and (i, j) in rivers:
            key = next((k for k, q in dr.SLOPES.items() if q == corners), 0)
            c.put(river_cell(idea, rivers[i, j], key), i, j, z)


# ---------------------------------------------------------------- 物ごとの比べ

def job_tiles():
    for kind in ("grass", "sand", "snow"):
        def panel(idea):
            """1 段の坂の小さな丘と、まわりの平地。"""
            c = Canvas(560, 440, 280, 146)
            terrain(c, idea, kind, lambda x, y: hill(x, y, 0, 0, 1, 1), (-4, 6, -4, 6))
            return c.im
        ps = [(f"{NAMES[kind]}　{t}", panel(i)) for i, t in IDEAS]
        strip(ps, f"compare_{kind}_1x")
        strip([(t, p[110:380, 20:380]) for t, p in ps], f"compare_{kind}_2x", 2)


NAMES = {"grass": "温帯の草", "sand": "砂漠", "snow": "雪"}


def hill(x, y, x0, y0, w, step):
    """上が w × w 升の平らな丘の、格子の点の高さ。まわりの 1 升が坂で、step 段上がる。"""
    return step if x0 <= x <= x0 + w and y0 <= y <= y0 + w else 0


def job_water():
    ps = []
    for idea, t in IDEAS:
        c = Canvas(560, 400, 280, -150)
        for i in range(-3, 9):
            for j in range(-3, 9):
                c.put(G.water(idea, min(4, max(0, i - 0))), i, j)
        ps.append((f"水（右下ほど深い。0〜4）　{t}", c.im))
    strip(ps, "compare_water_1x")
    strip([(t.replace("（右下ほど深い。0〜4）", ""), p[60:330, 90:450]) for t, p in ps], "compare_water_2x", 2)
    for idea, t in IDEAS:
        ps = []
        for f in range(8):
            c = Canvas(384, 192, 192, -150)
            for i in range(-1, 7):
                for j in range(-1, 7):
                    c.put(G.water(idea, 1, f), i, j)
            ps.append((f"{t}　コマ {f}", c.im))
        rows = [np.concatenate([p for _, p in ps[k:k + 4]], 1) for k in (0, 4)]
        im = Image.fromarray(np.concatenate(rows))
        for f, (n, _) in enumerate(ps):
            label(im, (f % 4 * 384 + 10, f // 4 * 192 + 8), n, 14)
        write(im, f"water_frames_{idea}")


N, E, S, W = dr.N, dr.E, dr.S, dr.W


def job_river():
    parts = (("直線", N | S, 0), ("曲がり", S | E, 0), ("合流", N | S | E, 0), ("1 段の坂", N | S, 3), ("1 段の坂（反対）", E | W, 6))
    ps = []
    for idea, t in IDEAS:
        row = []
        for n, ribi, key in parts:
            c = Canvas(256, 200, 128, 48)
            corners = dr.SLOPES.get(key, (0, 0, 0, 0))
            for i in range(-2, 3):
                for j in range(-2, 3):
                    if (i, j) != (0, 0):
                        c.put(G.ground(idea, "grass"), i, j)
            c.put(G.ground(idea, "grass", corners), 0, 0)
            c.put(river_cell(idea, ribi, key), 0, 0)
            row.append(c.im)
        ps.append((f"川　{t}", np.concatenate(row, 1)))
    strip(ps, "compare_river_1x", column=True)
    strip([(t, p[:, :1024]) for t, p in ps], "compare_river_2x", 2, column=True)


def job_walls():
    ps = []
    for idea, t in IDEAS:
        c = Canvas(560, 330, 270, 60)
        # 奥（北）と左（西）の升が 1 段・2 段高い段差
        for i, j in sorted(((i, j) for i in range(-4, 6) for j in range(-4, 6)), key=sum):
            z = level(i, j)
            c.put(G.ground(idea, "grass"), i, j, z)
            for kind, up in ((0, level(i - 1, j)), (1, level(i, j - 1))):
                for step in range(z, up):
                    c.put(wall_cell(idea, kind, 1, 1), i, j, step)
        ps.append((f"段差の壁　{t}", c.im))
    strip(ps, "compare_wall_1x")
    strip([(t, p[30:300, 90:450]) for t, p in ps], "compare_wall_2x", 2)


def level(i, j):
    return 2 if min(i, j) < 0 else 1 if min(i, j) < 1 else 0


# ---------------------------------------------------------------- 広い面

def job_wide():
    for idea, t in IDEAS:
        im = Image.fromarray(G.square_field(G.ground(idea, "grass"), 20))
        label(im, (20, 16), f"温帯の草 20 × 20 升（等倍）　{t}", 24)
        write(im, f"wide_grass_{idea}")


def job_small():
    """20 × 20 升を 1/4 に縮めた物。縮め方は箱（ゲームの縮小表示とは違うことがある）。"""
    rows = []
    for kind in ("grass", "sand", "snow", "water"):
        row = []
        for idea, t in IDEAS:
            c = G.water(idea, 1) if kind == "water" else G.ground(idea, kind)
            im = Image.fromarray(G.square_field(c, 20)).reduce(4).crop((320, 160, 960, 480))
            label(im, (10, 8), f"{NAMES.get(kind, '水')}　{t}（1/4）", 14)
            row.append(np.asarray(im))
        rows.append(np.concatenate(row, 1))
    write(Image.fromarray(np.concatenate(rows)), "wide_small")


# ---------------------------------------------------------------- 街・丘・海岸・川

@functools.lru_cache(maxsize=None)
def sprite(col, row, cell, *path):
    v = G.load(OBJ, *path)
    return v[row * cell:row * cell + cell, col * cell:col * cell + cell]


@functools.lru_cache(maxsize=None)
def way(name, col, row):
    v = G.load(ROOT, "infra", *name.split("/"), name.split("/")[1] + ".png")
    return v[row * 512:row * 512 + 512, col * 512:col * 512 + 512]


def job_town():
    """道路（東西）の両側の街と、手前の線路の列車。木は今の main の絵。"""
    houses = {(0, 1): "house_small", (1, 1): "shop", (2, 1): "office", (3, 1): "apartment", (4, 1): "house_wide", (5, 1): "row_house",
              (0, 3): "workshop", (1, 3): "house_wide", (3, 3): "store", (4, 3): "house_small", (6, 3): "factory", (6, 1): "house_small"}
    trees = {(2, 3): "zelkova", (5, 3): "birch", (1, 4): "birch", (2, 4): "zelkova", (6, 4): "zelkova", (1, 0): "zelkova", (3, 0): "birch",
             (2, 6): "zelkova", (4, 6): "birch", (5, 6): "zelkova", (3, 7): "zelkova", (5, 0): "zelkova", (-1, 3): "zelkova", (0, 4): "zelkova"}
    for idea, t in IDEAS:
        c = Canvas(1500, 860, 700, -10)
        for i in range(-7, 14):
            for j in range(-7, 14):
                c.put(G.ground(idea, "grass"), i, j)
        for i in range(-7, 14):
            c.put(way("road/pak256_road_city", 3, 0), i, 2, dx=-128, dy=-64)
            c.put(way("rail/pak256_rail", 3, 0), i, 5, dx=-128, dy=-64)
        things = []
        for (i, j), n in houses.items():
            things.append((i + j, sprite(0, 0, 256, "city", "town_buildings", n + ".png"), i, j, 0, 0))
        for k, ((i, j), n) in enumerate(trees.items()):
            for m in range(3):
                dx, dy = ((-52, 4), (40, -12), (6, 26))[m]
                things.append((i + j + dy / 64, sprite(4 - (k + m) % 2, 0, 256, "scenery", "trees", n + ".png"), i, j, dx, dy))
        train, pos = [("diesel_loco", 8), ("passenger_coach", 12), ("passenger_coach", 12)], 4.2
        for n, length in train:              # 基準点は車体の前の端。次の車両は length ずつ後ろ（docs/vehicles.md）
            things.append((pos + 5, sprite(5, 0, 512, "vehicle", "rail", n, n + ".png"), 0, 5, int(pos * 128) - 128, int(pos * 64) - 128))
            pos -= length / 16
        for n, col, at in (("bus", 5, 0.7), ("coal_truck", 1, 4.3)):      # 車線のずれは絵に入っている
            things.append((at + 2, sprite(col, 0, 256, "vehicle", "road", n, n + ".png"), 0, 2, int(at * 128), int(at * 64)))
        for _, im, i, j, dx, dy in sorted(things, key=lambda q: q[0]):
            c.put(im, i, j, dx=dx, dy=dy)
        im = Image.fromarray(c.im)
        label(im, (12, 10), f"街・木・道路・線路と列車（等倍）　{t}", 18)
        write(im, f"town_{idea}")


def job_hills():
    """左が 1 段、右が 2 段の坂の丘。上は 1 升。"""
    def h(x, y):
        return max(hill(x, y, 0, 3, 1, 1), hill(x, y, 3, 0, 1, 2))
    for kind in ("grass", "sand", "snow"):
        ps = []
        for idea, t in IDEAS:
            c = Canvas(1540, 480, 770, 16)
            terrain(c, idea, kind, h, (-6, 12, -6, 12))
            ps.append((f"{NAMES[kind]}　{t}　左は 1 段、右は 2 段の坂", c.im))
        strip(ps, f"hills_{kind}", column=True)


def job_coast():
    """入り江のある海岸。陸は水ぎわの 1 升が坂で、水は岸から離れるほど深い。"""
    sea = {(i, j) for i in range(-9, 14) for j in range(-9, 14) if j >= 4 + (1 if i < 1 else 0) - (2 if 3 <= i <= 5 else 0)}

    def height(x, y):
        return 0 if any((x + a, y + b) in sea for a in (-1, 0) for b in (-1, 0)) else 1

    def depth(i, j):
        if (i, j) not in sea:
            return None
        return min(max(abs(i - a), abs(j - b)) for a in range(i - 5, i + 6) for b in range(j - 5, j + 6) if (a, b) not in sea or max(abs(i - a), abs(j - b)) == 5) - 1
    for idea, t in IDEAS:
        c = Canvas(1240, 620, 560, -120)
        terrain(c, idea, "grass", height, (-7, 13, -7, 13), depth)
        im = Image.fromarray(c.im)
        label(im, (12, 10), f"海岸（等倍。沖ほど深い）　{t}", 18)
        write(im, f"coast_{idea}")


def job_junction():
    """坂を下りてきた川に、曲がった支流が合流する所。"""
    rivers = {(2, j): N | S for j in range(-6, 12)}
    rivers[2, 3] = N | S | E
    rivers.update({(3, 3): W | E, (4, 3): W | N, (4, 2): S | E, (5, 2): W | E, (6, 2): W | E, (7, 2): W | E, (8, 2): W | E})

    def height(x, y):
        return max(0, min(2, 1 - y))
    for idea, t in IDEAS:
        c = Canvas(1240, 620, 560, 20)
        terrain(c, idea, "grass", height, (-7, 13, -7, 13), rivers=rivers)
        im = Image.fromarray(c.im)
        label(im, (12, 10), f"川の坂・合流・曲がり（等倍）　{t}", 18)
        write(im, f"river_junction_{idea}")


JOBS = {"tiles": job_tiles, "water": job_water, "river": job_river, "walls": job_walls, "wide": job_wide, "small": job_small,
        "town": job_town, "hills": job_hills, "coast": job_coast, "junction": job_junction}

if __name__ == "__main__":
    for name in sys.argv[1:] or JOBS:
        JOBS[name]()
        print("compose", name, flush=True)
