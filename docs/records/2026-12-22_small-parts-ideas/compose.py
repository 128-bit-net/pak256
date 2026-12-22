"""#931 の比べの絵を作る（numpy と Pillow）。ゲームの画面ではなく、本体の組み立てを手元でまねた絵。MIT License。

使い方: python -X utf8 docs/records/2026-12-22_small-parts-ideas/compose.py [絵の種類 ...]   種類は JOBS の名前（省くと全部）
本体のまね（Canvas・ground）は #905 の案の ground_game.py を読む。絵は全部、本体と同じ 1 色 5 ビットに落としてから並べる。
"""
import functools
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-12-22_ground-river-ideas"))
import ground_game as G  # noqa: E402
from ground_game import OBJ, ROOT  # noqa: E402

IDEAS = (("now", "今の絵"), ("a", "案 A"), ("b", "案 B"))
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
BACK = (24, 24, 28)


# ---------------------------------------------------------------- 絵を引く

@functools.lru_cache(maxsize=None)
def sheet(*path):
    return G.load(ROOT, *path)


def cut(v, col, row, size=256):
    return v[row * size:row * size + size, col * size:col * size + size]


def now(what, *key):
    """今の絵のセル。"""
    if what == "construction":
        return cut(sheet("objects", "gui", "construction.png"), 0, 0)
    if what == "sidewalk":
        return cut(sheet("objects", "gui", "sidewalk.png"), key[0] // 3, key[0] % 3)
    if what == "tunnel":
        return cut(sheet("objects", "gui", "tunnel_texture.png"), key[0] % 9, key[0] // 9)
    if what == "fence":
        return cut(sheet("objects", "ground", "temperate", "fences.png"), ("left", "back", "both").index(key[0]), 0)
    if what == "oneway":
        return cut(sheet("objects", "airport", "oneway_sign", "oneway_sign.png"), key[0], 0)
    return cut(sheet("objects", "gui", f"power_{key[0]}.png"), key[1], 0)


def art(idea, what, *key):
    if idea == "now":
        return now(what, *key)
    name = f"power_{key[0]}_{idea}_{key[1]}" if what == "power" else "_".join(map(str, (what, idea, *key)))
    return sheet("docs", "records", os.path.basename(HERE), "cells", name + ".png")


def road(col, row, name="road/pak256_road_city"):
    return cut(sheet("infra", *name.split("/"), name.split("/")[1] + ".png"), col, row, 512)


def building(name, col=0, row=0):
    return cut(sheet("objects", "city", "town_buildings", name + ".png"), col, row)


def taxiway(ribi):
    return cut(sheet("objects", "airport", "taxiway", "taxiway.png"), ribi % 4, ribi // 4)


# ---------------------------------------------------------------- 書き出し

def label(img, xy, text, size=14):
    d, f = ImageDraw.Draw(img), ImageFont.truetype(FONT, size)
    b = d.textbbox(xy, text, font=f)
    d.rectangle((b[0] - 5, b[1] - 3, b[2] + 5, b[3] + 3), fill=(20, 20, 22))
    d.text(xy, text, font=f, fill=(255, 255, 255))


def write(img, name):
    img.save(os.path.join(HERE, name + ".png"), optimize=True)
    print(name, img.size, flush=True)


def field(kind, w, h, ox, oy):
    c = G.Canvas(w, h, ox, oy)
    if kind != "dark":
        for i in range(-12, 24):
            for j in range(-12, 24):
                c.put(G.ground("now", kind), i, j)
    return c


def table(name, cols, rows, box):
    """列 = 今・A・B、行 = 絵の種類。rows は [(名前, 地面, idea -> [セル])]。box = 菱形のセルから切り出す範囲。
    等倍の表 <name>_1x.png と、画素をそのまま 4 倍に広げた表 <name>_4x.png を書く。"""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    for k, suffix in ((1, "1x"), (4, "4x")):
        gap, head, size = 6, 24 if k == 1 else 40, 14 if k == 1 else 26
        out = Image.new("RGB", (len(cols) * (w * k + gap) - gap, len(rows) * (h * k + head + gap) - gap), BACK)
        for r, (title, ground, get) in enumerate(rows):
            for c, (idea, t) in enumerate(cols):
                v = field(ground, 256, 256, 128, 128)
                for q in get(idea):
                    off = (q.shape[1] - 256) // 2
                    v.put(q, 0, 0, dx=-off, dy=-(q.shape[0] - 256) // 4 if off else 0)
                im = Image.fromarray(v.im[y0:y1, x0:x1]).resize((w * k, h * k), 0)
                x, y = c * (w * k + gap), r * (h * k + head + gap)
                out.paste(im, (x, y + head))
                label(out, (x + 6, y + 5), f"{t}・{title}", size)
        write(out, f"{name}_{suffix}")


def stack(name, title, make):
    """今・A・B の場面を縦に並べる（等倍）。"""
    ims = [Image.fromarray(make(idea)) for idea, _ in IDEAS]
    gap = 6
    out = Image.new("RGB", (ims[0].width, sum(i.height + gap for i in ims) - gap), BACK)
    y = 0
    for (idea, t), im in zip(IDEAS, ims):
        out.paste(im, (0, y))
        label(out, (10, y + 8), f"{t}・{title}（等倍）", 16)
        y += im.height + gap
    write(out, name)


# ---------------------------------------------------------------- 物ごと

def job_construction():
    table("compare_construction", IDEAS, [("工事中", "grass", lambda i: [art(i, "construction")])], (0, 100, 256, 256))

    def scene(idea):
        c = field("grass", 1200, 560, 610, 10)
        for i in range(-4, 9):
            c.put(art("now", "sidewalk", 0), i, 1)
            c.put(road(3, 0), i, 1, dx=-128, dy=-64)
        for i, j, n in ((0, 0, "house_small"), (3, 0, "shop"), (0, 2, "row_house"), (4, 2, "apartment"), (1, 0, None), (2, 0, None),
                        (1, 2, None), (2, 2, None), (1, 3, None), (2, 3, None)):
            c.put(building(n) if n else art(idea, "construction"), i, j)
        return c.im
    stack("scene_construction", "街の道路と建物の間。手前は 2×2 升の敷地", scene)


def job_sidewalk():
    rows = [("平ら・夏", "grass", lambda i: [art(i, "sidewalk", 0)]), ("坂（12 番）・夏", "grass", lambda i: [art(i, "sidewalk", 12)]),
            ("平ら・雪", "snow", lambda i: [art(i, "sidewalk", 1)]), ("坂（12 番）・雪", "snow", lambda i: [art(i, "sidewalk", 13)])]
    table("compare_sidewalk", IDEAS, rows, (0, 90, 256, 256))

    def scene(kind):
        s = 1 if kind == "snow" else 0

        def make(idea):
            c = field(kind, 1240, 560, 684, -8)
            flat, up = art(idea, "sidewalk", s), art(idea, "sidewalk", 9 + s)
            for j in range(-3, 9):                      # 南北の道と、東西の道
                if j != 2:
                    c.put(flat, 0, j)
                    c.put(road(2, 4 * s), 0, j, dx=-128, dy=-64)
            for i in range(-6, 3):
                c.put(flat, i, 2)
                c.put(road(9, 3 + 4 * s) if i == 0 else road(3, 4 * s), i, 2, dx=-128, dy=-64)
            # 東へ 1 段下がる坂。上は 0 段、下は −1 段
            c.put(up, 3, 2, z=-1)
            c.put(road(1, 1 + 4 * s), 3, 2, z=-1, dx=-128, dy=-64)
            for i in range(4, 9):
                c.put(flat, i, 2, z=-1)
                c.put(road(3, 4 * s), i, 2, z=-1, dx=-128, dy=-64)
            for i, j, n in ((-2, 1, "shop"), (-1, 1, "office"), (1, 1, "house_wide"), (2, 1, "row_house"), (1, 4, "store"), (-1, 3, "house_small")):
                c.put(building(n, s), i, j)
            return c.im
        return make
    stack("scene_sidewalk", "街の道路（右は 1 段の坂）", scene("grass"))
    stack("scene_sidewalk_snow", "雪の街の道路（右は 1 段の坂）", scene("snow"))


def terrace(c, idea, n, m, z, x, y, wall="slope"):
    """n×m 升の、z 段高い台。奥の 2 辺に柵、手前の 2 辺に壁。"""
    for i in range(n):
        for j in range(m):
            c.put(G.ground("now", "grass"), x + i, y + j, z=z)
    # 手前の壁は、隣の低い升の奥の壁（南西→北西・北西→北東）として本体が描く
    for i in range(n):
        for k in range(z):
            c.put(np.array(G.gr.wall(wall, 1, 1, 1)), x + i, y + m, z=k)
    for j in range(m):
        for k in range(z):
            c.put(np.array(G.gr.wall(wall, 0, 1, 1)), x + n, y + j, z=k)
    for i in range(n):
        for j in range(m):
            kind = {(True, True): "both", (True, False): "left", (False, True): "back"}.get((i == 0, j == 0))
            if kind:
                c.put(art(idea, "fence", kind), x + i, y + j, z=z)


def job_fence():
    rows = [("左と奥（2 番）", "grass", lambda i: [art(i, "fence", "both")]), ("左（0 番）", "grass", lambda i: [art(i, "fence", "left")]),
            ("奥（1 番）", "grass", lambda i: [art(i, "fence", "back")])]
    table("compare_fence", IDEAS, rows, (0, 90, 256, 206))

    def scene(idea):
        c = field("grass", 1310, 470, 268, 70)
        terrace(c, idea, 3, 2, 1, 0, 0)
        terrace(c, idea, 2, 2, 2, 4, -2, "basement")
        c.put(building("house_wide"), 1, 1, z=1)
        c.put(building("house_small"), 2, 1, z=1)
        c.put(building("workshop"), 5, -1, z=2)
        return c.im
    stack("scene_fence", "1 段の台（土の崖）と 2 段の台（コンクリートの壁）", scene)


def job_oneway():
    rows = [("南北の誘導路（0 番）", "grass", lambda i: [taxiway(5), art(i, "oneway", 0)]),
            ("東西の誘導路（2 番）", "grass", lambda i: [taxiway(10), art(i, "oneway", 2)])]
    table("compare_oneway", IDEAS, rows, (28, 140, 228, 246))

    def scene(idea):
        c = field("grass", 1000, 320, 756, -32)
        for i in range(-6, 9):
            c.put(taxiway(15 if i == 0 else 10), i, 2)
        for j in (*range(-3, 2), 3, 4):
            c.put(taxiway(5), 0, j)
        c.put(art(idea, "oneway", 0), 0, 1)
        c.put(art(idea, "oneway", 2), 2, 2)
        c.put(art(idea, "oneway", 2), -2, 2)
        return c.im
    stack("scene_oneway", "誘導路の分かれ道", scene)


def job_power():
    names = {("source", 1): "発電所・動いている", ("source", 0): "発電所・止まっている", ("dest", 1): "使う側・動いている", ("dest", 0): "使う側・止まっている"}
    rows = [(t, "grass", lambda i, k=k: [art(i, "power", *k)]) for k, t in names.items()]
    table("compare_power", IDEAS, rows, (28, 100, 228, 246))

    def scene(idea):
        c = field("grass", 1000, 560, 330, 30)
        for i in range(-5, 9):
            c.put(art("now", "sidewalk", 0), i, 2)
            c.put(road(3, 0), i, 2, dx=-128, dy=-64)
        for i, n in enumerate(("workshop", "warehouse", "factory")):
            c.put(building(n), i, 0)
        for i in (4, 5):
            c.put(G.ground("now", "snow"), i, 1)
        for i, k in enumerate((("source", 1), ("source", 0), ("dest", 1), ("dest", 0), ("source", 1), ("dest", 1))):
            c.put(art(idea, "power", *k), i, 1)
        return c.im
    stack("scene_power", "工場の前。右の 2 つは雪の升に置いた物", scene)


def job_tunnel():
    rows = [("平ら（0 番）", "dark", lambda i: [art(i, "tunnel", 0)]), ("坂（12 番）", "dark", lambda i: [art(i, "tunnel", 12)])]
    table("compare_tunnel", IDEAS, rows, (0, 90, 256, 256))

    def scene(idea):
        c = field("dark", 1240, 520, 748, -60)
        c.im[:] = 0
        rail = "rail/pak256_rail"
        for i in range(-5, 3):
            c.put(art(idea, "tunnel", 0), i, 2)
            c.put(road(3, 0, rail), i, 2, dx=-128, dy=-64)
        c.put(art(idea, "tunnel", 9), 3, 2, z=-1)
        c.put(road(1, 1, rail), 3, 2, z=-1, dx=-128, dy=-64)
        for i in range(4, 9):
            c.put(art(idea, "tunnel", 0), i, 2, z=-1)
            c.put(road(3, 0, rail), i, 2, z=-1, dx=-128, dy=-64)
        for i in range(-1, 2):                         # つなぎ目を見る、線路の無い面
            for j in range(3, 5):
                c.put(art(idea, "tunnel", 0), i, j)
        return c.im
    stack("scene_tunnel", "地下の表示のトンネル（右は 1 段の坂）", scene)


JOBS = {"construction": job_construction, "sidewalk": job_sidewalk, "fence": job_fence, "oneway": job_oneway, "power": job_power, "tunnel": job_tunnel}

if __name__ == "__main__":
    for key in sys.argv[1:] or JOBS:
        JOBS[key]()
