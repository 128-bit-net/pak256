"""小型の蒸気機関車と初期の路面電車の見本（#1328）を並べて見せる絵を作る（numpy と Pillow）。ゲームの画面ではなく、本体の組み立てをまねた絵。MIT License。

    python -X utf8 docs/records/2026-12-26_era-1900-rail-ideas/compose.py [絵の種類 ...]   種類は JOBS の名前（省くと全部）

- 色はどの絵も、ゲームと同じ 8 段きざみ（各色を 8 の倍数へ切り捨て）。会社の色は最初の会社の青。
- 線路・道・架線・地面・建物・今の車両は、リポジトリの今の絵。置き方は 2026-12-24_vehicle-variety-ideas/compose.py の部品を使う。
- 1/2・1/4 は、絵 1 枚ずつを本体の縮め方（tools/zoom_preview.py の rezoom）で縮めてから置く。見やすいように、縮めた絵を拡大した図も付ける。
- 夜は近似（普通の色に 0.75^3、青は 0.83^3 を掛け、灯りの色だけをそのまま残す）。
"""
import importlib.util
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
_spec = importlib.util.spec_from_file_location("variety_compose", os.path.join(HERE, "..", "2026-12-24_vehicle-variety-ideas", "compose.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)
W, V = C.W, C.V
GREY = (112, 120, 104)
C.NOW.update({n: (os.path.join(HERE, "sheets", n), 512 if n.startswith("loco") else 256, k, 0)
              for n, k in (("loco_a", 6), ("loco_b", 8), ("tram_a", 5), ("tram_b", 5))})
C.NOW.update({"steam": ("rail/steam_loco/steam_loco", 512, 10, 0), "coach": ("rail/passenger_coach/passenger_coach", 512, 12, 0),
              "coal_wagon": ("rail/coal_wagon/coal_wagon", 512, 5, 1), "tram_now": ("tram/tramcar/tramcar", 256, 7, 0)})
NAMES = {"loco_a": "機関車 案 A（タンク式）", "loco_b": "機関車 案 B（炭水車付き）", "tram_a": "路面電車 案 A（二重屋根・前が開く）", "tram_b": "路面電車 案 B（丸屋根・前にガラス）",
         "steam": "今の蒸気機関車", "tram_now": "今の路面電車"}
_small = {}


def shrink(im, den):
    """絵 1 枚を本体の縮め方で 1/den にする: (絵, 左, 上)。左・上はセルの左上（512 のセルは、ずらしの後）から"""
    key = (im.tobytes(), im.shape, den)
    if key not in _small:
        off = (-128, -128) if im.shape[0] == 512 else (0, 0)
        px = C.zoom_preview.rezoom(Image.fromarray(im), 1, den, off)
        xs, ys = [p[0] for p in px] or [0], [p[1] for p in px] or [0]
        out = np.zeros((max(ys) - min(ys) + 1, max(xs) - min(xs) + 1, 4), np.uint8)
        for (x, y), c in px.items():
            out[y - min(ys), x - min(xs)] = c
        _small[key] = out, min(xs), min(ys)
    return _small[key]


class Canvas(W.Canvas):
    """W.Canvas の、縮めて置く版（den = 1 はそのまま）"""
    den = 1

    def put(self, cell, i, j, z=0, dx=0, dy=0):
        if self.den == 1:
            return super().put(cell, i, j, z, dx, dy)
        x, y = self.ox + int((i - j) * 128) + dx - 128, self.oy + int((i + j) * 64) - 32 * z + dy - 128
        im, ax, ay = shrink(cell, self.den)
        x, y = x // self.den + ax, y // self.den + ay
        h, w = self.im.shape[:2]
        x0, y0, x1, y1 = max(0, x), max(0, y), min(w, x + im.shape[1]), min(h, y + im.shape[0])
        if x0 < x1 and y0 < y1:
            src = im[y0 - y:y1 - y, x0 - x:x1 - x]
            m = src[..., 3] >= 128
            self.im[y0:y1, x0:x1][m] = src[..., :3][m]


class Scene(C.Scene):
    def __init__(self, w, h, ox, oy, night=False, den=1):
        super().__init__(w, h, ox, oy, False, night)
        self.c = Canvas(w // den, h // den, ox, oy)
        self.c.den = den


def scale(im, k):
    return im.resize((im.width * k, im.height * k), 0)


def title(im, s, size=15):
    W.label(im, (10, 8), s, size)
    return im


def grid(rows, gap=6, bg=C.DARK):
    w = max(sum(i.width for i in r) + gap * (len(r) - 1) for r in rows)
    h = sum(max(i.height for i in r) for r in rows) + gap * (len(rows) - 1)
    out, y = Image.new("RGB", (w, h), bg), 0
    for r in rows:
        x = 0
        for i in r:
            out.paste(i, (x, y))
            x += i.width + gap
        y += max(i.height for i in r) + gap
    return out


def save(im, name):
    name = name.replace("_", "-")   # 画像の名前はハイフン区切り（PR の本文で、下線の入った画像の行が崩れた）
    if im.getcolors(256):
        im = W.indexed(im)
    path = os.path.join(HERE, name + ".png")
    im.save(path, optimize=True)
    print(name, im.size, os.path.getsize(path) // 1024, "KiB", flush=True)


# ---------------------------------------------------------------- 案ごとの絵

def job_ideas():
    """案ごとに、上の段が等倍の 8 方向、下の 2 段が 3 倍"""
    for n in ("loco_a", "loco_b", "tram_a", "tram_b"):
        cells = [C.joined((n,), d, 4, GREY)[0] for d in C.DIRS]
        rows = [cells] + [[scale(i, 3) for i in cells[k:k + 4]] for k in (0, 4)]
        w = max(sum(i.width for i in r) + 8 * len(r) for r in rows)
        out, y = Image.new("RGB", (w, sum(max(i.height for i in r) + 28 for r in rows) + 30), GREY), 34
        for q, r in enumerate(rows):
            x = 4
            for k, i in enumerate(r):
                C.text(out, (x + 2, y), C.DIRS[k if q == 0 else k + 4 * (q - 1)], 14)
                out.paste(i, (x, y + 18))
                x += i.width + 8
            y += max(i.height for i in r) + 28
        save(title(out, f"{NAMES[n]}　上 = 等倍、下 = 3 倍"), n)


def job_compare():
    """今の物と並べた形: 3 倍・1/2・1/4（縮めた物は同じ大きさに拡大）"""
    for key, names in (("loco", ("loco_a", "loco_b", "steam")), ("tram", ("tram_a", "tram_b", "tram_now"))):
        rows = []
        for n in names:
            r = [scale(C.joined((n,), d, 4, GREY)[0], 3) for d in ("sw", "s")]
            for den in (2, 4):
                for d in ("sw", "s"):
                    sc = Scene(320, 256, 160 if d != "sw" else 80, 150, den=den)
                    sc.c.im[:] = GREY
                    sc.vehicle(n, d, 0, 0)
                    v = np.asarray(sc.image())
                    m = (v != np.array(GREY, np.uint8) & 248).any(-1)
                    ys, xs = np.where(m.any(1))[0], np.where(m.any(0))[0]
                    im = Image.fromarray(v[max(0, ys[0] - 2):ys[-1] + 3, max(0, xs[0] - 2):xs[-1] + 3])
                    r.append(scale(im, 3 * den // 2 if den == 2 else 6))
            rows.append((NAMES[n].replace("（", "\n（"), r))
        ws = [max(r[i].width for _, r in rows) for i in range(6)]
        out, y = Image.new("RGB", (168 + sum(ws) + 48, 28 + sum(max(i.height for i in r) + 8 for _, r in rows)), GREY), 28
        x = 168
        for w, t in zip(ws, ("3 倍", "", "1/2 の絵を 3 倍", "", "1/4 の絵を 6 倍", "")):
            C.text(out, (x + 2, 6), t, 14)
            x += w + 8
        for t, r in rows:
            for q, line in enumerate(t.split("\n")):
                C.text(out, (8, y + 10 + 20 * q), line, 14)
            x = 168
            for w, i in zip(ws, r):
                out.paste(i, (x, y))
                x += w + 8
            y += max(i.height for i in r) + 8
        save(out, f"compare_{key}")


# ---------------------------------------------------------------- 線路の上

TRAINS = (("今の蒸気機関車 + 客車 2 両", ("steam", "coach", "coach")), ("案 A + 客車 2 両", ("loco_a", "coach", "coach")), ("案 B + 客車 2 両", ("loco_b", "coach", "coach")),
          ("案 A + 石炭の貨車 3 両", ("loco_a",) + ("coal_wagon",) * 3), ("案 B + 石炭の貨車 3 両", ("loco_b",) + ("coal_wagon",) * 3))


def railway(axis, den=1, night=False):
    """5 本の線路に 1 編成ずつ（奥から TRAINS の順）。axis EW = 右下へ進む編成（e 向き）、NS = 左下へ進む編成（s 向き）"""
    ew = axis == "EW"
    w, h = 800, 660
    sc = Scene(w, h, *((400, 60) if ew else (400, 60)), night=night, den=den)
    sc.fill()
    for k, (t, names) in enumerate(TRAINS):
        c, head = k - 0.0, 0.75 + 0.6 * k      # 線路の位置と、先頭の基準点の位置（升）
        for a in range(-9, 11):
            sc.way(C.RAIL, axis.lower(), *((a, c) if ew else (c, a)))
        sc.convoy(names, [(-9.5, c), (12.5, c)] if ew else [(c, -9.5), (c, 12.5)], 9.5 + head)
    im = sc.image()
    if den == 1:
        for k, (t, _) in enumerate(TRAINS):   # 編成の先の、空いた線路の上に名前
            a = 0.75 + 0.6 * k + 0.2
            x, y = (a, k) if ew else (k, a)
            px, py = sc.ox + int((x - y) * 128), sc.oy + 64 + int((x + y) * 64)
            W.label(im, (px + 10 if ew else max(8, px - 172), py - 4), t, 12)
    return im


def job_rail():
    for axis, t in (("EW", "e"), ("NS", "s")):
        save(railway(axis), f"rail_{t}")
    for den in (2, 4):
        im = grid([[railway(ax, den) for ax in ("EW", "NS")]])
        save(im if den == 2 else scale(im, 2), "rail_half" if den == 2 else "rail_quarter_x2")
    save(joints(), "joints_3x")


def joints():
    """連結したときの、連結器の高さと車体の高さのつり合い（3 倍）。真横（sw）と斜め（s）"""
    rows = []
    for d in ("sw", "s"):
        cells = []
        for q, u in (("coach", "客車"), ("coal_wagon", "石炭の貨車")):
            for n, t in (("loco_a", "案 A"), ("loco_b", "案 B"), ("steam", "今の蒸気機関車")):
                im = scale(C.joined((n, q), d, 3, GREY)[0], 3)
                out = Image.new("RGB", (im.width, im.height + 20), GREY)
                out.paste(im, (0, 20))
                C.text(out, (6, 2), f"{t} + {u}", 14)
                cells.append(out)
        rows += [cells[:2], cells[2:4], cells[4:]]
    return grid(rows, bg=GREY)


# ---------------------------------------------------------------- 街の軌道

HOUSES = ("row_house", "office_brick", "shop", "house_small", "office_stone", "row_house", "house_wide", "shop", "house_small", "office_brick")


def street(axis, den=1, night=False, trams=(("tram_a", 1.4), ("tram_b", 0.4), ("tram_now", -0.6)), size=(860, 400)):
    """街の道路の軌道と架線に、案 A・案 B・今の路面電車を手前から並べる"""
    ew = axis == "EW"
    sc = Scene(*size, size[0] // 2, size[1] // 2 - 70, night=night, den=den)
    sc.fill()
    for a in range(-8, 9):
        x, y = (a, 0) if ew else (0, a)
        sc.back.append((x + y - 0.5, W.sprite("objects/gui/sidewalk.png", 0, 0), x, y, 0, 0))
        for p in (C.ROAD, C.TRACK):
            sc.way(p, axis.lower(), x, y)
        sc.wire(C.CAT_TRAM, axis.lower(), x, y)
        im = W.sprite(f"objects/city/town_buildings/{HOUSES[(a * 3) % len(HOUSES)]}.png", 0, 0)
        if night:
            im = im.copy()
            im[..., :3] = C.darken(im[..., :3])
        sc.add(im, *((a, -1) if ew else (-1, a)))
    for n, a in trams:
        sc.vehicle(n, "e" if ew else "s", *((a, 0) if ew else (0, a)))
    return sc.image()


def job_street():
    rows = [[title(street("EW"), "e 向き。右から 案 A・案 B・今の路面電車（等倍）", 13)], [title(street("NS"), "s 向き。左から 案 A・案 B・今の路面電車（等倍）", 13)]]
    save(grid(rows), "street")
    small = grid([[street(ax, 2) for ax in ("EW", "NS")], [scale(street(ax, 4), 2) for ax in ("EW", "NS")]])
    save(title(small, "上 = 1/2、下 = 1/4 を 2 倍に拡大", 13), "street_small")
    rows = []
    for ax, d in (("EW", "e"), ("NS", "s")):   # 架線と集電装置（3 倍）
        r = []
        for n in ("tram_a", "tram_b", "tram_now"):
            im = street(ax, trams=((n, 0.62),), size=(420, 300))
            cx = 210 + (48 if ax == "EW" else -48)
            r.append(title(scale(im.crop((cx - 72, 112, cx + 72, 212)), 3), f"{NAMES[n].split('（')[0]}　{d}　3 倍", 13))
        rows.append(r)
    save(grid(rows), "wire_3x")


def job_wire():
    """架線と集電装置の高さの確かめ（3 倍）: 道路と軌道を外し、架線の絵だけを橙にした"""
    rows = []
    for ax, d in (("ew", "e"), ("ns", "s")):
        r = []
        for n in ("tram_a", "tram_b", "tram_now"):
            sc = Scene(420, 300, 210, 80)
            sc.c.im[:] = GREY
            for a in range(-3, 4):
                for key, group in (("backimage", sc.back), ("frontimage", sc.front)):
                    x, y = (a, 0) if ax == "ew" else (0, a)
                    col, row = C.way(C.CAT_TRAM)[(key, ax, 0)]
                    im = W.sprite(f"infra/{C.CAT_TRAM}/{os.path.basename(C.CAT_TRAM)}.png", col, row, 512).copy()
                    im[..., :3] = (248, 160, 40)
                    group.append((x + y, im, x, y, -128, -64))
            sc.vehicle(n, d, *((0.62, 0) if ax == "ew" else (0, 0.62)))
            cx = 210 + (48 if ax == "ew" else -48)
            r.append(title(scale(sc.image().crop((cx - 72, 112, cx + 72, 212)), 3), f"{NAMES[n].split('（')[0]}　{d}　橙 = 架線", 13))
        rows.append(r)
    save(grid(rows), "wire_check_3x")


def job_night():
    rows = [[title(railway("EW", night=True).crop((0, 20, 800, 480)), "夜（近似）　線路", 13)], [title(street("EW", night=True).crop((30, 0, 830, 400)), "夜（近似）　街の軌道", 13)]]
    save(grid(rows), "night")
    cells = [[scale(C.joined((n,), d, 4, (48, 52, 60), night=True)[0], 3) for d in ("e", "w")] for n in ("loco_a", "loco_b", "tram_a", "tram_b")]
    save(grid([cells[0] + cells[1], cells[2] + cells[3]]), "night_3x")


def job_steps():
    """元の色（左）と、8 段きざみの色（右）。3 倍"""
    rows = []
    for pair in (("loco_a", "loco_b"), ("tram_a", "tram_b")):
        r = []
        for n in pair:
            v = C.cell(n, "e")
            x0, y0, x1, y1 = C.trim(v)
            v = v[y0 - 3:y1 + 3, x0 - 3:x1 + 3]
            rgb = v[..., :3].copy()
            rgb[v[..., 3] == 0] = GREY
            r += [scale(Image.fromarray(q), 3) for q in (rgb, rgb & 0xF8)]
        rows.append(r)
    save(grid(rows, bg=GREY), "steps8")


JOBS = {"ideas": job_ideas, "compare": job_compare, "rail": job_rail, "street": job_street, "wire": job_wire, "night": job_night, "steps": job_steps}

if __name__ == "__main__":
    for _n in sys.argv[1:] or JOBS:
        JOBS[_n]()
