"""#1330 の並べて見せる絵を作る（numpy と Pillow）。ゲームの画面ではなく、本体の組み立てをまねた絵。MIT License。

    python -X utf8 docs/records/2026-12-26_old-furniture-store-ideas/compose.py [絵の種類 ...]   種類は JOBS の名前（省くと全部）

- 見本は sheets/（render_ideas.py が書いた物）、ほかの絵（家具店・家具工場・街の建物・道・歩道・草）はリポジトリの今の絵。
- 縮小は本体と同じ区切り（tools/zoom_preview.py の rezoom）。色は、3 倍の絵のほかは、ゲームと同じ 8 段きざみ（8 の倍数へ切り捨て）。
- 夜は近似（普通の色を暗くし、光る色だけを夜の色にする。zoom_preview.py の DARK・NIGHT と同じ）。
"""
import functools
import importlib.util
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import zoom_preview as Z  # noqa: E402

_spec = importlib.util.spec_from_file_location("variety_compose", os.path.join(HERE, "..", "2026-12-24_vehicle-variety-ideas", "compose.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)
W = C.W                                   # 地面・スプライトの読み方（2026-12-22_ground-river-redraw/compose.py）
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
REL = os.path.relpath(HERE, ROOT).replace(os.sep, "/")
WOOD, CITY = "objects/industry/wood_chain", "objects/city"
BG = (52, 54, 58)

# 2x2 の産業: 名前 → (シート, front の行の始まり)
SITES = {"a": f"{REL}/sheets/old_store_a.png", "b": f"{REL}/sheets/old_store_b.png",
         "now": f"{WOOD}/furniture_store.png", "factory": f"{WOOD}/furniture_factory.png"}
LABEL = {"a": "案 A（れんがの通り店）", "b": "案 B（木の店と作業場）", "now": "今の家具店（1940 年から）", "factory": "今の家具工場"}


@functools.lru_cache(maxsize=None)
def sheet(path):
    """シートを RGBA の配列にする（透明色は α 0）"""
    v = np.asarray(Image.open(os.path.join(ROOT, path)).convert("RGBA")).copy()
    v[(v[..., :3] == (231, 255, 255)).all(-1), 3] = 0
    return v


def cut(path, col, row, size=256):
    return sheet(path)[row * size:(row + 1) * size, col * size:(col + 1) * size]


def site_cells(key, snow):
    """[(tx, ty, back, front)]"""
    return [(x, y, cut(SITES[key], x, 2 * snow + y), cut(SITES[key], x, 4 + 2 * snow + y)) for y in range(2) for x in range(2)]


def recolor(im, night, lights=True):
    """lights=False は地面と道（W.sprite が色を丸めるので、光る色にたまたま当たる）"""
    out = im.copy()
    rgb = im[..., :3].astype(int)
    code = rgb[..., 0] << 16 | rgb[..., 1] << 8 | rgb[..., 2]
    out[..., :3] = (rgb & 0xF8) * (Z.DARK if night else (1, 1, 1))
    if night and lights:
        for k, c in Z.NIGHT.items():
            out[code == (k[0] << 16 | k[1] << 8 | k[2]), :3] = c
    return out


class Scene:
    """升 (x, y) に絵を置く。x = 画面の右下、y = 左下"""

    def __init__(self, snow=0):
        self.snow, self.floor, self.things = snow, [], []

    def grass(self, x0, x1, y0, y1):
        g = W.ground("new", "arctic" if self.snow else "temperate")
        self.floor += [(-99, g, x, y, 0) for x in range(x0, x1) for y in range(y0, y1)]

    def road(self, x, y, ribi):
        path = "road/pak256_road_city"
        self.floor.append((x + y, W.sprite("objects/gui/sidewalk.png", 0, self.snow), x, y, 0))
        ways = C.way(path)
        col, row = ways[("image", ribi, self.snow if ("image", ribi, self.snow) in ways else 0)]
        self.floor.append((x + y + 0.1, W.sprite(f"infra/{path}/pak256_road_city.png", col, row, 512), x, y, -128))

    def site(self, key, x, y):
        self.things += [(x + tx + y + ty, im, x + tx, y + ty, 0) for tx, ty, b, f in site_cells(key, self.snow) for im in (b, f)]

    def house(self, name, x, y):
        p = f"{CITY}/town_buildings/{name}.png"
        self.things += [(x + y, cut(p, self.snow, r), x, y, 0) for r in (0, sheet(p).shape[0] // 512)]     # 上の半分が back、下の半分が front（向きの多い物は配置 0）

    def row_shops(self, x, y):
        """店の列（3x1、正面が左下）。シートの行 = 夏・雪の back、その 4 行下が front。列 = タイル"""
        p = f"{CITY}/town_blocks/row_shops.png"
        self.things += [(x + i + y, cut(p, i, r + self.snow), x + i, y, 0) for i in range(3) for r in (0, 4)]

    def image(self, box, num=1, den=1, night=False):
        """box = (左, 上, 右, 下)（等倍の画面の座標。升 (0, 0) の菱形の中心が (0, 0)）"""
        w, h = (box[2] - box[0]) * num // den, (box[3] - box[1]) * num // den
        out = np.zeros((h, w, 3), np.float32)
        out[:] = BG
        order = sorted(self.floor, key=lambda q: q[0]) + sorted(self.things, key=lambda q: q[0])
        cache = {}
        flat = {id(q[1]) for q in self.floor}
        for _, im, x, y, d in order:
            sx, sy = ((x - y) * 128 - 128 + d - box[0]) * num // den, ((x + y) * 64 - 192 + d // 2 - box[1]) * num // den
            if id(im) not in cache:
                q = im
                if den > 1:
                    q = np.zeros((im.shape[0], im.shape[1], 4), np.uint8)
                    for (u, v), c in Z.rezoom(Image.fromarray(im), num, den, (d, d // 2)).items():
                        if 0 <= u < q.shape[1] and 0 <= v < q.shape[0]:
                            q[v, u] = c
                cache[id(im)] = recolor(q, night, id(im) not in flat)
            q = cache[id(im)]
            a, b = max(0, -sx), max(0, -sy)
            q = q[b:max(b, min(q.shape[0], h - sy)), a:max(a, min(q.shape[1], w - sx))]
            if q.size:
                part = out[sy + b:sy + b + q.shape[0], sx + a:sx + a + q.shape[1]]
                al = q[..., 3:].astype(np.float32) / 255
                part[:] = part * (1 - al) + q[..., :3] * al
        return Image.fromarray(out.astype(np.uint8))


def alone(key, snow=0, night=False, num=1, den=1, pad=10):
    """1 つの敷地を草の上に置いた絵"""
    s = Scene(snow)
    s.grass(-2, 4, -2, 4)
    s.site(key, 0, 0)
    return s.image((-256 - pad, -150, 256 + pad, 192 + pad), num, den, night)


def label(img, text, size=17):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, size)
    b = d.textbbox((0, 0), text, font=f)
    d.rectangle((0, 0, b[2] + 14, b[3] + 9), fill=(24, 24, 26))
    d.text((7, 4), text, font=f, fill=(240, 240, 236))
    return img


def grid(rows, gap=6):
    w = max(sum(i.width + gap for i in r) - gap for r in rows)
    h = sum(max(i.height for i in r) + gap for r in rows) - gap
    out = Image.new("RGB", (w, h), BG)
    y = 0
    for r in rows:
        x = 0
        for i in r:
            out.paste(i, (x, y))
            x += i.width + gap
        y += max(i.height for i in r) + gap
    return out


def save(img, name, photo=True):
    """photo: JPEG（品質 90・色の間引きなし。docs/layout.md の「記録の画像」）"""
    assert img.width <= 1600, (name, img.size)
    path = os.path.join(HERE, name + (".jpg" if photo else ".png"))
    img.save(path, **({"quality": 90, "subsampling": 0, "optimize": True} if photo else {"optimize": True}))
    print(f"{os.path.basename(path)} {img.size} {os.path.getsize(path) // 1024}KiB", flush=True)


def one(key, snow=0):
    """等倍（昼と夜）と、3 倍の昼・夜"""
    tail = "_snow" if snow else ""
    save(grid([[label(alone(key, snow, n), t) for n, t in ((False, "昼"), (True, "夜（近似）"))]]), f"{key}{tail}_1x", False)
    for n in (False,) if snow else (False, True):          # 雪の夜は等倍だけ（記録の画像の量を抑える）
        i = alone(key, snow, n, pad=4)
        save(i.resize((i.width * 3, i.height * 3), Image.NEAREST), f"{key}{tail}{'_night' if n else ''}_3x")


def lineup():
    order = ("a", "b", "now", "factory")
    pics = [label(alone(k), LABEL[k]) for k in order]
    save(grid([pics[:2], pics[2:]]), "lineup_1x")
    save(grid([[alone(k, 0, n, 1, d) for k in order] for d, n in ((2, False), (4, False), (2, True), (4, True))]), "lineup_small")


def town(key, snow=0, night=False, num=1, den=1):
    """左から、軒を連ねる商店・見本・縦の道・店と小さな家。奥にれんがのオフィス、手前に道と家"""
    s = Scene(snow)
    s.grass(-6, 14, -6, 14)
    for x in range(-5, 12):
        s.road(x, 3, "ew" if x != 5 else "nsew")
    for y in range(-5, 9):
        if y != 3:
            s.road(5, y, "ns")
    s.row_shops(0, 2)
    s.site(key, 3, 1)
    for n, x, y in (("house_small", 0, 1), ("row_house", 1, 1), ("house_wide", 2, 1), ("office_brick", 3, 0), ("store", 4, 0), ("office_brick", 6, 0), ("shop", 6, 1), ("house_small", 6, 2),
                    ("house_small", 0, 4), ("shop", 1, 4), ("house_wide", 2, 4), ("house_small", 3, 4), ("shop", 4, 4), ("house_wide", 7, 4),
                    ("house_small", 7, 2), ("house_wide", 7, 1), ("house_small", 1, 0), ("house_small", -1, 2), ("house_wide", -1, 1)):
        s.house(n, x, y)
    return s.image((-500, -30, 780, 640), num, den, night)


def towns():
    for k in "ab":
        save(town(k), f"town_{k}")
    save(town("a", night=True), "town_a_night")
    save(town("a", snow=1), "town_a_snow")
    save(grid([[label(town(k, num=1, den=2), LABEL[k]) for k in "ab"]]), "town_half")


JOBS = {"a": lambda: one("a"), "a_snow": lambda: one("a", 1), "b": lambda: one("b"), "b_snow": lambda: one("b", 1), "lineup": lineup, "town": towns}

if __name__ == "__main__":
    for name in sys.argv[1:] or JOBS:
        JOBS[name]()
