"""車庫の案（#944）の比べの絵を作る（Pillow だけ。draw_ideas.py の後に流す）。MIT License。

    python -X utf8 docs/records/2026-12-22_depot-ideas/compose.py [compare] [turns] [vehicles] [others] [inside] [town] [colors] [game] [icons]

- 重ねる順はゲームと同じ: 道の絵 → 奥の絵 → 車両 → 手前の絵。道・車両・街・駅の絵はリポジトリの今の絵。地面は無地（ゲームの地面ではない）。
- 3 倍の絵は等倍の画素をそのまま拡大した物。`game_*.png` は各色を 8 の倍数へ切り捨てた絵（本体は色を 8 段きざみに落とす）。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from playercolor import PC1, PC2  # noqa: E402

CLEAR, GRASS, SNOW, BG = (231, 255, 255), (98, 128, 68), (222, 228, 236), (32, 34, 38)
FONT = next(p for p in ("/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc") if os.path.isfile(p))
NAME = {"rail": "線路", "road": "道路", "canal": "運河", "tram": "路面電車", "narrow": "狭軌", "wide": "広軌", "monorail": "モノレール"}
WAY = {"rail": ("rail", "pak256_rail"), "road": ("road", "pak256_road_city"), "canal": ("canal", "pak256_canal"), "tram": ("tram", "pak256_tram_track"),
       "narrow": ("narrow", "pak256_narrow_rail"), "wide": ("wide", "pak256_wide_rail"), "monorail": ("monorail", "pak256_monorail_track")}
NOW = {"rail": "pak256_rail_depot", "road": "pak256_road_depot", "canal": "pak256_canal_depot", "tram": "pak256_tram_depot", "narrow": "pak256_narrow_rail_depot",
       "wide": "pak256_wide_rail_depot", "monorail": "pak256_monorail_depot"}
CAR = {"rail": "rail/diesel_loco", "road": "road/bus", "canal": "water/ferry", "tram": "tram/tramcar", "narrow": "narrow/railcar", "wide": "wide/railcar", "monorail": "monorail/monorail"}
DIRS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")
END_COL = (5, 8, 7, 6)            # 行き止まりの道の列（向き 0〜3 = 南・東・北・西につながる）
OUT = ((0, 1, "s", 2), (1, 0, "e", 3), (0, -1, "n", 2), (-1, 0, "w", 3))   # 向き → 出る先の升・車両の向き・直線の道の列
RED = ((64, 0, 0), (96, 0, 0), (128, 0, 0), (192, 0, 0), (255, 0, 0), (255, 64, 64), (255, 96, 96), (255, 128, 128))
GREY = ((88, 88, 88), (107, 107, 107), (125, 125, 125), (144, 144, 144), (162, 162, 162), (181, 181, 181), (200, 200, 200), (219, 219, 219))
RECOLOR = dict(zip(PC1 + PC2, RED + GREY))
_cache = {}


def rgba(im, table=None):
    im = im.convert("RGBA")
    table = {CLEAR: (0, 0, 0, 0), **{a: b + (255,) for a, b in (table or {}).items()}}
    im.putdata([table.get(p[:3], p) if p[3] else p for p in im.get_flattened_data()])
    return im


def cell(path, col, row, size, origin):
    key = (path, col, row)
    if key not in _cache:
        im = Image.open(os.path.join(ROOT, path)).crop((col * size, row * size, (col + 1) * size, (row + 1) * size))
        _cache[key] = (rgba(im), origin)
    return _cache[key]


def way(kind, col, row=0, snow=False):
    d, n = WAY[kind]
    return cell(f"infra/{d}/{n}/{n}.png", col, row + (4 if snow else 0), 512, (256, 256))


def now(kind, layout, layer, snow=False):
    n = NOW[kind]
    return cell(f"infra/{WAY[kind][0]}/{n}/{n}.png", layout, "bf".index(layer) + (2 if snow else 0), 512, (256, 384))


def idea(key, layout, layer, snow=False):
    return cell(os.path.relpath(os.path.join(HERE, f"{key}_{'snow' if snow else 'summer'}.png"), ROOT), layout, "bf".index(layer), 256, (128, 192))


def car(name, direction):
    path = f"objects/vehicle/{name}/{name.split('/')[-1]}.png"
    size = Image.open(os.path.join(ROOT, path)).width // 8
    return cell(path, DIRS.index(direction), 0, size, (256, 320) if size == 512 else (128, 192))


def thing(path, col=0, row=0):
    return cell(path, col, row, 256, (128, 192))


class View:
    """升の座標（x = 東・y = 南。升の中心が整数）で絵を置く画面。"""

    def __init__(self, w, h, ox, oy, ground=GRASS):
        self.im, self.o = Image.new("RGBA", (w, h), ground + (255,)), (ox, oy)

    def put(self, art, x=0.0, y=0.0):
        im, (ax, ay) = art
        px, py = round(self.o[0] + (x - y) * 128 - ax), round(self.o[1] + (x + y) * 64 - ay)
        l, t = max(0, -px), max(0, -py)
        if l < im.width and t < im.height and px < self.im.width and py < self.im.height:
            self.im.alpha_composite(im.crop((l, t, im.width, im.height)), (px + l, py + t))


def shot(kind, art, layout=0, snow=False, vehicle=None, at=0.0, size=(268, 206), org=(134, 132), extra=False):
    """1 棟の絵。art(layer) が奥・手前の絵を返す。vehicle は車両の名前、at は升の中心から出口へ向かう位置（升）。extra = 出口の先の升も描く。"""
    v = View(*size, *org, SNOW if snow else GRASS)
    dx, dy, d, col = OUT[layout]
    if extra:
        v.put(way(kind, col, 0, snow), dx, dy)
    v.put(way(kind, END_COL[layout], 0, snow))
    near = layout < 2
    out = vehicle and at > 0.5
    if out and not near:                 # 奥へ出た車両は、奥の升の物なので先に描かれる
        v.put(car(vehicle, d), dx * at, dy * at)
    v.put(art("b"))
    if vehicle and not out:
        v.put(car(vehicle, d), dx * at, dy * at)
    v.put(art("f"))
    if out and near:
        v.put(car(vehicle, d), dx * at, dy * at)
    return v.im


def label(im, text, scale=1, size=16, h=26):
    im = im.convert("RGB")
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    out = Image.new("RGB", (im.width, im.height + h), BG)
    out.paste(im, (0, h))
    ImageDraw.Draw(out).text((8, (h - size) // 2 - 1), text, font=ImageFont.truetype(FONT, size), fill=(244, 244, 240))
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


def plans(kind):
    return (("今", lambda l, s: lambda k: now(kind, l, k, s)), ("案 A", lambda l, s: lambda k: idea(kind + "_a", l, k, s)), ("案 B", lambda l, s: lambda k: idea(kind + "_b", l, k, s)))


def compare():
    for kind in ("rail", "road"):
        for scale in (1, 3):
            save(grid([[label(shot(kind, f(0, s), 0, s), f"{NAME[kind]}の車庫 {t}（{'雪' if s else '夏'}）", scale, 15 if scale == 1 else 26, 24 if scale == 1 else 40) for t, f in plans(kind)]
                       for s in (False, True)]), f"compare_{kind}_{scale}x.png")


def turns():
    for kind in ("rail", "road"):
        for p in "ab":
            save(grid([[label(shot(kind, lambda k, i=i, s=s: idea(f"{kind}_{p}", i, k, s), i, s), f"案 {p.upper()} 入口が{'南東北西'[i]}（{'雪' if s else '夏'}）", 2, 18, 28) for i in range(4)]
                       for s in (False, True)]), f"turns_{kind}_{p}.png")


def vehicles():
    """列 = 今・案 A・案 B、行 = 車両の位置。升の境（0.5）を越えた車両は、出た先の升の物として、手前の口では後から、奥の口では先に描く。"""
    spots = ((0, -0.05, "南の口・中"), (0, 0.42, "南の口を出る"), (0, 0.56, "升の境を越えた所"), (0, 1.0, "南へ出た"), (1, 0.42, "東の口を出る"), (2, 0.9, "北へ出た"))
    for kind in ("rail", "road"):
        rows = []
        for i, at, text in spots:
            size, org = ((330, 236), (200, 132)) if i == 0 else ((330, 236), (130, 132)) if i == 1 else ((330, 236), (134, 158))
            rows.append([label(shot(kind, f(i, False), i, False, CAR[kind], at, size, org, True), f"{t}: {text}", 2, 18, 28) for t, f in plans(kind)])
        save(grid(rows), f"vehicles_{kind}.png")


OTHERS = (("canal", "船の修理場"), ("tram", "街なかの電車庫"), ("narrow", "木造の小さい庫"), ("wide", "大きい庫"), ("monorail", "門に吊った庫"))


def others():
    small = [[], []]
    for kind, text in OTHERS:
        a, b = (lambda k: now(kind, 0, k)), (lambda k: idea(kind, 0, k))
        small[0].append(label(shot(kind, a), f"{NAME[kind]} 今"))
        small[1].append(label(shot(kind, b), f"{NAME[kind]} 案: {text}"))
        big = (300, 216), (152, 132)
        save(grid([[label(shot(kind, a, size=big[0], org=big[1]), f"{NAME[kind]}の車庫 今", 3, 26, 40), label(shot(kind, b, size=big[0], org=big[1]), f"案（{text}）", 3, 26, 40)],
                   [label(shot(kind, b, 0, False, CAR[kind], at, (300, 256), (182, 132), True), t, 3, 26, 40) for at, t in ((-0.05, "中にいる"), (0.45, "口を出る"))]]), f"other_{kind}_3x.png")
    save(grid(small), "others_1x.png")


def inside():
    """手前の絵を外した、奥の絵だけ（中の作り込み）。"""
    rows = []
    for kind in ("rail", "road"):
        rows.append([label(shot(kind, lambda k, f=f: f(0, False)(k) if k == "b" else (Image.new("RGBA", (1, 1)), (0, 0)), 0), f"{NAME[kind]} {t}（奥の絵だけ）", 3, 26, 40) for t, f in plans(kind)])
    save(grid(rows), "inside_3x.png")


def colors():
    rows = []
    for table, text in ((None, "青 + 黄"), (RECOLOR, "赤 + 灰")):
        r = []
        for key in ("rail_a", "rail_b", "road_a", "road_b"):
            kind = key.split("_")[0]
            r.append(label(shot(kind, lambda k: (rgba(idea(key, 0, k)[0], table), (128, 192)) if table else idea(key, 0, k)), f"{NAME[kind]} 案 {key[-1].upper()}（{text}）", 2, 18, 28))
        rows.append(r)
    save(grid(rows), "colors.png")


def cut8(im):
    return im.convert("RGB").point(lambda v: v & 0xF8)


def game():
    """8 段きざみに落とした絵。"""
    rows = [[label(cut8(shot(k.split("_")[0], lambda q: idea(k, 0, q, s), 0, s)), f"{NAME[k.split('_')[0]]} 案 {k[-1].upper()}（8 段・{'雪' if s else '夏'}）", 3, 26, 40) for k in ks] for ks in (("rail_a", "rail_b"), ("road_a", "road_b")) for s in (False, True)]
    save(grid(rows), "game_ab.png")
    save(grid([[label(cut8(shot(k, lambda q: idea(k, 0, q))), f"{NAME[k]} 案（8 段）", 2, 18, 28) for k, _ in OTHERS]]), "game_others.png")


TOWN = "objects/city/town_buildings/"


def town():
    for kind in ("rail", "road"):
        for snow in (False, True):
            nx, ny, ry = 8, 5, 3
            v = View(1500, 860, 560, 170, SNOW if snow else GRASS)
            win = 1 if snow else 0
            spots = {(1, 1): "今", (3, 1): "a", (5, 1): "b"}
            for y in range(ny):
                for x in range(nx):
                    if y == ry:
                        v.put(way(kind, *((6, 3) if (x, y - 2) in spots else (3, 0)), snow), x, y)
                    elif y == 2 and (x, 1) in spots:
                        v.put(way(kind, 2, 0, snow), x, y)
                    elif (x, y) in spots:
                        v.put(way(kind, END_COL[0], 0, snow), x, y)
            b = {(0, 0): "office", (2, 0): "factory", (4, 0): "warehouse", (6, 0): "office", (7, 1): "apartment", (7, 0): "shop",
                 (0, 4): "house_small", (1, 4): "shop", (3, 4): "house_wide", (4, 4): "workshop", (6, 4): "house_small", (0, 1): "house_wide", (2, 2): "house_small", (6, 2): "workshop", (4, 2): "house_small"}
            cars = {"rail": [(5, 1.45, "s", "rail/diesel_loco"), (3, 2.0, "s", "rail/diesel_loco"), (6.0, 3, "e", "rail/passenger_coach"), (6.62, 3, "e", "rail/passenger_coach")],
                    "road": [(5, 2.0, "s", "road/bus"), (3, 2.0, "s", "road/mail_truck"), (6.0, 3, "e", "road/bus"), (1.8, 3, "w", "road/post_truck"), (1, 2.1, "s", "road/bus")]}[kind]
            for s in range(nx + ny - 1):
                for x in range(nx):
                    y = s - x
                    if not 0 <= y < ny:
                        continue
                    st = kind == "rail" and (x, y) in ((2, 3), (4, 3))
                    p = spots.get((x, y))
                    art = None
                    if p == "今":
                        art = lambda k: now(kind, 0, k, snow)
                    elif p:
                        art = lambda k: idea(f"{kind}_{p}", 0, k, snow)
                    if art:
                        v.put(art("b"), x, y)
                    if st:
                        v.put(thing("objects/station/rail_stops/train_station.png", 1, 0), x, y)
                    if (x, y) in b:
                        v.put(thing(f"{TOWN}{b[x, y]}.png", win), x, y)
                    for cx, cy, d, n in cars:
                        if (round(cx), round(cy)) == (x, y):
                            v.put(car(n, d), cx, cy)
                    if art:
                        v.put(art("f"), x, y)
                    if st:
                        v.put(thing("objects/station/rail_stops/train_station.png", 1, 1), x, y)
            im = label(v.im, f"{NAME[kind]}の車庫を街{'・駅・線路' if kind == 'rail' else '・道路'}の横に置いた絵（等倍・{'雪' if snow else '夏'}）。左から 今・案 A・案 B", 1, 20, 34)
            dr = ImageDraw.Draw(im)
            for (x, y), t in spots.items():
                px, py = 560 + (x - y) * 128, 34 + 170 + (x + y) * 64 - 118
                t = t if t == "今" else "案 " + t.upper()
                f = ImageFont.truetype(FONT, 18)
                w = dr.textlength(t, font=f)
                dr.rectangle((px - w / 2 - 6, py - 4, px + w / 2 + 6, py + 22), fill=(20, 20, 22))
                dr.text((px - w / 2, py - 1), t, font=f, fill=(255, 255, 255))
            save(im, f"town_{kind}{'_snow' if snow else ''}.png")


def icons():
    """今の道具（tools/way_icons.py）で、案の絵からアイコン（48px）を作った見本。シートは手元で組むだけで、置き場には書かない。"""
    import ami_way
    import way_icons
    found = ami_way.specs()
    r = []
    for key in ("rail_a", "rail_b", "road_a", "road_b", "canal", "tram", "narrow", "wide", "monorail"):
        kind = key.split("_")[0]
        sheet, dat = way_icons.load_thing(NOW[kind], found)
        old = way_icons.make_icon(NOW[kind], sheet, dat, found)
        for i, layer in enumerate("bf"):
            sheet.paste(CLEAR, (0, i * 512, 512, i * 512 + 512))
            im = Image.open(os.path.join(HERE, f"{key}_summer.png")).convert("RGB").crop((0, i * 256, 256, i * 256 + 256))
            sheet.paste(im, (128, i * 512 + 192))
        pair = Image.new("RGB", (104, 48), BG)
        pair.paste(old.convert("RGB"), (0, 0))
        pair.paste(way_icons.make_icon(NOW[kind], sheet, dat, found).convert("RGB"), (56, 0))
        r.append(label(pair, f"{NAME[kind]}{' 案 ' + key[-1].upper() if '_' in key else ''}: 今 → 案", 3, 17, 28))
    save(grid([r[:5], r[5:]]), "icons_3x.png")


if __name__ == "__main__":
    jobs = {f.__name__: f for f in (compare, turns, vehicles, others, inside, town, colors, game, icons)}
    for n in sys.argv[1:] or jobs:
        jobs[n]()
