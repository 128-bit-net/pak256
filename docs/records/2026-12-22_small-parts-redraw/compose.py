"""#941 の比べの絵を作る（numpy と Pillow。約 30 秒）。ゲームの画面ではなく、本体の組み立てを手元でまねた絵。MIT License。

使い方（リポジトリの直下で）: python -X utf8 docs/records/2026-12-22_small-parts-redraw/compose.py [絵の種類 ...]   種類は JOBS の名前（省くと全部）
本体のまね（Canvas・ground）は #905 の案の ground_game.py を読む。絵は全部、本体と同じ 1 色 5 ビットに落としてから並べる。
「今」は差し替える前のコミット（BEFORE）の絵を git から読む。
"""
import functools
import io
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-12-22_ground-river-ideas"))
import ground_game as G  # noqa: E402
from ground_game import ROOT  # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "objects", "gui"))
import tile_art as T  # noqa: E402

BEFORE = "93f981d"
SIDES = (("now", "今の絵"), ("new", "新しい絵"))
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
BACK = (24, 24, 28)
GUI, FENCES = "objects/gui/", "objects/ground/temperate/fences.png"


# ---------------------------------------------------------------- 絵を引く

def five(im):
    """1 色 5 ビットの絵（本体の見え方）。"""
    v = np.asarray(im.convert("RGBA")).copy()
    v[(v[..., 0] == 231) & (v[..., 1] == 255) & (v[..., 2] == 255), 3] = 0
    v[..., :3] = G.eight(G.five(v[..., :3]))
    return v


@functools.lru_cache(maxsize=None)
def picture(side, path):
    if side == "now":
        path = io.BytesIO(subprocess.run(["git", "show", f"{BEFORE}:{path}"], cwd=ROOT, capture_output=True, check=True).stdout)
    else:
        path = os.path.join(ROOT, path)
    return Image.open(path).convert("RGBA")


@functools.lru_cache(maxsize=None)
def sheet(side, path):
    return five(picture(side, path))


def cut(v, col, row=0, size=256):
    return v[row * size:row * size + size, col * size:col * size + size]


def art(side, what, *key, raw=False):
    get = (lambda s, p: np.asarray(picture(s, p))) if raw else sheet
    if what == "construction":
        return cut(get(side, GUI + "construction.png"), key[0] % 5, key[0] // 5)
    if what == "sidewalk":                       # key = 坂の番号（3 の倍数）＋ 雪 1
        return cut(get(side, GUI + "sidewalk.png"), key[0] // 3, key[0] % 3)
    if what == "tunnel":
        return cut(get(side, GUI + "tunnel_texture.png"), key[0] % 9, key[0] // 9)
    if what == "fence":                          # key = (自然 0・建物 1, 左 0・奥 1・両方 2)
        return cut(get(side, FENCES), key[1], key[0])
    return cut(get(side, GUI + f"power_{key[0]}.png"), key[1])


def way(col, row, name="road/pak256_road_city"):
    return cut(sheet("new", f"infra/{name}/{name.split('/')[1]}.png"), col, row, 512)


def building(name, col=0):
    return cut(sheet("new", f"objects/city/town_buildings/{name}.png"), col)


# ---------------------------------------------------------------- 書き出し

def label(img, xy, text, size=14):
    d, f = ImageDraw.Draw(img), ImageFont.truetype(FONT, size)
    b = d.textbbox(xy, text, font=f)
    d.rectangle((b[0] - 5, b[1] - 3, b[2] + 5, b[3] + 3), fill=(20, 20, 22))
    d.text(xy, text, font=f, fill=(255, 255, 255))


def write(img, name):
    img.save(os.path.join(HERE, name + ".png"), optimize=True)
    print(name, img.size, flush=True)


def stack(name, parts):
    """[(見出し, 絵の配列)] を縦に並べる。"""
    gap, ims = 6, [(t, Image.fromarray(a)) for t, a in parts]
    out = Image.new("RGB", (max(i.width for _, i in ims), sum(i.height + gap for _, i in ims) - gap), BACK)
    y = 0
    for t, im in ims:
        out.paste(im, (0, y))
        label(out, (10, y + 8), t, 16)
        y += im.height + gap
    write(out, name)


def scenes(name, title, make):
    stack(name, [(f"{t}・{title}（等倍）", make(side)) for side, t in SIDES])


def field(kind, w, h, ox, oy):
    c = G.Canvas(w, h, ox, oy)
    if kind != "dark":
        for i in range(-14, 26):
            for j in range(-14, 26):
                c.put(G.ground("now", kind), i, j)
    else:
        c.im[:] = 0
    return c


def table(name, rows, box):
    """列 = 今・新しい絵、行 = 絵の種類。rows は [(名前, 地面, side -> [セル], 高さの段)]。
    等倍の表 <name>_1x.png と、画素をそのまま 4 倍に広げた表 <name>_4x.png を書く。"""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    for k, suffix in ((1, "1x"), (4, "4x")):
        gap, head, size = 6, 24 if k == 1 else 40, 14 if k == 1 else 26
        across = 2 if k == 1 and len(rows) > 2 else 1            # 等倍の表は、行が多ければ 2 組ずつ横に並べる
        lines = -(-len(rows) // across)
        out = Image.new("RGB", (len(SIDES) * across * (w * k + gap) - gap, lines * (h * k + head + gap) - gap), BACK)
        for r, (title, ground, get) in enumerate(rows):
            for c, (side, t) in enumerate(SIDES):
                v = field(ground, 256, 256, 128, 128)
                for q in get(side):
                    v.put(q, 0, 0)
                im = Image.fromarray(v.im[y0:y1, x0:x1]).resize((w * k, h * k), 0)
                x, y = (c + r % across * len(SIDES)) * (w * k + gap), r // across * (h * k + head + gap)
                out.paste(im, (x, y + head))
                label(out, (x + 6, y + 5), f"{t}・{title}", size)
        write(out, f"{name}_{suffix}")


def spread(cell, w, h, name="dark"):
    c = field(name, w, h, w // 2, -128)
    for i in range(-14, 26):
        for j in range(-14, 26):
            c.put(cell, i, j)
    return c.im


# ---------------------------------------------------------------- 物ごと

def put_road(c, i, j, z, side, number, snow, col, row):
    """街の道路の升。number は坂の番号、col・row は道路のシートの升。"""
    c.put(art(side, "sidewalk", number + snow), i, j, z=z)
    c.put(way(col, row + 4 * snow), i, j, z=z, dx=-128, dy=-64)


def job_sidewalk():
    names = {0: "平ら", 12: "1 段の坂（12 番）", 24: "2 段の坂（24 番）"}
    rows = [(f"{t}・{s}", g, lambda side, n=n + k: [art(side, "sidewalk", n)]) for k, s, g in ((0, "夏", "grass"), (1, "雪", "snow")) for n, t in names.items()]
    table("compare_sidewalk", rows, (0, 60, 256, 256))

    def scene(kind):
        s = int(kind == "snow")

        def make(side):
            c = field(kind, 1240, 640, 684, 40)
            for j in range(-3, 9):                      # 南北の道と、東西の道
                if j != 2:
                    put_road(c, 0, j, 0, side, 0, s, 2, 0)
            for i in range(-6, 3):
                put_road(c, i, 2, 0, side, 0, s, *((9, 3) if i == 0 else (3, 0)))
            put_road(c, 3, 2, -1, side, 9, s, 1, 1)     # 東へ 1 段下がる坂
            put_road(c, 4, 2, -1, side, 0, s, 3, 0)
            for i, j, n in ((-2, 1, "shop"), (-1, 1, "office"), (1, 1, "house_wide"), (2, 1, "row_house"), (1, 4, "store"), (-1, 3, "house_small")):
                c.put(building(n, s), i, j)
            return c.im
        return make
    scenes("scene_sidewalk", "街の道路（右の端は 1 段の坂）", scene("grass"))
    scenes("scene_sidewalk_snow", "雪の街の道路（右の端は 1 段の坂）", scene("snow"))

    def slopes(side):
        """8 つの坂を、道路を乗せずに並べる（上の段が 1 段、下の段が 2 段。左が夏、右が雪）。"""
        out = []
        for numbers in ((3, 6, 9, 12), (15, 18, 21, 24)):
            line = []
            for snow in (0, 1):
                for n in numbers:
                    c = field("dark", 256, 200, 128, 72)
                    c.im[:] = BACK
                    c.put(art(side, "sidewalk", n + snow), 0, 0)
                    line.append(c.im[:, ::1])
            out.append(np.concatenate(line, 1)[:, :, :])
        return np.concatenate(out)
    stack("slopes_sidewalk", [(f"{t}・8 つの坂の歩道（左 4 つが夏、右 4 つが雪）", slopes(side)) for side, t in SIDES])

    def joints():
        for joint, radius in ((0.6, 0.12), (T.SNOW_JOINT, T.SNOW_SOFT), (1.5, 0.09)):
            keep = T.SNOW_JOINT, T.SNOW_SOFT
            T.SNOW_JOINT, T.SNOW_SOFT = joint, radius
            T.slabs.cache_clear()
            cell = five(T.sidewalk(T.FLAT, True))
            T.SNOW_JOINT, T.SNOW_SOFT = keep
            T.slabs.cache_clear()
            c = field("snow", 1000, 260, 500, -64)
            for i in range(-8, 14):
                c.put(cell, i, 2)
                c.put(way(3, 4), i, 2, dx=-128, dy=-64)
                c.put(cell, i, 3)
            yield f"目地の濃さ {joint}" + {0.6: "（案 A のまま）", keep[0]: "（選んだ）"}.get(joint, ""), c.im
    stack("trials_snow_joint", list(joints()))


def job_tunnel():
    rows = [(t, "dark", lambda side, n=n: [art(side, "tunnel", n)]) for n, t in ((0, "平ら（0 番）"), (12, "1 段の坂（12 番）"), (24, "2 段の坂（24 番）"))]
    table("compare_tunnel", rows, (0, 60, 256, 256))

    def scene(side):
        c = field("dark", 1240, 560, 748, -60)
        rail = "rail/pak256_rail"
        for i in range(-1, 3):                         # つなぎ目を見る、線路の無い面
            for j in range(3, 5):
                c.put(art(side, "tunnel", 0), i, j)
        for i in range(-5, 3):
            c.put(art(side, "tunnel", 0), i, 2)
            c.put(way(3, 0, rail), i, 2, dx=-128, dy=-64)
        c.put(art(side, "tunnel", 9), 3, 2, z=-1)
        c.put(way(1, 1, rail), 3, 2, z=-1, dx=-128, dy=-64)
        for i in range(4, 9):
            c.put(art(side, "tunnel", 0), i, 2, z=-1)
            c.put(way(3, 0, rail), i, 2, z=-1, dx=-128, dy=-64)
        return c.im
    scenes("scene_tunnel", "地下の表示のトンネル（右は 1 段の坂）", scene)

    trials = [(f"割れ目の濃さ {k}" + {0.0: "（凸凹だけ）", T.CRACK: "（選んだ）"}.get(k, ""), five(T.tunnel(T.FLAT, k))) for k in (0.0, 0.15, T.CRACK, 0.45, 0.6)]
    trials.insert(0, ("案 A", five(Image.open(os.path.join(HERE, "..", "2026-12-22_small-parts-ideas", "cells", "tunnel_a_0.png")))))
    stack("trials_crack", [(t, spread(v, 1000, 230)) for t, v in trials])
    write(Image.fromarray(G.square_field(five(T.tunnel(T.FLAT)), 10)), "rock_10x10")
    half = [(t, np.asarray(Image.fromarray(G.square_field(v, 10)).resize((1280, 640), Image.BOX))[130:510]) for t, v in trials if "0.0" not in t and "0.15" not in t]
    stack("rock_10x10_half", [(t + "・10 × 10 升を 1/2 に縮めた絵", v) for t, v in half])


def job_construction():
    table("compare_site", [("工事中（0 番）", "grass", lambda side: [art(side, "construction", 0)])], (0, 100, 256, 256))

    def scene(side):
        c = field("grass", 1200, 560, 610, 10)
        for i in range(-4, 9):
            put_road(c, i, 1, 0, side, 0, 0, 3, 0)
        for i, j, n in ((0, 0, "house_small"), (3, 0, "shop"), (0, 2, "row_house"), (4, 2, "apartment"), (1, 0, None), (2, 0, None),
                        (1, 2, None), (2, 2, None), (1, 3, None), (2, 3, None)):
            c.put(building(n) if n else art(side, "construction", 0), i, j)
        return c.im
    scenes("scene_site", "街の道路と建物の間。手前は 2×2 升の敷地", scene)

    def hidden(side):
        c = field("grass", 1200, 480, 480, 10)
        for i in range(-4, 9):
            put_road(c, i, 1, 0, side, 0, 0, 3, 0)
        for i, j, n in ((0, 0, 7), (1, 0, 7), (2, 0, 8), (3, 0, 8), (4, 0, 7), (0, 2, 7), (1, 2, 9), (2, 2, 9), (1, 3, 9), (2, 3, 9),
                        (3, 2, 5), (4, 2, 3), (5, 2, 1), (5, 0, 2), (6, 0, 4), (6, 2, 6)):
            c.put(art(side, "construction", n), i, j)
        return c.im
    scenes("scene_hidden", "建物を隠した街（7 住宅・8 商業・9 工業、右は 1〜6 番）", hidden)


def terrace(c, side, x, y, n, m, z, wall, built=()):
    """n×m 升の、z 段高い台。奥の 2 辺に柵、手前の 2 辺に壁。built は建物の升（建物の柵になる）。"""
    for i in range(n):
        for j in range(m):
            c.put(G.ground("now", "grass"), x + i, y + j, z=z)
    for k in range(z):                                   # 手前の壁は、隣の低い升の奥の壁として本体が描く
        for i in range(n):
            c.put(five(G.gr.wall(wall, 1, 1, 1)), x + i, y + m, z=k)
        for j in range(m):
            c.put(five(G.gr.wall(wall, 0, 1, 1)), x + n, y + j, z=k)
    for i in range(n):
        for j in range(m):
            if i == 0 or j == 0:
                c.put(art(side, "fence", int((i, j) in built), 2 if i == j else 0 if i == 0 else 1), x + i, y + j, z=z)


def job_fence():
    rows = [(f"{k}・{e}（{a * 3 + b} 番）", "grass", lambda side, a=a, b=b: [art(side, "fence", a, b)])
            for a, k in enumerate(("自然", "建物")) for b, e in enumerate(("左", "奥", "左と奥"))]
    table("compare_fence", rows, (0, 90, 256, 206))

    def scene(side):
        c = field("grass", 1310, 520, 300, 110)
        terrace(c, side, 0, 0, 3, 2, 1, "slope")
        terrace(c, side, 4, -2, 3, 2, 2, "basement", {(0, 0), (1, 0), (0, 1), (2, 0)})
        for x, y, z, n in ((1, 1, 1, "house_wide"), (4, -2, 2, "office"), (5, -2, 2, "house_small"), (6, -2, 2, "shop"), (4, -1, 2, "workshop")):
            c.put(building(n), x, y, z=z)
        return c.im
    scenes("scene_fence", "左は草地の台（自然の柵）、右は建物の台（建物の柵）", scene)

    def mixed(side):
        c = field("grass", 1000, 330, 330, 110)
        terrace(c, side, 0, 0, 5, 2, 1, "slope", {(1, 0), (2, 0)})
        for x, n in ((1, "house_small"), (2, "shop")):
            c.put(building(n), x, 0, z=1)
        return c.im
    scenes("scene_fence_mixed", "草地の升と建物の升が並ぶ台（柵の種類が升ごとに替わる）", mixed)


def job_power():
    names = {("source", 1): "発電所・動いている", ("source", 0): "発電所・止まっている", ("dest", 1): "使う側・動いている", ("dest", 0): "使う側・止まっている"}
    table("compare_power", [(t, "grass", lambda side, k=k: [art(side, "power", *k)]) for k, t in names.items()], (28, 130, 228, 246))

    def scene(side):
        c = field("grass", 1000, 560, 330, 30)
        for i in range(-5, 9):
            put_road(c, i, 2, 0, side, 0, 0, 3, 0)
        for i, n in enumerate(("workshop", "warehouse", "factory")):
            c.put(building(n), i, 0)
        for i in (4, 5):
            c.put(G.ground("now", "snow"), i, 1)
        for i, k in enumerate((("source", 1), ("source", 0), ("dest", 1), ("dest", 0), ("source", 1), ("dest", 1))):
            c.put(art(side, "power", *k), i, 1)
        return c.im
    scenes("scene_power", "工場の前。右の 2 つは雪の升に置いた物", scene)


def job_bits():
    """元の絵と、各色を 8 の倍数へ切り捨てた絵を並べる（2 倍）。"""
    items = [("歩道・夏", ("sidewalk", 0)), ("歩道・雪", ("sidewalk", 1)), ("岩肌", ("tunnel", 0)), ("工事中", ("construction", 0)),
             ("隠した住宅", ("construction", 7)), ("自然の柵", ("fence", 0, 2)), ("建物の柵", ("fence", 1, 2)), ("発電所の印", ("power", "source", 1))]
    k, w, h, gap = 2, 256, 160, 6
    out = Image.new("RGB", (4 * (w * k + gap) - gap, 4 * (h * k + 26 + gap) - gap), BACK)
    for n, (title, key) in enumerate(items):
        v = art("new", *key, raw=True)
        for s, (t, rgb) in enumerate((("元の絵", v[..., :3]), ("8 の倍数", v[..., :3] // 8 * 8))):
            q = np.where(v[..., 3:] > 0, rgb, np.array(BACK, np.uint8)).astype(np.uint8)
            x, y = (n % 2 * 2 + s) * (w * k + gap), n // 2 * (h * k + 26 + gap)
            out.paste(Image.fromarray(q[256 - h:]).resize((w * k, h * k), 0), (x, y + 26))
            label(out, (x + 6, y + 5), f"{title}・{t}")
    write(out, "five_bits_2x")


JOBS = {"sidewalk": job_sidewalk, "tunnel": job_tunnel, "construction": job_construction, "fence": job_fence, "power": job_power, "bits": job_bits}

if __name__ == "__main__":
    for key in sys.argv[1:] or JOBS:
        JOBS[key]()
