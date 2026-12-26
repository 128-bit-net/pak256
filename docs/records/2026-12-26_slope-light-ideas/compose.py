"""#1358 の比べの絵を作る（numpy と Pillow）。ゲームの画面ではなく、本体の組み立てをまねた絵。MIT License。

使い方: python -X utf8 docs/records/2026-12-26_slope-light-ideas/compose.py [絵の種類 ...]   種類は JOBS の名前（省くと全部）
地面は「光 × 模様 // 16（31 で頭打ち）」を各色 5 ビットで計算し、重ねる絵も全部 5 ビットに落とす。
"""
import functools
import math
import multiprocessing
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import light as L
import ground_art as A  # noqa: E402  light が道を通す
import ground_field as F  # noqa: E402
from light import HERE, IDEAS, ROOT

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
CLIMATE = {"grass": (4, "温帯"), "snow": (7, "雪"), "sand": (1, "砂漠"), "tropic": (2, "熱帯")}
BACK = (28, 32, 44)


def eight(c5):
    return (c5 << 3 | c5 >> 2).astype(np.uint8)


@functools.lru_cache(maxsize=None)
def load(*path):
    """絵を RGBA の配列にする（透明色 #E7FFFF は α 0、色は 5 ビット）。"""
    v = np.asarray(Image.open(os.path.join(ROOT, *path)).convert("RGBA")).copy()
    v[(v[..., 0] == 231) & (v[..., 1] == 255) & (v[..., 2] == 255), 3] = 0
    v[..., :3] = eight(v[..., :3].astype(np.int32) >> 3)
    return v


@functools.lru_cache(maxsize=None)
def texture(kind):
    i = CLIMATE[kind][0] * 256
    im = Image.open(os.path.join(ROOT, "objects", "ground", "temperate", "texture-climate.png")).convert("RGB")
    return np.asarray(im.crop((i, 0, i + 256, 256))).astype(np.int32) >> 3


@functools.lru_cache(maxsize=None)
def ground(idea, kind, corners=(0, 0, 0, 0)):
    g, mask = L.light(idea, corners)
    out = np.zeros((256, 256, 4), np.uint8)
    out[..., :3] = eight(np.minimum(31, g[..., None] * texture(kind) // 16))
    out[..., 3] = mask * 255
    return out


class Canvas:
    """升 (i, j) と高さ（段）で絵を置く。i は画面の右下、j は左下へ進む。"""

    def __init__(self, w, h, ox, oy):
        self.im = np.zeros((h, w, 3), np.uint8)
        self.im[:] = BACK
        self.ox, self.oy = ox, oy

    def put(self, cell, i, j, z=0, dx=0, dy=0):
        x, y = self.ox + round((i - j) * 128) + dx - 128, self.oy + round((i + j) * 64) - round(32 * z) + dy - 128
        x0, y0, x1, y1 = max(0, x), max(0, y), min(self.im.shape[1], x + cell.shape[1]), min(self.im.shape[0], y + cell.shape[0])
        if x0 < x1 and y0 < y1:
            src = cell[y0 - y:y1 - y, x0 - x:x1 - x]
            m = src[..., 3] >= 128
            self.im[y0:y1, x0:x1][m] = src[..., :3][m]


def corners_of(height, i, j):
    hs = [height(i, j + 1), height(i + 1, j + 1), height(i + 1, j), height(i, j)]     # sw se ne nw
    z = min(hs)
    return z, tuple(h - z for h in hs)


def terrain(c, idea, kind, height, size, over=None, trees=()):
    """奥の升から順に、地面、上に載る道（over(i, j, 形) が絵を返す）、木を置く。"""
    for i, j in sorted(((i, j) for i in range(size[0], size[1]) for j in range(size[2], size[3])), key=lambda q: (sum(q), q)):
        z, corners = corners_of(height, i, j)
        c.put(ground(idea, kind, corners), i, j, z)
        cell = over and over(i, j, corners)
        if cell is not None:
            c.put(cell, i, j, z, -128, -64)
        for a, b, art in trees:
            if (int(a // 1), int(b // 1)) == (i, j):
                sw, se, ne, nw = corners
                u, v = a - i, b - j
                h = nw * (1 - u) * (1 - v) + ne * u * (1 - v) + sw * (1 - u) * v + se * u * v
                c.put(art, a - 0.5, b - 0.5, z + h)


# ---------------------------------------------------------------- 地形

def limit(h):
    """1 升の 4 隅の高さの差を 2 段までにする（高い所を削る。坂の絵は 2 段まで）。"""
    h = h.copy()
    while True:
        low = np.minimum(np.minimum(h[:-1, :-1], h[1:, :-1]), np.minimum(h[:-1, 1:], h[1:, 1:])) + 2
        n = h.copy()
        for a in (slice(None, -1), slice(1, None)):
            for b in (slice(None, -1), slice(1, None)):
                n[a, b] = np.minimum(n[a, b], low)
        if (n == h).all():
            return h
        h = n


LOW, HIGH = -7, 11


@functools.lru_cache(maxsize=None)
def valley_heights():
    """高さ 0〜5。左奥と右に尾根、間を手前へ下る谷。尾根の端は 2 段の坂も混じる。"""
    y, x = np.mgrid[LOW:HIGH + 1, LOW:HIGH + 1].astype(float)
    bend = 0.9 * np.sin(y * 0.62)
    left = 5.6 * np.exp(-((x + 2.6 - bend) / 2.5) ** 2 - ((y - 0.6) / 4.4) ** 2)
    right = 5.4 * np.exp(-((x - 5.3 - bend) / 2.2) ** 2 - ((y + 1.2) / 3.6) ** 2)
    spur = 3.2 * np.exp(-((x - 4.6) / 2.6) ** 2 - ((y - 5.6) / 1.8) ** 2)
    h = np.clip(np.round(np.maximum(np.maximum(left, right), spur)), 0, 5).astype(int)
    return limit(h)


def valley(x, y):
    h = valley_heights()
    return int(h[min(max(y, LOW), HIGH) - LOW, min(max(x, LOW), HIGH) - LOW])


VIEW = (2112, 1440)


def scene(idea, kind, trees=()):
    c = Canvas(*VIEW, 900, 420)
    terrain(c, idea, kind, valley, (LOW, HIGH, LOW, HIGH), trees=trees)
    return c.im


# ---------------------------------------------------------------- 並べる

def label(img, xy, text, size=16):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, size)
    b = d.textbbox(xy, text, font=f)
    d.rectangle((b[0] - 6, b[1] - 4, b[2] + 6, b[3] + 4), fill=(20, 20, 22))
    d.text(xy, text, font=f, fill=(255, 255, 255))


def grid(panels, cols, name, size=16, gap=6):
    """panels は [(名前, 配列か絵)]。どれも同じ大きさ。"""
    ims = [(t, p if isinstance(p, Image.Image) else Image.fromarray(p)) for t, p in panels]
    w, h = ims[0][1].size
    rows = math.ceil(len(ims) / cols)
    out = Image.new("RGB", (cols * (w + gap) - gap, rows * (h + gap) - gap), (20, 20, 22))
    for n, (t, im) in enumerate(ims):
        x, y = n % cols * (w + gap), n // cols * (h + gap)
        out.paste(im, (x, y))
        label(out, (x + 10, y + 8), t, size)
    out.save(os.path.join(HERE, name + ".png"), optimize=True)


def many(crop, kind, scale=1, trees=()):
    y0, y1, x0, x1 = crop
    out = []
    for i, (t, _, _) in IDEAS.items():
        im = Image.fromarray(scene(i, kind, trees)[y0:y1, x0:x1])
        out.append((t, im.reduce(scale) if scale > 1 else im))
    return out


NEAR, WIDE, TALL = (340, 760, 700, 1228), (240, 960, 560, 1616), (150, 1350, 560, 1616)     # 上・下・左・右


def job_full(kind):
    """等倍。広い地形の、尾根と谷にかかる同じ所を切り出す。"""
    grid([(f"{CLIMATE[kind][1]}　{t}", p) for t, p in many(NEAR, kind)], 3, f"full_{kind}")


def job_half(kind):
    grid([(f"{CLIMATE[kind][1]} 1/2　{t}", p) for t, p in many(WIDE, kind, 2)], 3, f"half_{kind}")


def job_quarter():
    grid([(f"{title} 1/4　{t}", p) for kind, (_, title) in CLIMATE.items() for t, p in many(TALL, kind, 4)], 6, "quarter", 13)


# 木: (種類, 夏の行, 雪の行)
WOODS = {"grass": (("zelkova", 0), ("birch", 0), ("cedar", 0)), "snow": (("spruce", 1), ("pine", 1), ("birch", 4))}


def job_trees(kind):
    """尾根に林、谷にまばらに木を散らす。"""
    rng = np.random.default_rng(1358)
    trees = []
    for a, b in rng.uniform(LOW, HIGH, (420, 2)):
        if rng.random() < 0.18 + 0.16 * valley(round(a), round(b)):
            name, row = WOODS[kind][rng.integers(3)]
            age = rng.integers(2, 5)
            art = load("objects", "scenery", "trees", name + ".png")[row * 256:row * 256 + 256, age * 256:age * 256 + 256]
            trees.append((a, b, art))
    trees.sort(key=lambda q: q[0] + q[1])
    grid([(f"{CLIMATE[kind][1]}と木 1/2　{t}", p) for t, p in many(WIDE, kind, 2, trees)], 3, f"trees_{kind}")


def bump(step, w=1, d=1):
    """上が w × d 升の丘（step が負なら凹み）。まわりの 1 升が坂。"""
    base = max(0, -step)
    return lambda x, y: base + (step if 0 <= x <= w and 0 <= y <= d else 0)


def job_detail(kind):
    """列は 1 段の丘・2 段の丘・1 段の凹み、行は案。等倍。"""
    ps = []
    for idea, (t, _, _) in IDEAS.items():
        for name, step in (("1 段の丘", 1), ("2 段の丘", 2), ("1 段の凹み", -1)):
            c = Canvas(528, 280, 264, 104 if step > 0 else 108)
            terrain(c, idea, kind, bump(step), (-4, 6, -4, 6))
            ps.append((f"{t}　{name}", c.im))
    grid(ps, 3, f"detail_{kind}")


UP = {(0, 0, 1, 1): 0, (1, 0, 0, 1): 1, (1, 1, 0, 0): 2, (0, 1, 1, 0): 3}     # 坂の形 → 道のシートの列（imageup 12・9・3・6）


def way(name, axis, corners, snow):
    """道の絵。axis は 0 が東西（i の向き）、1 が南北。シートの列は dat の image・imageup・imageup2 のとおり。"""
    top = max(corners)
    row, col = (1, UP[tuple(c // top for c in corners)] + 5 * (top - 1)) if top else (0, 2 if axis else 3)
    y, x = (row + 4 * snow) * 512, col * 512
    return load("infra", *name.split("/"), name.split("/")[1] + ".png")[y:y + 512, x:x + 512]


def job_ways(kind):
    """丘を越える線路と道路。列は 東西・1 段、東西・2 段、南北・1 段。等倍。坂の面の平均は B の有無で変わらないので、陰の値の違う 3 通りだけを並べる。"""
    ps = []
    for idea in ("now", "a1b", "a2b"):
        t = IDEAS[idea][0]
        for name, axis, step in (("東西 1 段", 0, 1), ("東西 2 段", 0, 2), ("南北 1 段", 1, 1)):
            def over(i, j, corners):
                line = (i, j)[1 - axis]
                art = {0: "rail/pak256_rail", 1: "road/pak256_road_city"}.get(line)
                return art and way(art, axis, corners, kind == "snow")
            c = Canvas(528, 300, 264 + (64 if axis else -64), 100)
            terrain(c, idea, kind, bump(step, *((1, 3) if not axis else (3, 1))), (-5, 7, -5, 7), over)
            ps.append((f"{t}　{name}", c.im))
    grid(ps, 3, f"ways_{kind}")


@functools.lru_cache(maxsize=None)
def rough_snow(gain):
    """雪の模様の濃淡を gain 倍にした物（平均の色と、白飛びを抑える式は今のまま）。"""
    c = A.arctic()
    mean = c.mean((0, 1))
    return F.square(F.finish(A.snow_limit(mean + (c - mean) * gain))).astype(np.int32) >> 3


def job_snow():
    """雪の模様の側で和らげる試し。"""
    global texture
    plain, ps = texture, []
    for t, gain in (("今の模様", 1.0), ("濃淡 2 倍", 2.0)):
        ground.cache_clear()
        texture = plain if gain == 1 else lambda kind: rough_snow(gain)
        for i in ("now", "a1b", "a2b"):
            ps.append((f"雪　{t}　{IDEAS[i][0]}", scene(i, "snow")[NEAR[0]:NEAR[1], NEAR[2]:NEAR[3]]))
    texture = plain
    grid(ps, 3, "snow_texture")


def job_tried():
    """試して外した形: 辺へ向けて明るさを寄せる（陰の値は案 A 弱）。"""
    ps, plain = [], L.soft
    for kind in ("snow", "grass"):
        for t, kw in (("A 弱", None), ("A 弱 ＋ B", {}), ("辺へ半分寄せる（外した）", {"pull": 0.5})):
            ground.cache_clear()
            L.light.cache_clear()
            L.soft = functools.partial(plain, **(kw or {}))
            im = scene("a1" if kw is None else "a1b", kind)[WIDE[0]:WIDE[1], WIDE[2]:WIDE[3]]
            ps.append((f"{CLIMATE[kind][1]} 1/2　{t}", Image.fromarray(im).reduce(2)))
    L.soft = plain
    grid(ps, 3, "tried_edges")


LUM = np.array((0.299, 0.587, 0.114))
FACES = (("平ら", (0, 0, 0, 0)), ("光 1 段", (0, 0, 1, 1)), ("光 2 段", (0, 0, 2, 2)), ("陰 1 段", (1, 1, 0, 0)), ("陰 2 段", (2, 1, 0, 1)))


def job_table():
    """面ごとの光の刻みと明るさ（表の行の形）。明るさは 0.299R + 0.587G + 0.114B の平均。陰 2 段は、画面に見える (2,1,0,1) の形で測る。"""
    lines = ["| 面 | 案 | 光の平均の刻み（出る刻み） | " + " | ".join(t for _, t in CLIMATE.values()) + " |", "|---|---|---|" + "---|" * len(CLIMATE)]
    for name, corners in FACES:
        for idea, (t, _, _) in IDEAS.items():
            g, mask = L.light(idea, corners)
            v = g[mask]
            row = []
            for kind in CLIMATE:
                def bright(q):
                    c = ground(idea, kind, q)
                    return (c[c[..., 3] > 0][:, :3] @ LUM).mean()
                b, flat = bright(corners), bright((0, 0, 0, 0))
                row.append(f"{b:.1f}" + (f"（{b - flat:+.1f}）" if any(corners) else ""))
            lines.append(f"| {name} | {t} | {v.mean():.2f}（{'・'.join(map(str, np.unique(v)))}） | " + " | ".join(row) + " |")
    lines += ["", "| 模様 | 光の刻み 11〜20 の平均の色（雪） |", "|---|---|"]
    for g in (11, 12, 13, 14, 15, 16, 19, 20):
        lines.append(f"| {g} | {tuple(int(q) for q in eight(np.minimum(31, texture('snow') * g // 16)).reshape(-1, 3).mean(0).round())} |")
    lines += ["", "| 気候 | 平らの明るさ | 模様の濃淡（標準偏差） | 陰 1 段との差（今） | 差 ÷ 濃淡 |", "|---|---|---|---|---|"]
    for kind, (_, t) in CLIMATE.items():
        a, b = (ground("now", kind, q) for q in ((0, 0, 0, 0), (1, 1, 0, 0)))
        a, b = (c[c[..., 3] > 0][:, :3] @ LUM for c in (a, b))
        lines.append(f"| {t} | {a.mean():.1f} | {a.std():.1f} | {a.mean() - b.mean():.1f} | {(a.mean() - b.mean()) / a.std():.1f} |")
    lines += ["", "真っ白（248 以上が 3 色とも）の割合（雪）: " + "、".join(
        f"{IDEAS[i][0]} 1 段 {white(i, (0, 0, 1, 1)):.2%}・2 段 {white(i, (0, 0, 2, 2)):.2%}" for i in IDEAS)]
    with open(os.path.join(HERE, "table.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def white(idea, corners):
    c = ground(idea, "snow", corners)
    return (c[c[..., 3] > 0][:, :3] >= 248).all(-1).mean()


def job_ratio():
    """道・川の坂の絵の明るさが、同じ向きの平らな絵の何倍か。地面の倍率と比べる。"""
    def mean(v):
        return (v[v[..., 3] > 127][:, :3] @ LUM).mean()
    lines = ["| 絵 | 光 1 段（奥・手前） | 光 2 段 | 陰 1 段（奥・手前） | 陰 2 段 |", "|---|---|---|---|---|"]
    for t, name in (("線路", "rail/pak256_rail"), ("街の道路", "road/pak256_road_city"), ("郊外の道路", "road/pak256_road_inter")):
        for snow in (0, 1):
            def r(q, k):
                axis = int(q in ((0, 0, 1, 1), (1, 1, 0, 0)))
                return f"{mean(way(name, axis, tuple(c * k for c in q), snow)) / mean(way(name, axis, (0, 0, 0, 0), snow)):.2f}"
            lit, dark = ((0, 0, 1, 1), (0, 1, 1, 0)), ((1, 0, 0, 1), (1, 1, 0, 0))
            lines.append(f"| {t}（{'雪' if snow else '夏'}） | " + " | ".join("・".join(r(q, k) for q in qs) for qs in (lit, dark) for k in (1, 2)) + " |")
    for kind in ("grass", "snow"):
        for i in IDEAS:
            def g(q):
                return f"{mean(ground(i, kind, q)) / mean(ground(i, kind)):.2f}"
            lines.append(f"| 地面（{CLIMATE[kind][1]}）{IDEAS[i][0]} | " + " | ".join(g(q) for q in ((0, 0, 1, 1), (0, 0, 2, 2), (1, 1, 0, 0), (2, 1, 0, 1))) + " |")
    with open(os.path.join(HERE, "ratio.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


JOBS = {f"{n}_{k}": functools.partial(f, k) for n, f, ks in (
    ("full", job_full, CLIMATE), ("half", job_half, CLIMATE), ("trees", job_trees, WOODS), ("detail", job_detail, WOODS), ("ways", job_ways, WOODS))
    for k in ks}
JOBS.update(quarter=job_quarter, snow=job_snow, tried=job_tried, table=job_table, ratio=job_ratio)


def run(job):
    JOBS[job]()
    return job


if __name__ == "__main__":
    with multiprocessing.Pool(4) as pool:
        for done in pool.imap_unordered(run, sys.argv[1:] or list(JOBS), 1):
            print("compose", done, flush=True)
