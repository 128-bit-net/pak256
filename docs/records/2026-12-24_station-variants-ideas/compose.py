"""駅の種類の案（#1072）の比べの絵を作る（Pillow だけ。draw_ideas.py の後に流す）。MIT License。

    python -X utf8 docs/records/2026-12-24_station-variants-ideas/compose.py [ideas] [layers] [turns] [join] [parallel] [houses] [scene] [night] [game] [colors]

- 重ねる順は本体と同じ: 線路ごとに、線路の絵 → 架線の奥 → 駅の奥の絵 → 車両 → 架線の手前 → 駅の手前の絵。奥の線路から手前の線路へ。地面は無地（ゲームの地面ではない）。
- 3 倍・2 倍の絵は等倍の画素をそのまま拡大した物。すべての絵は、本体と同じく各色を 8 の倍数へ切り捨ててある（`game.png` は、切り捨てる前と後を並べた確かめ）。
- 夜の絵は、本体の決まり（普通の色は 0.75^n・青は 0.83^n、光る色は夜の色）をまねた近似。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from art_history import NIGHT_LIGHTS  # noqa: E402
from playercolor import PC1, PC2  # noqa: E402

CLEAR, GRASS, SNOW, BG = (231, 255, 255), (98, 128, 68), (222, 228, 236), (32, 34, 38)
FONT = next(p for p in ("/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc") if os.path.isfile(p))
DIRS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")
RED = ((64, 0, 0), (96, 0, 0), (128, 0, 0), (192, 0, 0), (255, 0, 0), (255, 64, 64), (255, 96, 96), (255, 128, 128))
GREY = ((88, 88, 88), (107, 107, 107), (125, 125, 125), (144, 144, 144), (162, 162, 162), (181, 181, 181), (200, 200, 200), (219, 219, 219))
RECOLOR = dict(zip(PC1 + PC2, RED + GREY))
TERM_WAY = {0: 5, 1: 8, 2: 7, 3: 6}      # 行き止まりの線路の列（向き 0〜3 = 南・東・北・西につながる）
TERM_NAME = ("線路が南へ", "線路が東へ", "線路が北へ", "線路が西へ")
EMU, DMU = "rail/emu_2", "rail/railcar_2"
_cache = {}


def rgba(im, table=None):
    im = im.convert("RGBA")
    table = {CLEAR: (0, 0, 0, 0), **{a: b + (255,) for a, b in (table or {}).items()}}
    im.putdata([table.get(p[:3], p) if p[3] else p for p in im.get_flattened_data()])
    return im


def cell(path, col, row, size, origin, table=None):
    key = (path, col, row, bool(table))
    if key not in _cache:
        im = Image.open(os.path.join(ROOT, path)).crop((col * size, row * size, (col + 1) * size, (row + 1) * size))
        _cache[key] = (rgba(im, table), origin)
    return _cache[key]


def rel(name):
    return os.path.relpath(os.path.join(HERE, name), ROOT)


def way(col, snow=False, name="pak256_rail", folder="rail"):
    return cell(f"infra/{folder}/{name}/{name}.png", col, 4 if snow else 0, 512, (256, 256))


def wire(col, front):
    return cell("infra/rail/pak256_rail_catenary/pak256_rail_catenary.png", col, 4 if front else 0, 512, (256, 256))


def now(layout, front, snow=False, name="train_station"):
    return cell(f"objects/station/rail_stops/{name}.png", layout, (1 if front else 0) + (3 if snow else 0), 256, (128, 192))


def idea(key, layout, front, snow=False, table=None):
    return cell(rel(f"{key}_{'snow' if snow else 'summer'}.png"), layout, 1 if front else 0, 256, (128, 192), table)


def house(key, rot, snow=False, lit=False, table=None):
    size = 512 if key.endswith("large") else 256
    return cell(rel(f"{key}_{'lit' if lit else 'snow' if snow else 'summer'}.png"), rot, 0, size, (256, 320) if size == 512 else (128, 192), table)


def car(name, direction):
    path = f"objects/vehicle/{name}/{name.split('/')[-1]}.png"
    size = Image.open(os.path.join(ROOT, path)).width // 8
    return cell(path, DIRS.index(direction), 0, size, (256, 320) if size == 512 else (128, 192))


def thing(path, col=0, row=0):
    return cell(path, col, row, 256, (128, 192))


class View:
    """升の座標（x = 東・y = 南。升の中心が整数）で絵を置く画面。"""

    def __init__(self, w, h, ox, oy, ground=GRASS):
        self.im, self.o, self.ground = Image.new("RGBA", (w, h), ground + (255,)), (ox, oy), ground

    def put(self, art, x=0.0, y=0.0):
        im, (ax, ay) = art
        px, py = round(self.o[0] + (x - y) * 128 - ax), round(self.o[1] + (x + y) * 64 - ay)
        l, t = max(0, -px), max(0, -py)
        if l < im.width and t < im.height and px < self.im.width and py < self.im.height:
            self.im.alpha_composite(im.crop((l, t, im.width, im.height)), (px + l, py + t))


def line(v, tiles, cars=(), snow=False, wires=False, table=None, layers="bcf"):
    """1 本の線路。tiles = [(x, y, 線路の列, 駅)]（駅は None か (案の名前か "now", 向き)）、cars = [(名前, 向き, x, y)]。"""
    def art(st, front):
        return now(st[1], front, snow) if st[0] == "now" else idea(st[0], st[1], front, snow, table)

    for x, y, col, _ in tiles:
        v.put(way(col, snow), x, y)
    for x, y, col, st in tiles:
        if st and "b" in layers:
            v.put(art(st, False), x, y)
        if wires:
            v.put(wire(col, False), x, y)
    if "c" in layers:
        for n, d, x, y in cars:
            v.put(car(n, d), x, y)
    for x, y, col, st in tiles:
        if wires:
            v.put(wire(col, True), x, y)
        if st and "f" in layers:
            v.put(art(st, True), x, y)


def cut8(im):
    return im.convert("RGB").point(lambda c: c & 0xF8)


def label(im, text, scale=1, size=None, raw=False):
    im = im.convert("RGB") if raw else cut8(im)
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    size = size or (15 if scale == 1 else 18 if scale == 2 else 26)
    h = size + 12
    font = ImageFont.truetype(FONT, size)
    out = Image.new("RGB", (im.width, im.height + h), BG)
    out.paste(im, (0, h))
    d = ImageDraw.Draw(out)
    while d.textlength(text, font=font) > im.width - 12 and size > 9:
        size -= 1
        font = ImageFont.truetype(FONT, size)
    d.text((8, (h - size) // 2 - 1), text, font=font, fill=(244, 244, 240))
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


# ---- 1 升の絵 ----
def stop_car(key, layout, name):
    """その向きの線路に停まる車両（絵の先頭が、行き止まりでは車止めの手前に来る位置）。"""
    if key == "terminus":
        d, dx, dy = (("n", 0, -0.09), ("w", -0.09, 0), ("s", 0, 0.09), ("e", 0.09, 0))[layout]
        return [(name, d, dx, dy)]
    return [(name, "e", 0.40, 0)] if layout % 2 else [(name, "s", 0, 0.40)]


def one(key, layout, snow=False, name=None, layers="bcf", table=None, size=(268, 226), org=(134, 152)):
    v = View(*size, *org, SNOW if snow else GRASS)
    col = TERM_WAY[layout] if key == "terminus" else 2 + layout % 2
    st = ("now", layout) if key == "now" else (key, layout)
    line(v, [(0, 0, col, st)], stop_car(key, layout, name) if name else (), snow, table=table, layers=layers)
    return v.im


STOPS = (("terminus", 0, "行き止まりの駅"), ("both_a", 7, "両側ホーム A（手前は屋根なし）"), ("both_b", 7, "両側ホーム B（手前は細い屋根）"), ("bridge", 7, "跨線橋"))


def ideas():
    for scale in (1, 3):
        for name, kinds in (("terminus", (("terminus", 0, "行き止まりの駅 向き 0"), ("terminus", 3, "向き 3"))),
                            ("both", (("now", 7, "今の駅"), ("both_a", 7, "案 A（手前は屋根なし）"), ("both_b", 7, "案 B（手前は細い屋根）"))),
                            ("bridge", (("bridge", 7, "跨線橋 東西"), ("bridge", 6, "跨線橋 南北")))):
            rows = []
            for snow, cars in ((False, None), (False, EMU), (True, None)):
                rows.append([label(one(k, i, snow, cars), f"{t}（{'雪' if snow else '夏'}{'・電車' if cars else ''}）", scale) for k, i, t in kinds])
            save(grid(rows), f"{name}_{scale}x.png")


def layers():
    rows = []
    for (k, i, t), name in zip(STOPS, (DMU, EMU, EMU, DMU)):
        rows.append([label(one(k, i, False, name, q), f"{t}: {w}", 2) for q, w in (("b", "線路と奥の絵"), ("bc", "＋車両"), ("bcf", "＋手前の絵"), ("f", "手前の絵だけ"))])
    save(grid(rows), "layers.png")


def turns():
    save(grid([[label(one("terminus", i, s), f"{TERM_NAME[i]}（向き {i}・{'雪' if s else '夏'}）", 2) for i in range(4)] for s in (False, True)]
              + [[label(one("terminus", i, False, (EMU, DMU)[i % 2]), f"{TERM_NAME[i]}・車両を入れた絵", 2) for i in range(4)]]), "terminus_turns.png")
    kinds = ("南北の中", "東西の中", "南北の南端", "東西の東端", "南北の北端", "東西の西端", "南北に 1 つ", "東西に 1 つ")
    for k, t in (("both_a", "A"), ("both_b", "B"), ("bridge", "橋")):
        save(grid([[label(one(k, i), f"{t} {i}: {kinds[i]}") for i in r] for r in (range(4), range(4, 8))]), f"{k}_turns.png")


# ---- 並べた絵 ----
def ew(y, mid, x0=0):
    """東西の線路の、西から東へ並べた駅。mid = 案の名前の並び。端の向きは本体と同じく、連なりの端だけに付ける。"""
    n = len(mid)
    out = []
    for k, key in enumerate(mid):
        i = 7 if n == 1 else 5 if k == 0 else 3 if k == n - 1 else 1
        out.append((x0 + k, y, 3, (key, i) if key else None))
    return out


def join():
    """今の駅と続けて並べた絵（段がつかないこと）。"""
    rows = []
    for key, t in (("both_a", "両側ホーム A"), ("both_b", "両側ホーム B"), ("bridge", "跨線橋")):
        r = []
        for snow in (False, True):
            v = View(790, 400, 150, 116, SNOW if snow else GRASS)
            tiles = [(-1, 0, 3, None), *ew(0, ("now", key, key, "now")), (4, 0, 3, None)]
            line(v, tiles, [(EMU, "e", 1.62, 0), ("rail/emu_trailer_2", "e", 0.87, 0)], snow)
            r.append(label(v.im, f"今の駅 → {t} ×2 → 今の駅（{'雪' if snow else '夏'}、等倍）"))
        rows.append(r)
    r = []
    for snow in (False, True):
        v = View(790, 400, 150, 116, SNOW if snow else GRASS)
        line(v, [(0, 0, TERM_WAY[1], ("terminus", 1)), (1, 0, 3, ("both_b", 1)), (2, 0, 3, ("both_b", 3)), (3, 0, 3, None)], [(DMU, "w", 0.0, 0), ("rail/railcar_trailer_2", "w", 0.75, 0)], snow)
        r.append(label(v.im, f"行き止まりの駅 → 両側ホーム B ×2（{'雪' if snow else '夏'}、等倍）"))
    rows.append(r)
    save(grid(rows), "join_1x.png")


def parallel():
    """線路 2 本・3 本に並べた跨線橋（橋がひと続き）と、行き止まりの駅。架線つきの絵も。"""
    a = View(700, 470, 400, 130)
    for y in range(3):
        line(a, ew(y, ("both_a", "bridge")), [(EMU, "e", 0.9 + 0.1 * y, y)] if y != 1 else [(DMU, "w", 0.2, y)])
    b = View(700, 470, 290, 130)
    for x in range(3):
        line(b, [(x, 0, 2, ("both_a", 4)), (x, 1, 2, ("bridge", 2))], [(EMU, "s", x, 0.9)] if x == 1 else [])
    save(grid([[label(a.im, "東西の線路 3 本に跨線橋（等倍）"), label(b.im, "南北の線路 3 本に跨線橋（等倍）")]]), "bridge_parallel_1x.png")
    c = View(450, 330, 290, 160)
    for y in range(2):
        line(c, ew(y, ("bridge",)), [(EMU, "e", 0.42, y)], wires=True)
    d = View(450, 330, 160, 160)
    for x in range(2):
        line(d, [(x, 0, 2, ("bridge", 6))], [(EMU, "s", x, 0.42)], wires=True)
    save(grid([[label(c.im, "架線と電車（東西 2 本）", 2), label(d.im, "架線と電車（南北 2 本）", 2)]]), "bridge_wire_2x.png")
    r = []
    for i, step in ((0, (1, 0)), (3, (0, 1))):
        v = View(520, 350, 200 if i == 0 else 330, 150)
        for k in range(2):
            line(v, [(step[0] * k, step[1] * k, TERM_WAY[i], ("terminus", i))], [(EMU, "n", k, -0.09)] if i == 0 and k == 0 else [])
        r.append(label(v.im, f"行き止まりの駅を 2 本並べた絵（向き {i}）", 2))
    save(grid([r]), "terminus_parallel_2x.png")


def houses():
    for scale in (1, 3):
        big = [label(alone("house_small", i, s), f"小さい駅舎 向き {i}（{'雪' if s else '夏'}）", scale) for s in (False, True) for i in range(4)]
        save(grid([big[:4], big[4:]] if scale == 1 else [big[:2], big[2:4], [big[4], big[7]]]), f"house_small_{scale}x.png")
    im = [[label(alone("house_large", i, s), f"大きい駅舎 向き {i}（{'雪' if s else '夏'}）") for i in range(4)] for s in (False, True)]
    save(grid([im[0][:2], im[0][2:], im[1][:2], im[1][2:]]), "house_large_1x.png")
    save(grid([[label(alone("house_large", i, s, crop=True), f"大きい駅舎 向き {i}（{'雪' if s else '夏'}）", 3)] for i, s in ((0, False), (2, False), (0, True))]), "house_large_3x.png")


def alone(key, rot, snow=False, lit=False, crop=False, table=None):
    big = key.endswith("large")
    v = View(*((400, 292, 200, 172) if big else (262, 200, 131, 132)), SNOW if snow else GRASS)
    v.put(house(key, rot, snow, lit, table))
    return v.im


TOWN = "objects/city/town_buildings/"


def scene_view(snow=False, lit=False, wires=False):
    """駅前の場面: 線路 2 本（両側ホーム + 跨線橋）と、大きい駅舎・小さい駅舎・道路・街。lit は灯りのある絵（夜の元）。"""
    v = View(1500, 930, 640, 200, SNOW if snow else GRASS)
    nx = 8
    back = {(0, -1): "office", (1, -1): "store", (3, -1): "office_brick", (5, -1): "shop", (6, -1): "house_wide"}
    for (x, y), n in sorted(back.items(), key=lambda q: sum(q[0])):
        v.put(thing(f"{TOWN}{n}.png", 1 if snow else 0), x, y)
    names = {0: (None, "now", "both_b", "bridge", "both_b", "now", None, None), 1: (None, "now", "both_b", "bridge", "both_b", "now", None, None)}
    for y in (0, 1):
        st = [k for k, n in enumerate(names[y]) if n]
        tiles = [(-1, y, 3, None)]
        for x in range(nx):
            n = names[y][x]
            i = 5 if x == st[0] else 3 if x == st[-1] else 1
            tiles.append((x, y, 3, (n, i) if n else None))
        cars = {0: [(EMU, "e", 4.2, 0), ("rail/emu_trailer_2", "e", 3.45, 0), ("rail/emu_trailer_2", "e", 2.7, 0)], 1: [(DMU, "w", 5.2, 1), ("rail/railcar_trailer_2", "w", 5.95, 1)]}[y]
        line(v, tiles, cars, snow, wires)
    road = "pak256_road_city"
    for x in range(-1, nx):
        v.put(way(3, snow, road, "road"), x, 3)
    v.put(house("house_large", 0, snow, lit), 2.5, 2)
    v.put(house("house_small", 0, snow, lit), 5, 2)
    for (x, y), n in {(0, 2): "house_small", (1, 2): "shop", (7, 2): "house_wide"}.items():
        v.put(thing(f"{TOWN}{n}.png", 1 if snow else 0), x, y)
    for n, d, x in (("road/bus", "e", 2.4), ("road/post_truck", "w", 4.6), ("road/city_bus", "e", 5.6)):
        v.put(car(n, d), x, 3)
    for (x, y), n in {(0, 4): "store_round", (2, 4): "shop", (3, 4): "house_wide", (5, 4): "office_stone"}.items():
        v.put(thing(f"{TOWN}{n}.png", 1 if snow else 0), x, y)
    return v.im


def scene():
    for snow in (False, True):
        save(label(scene_view(snow), f"駅前に並べた絵（等倍・{'雪' if snow else '夏'}）。奥の 2 本の線路: 今の駅・両側ホーム B・跨線橋・両側ホーム B・今の駅。手前: 大きい駅舎と小さい駅舎"), f"scene_{'snow' if snow else 'summer'}_1x.png")
    v = View(860, 560, 330, 150)
    for y in range(2):
        line(v, [(0, y, TERM_WAY[1], ("terminus", 1)), (1, y, 3, ("both_b", 1)), (2, y, 3, ("now", 3)), (3, y, 3, None)], [(EMU, "w", 0.0, y), ("rail/emu_trailer_2", "w", 0.75, y)] if y == 0 else [])
    v.put(house("house_small", 0), 1, 2)
    v.put(thing(f"{TOWN}shop.png"), 0, 2)
    v.put(thing(f"{TOWN}house_wide.png"), 2, 2)
    save(label(v.im, "行き止まりの駅 2 本と、小さい駅舎（等倍）"), "scene_terminus_1x.png")


# ---- 夜・色 ----
def night(im, n=4):
    """夜の画面の近似。光る色は夜の色へ、ほかは暗くする。"""
    k, kb = 0.75 ** n, 0.83 ** n
    out = im.convert("RGB")
    out.putdata([NIGHT_LIGHTS.get(p) or (int((p[0] & 248) * k), int((p[1] & 248) * k), int((p[2] & 248) * kb)) for p in out.get_flattened_data()])
    return out


def night_shots():
    row1 = [label(night(one(k, i, False, None if k == "terminus" else EMU), 3), t, 2, raw=True) for k, i, t in STOPS]
    row2 = [label(night(alone("house_small", i, lit=True), 3), f"小さい駅舎 向き {i}", 2, raw=True) for i in (0, 2)]
    row3 = [label(night(alone("house_large", i, lit=True), 3), f"大きい駅舎 向き {i}", 2, raw=True) for i in (0, 2)]
    save(grid([row1[:2], row1[2:], row2, row3]), "night_2x.png")
    save(label(night(scene_view(lit=True), 3), "駅前に並べた絵の夜（近似・等倍。街の建物の灯りは重ねていない）", raw=True), "scene_night_1x.png")


def game():
    """8 段きざみに落とす前と後。"""
    r = []
    for snow in (False, True):
        for raw in (True, False):
            t = f"{'雪' if snow else '夏'}・{'描いた絵' if raw else '8 段'}"
            r.append([label(one(k, i, snow), f"{n}（{t}）", 2, raw=raw) for k, i, n in STOPS] + [label(alone("house_small", 0, snow), f"小さい駅舎（{t}）", 2, raw=raw)])
    save(grid(r), "game.png")
    save(grid([[label(alone("house_large", i, s), f"大きい駅舎（{'雪' if s else '夏'}・{'描いた絵' if raw else '8 段'}）", 2, raw=raw) for raw in (True, False)] for i, s in ((0, False), (0, True))]), "game_large.png")


def colors():
    rows = []
    for table, t in ((None, "青 + 黄"), (RECOLOR, "赤 + 灰")):
        rows.append([label(one(k, i, table=table), f"{n}（{t}）", 2) for k, i, n in STOPS])
        rows.append([label(alone("house_small", 0, table=table), f"小さい駅舎（{t}）", 2), label(alone("house_large", 0, table=table), f"大きい駅舎（{t}）", 2)])
    save(grid(rows), "colors.png")


if __name__ == "__main__":
    jobs = {"ideas": ideas, "layers": layers, "turns": turns, "join": join, "parallel": parallel, "houses": houses, "scene": scene, "night": night_shots, "game": game, "colors": colors}
    for n in sys.argv[1:] or jobs:
        jobs[n]()
