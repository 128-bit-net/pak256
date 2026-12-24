"""#1074 の比べる絵を作る（numpy と Pillow）。ゲームの画面ではなく、本体の組み立てをまねた絵。MIT License。

    python -X utf8 docs/records/2026-12-24_vehicle-variety-ideas/compose.py [絵の種類 ...]   種類は JOBS の名前（省くと全部）

- 色はどの絵も、ゲームと同じ 8 段きざみ（各色を 8 の倍数へ切り捨て）。会社の色は最初の会社の青。
- 曲がり: 本体は車両ごとに「升の辺の真ん中」を結ぶ折れ線の上を走らせ、向きの絵を辺で切り替え、2 両目以降の基準点を前の車両の `length` 後ろに置く
  （本家のソースの vehicle/vehicle_base.cc と、今の気動車の曲がりの画面 site/public/spec/rail-curve.png と同じ形になることを見た）。
  手前と奥の順は、基準点の升の並びで決める近似。
- 夜: 普通の色に 0.75^n（青は 0.83^n）を掛け、光る色だけを夜の色にする（docs/blender-art.md・AMI の pak-image-color.md の式。n = 3）。
地面・道・建物・今の車両は main の絵。地面の組み立ては 2026-12-22_ground-river-redraw/compose.py の部品を読んで使う。
"""
import functools
import importlib.util
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vehicles as V  # noqa: E402
import zoom_preview  # noqa: E402


def module(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, *path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


W = module("ground_compose", "docs", "records", "2026-12-22_ground-river-redraw", "compose.py")
DIRS = V.DIRECTIONS
DARK, GRASS, SNOW = (24, 24, 26), (80, 112, 48), (224, 232, 240)
NIGHT = {0x57656F: (0xD3, 0xC3, 0x80), 0x4D4D4D: (0xD3, 0xC3, 0x80), 0xC9C9C9: (0xC9, 0xC9, 0xC9), 0xFF211D: (0xFF, 0x21, 0x1D)}

# 案の車両: 名前 → (シート, セル, length)。今の車両は (objects/vehicle からの道, セル, length, 行)
IDEAS = {
    "bus_f": ("articulated_bus_front", 256, 8), "bus_r": ("articulated_bus_rear", 256, 6),
    "tram_f": ("lowfloor_tram_front", 256, 5), "tram_m": ("lowfloor_tram_middle", 256, 3), "tram_r": ("lowfloor_tram_rear", 256, 5),
    "emu_f": ("express_emu_lead", 512, 15), "emu_m": ("express_emu_middle", 512, 15), "emu_r": ("express_emu_tail", 512, 15),
    "emu20_f": ("express_emu_lead20", 512, 12), "emu20_m": ("express_emu_middle20", 512, 12), "emu20_r": ("express_emu_tail20", 512, 12),
}
for _c in "ab":
    for _r in ("coal", "coalfull", "log", "logfull", "furniture", "furniturefull"):
        IDEAS[f"{_c}-{_r}"] = (f"trucks_1960_{_c}-{_r}", 256, 8)
NOW = {
    "coal": ("road/coal_truck/coal_truck", 256, 8, 0), "coalfull": ("road/coal_truck/coal_truck", 256, 8, 1),
    "log": ("road/log_truck/log_truck", 256, 8, 0), "logfull": ("road/log_truck/log_truck", 256, 8, 1),
    "furniture": ("road/furniture_truck/furniture_truck", 256, 8, 0), "furniturefull": ("road/furniture_truck/furniture_truck", 256, 8, 1),
    "city_bus": ("road/city_bus/city_bus", 256, 9, 0), "city_tram": ("tram/city_tram/city_tram", 256, 7, 0),
    "emu_2": ("rail/emu_2/emu_2", 512, 12, 0), "emu_trailer_2": ("rail/emu_trailer_2/emu_trailer_2", 512, 12, 0),
}
BUS, TRAM = ("bus_f", "bus_r"), ("tram_f", "tram_m", "tram_r")
EMU, EMU20 = ("emu_f", "emu_m", "emu_m", "emu_r"), ("emu20_f", "emu20_m", "emu20_m", "emu20_r")


@functools.lru_cache(maxsize=None)
def cell(name, d):
    """(RGBA の配列, 中心からのずれ)。α は 0 か 255"""
    if name in IDEAS:
        f, size, _ = IDEAS[name]
        path, row = os.path.join(HERE, f + ".png"), 0
    else:
        f, size, _, row = NOW[name]
        path = os.path.join(ROOT, "objects", "vehicle", f + ".png")
    i = DIRS.index(d)
    return np.asarray(Image.open(path).convert("RGBA").crop((i * size, row * size, (i + 1) * size, (row + 1) * size))).copy()


def length(name):
    return (IDEAS.get(name) or NOW[name])[2]


def darken(rgb, n=3):
    v = rgb.astype(np.float64)
    v[..., :2] *= 0.75 ** n
    v[..., 2] *= 0.83 ** n
    return v.astype(np.uint8)


def night_cell(im, n=3):
    """車両のセルを夜の色にする（光る色はそのまま明るい）"""
    code = im[..., 0].astype(int) << 16 | im[..., 1].astype(int) << 8 | im[..., 2]
    out = im.copy()
    out[..., :3] = darken(im[..., :3] & 0xF8, n)
    for k, c in NIGHT.items():
        out[code == k, :3] = c
    return out


@functools.lru_cache(maxsize=None)
def way(path):
    """dat の絵の引き方 {(鍵, 季節): (列, 行)}"""
    base = os.path.join(ROOT, "infra", path, os.path.basename(path))
    out = {}
    with open(base + ".dat", encoding="utf-8") as f:
        for line in f:
            m = re.match(r"(\w+)\[([\w-]+)\](?:\[(\d)\])?=\w+\.(\d+)\.(\d+)", line)
            if m:
                out[(m[1], m[2], int(m[3] or 0))] = (int(m[5]), int(m[4]))
    return out


ROAD, INTER, RAIL, TRACK = "road/pak256_road_city", "road/pak256_road_inter", "rail/pak256_rail", "tram/pak256_tram_track"
CAT_RAIL, CAT_TRAM = "rail/pak256_rail_catenary", "tram/pak256_tram_catenary"


class Scene:
    """升に物を置く。x = 画面の右下、y = 左下（升の真ん中が整数）"""

    def __init__(self, w, h, ox, oy, snow=False, night=False):
        self.c, self.snow, self.night = W.Canvas(w, h, ox, oy), snow, night
        self.back, self.things, self.front = [], [], []
        self.w, self.h, self.ox, self.oy = w, h, ox, oy

    def fill(self):
        g = W.ground("new", "arctic" if self.snow else "temperate")
        r = range(-16, 20)
        for i in r:
            for j in r:
                x, y = self.ox + (i - j) * 128, self.oy + (i + j) * 64
                if -200 < x < self.w + 200 and -200 < y < self.h + 200:
                    self.c.put(g, i, j)

    def way(self, path, ribi, x, y, key="image", layer=None):
        col, row = way(path)[(key, ribi, 1 if self.snow and (key, ribi, 1) in way(path) else 0)]
        im = W.sprite(f"infra/{path}/{os.path.basename(path)}.png", col, row, 512)
        (self.back if layer is None else layer).append((x + y, im, x, y, -128, -64))

    def wire(self, path, ribi, x, y):
        for key, layer in (("back", self.back), ("front", self.front)):
            k = key + "image"
            if (k, ribi, 0) in way(path):
                self.way(path, ribi, x, y, k, layer)

    def add(self, im, x, y, order=None, dx=0, dy=0):
        self.things.append((x + y if order is None else order, im, x, y, dx, dy))

    def vehicle(self, name, d, x, y, order=0.0):
        im = cell(name, d)
        if self.night:
            im = night_cell(im)
        k = -128 if im.shape[0] == 512 else 0
        self.add(im, x, y, math.floor(x + 0.5) + math.floor(y + 0.5) + order, k, k)

    def convoy(self, names, path, s):
        """path = [(x, y), ...] の折れ線（升の辺の真ん中）の、先頭の基準点を s（升。長さの単位）に置いて、連結した車両を並べる"""
        at = []
        for k, n in enumerate(names):
            x, y, d = along(path, s)
            at.append((x, y, d))
            self.vehicle(n, d, x, y, -0.001 * k * (1 if V.HEADING[d][0] + V.HEADING[d][1] >= -1e-6 else -1))
            s -= length(n) / 16
        return at

    def image(self):
        for group in (self.back,):
            for _, im, x, y, dx, dy in sorted(group, key=lambda q: q[0]):
                self.c.put(im, x, y, dx=dx, dy=dy)
        if self.night:
            self.c.im[:] = darken(self.c.im)
        for _, im, x, y, dx, dy in sorted(self.things, key=lambda q: q[0]):
            self.c.put(im, x, y, dx=dx, dy=dy)
        for _, im, x, y, dx, dy in sorted(self.front, key=lambda q: q[0]):
            if self.night:
                im = im.copy()
                im[..., :3] = darken(im[..., :3])
            self.c.put(im, x, y, dx=dx, dy=dy)
        return Image.fromarray(self.c.im).point(lambda v: v & 248)


KEY = {(1, 0): "e", (-1, 0): "w", (0, 1): "s", (0, -1): "n", (1, 1): "se", (-1, -1): "nw", (1, -1): "ne", (-1, 1): "sw"}


def along(path, s):
    """折れ線の始めから s（升）の点と、そこの向き"""
    for (xa, ya), (xb, yb) in zip(path, path[1:]):
        n = math.hypot(xb - xa, yb - ya)
        if s <= n or (xb, yb) == path[-1]:
            t = s / n
            sg = tuple(0 if abs(v) < 1e-6 else (1 if v > 0 else -1) for v in (xb - xa, yb - ya))
            return xa + (xb - xa) * t, ya + (yb - ya) * t, KEY[sg]
        s -= n


def font(size):
    return ImageFont.truetype(W.FONT, size)


def text(img, xy, s, size=15, anchor="la", fill=(240, 240, 240)):
    ImageDraw.Draw(img).text(xy, s, font=font(size), fill=fill, anchor=anchor)


def save(img, name):
    W_ = img.convert("RGB")
    (W.indexed(W_) if W_.getcolors(256) else W_).save(os.path.join(HERE, name + ".png"), optimize=True)
    print(name, img.size, flush=True)


def trim(im):
    a = im[..., 3] > 0
    ys, xs = np.where(a.any(1))[0], np.where(a.any(0))[0]
    return xs[0], ys[0], xs[-1] + 1, ys[-1] + 1


def joined(names, d, pad=8, bg=GRASS, night=False):
    """直線でつないだ姿だけを、無地の上に置いた絵（8 段きざみ）と外接の大きさ"""
    size = 1400
    out = np.zeros((size, size, 4), np.uint8)
    hx, hy = V.HEADING[d]
    items, back = [], 0.0
    for k, n in enumerate(names):
        x, y = -hx * back / 16, -hy * back / 16
        items.append((x + y, k, n, x, y))
        back += length(n)
    for _, _, n, x, y in sorted(items):
        im = cell(n, d)
        im = night_cell(im) if night else im
        h = im.shape[0]
        ax, ay = size // 2 + round((x - y) * 128) - h // 2, size // 2 + round((x + y) * 64) - (192 if h == 256 else 320)
        m = im[..., 3] > 0
        out[ay:ay + h, ax:ax + h][m] = im[m]
    x0, y0, x1, y1 = trim(out)
    im = out[y0 - pad:y1 + pad, x0 - pad:x1 + pad]
    rgb = im[..., :3].copy()
    rgb[im[..., 3] == 0] = darken(np.array(bg, np.uint8)) if night else bg
    return Image.fromarray(rgb & 0xF8), (x1 - x0, y1 - y0)


def scale(im, k):
    return im.resize((im.width * k, im.height * k), 0)


def table(rows, name, head=None, gap=6, left=110):
    """rows = [(題, [絵, ...])] を表に並べる"""
    n = max(len(r) for _, r in rows)
    ws = [max([r[i].width for _, r in rows if i < len(r)] + [80 if head else 0]) for i in range(n)]
    hs = [max(i.height for i in r) for _, r in rows]
    top = 24 if head else 0
    out = Image.new("RGB", (left + sum(ws) + gap * (n - 1), top + sum(hs) + gap * (len(rows) - 1)), DARK)
    y = top
    for (t, r), h in zip(rows, hs):
        for q, line in enumerate(t.split("\n")):
            text(out, (8, y + 8 + q * 20), line)
        x = left
        for i, im in enumerate(r):
            out.paste(im, (x + (ws[i] - im.width) // 2, y + (h - im.height) // 2))
            x += ws[i] + gap
        y += h + gap
    if head:
        x = left
        for i, t in enumerate(head):
            text(out, (x + ws[i] // 2, 4), t, 15, "ma")
            x += ws[i] + gap
    save(out, name)


# ---------------------------------------------------------------- 案ごとの絵

SETS = {"bus": (BUS, "連節バス"), "tram": (TRAM, "低床の路面電車"), "emu": (EMU[:1] + EMU[2:], "高速の電車")}
LOADS = (("coal", "石炭"), ("log", "木材"), ("furniture", "家具"))


def kind_table(key, k, night=False):
    """斜め（e）と真横（sw）の、夏の草と雪の上"""
    names, title = SETS[key]
    head = ["斜め（e）", "真横（sw）"]
    rows = [("夏", [scale(joined(names, d, 6, GRASS)[0], k) for d in ("e", "sw")]), ("雪", [scale(joined(names, d, 6, SNOW)[0], k) for d in ("e", "sw")])]
    table(rows, f"{key}_{k}x", [f"{h}　{title}　" + ("等倍" if k == 1 else f"{k} 倍") if k > 1 else h for h in head], left=50)


def job_kinds():
    for key in SETS:
        for k in (1, 3):
            if key == "emu" and k == 3:   # 長いので、前の 2 両だけを上下に並べる
                out = []
                for n, t in ((("emu_f", "emu_m"), "先頭車 + 中間車"), (("emu_m", "emu_r"), "中間車 + 後ろの先頭車")):
                    for d, u in (("e", "斜め（e）"), ("sw", "真横（sw）")):
                        out.append((f"{u}\n{t}", n, d))
                for d, u in (("e", "斜め（e）"), ("sw", "真横（sw）")):
                    rows = [(f"{s}\n{t}", [scale(joined(n, d, 6, bg)[0], 3)]) for n, t in ((("emu_f", "emu_m"), "前の 2 両"), (("emu_m", "emu_r"), "後ろの 2 両"))
                            for s, bg in (("夏", GRASS), ("雪", SNOW))]
                    table(rows, f"emu_3x_{d}", [f"{u}　3 倍"], left=90)
            else:
                kind_table(key, k)


def job_trucks():
    for k in (1, 3):
        for cab in ("ab" if k == 3 else ("ab",)):
            rows = []
            for r, t in LOADS:
                for c in cab:
                    for bg, s in ((GRASS, "夏"), (SNOW, "雪")):
                        rows.append((f"{t}\n{c.upper()}・{s}", [scale(joined((f"{c}-{r}{f}",), d, 5, bg)[0], k) for d in ("e", "sw") for f in ("", "full")]))
            table(rows, f"trucks_{cab if k == 3 else ''}{'_' if k == 3 else ''}{k}x", ["斜め 空", "斜め 満載", "真横 空", "真横 満載"], left=80)


def job_compare():
    """今の同じ種類の車両と、同じ向き・同じ倍率で並べる（2 倍）"""
    sizes = []

    def row(t, names, k=2):
        r = []
        for d in ("e", "sw", "se"):
            im, wh = joined(names, d, 5, (104, 104, 104))
            sizes.append((t.replace("\n", " "), d, wh))
            r.append(scale(im, k))
        return t, r
    head = ["斜め（e）", "真横（sw）", "正面（se）"]
    for f, t in (("full", "満載"), ("", "空")):
        rows = []
        for r, u in LOADS:
            rows += [row(f"今 {u}\n（{t}）", (r + f,)), row(f"案 A\n{u}", (f"a-{r}{f}",)), row(f"案 B\n{u}", (f"b-{r}{f}",))]
        if f:
            table(rows, "compare_trucks", head)
    table([row("今\n路線バス", ("city_bus",)), row("案\n連節バス", BUS)], "compare_bus", head)
    table([row("今\n市電", ("city_tram",)), row("案\n低床", TRAM)], "compare_tram", head)
    table([row("今\n電車 2 形", ("emu_2", "emu_trailer_2"), 1), row("案\n25m", ("emu_f", "emu_m"), 1), row("案\n20m", ("emu20_f", "emu20_m"), 1)], "compare_emu", head)
    for t, d, wh in sizes:
        print(f"{t} {d}: {wh[0]}x{wh[1]}")


def job_night():
    """昼と夜（灯りの色を入れる場所）。前から見た向き e と、後ろの見える向き w"""
    items = (("トラック\n（A 石炭）", ("a-coalfull",), 3), ("トラック\n（B 家具）", ("b-furniturefull",), 3), ("連節バス", BUS, 3), ("低床の\n路面電車", TRAM, 3),
             ("高速の\n電車", ("emu_f",), 2), ("高速の\n電車（後ろ）", ("emu_r",), 2))
    for part, its in (("road", items[:3]), ("rail", items[3:])):
        table([(t, [scale(joined(n, d, 5, (56, 56, 60), night=q)[0], k) for d in ("e", "w") for q in (False, True)]) for t, n, k in its],
              f"night_{part}", ["前（e）昼", "前（e）夜", "後ろ（w）昼", "後ろ（w）夜"])


def job_zoom():
    """本体の縮小表示の下見（tools/zoom_preview.py と同じ切り捨て）。車両 1 つずつ、斜め（e）。どの倍率も同じ大きさに広げる"""
    rows = []
    steps = ((3, 4), (1, 2), (1, 4))
    for t, n in (("トラック A\n石炭", "a-coalfull"), ("トラック B\n家具", "b-furniturefull"), ("連節バス\n前", "bus_f"), ("路面電車\n前", "tram_f"), ("高速の電車\n先頭車", "emu_f")):
        im = Image.fromarray(cell(n, "e"))
        x0, y0, x1, y1 = im.getchannel("A").getbbox()
        off = (-128, -128) if im.width == 512 else (0, 0)
        r = []
        for night in (False, True):
            for a, b in steps:
                v = zoom_preview.view(im, None, a, b, night, off)
                v = v.crop((x0 * a // b - 3, y0 * a // b - 3, x1 * a // b + 5, y1 * a // b + 5))
                r.append(v.resize((v.width * 2 * b // a, v.height * 2 * b // a), 0) if im.width == 256 else v.resize((v.width * b // a, v.height * b // a), 0))
        rows.append((t, r))
    table(rows, "zoom", [f"{q} {a}/{b}" for q in ("昼", "夜") for a, b in steps])


def job_dirs():
    for key, (names, _) in SETS.items():
        rows = []
        for n in dict.fromkeys(names):
            rows.append(({"f": "前", "m": "中間", "r": "後ろ"}[n[-1]], [joined((n,), d, 4, (104, 104, 104))[0] for d in DIRS]))
        table(rows, f"dirs_{key}", list(DIRS), left=50)
    rows = [(f"{c.upper()} {u}\n{'満載' if f else '空'}", [joined((f"{c}-{r}{f}",), d, 4, (104, 104, 104))[0] for d in DIRS]) for c in "ab" for r, u in LOADS for f in ("", "full")]
    table(rows, "dirs_trucks", list(DIRS), left=80)


# ---------------------------------------------------------------- 曲がり

def curve(names, base, wire, s, kind, size, origin, snow=False, over=None):
    """kind "ne": 右上（n）→ 右（ne）→ 右下（e）。kind "se": 右下（e）→ 下（se）→ 左下（s）"""
    sc = Scene(*size, *origin, snow)
    sc.fill()
    if kind == "ne":
        tiles = [("ns", 0, y) for y in range(1, 6)] + [("se", 0, 0)] + [("ew", x, 0) for x in range(1, 6)]
        path = [(0, 5.5), (0, 0.5), (0.5, 0), (5.5, 0)]
        at = 5.0
    else:
        tiles = [("ew", x, 0) for x in range(-5, 0)] + [("sw", 0, 0)] + [("ns", 0, y) for y in range(1, 6)]
        path = [(-5.5, 0), (-0.5, 0), (0, 0.5), (0, 5.5)]
        at = 5.0
    for r, x, y in tiles:
        for b in ([base] if over is None else [base, over]):
            sc.way(b, r, x, y)
        if wire:
            sc.wire(wire, r, x, y)
    sc.convoy(names, path, at + s)
    return sc.image()


def job_curve():
    """曲がりの角に入ってから出るまでの 4 つの瞬間。s は、先頭の基準点が曲がりの升に入ってから進んだ長さ（単位 = 1/16 升）"""
    for name, names, base, over, wire, steps, size, origins, k in (
            ("curve_bus", BUS, ROAD, None, None, (1, 4, 8, 12), (310, 210), ((140, 50), (190, 45)), 2),
            ("curve_tram", TRAM, ROAD, TRACK, CAT_TRAM, (1, 4, 8, 12), (310, 210), ((140, 50), (190, 45)), 2),
            ("curve_emu", EMU, RAIL, None, CAT_RAIL, (1, 8, 15, 27), (600, 400), ((290, 110), (330, 130)), 1),
            ("curve_emu20", EMU20, RAIL, None, CAT_RAIL, (1, 8, 15, 27), (600, 400), ((290, 110), (330, 130)), 1)):
        rows = []
        for kind, o, t in (("ne", origins[0], "右上から\n右下へ"), ("se", origins[1], "右下から\n左下へ")):
            rows.append((t, [scale(curve(names, base, wire, s / 16, kind, size, o, over=over), k) for s in steps]))
        table(rows, name, [f"曲がりに入って {s} 単位" for s in steps], left=90)
    openings()


def openings():
    """つなぎ目の開き: 前の車体の後ろの端の真ん中と、後ろの車体の前の端の真ん中の、画面の距離（px）の最大と、曲がりの間の平均。
    2 つの曲がり（右上 → 右下・右下 → 左下）で見る。「真ん中」は、もし車体の真ん中を基準点に置いたら（今の決まりと違う）の比べ"""
    paths = ([(0, 9.5), (0, 0.5), (0.5, 0), (9.5, 0)], [(-9.5, 0), (-0.5, 0), (0, 0.5), (0, 9.5)])
    for t, names in (("連節バス 8 + 6", (8, 6)), ("連節バス 7 + 7（比べ）", (7, 7)), ("連節バス 7 + 7・真ん中（比べ）", (7, 7)), ("低床 5 + 3 + 5", (5, 3, 5)), ("低床 6 + 4 + 6（比べ）", (6, 4, 6)), ("高速の電車 15", (15, 15)),
                     ("高速の電車 12・今の電車", (12, 12)), ("今の市電 7 の 2 両", (7, 7))):
        out = []
        for a in range(len(names) - 1):
            ds = []
            for path in paths:
                for q in range(0, 16 * 40):
                    s = 9.0 + q / 160
                    x, y, d = along(path, s)
                    h = V.HEADING[d]
                    fx, fy, e = along(path, s - names[a] / 16)
                    ahead = names[a] / 32 if "真ん中" in t else 0.0     # 基準点より前に出る長さ
                    rx, ry = x - h[0] * (names[a] / 16 - ahead), y - h[1] * (names[a] / 16 - ahead)
                    fx, fy = fx + V.HEADING[e][0] * ahead, fy + V.HEADING[e][1] * ahead
                    # 道路の車両は、向きごとの車線のずれ（絵の中）も違う
                    lx, ly = [p - q for p, q in zip(V.lane_offset_px(d), V.lane_offset_px(e))] if "バス" in t else (0, 0)
                    ds.append(math.hypot((rx - fx - ry + fy) * 128 + lx, (rx - fx + ry - fy) * 64 + ly))
            hit = [v for v in ds if v > 0.5]
            out.append(f"最大 {max(ds):.0f}px、開いている間の平均 {sum(hit) / len(hit):.0f}px、開いて走る長さ {len(hit) / 20:.0f} 単位")
        print(t, " / ".join(out))


# ---------------------------------------------------------------- 街と線路に置いた絵（等倍）

def street(snow, night=False):
    sc = Scene(1400, 700, 720, 30, snow, night)
    s = 1 if snow else 0
    sc.fill()
    for i in range(-9, 14):
        for j in (2, 5):
            sc.back.append((i + j - 0.5, W.sprite("objects/gui/sidewalk.png", 0, s), i, j, 0, 0))
            sc.way(ROAD, "ew", i, j)
        sc.way(TRACK, "ew", i, 5)
        sc.wire(CAT_TRAM, "ew", i, 5)
    houses = {(-2, 1): "office", (-1, 1): "shop", (0, 1): "house_wide", (1, 1): "warehouse", (2, 1): "store", (3, 1): "apartment", (4, 1): "row_house", (5, 1): "workshop", (6, 1): "house_small",
              (-1, 4): "house_small", (0, 4): "house_wide", (2, 4): "shop", (3, 4): "house_small", (5, 4): "row_house", (7, 4): "house_wide",
              (1, 6): "house_small", (2, 6): "row_house", (4, 6): "house_wide", (0, 6): "shop"}
    for (i, j), n in houses.items():
        im = W.sprite(f"objects/city/town_buildings/{n}.png", s, 0)
        if night:
            im = im.copy()
            im[..., :3] = darken(im[..., :3])
        sc.add(im, i, j)
    for n, d, x in (("a-coalfull", "e", 0.15), ("coalfull", "e", 1.05), ("a-logfull", "e", 2.0), ("b-furniturefull", "e", 2.95), ("a-furniturefull", "e", 3.9), ("a-log", "e", 4.8),
                    ("b-logfull", "w", -0.7), ("city_bus", "w", 0.35), ("b-coal", "w", 4.4)):
        sc.vehicle(n, d, x, 2)
    sc.convoy(BUS, [(9.5, 2), (-9.5, 2)], 9.5 - 1.7)
    sc.convoy(TRAM, [(-9.5, 5), (13.5, 5)], 9.5 + 1.7)
    sc.vehicle("city_tram", "e", 3.0, 5)
    im = sc.image()
    W.label(im, (12, 10), f"街に置いた絵（等倍）　{'雪' if snow else '夏'}", 18)
    return im


def railway(snow):
    sc = Scene(1400, 620, 500, 30, snow)
    s = 1 if snow else 0
    sc.fill()
    for i in range(-9, 14):
        for j in (2, 3, 4):
            sc.way(RAIL, "ew", i, j)
            sc.wire(CAT_RAIL, "ew", i, j)
    for (i, j), n in {(-1, 0): "house_small", (0, 0): "warehouse", (1, 0): "house_wide", (3, 0): "row_house", (4, 0): "shop", (5, 0): "house_small", (0, 6): "house_wide", (2, 6): "house_small"}.items():
        sc.add(W.sprite(f"objects/city/town_buildings/{n}.png", s, 0), i, j)
    for k, (i, j) in enumerate(((2, 0), (6, 0), (-2, 1), (1, 6), (3, 6), (0, 1), (3, 1), (5, 1))):
        for m, (dx, dy) in enumerate(((-52, 4), (40, -12), (6, 26))):
            sc.add(W.sprite(f"objects/scenery/trees/{('zelkova', 'birch', 'spruce')[(k + m) % 3]}.png", 4 - (k + m) % 2, 4 * s), i, j, i + j + dy / 64, dx, dy)
    sc.convoy(EMU, [(-9.5, 3), (13.5, 3)], 9.5 + 3.6)
    sc.convoy(("emu_2", "emu_trailer_2", "emu_trailer_2", "emu_2"), [(13.5, 2), (-9.5, 2)], 13.5 - 1.2)
    sc.convoy(EMU20, [(-9.5, 4), (13.5, 4)], 9.5 + 2.4)
    im = sc.image()
    W.label(im, (12, 10), f"線路に置いた絵（等倍。奥 = 今の電車 2 形、真ん中 = 案 25m、手前 = 案 20m）　{'雪' if snow else '夏'}", 18)
    return im


def job_scenes():
    for snow in (False, True):
        t = "snow" if snow else "summer"
        save(street(snow), f"street_{t}")
        save(railway(snow), f"railway_{t}")


JOBS = {"kinds": job_kinds, "trucks": job_trucks, "compare": job_compare, "night": job_night, "zoom": job_zoom, "dirs": job_dirs, "curve": job_curve, "scenes": job_scenes}

if __name__ == "__main__":
    for _n in sys.argv[1:] or JOBS:
        JOBS[_n]()
