"""石畳の案（#1329）の、並べて見せる絵を作る（numpy と Pillow）。ゲームの画面ではなく、リポジトリの絵を重ねた物。MIT License。

    python -X utf8 docs/records/2026-12-27_cobblestone-road-ideas/compose.py [絵の種類 ...]   種類は JOBS の名前（省くと全部）

- 石畳のシートは、先に draw_ideas.py で build/cobble/<案>/sheet.png に描いておく。
- 色はどの絵も、ゲームと同じ 8 段きざみ（各色を 8 の倍数へ切り捨て）。
- 夜は近似（普通の色に 0.75^n、青は 0.83^n を掛け、赤・青は 8、緑は 4 の倍数へ切り捨てる。n = 3。窓の灯りは本体の夜の色の表）。
- 縮小は、画素の区画ごとに 5 ビットの平均を取る近似（本体は絵を 1 枚ずつ縮めるので、絵の縁は少し違う）。
"""
import functools
import importlib.util
import os
import sys

import numpy as np
from PIL import Image, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
_spec = importlib.util.spec_from_file_location("variety_compose", os.path.join(HERE, "..", "2026-12-24_vehicle-variety-ideas", "compose.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)
import art_history  # noqa: E402  （tools/ は上の部品が道に足す）
W, V = C.W, C.V
DARK = (24, 24, 26)
BEST = "a"
TITLE = {"city": "今の街の道路", "a": "案 A 角石の横並べ", "b": "案 B 丸石", "c": "案 C 弓形の並べ"}
SLOPE = {(0, 0, 1, 1): 12, (1, 0, 0, 1): 9, (1, 1, 0, 0): 3, (0, 1, 1, 0): 6}  # 角の高さ (sw, se, ne, nw) → 坂の番号
SIDE = {"n": (0, -1), "s": (0, 1), "e": (1, 0), "w": (-1, 0)}


@functools.lru_cache(maxsize=None)
def road_sheet(kind):
    path = os.path.join(ROOT, *(("infra", "road", "pak256_road_city", "pak256_road_city.png") if kind == "city" else ("build", "cobble", kind, "sheet.png")))
    return W.load(path)


def road_cell(kind, key, snow=False):
    col, row = C.way(C.ROAD)[(*key, int(snow))]
    return road_sheet(kind)[row * 512:row * 512 + 512, col * 512:col * 512 + 512]


@functools.lru_cache(maxsize=None)
def raw(path):
    """シートを、色を変えずに RGBA で読む（夜に光る色と、灯りの濃さを残す）"""
    v = np.asarray(Image.open(os.path.join(ROOT, path)).convert("RGBA")).copy()
    v[(v[..., :3] == (231, 255, 255)).all(-1), 3] = 0
    return v


def piece(path, col, row, size=256):
    return raw(path)[row * size:row * size + size, col * size:col * size + size]


def night(im, n=3, lights=True):
    """夜の色。夜に光る色（本体の表）は、夜の色に置き換える（地面と道は、8 段に落とした絵を読むので lights を偽にする）"""
    out = im.copy()
    out[..., :3] = C.darken(im[..., :3] & 0xF8, n) // (8, 4, 8) * (8, 4, 8)
    if not lights:
        return out
    code = im[..., 0].astype(int) << 16 | im[..., 1].astype(int) << 8 | im[..., 2]
    for (r, g, b), lit in art_history.NIGHT_LIGHTS.items():
        out[code == (r << 16 | g << 8 | b), :3] = lit
    return out


def stamp(cv, im, i, j, z, dx, dy):
    """半透明（灯り・影）は下の色と混ぜて置く"""
    x, y = cv.ox + int((i - j) * 128) + dx - 128, cv.oy + int((i + j) * 64) - 32 * z + dy - 128
    x0, y0, x1, y1 = max(0, x), max(0, y), min(cv.im.shape[1], x + im.shape[1]), min(cv.im.shape[0], y + im.shape[0])
    if x0 < x1 and y0 < y1:
        src, dst = im[y0 - y:y1 - y, x0 - x:x1 - x], cv.im[y0:y1, x0:x1]
        a = src[..., 3:] / 255
        dst[:] = (dst * (1 - a) + src[..., :3] * a + 0.5).astype(np.uint8)


class Scene:
    """升 (i, j) に置く。i は画面の右下（東）、j は左下（南）。roads は {(i, j): 路面の種類}"""

    def __init__(self, w, h, ox, oy, roads, snow=False, dark=False, tram=(), height=None, plain=False):
        self.w, self.h, self.ox, self.oy = w, h, ox, oy
        self.roads, self.snow, self.dark, self.tram = roads, snow, dark, set(tram)
        self.height = height or (lambda x, y: 0)
        self.plain = plain  # 草を無地にする（道の形を見せる絵。記録の画像を軽くする）
        self.things = []

    def corners(self, i, j):
        hs = [self.height(*p) for p in ((i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j))]
        return min(hs), tuple(h - min(hs) for h in hs)

    def ribi(self, i, j, cells):
        return "".join(d for d in "nsew" if (i + SIDE[d][0], j + SIDE[d][1]) in cells) or "-"

    def put(self, im, i, j, tile, layer, dx=0, dy=0, z=0):
        self.things.append(((tile[0] + tile[1], tile[0], layer), im, i, j, dx, dy, z))

    def building(self, name, i, j):
        path = f"objects/city/town_buildings/{name}.png"
        rows = raw(path).shape[0] // 256
        self.put(piece(path, int(self.snow), 0), i, j, (i, j), 1)
        if rows > 1:  # 窓の灯りの絵（半透明）
            self.put(piece(path, int(self.snow), rows // 2), i, j, (i, j), 4)

    def tree(self, name, i, j, spots=((-40, 2), (36, -10), (4, 24))):
        for k, (dx, dy) in enumerate(spots):
            self.put(piece(f"objects/scenery/trees/{name}.png", 4 - k % 2, 4 * self.snow), i, j, (i, j), 1 + dy / 100, dx, dy)

    def car(self, path, d, i, j):  # 車線のずれは車両の絵が持っている
        k = V.DIRECTIONS.index(d)
        self.put(piece(f"objects/{path}.png", k, 0), i, j, (int(np.floor(i + 0.5)), int(np.floor(j + 0.5))), 3)

    def stop(self, tram, i, j, ew, k, n):
        """停留所の奥と手前の絵。k は n 升の並びの何番目か"""
        path = "objects/station/" + ("tram_stops/tram_stop.png" if tram else "road_stops/bus_stop.png")
        col = (6 if n == 1 else 4 if k == 0 else 2 if k == n - 1 else 0) + int(ew)
        for row, layer in ((0, 1), (1, 4)):
            self.put(piece(path, col, row + 3 * self.snow), i, j, (i, j), layer)

    def render(self):
        cv = W.Canvas(self.w, self.h, self.ox, self.oy)
        kind = "arctic" if self.snow else "temperate"
        far = 22
        for i, j in sorted(((i, j) for i in range(-far, far) for j in range(-far, far)), key=sum):
            x, y = self.ox + (i - j) * 128, self.oy + (i + j) * 64
            if not (-200 < x < self.w + 200 and -260 < y < self.h + 200):
                continue
            z, corners = self.corners(i, j)
            if (i, j) not in self.roads:
                g = W.ground("new", kind, corners)
                if self.plain:
                    g = np.dstack([np.broadcast_to(g[g[..., 3] > 0][:, :3].mean(0).astype(np.uint8), (256, 256, 3)), g[..., 3]])
                cv.put(g, i, j, z)
                continue
            steps = max(corners)
            slope = SLOPE.get(tuple(c // steps for c in corners), 0) if steps else 0
            cv.put(W.sprite("objects/gui/sidewalk.png", slope // 3 + (4 if steps == 2 else 0), int(self.snow)), i, j, z)
            ribi = self.ribi(i, j, self.roads)
            key = (("imageup2" if steps == 2 else "imageup"), str(slope)) if slope else ("image", ribi)
            cv.put(road_cell(self.roads[i, j], key, self.snow), i, j, z, dx=-128, dy=-64)
            if (i, j) in self.tram:
                line = self.ribi(i, j, self.tram)
                col, row = C.way(C.TRACK)[("image", line, int(self.snow))]
                cv.put(W.sprite(f"infra/{C.TRACK}/{os.path.basename(C.TRACK)}.png", col, row, 512), i, j, z, dx=-128, dy=-64)
                for part, layer in (("backimage", 2), ("frontimage", 5)):
                    wire = C.way(C.CAT_TRAM).get((part, line, 0))
                    if wire:
                        self.put(piece(f"infra/{C.CAT_TRAM}/{os.path.basename(C.CAT_TRAM)}.png", *wire, 512), i, j, (i, j), layer, -128, -64)
        if self.dark:
            cv.im[:] = night(cv.im, lights=False)
        for _, im, i, j, dx, dy, z in sorted(self.things, key=lambda q: q[0]):
            stamp(cv, night(im) if self.dark else im, i, j, z, dx, dy)
        out = cv.im.copy()
        return Image.fromarray(out if self.dark else out & 0xF8)


# ---------------------------------------------------------------- 並べる・縮める

def small(im, num, den):
    """num/den に縮める（区画ごとに 5 ビットの平均）"""
    v = np.asarray(im)
    v = np.repeat(np.repeat(v, num, 0), num, 1) if num > 1 else v
    h, w = v.shape[0] // den * den, v.shape[1] // den * den
    q = (v[:h, :w] >> 3).reshape(h // den, den, w // den, den, 3).astype(int).sum((1, 3)) // (den * den)
    return Image.fromarray((q << 3).astype(np.uint8))


def title(im, s, size=15):
    W.label(im, (10, 8), s, size)
    return im


def grid(rows, gap=6):
    w = max(sum(i.width for i in r) + gap * (len(r) - 1) for r in rows)
    out, y = Image.new("RGB", (w, sum(max(i.height for i in r) for r in rows) + gap * (len(rows) - 1)), DARK), 0
    for r in rows:
        x = 0
        for i in r:
            out.paste(i, (x, y))
            x += i.width + gap
        y += max(i.height for i in r) + gap
    return out


def save(im, name, photo=False):
    """photo なら JPEG（品質 90・色の間引きなし。docs/layout.md の「記録の画像」）、でなければ PNG"""
    path = os.path.join(HERE, name + (".jpg" if photo else ".png"))
    if photo:
        im.save(path, quality=90, subsampling=0, optimize=True)
    else:
        (W.indexed(im) if im.getcolors(256) else im).save(path, optimize=True)
    print(name, im.size, os.path.getsize(path) // 1024, "KiB", flush=True)


# ---------------------------------------------------------------- 絵の種類

SHAPES = ("ns", "ew", "sw", "nw", "nse", "nsew", "s")


def one_cell(kind, key, snow=False, box=(220, 148)):
    """1 升だけ（歩道の地面の上）"""
    cv = W.Canvas(*box, box[0] // 2, 10)
    cv.im[:] = np.asarray((224, 232, 240) if snow else (80, 112, 48), np.uint8)
    slope = int(key[1]) if key[0].startswith("imageup") else 0
    up = key[0] == "imageup2"
    z = 0
    if slope:
        cv.oy = box[1] - 138
    cv.put(W.sprite("objects/gui/sidewalk.png", slope // 3 + 4 * up, int(snow)), 0, 0, z)
    cv.put(road_cell(kind, key, snow), 0, 0, z, dx=-128, dy=-64)
    return Image.fromarray(cv.im & 0xF8)


def row(kind, snow=False):
    """全部の形を横に並べる: まっすぐ 2 方向・曲がり 2 種・T 字・十字・行き止まり"""
    return [one_cell(kind, ("image", q), snow) for q in SHAPES]


def job_ideas():
    """3 案の全部の形（等倍）と、案ごとの 3 倍"""
    rows = [row(k) for k in "abc"]
    for k, r in zip("abc", rows):
        title(r[0], f"{TITLE[k]}　等倍", 12)
    save(grid(rows), "ideas_1x")
    for k in "abc":
        save(title(loop(k).crop((150, 4, 670, 304)).resize((1560, 900), 0), f"{TITLE[k]}　3 倍", 20), f"idea_{k}_3x")


def cross(kind, w, h, **kw):
    """まっすぐ・十字・T 字・曲がり・行き止まりが 1 つずつ入る道"""
    roads = {p: kind for p in ((-3, 0), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (3, 0), (0, -3), (0, -2), (0, -1), (0, 1), (0, 2), (0, 3))}
    return Scene(w, h, w // 2 + 40, h // 2 - 64, roads, **kw).render()


def loop(kind, **kw):
    """全部の形が入る道の輪（等倍）"""
    cells = {(i, j) for i in range(3) for j in range(3)} - {(1, 1)} | {(-1, 0), (0, -1), (1, 3), (3, 1)}
    return Scene(794, 500, 397, 70, {p: kind for p in cells}, plain=True, **kw).render()


def job_overview():
    """今の街の道路と 3 案を、同じ道の形で並べる（等倍）"""
    ims = [title(loop(k), f"{TITLE[k]}　等倍") for k in ("city", "a", "b", "c")]
    save(grid([ims[:2], ims[2:]]), "overview")


HOUSES = {(-1, -1): "office_brick", (1, -1): "office_stone", (-1, 1): "row_house", (1, 1): "store", (-2, -1): "row_house", (2, -1): "shop",
          (-2, 1): "office_brick", (2, 1): "row_house", (-1, -2): "townhall", (1, -2): "row_house", (-1, 2): "office_stone", (1, 2): "shop",
          (-3, -1): "shop", (3, -1): "row_house", (-3, 1): "row_house", (3, 1): "office_brick", (-1, 3): "row_house", (1, 3): "store"}


def town(kind, w=794, h=640, cars=True, roads=None, **kw):
    """街の一角。十字路のまわりに、れんがと石の建物"""
    roads = roads or {**{(i, 0): kind for i in range(-9, 10)}, **{(0, j): kind for j in range(-9, 10)}}
    sc = Scene(w, h, w // 2, h // 2 - 30, roads, **kw)
    for (i, j), n in HOUSES.items():
        sc.building(n, i, j)
    for p in ((-2, -2), (2, -2), (-2, 2), (2, 2), (-3, 2), (3, -2)):
        sc.tree("zelkova", *p)
    if cars:
        sc.car("vehicle/road/bus_1930/bus_1930", "e", 1.45, 0)
        sc.car("citycar/citycars/sedan", "w", -1.1, 0)
        sc.car("citycar/citycars/small", "s", 0, 1.4)
        sc.car("vehicle/road/furniture_truck/furniture_truck", "n", 0, -1.25)
    return sc.render()


def job_town():
    save(grid([[title(town(k), f"{TITLE[k]}　等倍") for k in ("city", BEST)]]), "town_1x", True)
    save(grid([[title(town(k), f"{TITLE[k]}　等倍") for k in "bc"]]), "town_1x_bc", True)
    big = {k: town(k, 1560, 760) for k in ("city", "a", "b", "c")}
    for den, name in ((2, "town_half"), (4, "town_quarter")):
        ims = [title(small(big[k], 1, den), f"{TITLE[k]}　1/{den}", 13) for k in big]
        save(grid([ims[:2], ims[2:]] if den == 2 else [ims]), name)


def job_zoom():
    """全部の形を、縮小の段ごとに（同じ大きさに拡大して並べる。しまが出ないかを見る）"""
    rows = []
    for k in ("city", "a", "b", "c"):
        im, r = loop(k), []
        for num, den in ((3, 4), (1, 2), (3, 8), (1, 4)):
            q = small(im, num, den)
            r.append(title(q.resize((390, q.height * 390 // q.width), 0), f"{TITLE[k]}　{num}/{den}", 12))
        rows.append(r)
    save(grid(rows), "zoom_levels")


def job_joint():
    """石畳と今の街の道路がつながる所（まっすぐ 2 方向・T 字・坂）"""
    roads = {**{(i, 0): BEST if i < 0 else "city" for i in range(-9, 10)}}
    a = Scene(520, 300, 240, 96, roads, plain=True).render()
    b = Scene(520, 300, 280, 96, {(0, j): BEST if j < 0 else "city" for j in range(-9, 10)}, plain=True).render()
    mixed = {**{(i, 0): "city" for i in range(-9, 10)}, **{(0, j): BEST for j in range(1, 9)}}
    c = Scene(520, 300, 300, 60, mixed, plain=True).render()
    save(grid([[title(a, "東西のまっすぐ　等倍", 13), title(b, "南北のまっすぐ", 13), title(c, "T 字（枝だけ石畳）", 13)]]), "joint_1x")
    zoom = [q.crop(box).resize((780, 480), 0) for q, box in ((a, (110, 40, 370, 200)), (b, (150, 40, 410, 200)))]
    save(grid([[title(zoom[0], "東西　3 倍", 17), title(zoom[1], "南北　3 倍", 17)]]), "joint_3x")


def tram_scene(kind, stops, snow=False, dark=False):
    """路面軌道と停留所・バス停を重ねた街"""
    roads = {**{(i, 0): kind for i in range(-9, 10)}, **{(0, j): kind for j in range(-9, 10)}}
    sc = Scene(794, 560, 397, 230, roads, snow, dark, tram={(i, 0) for i in range(-9, 10)})
    for (i, j), n in HOUSES.items():
        if j < 2:
            sc.building(n, i, j)
    if stops:
        for k in range(2):
            sc.stop(True, 1 + k, 0, True, k, 2)
            sc.stop(False, 0, 1 + k, False, k, 2)
    sc.car("vehicle/tram/tramcar/tramcar", "e", 1.75, 0)
    sc.car("vehicle/road/bus_1930/bus_1930", "s", 0, 1.7)
    sc.car("citycar/citycars/sedan", "w", -1.3, 0)
    return sc.render()


def job_tram():
    save(grid([[title(tram_scene(k, True), f"{TITLE[k]}　路面軌道・停留所・バス停　等倍") for k in ("city", BEST)]]), "tram_1x", True)
    base = tram_scene(BEST, False)
    save(title(base.crop((60, 60, 320, 260)).resize((1040, 800), 0), f"{TITLE[BEST]}　路面軌道の重なり　4 倍", 18), "tram_4x")


def job_season():
    """夏・雪・夜"""
    rows = []
    for t, kw in (("夏", {}), ("雪", dict(snow=True)), ("夜（近似）", dict(dark=True))):
        rows.append([title(town(k, 794, 400, **kw), f"{TITLE[k]}　{t}") for k in ("city", BEST)])
    save(grid(rows), "season", True)


def job_snow():
    """雪の、全部の形（等倍）と 3 倍"""
    save(grid([row(BEST, True)]), "snow_1x")
    save(grid([[title(cross(k, 262, 240, snow=True).resize((786, 720), 0), f"{TITLE[k]}　雪　3 倍", 17) for k in ("city", BEST)]]), "snow_3x")


def job_slope():
    """坂（1 段 4 向き・2 段 4 向き）と、丘を越える道"""
    save(grid([[one_cell(BEST, (k, q), snow, (256, 200)) for snow in (False, True) for q in (("12", "9", "3", "6") if not snow else ("12", "9"))] for k in ("imageup", "imageup2")]), "slope_cells")
    rows = []
    for ew in (True, False):
        r = []
        for k in ("city", BEST):
            at = (lambda x, y: {0: 1, 1: 1}.get(x, 0)) if ew else (lambda x, y: {0: 1, 1: 1}.get(y, 0))  # 手前と奥の両側に 1 段の坂
            roads = {(i, 0) if ew else (0, i): k for i in range(-9, 10)}
            im = Scene(794, 290, 397, 92, roads, height=at, plain=True).render()
            r.append(title(im, f"{TITLE[k]}　坂（{'東西' if ew else '南北'}）　等倍"))
        rows.append(r)
    save(grid(rows), "slope_1x")


def job_steps():
    """8 段きざみに切り捨てた色と、夜の深さ 1〜4"""
    v, city = (np.asarray(cross(k, 262, 200)) for k in (BEST, "city"))
    show = lambda q, t: title(Image.fromarray(q).resize((524, 400), 0), t, 14)
    out = [show(v, "昼（8 段きざみ）　2 倍")] + [show(night(v, n, False), f"夜の深さ {n}") for n in (1, 2, 3, 4)]
    out.append(show(night(city, 3, False), "今の街の道路　夜の深さ 3"))
    save(grid([out[:3], out[3:]]), "steps_night")


JOBS = {"ideas": job_ideas, "overview": job_overview, "town": job_town, "zoom": job_zoom, "joint": job_joint, "tram": job_tram, "season": job_season, "snow": job_snow,
        "slope": job_slope, "steps": job_steps}

if __name__ == "__main__":
    for _n in sys.argv[1:] or JOBS:
        JOBS[_n]()
