"""ホームの見本（#1341）を、今の駅・線路・草・電車の絵に重ねて並べ、記録の画像を書く。MIT License。ゲームは起動しない。

    python -X utf8 docs/records/2026-12-26_platform-tiles-ideas/compose.py --out <置き場> [画像の名前 ...]

- 見本の升は render_tiles.py が build/blender/platform_tiles/cells/ に書いた物。両側ホームの見本は、奥のホームと手前のホームの絵を重ねる。
- 重ねる順: 地面 → 線路ごとに（線路 → 駅の奥の絵 → 電車 → 駅の手前の絵）。奥の線路から手前の線路へ。
- 色は本体と同じく 8 の倍数へ切り捨てる（raw=True の図だけ元の色）。1/2・1/4 は tools/zoom_preview.py の、本体と同じ縮め方（升の絵ごとに縮めてから重ねる）。
- 夜は tools/art_history.py の、本体の光る色の表と暗さの目安。
- 並びの記号: . = 今の駅、A・B = 屋根の無いホーム、1・2 = 待合室のあるホーム、空白 = 駅なし。
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont, ImageStat

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import art_history  # noqa: E402
from zoom_preview import cell, rezoom  # noqa: E402

CELLS = os.path.join(ROOT, "build", "blender", "platform_tiles", "cells")
STOPS = os.path.join(ROOT, "objects", "station", "rail_stops")
RAIL = os.path.join(ROOT, "infra", "rail", "pak256_rail", "pak256_rail.png")
GROUND = os.path.join(ROOT, "objects", "ground", "temperate", "texture-climate.png")
FONT = next((p for p in ("/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf", "C:/Windows/Fonts/meiryo.ttc") if os.path.isfile(p)), None)
KIND = {"A": "open_a", "B": "open_b", "1": "wait_1", "2": "wait_2"}
DIRS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")
WAYS = (("EW", "東西"), ("NS", "南北"))
NOW, MIX1, MIX2 = "..........", "BB..2...BB", ".2B.2B.2B."
PAPER, INK = (255, 255, 255), (20, 22, 26)
TRAIN = (("emu_2", 0), ("emu_trailer_2", 1), ("emu_trailer_2", 2), ("emu_trailer_2", 3))
_memo = {}


def sheet(path, col, row, size=256):
    key = (path, col, row)
    if key not in _memo:
        with Image.open(path) as im:
            _memo[key] = cell(im, col, row, size).convert("RGBA")
    return _memo[key]


def grass(snow, soft=False):
    """平らな地面の 1 升。soft は、10 升を並べた図のために模様を 3 割に弱めた物（駅が見やすく、画像も小さい）。"""
    key = ("grass", snow, soft)
    if key not in _memo:
        im = sheet(GROUND, 7 if snow else 4, 0).copy()
        if soft:
            rgb = im.convert("RGB")
            mean = tuple(round(v) for v in ImageStat.Stat(rgb, im.getchannel("A")).mean)
            im = Image.blend(Image.new("RGB", im.size, mean), rgb, 0.3).convert("RGBA")
        mask = Image.new("L", im.size, 0)
        for k in range(1, 128):
            w = 4 * min(k, 128 - k)
            mask.paste(255, (128 - w // 2, 128 + k, 128 + w // 2, 129 + k))
        im.putalpha(mask)
        _memo[key] = im
    return _memo[key]


def shrink(im, den):
    if den == 1:
        return im
    key = ("shrink", id(im), den)
    if key not in _memo:
        out = Image.new("RGBA", (im.width // den + 2, im.height // den + 2))
        px = out.load()
        for (x, y), c in rezoom(im, 1, den).items():
            if 0 <= x < out.width and 0 <= y < out.height:
                px[x, y] = c
        _memo[key] = out
    return _memo[key]


def layout(axis, k, n):
    """連なりの k 番目（奥の端が 0）の向き 0〜7。"""
    i = 6 if n == 1 else 4 if k == 0 else 2 if k == n - 1 else 0
    return i + (axis == "EW")


def station(kind, side, i, snow):
    """(奥の絵の並び, 手前の絵の並び)。side は near・far・both。"""
    s, row = "_snow" if snow else "", 3 if snow else 0
    if kind == ".":
        if side == "both":
            path = os.path.join(STOPS, "train_station_both.png")
            return [sheet(path, i, row)], [sheet(path, i, row + 1)]
        path = os.path.join(STOPS, "train_station.png")
        return ([sheet(path, i, row)], [sheet(path, i, row + 1)]) if side == "near" else ([sheet(path, i + 8, row)], [])
    get = lambda n: sheet(os.path.join(CELLS, KIND[kind], f"{n}{i}{s}.png"), 0, 0)      # noqa: E731
    back = ([get("far_b")] if side != "near" else []) + ([get("near_b")] if side != "far" else [])
    return back, ([get("near_f")] if side != "far" else [])


class View:
    """升の座標（x = 東・y = 南）で絵を置く画面。o は升 (0, 0) の中心の画素（等倍）。"""

    def __init__(self, w, h, o, snow=False, den=1, ground=True, soft=False):
        self.im, self.o, self.snow, self.den = Image.new("RGBA", (w // den, h // den), PAPER + (255,)), o, snow, den
        if ground:
            tiles = [(x, y) for x in range(-12, 26) for y in range(-12, 26)]
            for x, y in sorted(tiles, key=sum):
                self.put(grass(snow, soft), (128, 192), x, y)

    def put(self, im, anchor, x, y):
        d = self.den
        px = round((self.o[0] + (x - y) * 128 - anchor[0]) / d)
        py = round((self.o[1] + (x + y) * 64 - anchor[1]) / d)
        if px >= self.im.width or py >= self.im.height or px + im.width // d <= 0 or py + im.height // d <= 0:
            return
        im = shrink(im, d)
        left, top = max(0, -px), max(0, -py)
        if left < im.width and top < im.height:
            self.im.alpha_composite(im.crop((left, top, im.width, im.height)), (px + left, py + top))

    def line(self, axis, side, kinds, at=(0, 0), train=None, extra=1, layers="bcf"):
        """1 本の線路と駅。kinds は奥の端からの並び、at は奥の端の升、train は先頭の位置（升）と向き、extra は駅の先へ伸ばす線路の升の数。"""
        n = len(kinds)
        spot = lambda k: (at[0] + k, at[1]) if axis == "EW" else (at[0], at[1] + k)      # noqa: E731
        for k in range(-extra, n + extra):
            self.put(sheet(RAIL, 3 if axis == "EW" else 2, 4 if self.snow else 0, 512), (256, 256), *spot(k))
        art = [station(q, side, layout(axis, k, n), self.snow) for k, q in enumerate(kinds)]
        for k, (back, _) in enumerate(art):
            for im in back:
                self.put(im, (128, 192), *spot(k))
        if train is not None and "c" in layers:
            for name, j in reversed(TRAIN):
                path = os.path.join(ROOT, "objects", "vehicle", "rail", name, f"{name}.png")
                self.put(sheet(path, DIRS.index("e" if axis == "EW" else "s"), 0, 512), (256, 320), *spot(train - 0.75 * j))
        if "f" in layers:
            for k, (_, front) in enumerate(art):
                for im in front:
                    self.put(im, (128, 192), *spot(k))

    def done(self, night=False, raw=False):
        out = self.im.convert("RGB")
        if night:
            out = art_history.recolor(out, lambda p: art_history.NIGHT_LIGHTS.get(p) or art_history.darken(p))
        return out if raw else out.point(lambda v: v & 0xF8)


def label(im, text, size=20):
    font = ImageFont.truetype(FONT, size)
    while font.getlength(text) > im.width - 12 and size > 11:
        size -= 1
        font = ImageFont.truetype(FONT, size)
    out = Image.new("RGB", (im.width, im.height + size + 12), PAPER)
    out.paste(im, (0, size + 12))
    ImageDraw.Draw(out).text((6, 5), text, fill=INK, font=font)
    return out


def grid(rows, gap=8):
    out = Image.new("RGB", (max(sum(i.width for i in r) + gap * (len(r) - 1) for r in rows), sum(max(i.height for i in r) for r in rows) + gap * (len(rows) - 1)), PAPER)
    y = 0
    for r in rows:
        x = 0
        for i in r:
            out.paste(i, (x, y))
            x += i.width + gap
        y += max(i.height for i in r) + gap
    return out


def big(im, k=3):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


# ---- 1 升の見本 ----
def one(kind, side, axis, snow=False, night=False, w=258, h=186, near=False):
    """連なりの中ほどの 1 升。まわりは草と線路。near なら、ホームを画面の中央に寄せる。"""
    c = {"near": 0.25, "far": -0.25}.get(side, 0) if near else 0
    x, y = (0, c) if axis == "EW" else (c, 0)
    v = View(w, h, (w // 2 - round((x - y) * 128), h // 2 + 14 - round((x + y) * 64)), snow, soft=True)
    n = 3
    spot = (0, 0)
    v.put(sheet(RAIL, 3 if axis == "EW" else 2, 4 if snow else 0, 512), (256, 256), *spot)
    back, front = station(kind, side, layout(axis, 1, n), snow)
    for im in back + front:
        v.put(im, (128, 192), *spot)
    return v.done(night)


SIDES = (("near", "手前のホーム"), ("far", "奥のホーム"), ("both", "両側"))


def idea(kind, title):
    small = [[label(one(kind, s, a, snow), f"{t}・{d}・{'雪' if snow else '夏'}", 14) for a, d in WAYS for s, t in SIDES] for snow in (False, True)]
    large = [[label(big(one(kind, s, a, h=150, near=True)), f"3 倍: {t}・{d}") for s, t in SIDES[:2]] for a, d in WAYS]
    return grid([[label(grid(small), f"{title}（等倍。連なりの中ほどの 1 升）", 24)], *large])


# ---- 10 升 ----
def strip(axis, side, kinds, den=1, snow=False, night=False, train=None, n=10, raw=False):
    """n 升の駅を画面に収めた 1 枚。片側（pair）は、奥のホームの線路と手前のホームの線路を向かい合わせに置く。"""
    pair = side == "pair"
    w = (n + 1 + pair) * 128 + 48
    h = (n + 1 + pair) * 64 + 96
    ox = 128 + 32 + (128 if pair else 0) if axis == "EW" else w - 160 - (128 if pair else 0)
    v = View(w, h, (ox, 64 + 62), snow, den, soft=True)
    lines = (("far", 0), ("near", 1)) if pair else ((side, 0),)
    for s, off in lines:
        v.line(axis, s, kinds, (0, off) if axis == "EW" else (off, 0), None if train is None else train + (0.6 if off else 0))
    return v.done(night, raw)


def stacked(axis, side, rows, den=1, **kw):
    """同じ向きの列を縦にずらして重ね、1 枚に並べる。rows は (並び, 題)。"""
    pair = side == "pair"
    n, step = len(rows[0][0]), 3 if pair else 2
    snow, night, train = kw.get("snow", False), kw.get("night", False), kw.get("train")
    m = len(rows)
    w = (n + 1 + pair) * 128 + 16
    h = (n + pair) * 64 + 128 * step * (m - 1) + 190
    ox = 144 + (128 if pair else 0) if axis == "EW" else w - 144 - (128 if pair else 0)
    v = View(w, h, (ox, 112), snow, den, soft=True)
    for r, (kinds, _) in enumerate(rows):
        for s, off in ((("far", 0), ("near", 1)) if pair else ((side, 0),)):
            at = (r * step, r * step + off) if axis == "EW" else (r * step + off, r * step)
            v.line(axis, s, kinds, at, None if train is None else train + (0.6 if off else 0))
    out = v.done(night)
    size = max(14, 26 // den)                            # 番号は、列の奥の端の外の余白に置く
    page = Image.new("RGB", (out.width + size + 6, out.height), PAPER)
    page.paste(out, (size + 6 if axis == "EW" else 0, 0))
    d, font = ImageDraw.Draw(page), ImageFont.truetype(FONT, size)
    for r, (_, text) in enumerate(rows):
        d.text((3 if axis == "EW" else out.width + 3, (112 + r * step * 128) // den - size // 2), text[0], fill=INK, font=font)
    return page


LEGEND = "① 今の升だけ　② 両端 2 升を屋根なし・中に待合室 1 升　③ 今・待合室・屋根なしを 3 升ごと"


def rows(ideas="B2"):
    o, w = ideas
    swap = lambda s: s.replace("B", o).replace("2", w)      # noqa: E731
    return ((NOW, "① 今の升だけ"), (swap(MIX1), "② 両端 2 升を屋根なし・中に待合室 1 升"), (swap(MIX2), "③ 今・待合室・屋根なしを 3 升ごと"))


# ---- 境の拡大 ----
def joint(axis, side, kinds, k, snow=False, w=262, h=176):
    """kinds の k 番目と k+1 番目の境を中央にした切り抜き（3 倍）。"""
    n = len(kinds)
    a = k + 0.5
    c = 0.25 if side == "near" else -0.25
    x, y = (a, c) if axis == "EW" else (c, a)
    v = View(w, h, (w // 2 - round((x - y) * 128), h // 2 + 10 - round((x + y) * 64)), snow)
    v.line(axis, side, kinds, extra=1 if n else 0)
    return big(v.done())


def joints(kinds):
    out = []
    for axis, side, k, t in (("EW", "near", 1, "手前・東西: 今の升 → 見本"), ("EW", "near", 2, "手前・東西: 見本 → 今の升"),
                             ("NS", "far", 1, "奥・南北: 今の升 → 見本"), ("NS", "far", 2, "奥・南北: 見本 → 今の升")):
        out.append([label(joint(axis, side, f"..{q}..", k), f"案 {q}  {t}（奥の端から）") for q in kinds])
    return grid(out)


def trains():
    """停まった電車（3 倍の寄り）。"""
    out = []
    for q in "B2":
        r = []
        for axis, side in (("EW", "near"), ("NS", "far")):
            w, h = 262, 190
            x, y = (2, 0.1) if axis == "EW" else (-0.1, 2)
            v = View(w, h, (w // 2 - round((x - y) * 128), h // 2 - round((x + y) * 64)))
            v.line(axis, side, f"..{q}..", train=3.35)
            r.append(label(big(v.done()), f"案 {q} に停まった電車（{'手前' if side == 'near' else '奥'}のホーム・{dict(WAYS)[axis]}、3 倍）"))
        out.append(r)
    return grid(out)


def combos():
    """案の組み合わせを同じ混ぜ方（③）で比べる（1/2）。"""
    out = []
    for axis, d in WAYS[:1]:
        out.append([label(strip(axis, "pair", MIX2.replace("B", o).replace("2", w), 2), f"③ の混ぜ方で 屋根なし {o} + 待合室 {w}（{d}、1/2）", 17) for o, w in ("A1", "B1")])
        out.append([label(strip(axis, "pair", MIX2.replace("B", o).replace("2", w), 2), f"③ の混ぜ方で 屋根なし {o} + 待合室 {w}（{d}、1/2）", 17) for o, w in ("A2", "B2")])
    return grid(out)


def small(side, title):
    half = [label(stacked(a, side, rows(), 2), f"{title}・{d}（1/2）", 18) for a, d in WAYS]
    quarter = [label(stacked(a, side, rows(), 4), f"{title}・{d}（1/4）", 16) for a, d in WAYS]
    return label(grid([half, quarter]), LEGEND)


def island():
    """島式（手前のホームと、1 本手前の線路の奥のホームを背中合わせに置く）。5 升、等倍。"""
    out = []
    for axis, d in WAYS:
        v = View(792, 520, (224, 126) if axis == "EW" else (568, 126), soft=True)
        for s, off in (("near", 0), ("far", 1)):
            v.line(axis, s, ".2B2.", (0, off) if axis == "EW" else (off, 0))
        out.append(label(v.done(), f"島式・{d}・5 升（今・2・B・2・今、等倍）"))
    return grid([out])


def nights():
    """夜の 1 升（3 倍）。"""
    return grid([[label(big(one(q, s, a, night=True, h=150, near=True)), f"夜: 案 {q}（{t}・{dict(WAYS)[a]}、3 倍）") for q in p] for p, s, t, a in (("B2", "near", "手前のホーム", "EW"), ("12", "far", "奥のホーム", "NS"))])


def steps():
    """元の色と、8 段きざみの色（3 倍）。"""
    out = []
    for q in "B2":
        v = View(262, 130, (131, 40))
        v.line("EW", "near", f".{q}.", (-1, 0))
        out.append([label(big(v.done(raw=raw)), f"案 {q}: {'元の PNG の色' if raw else 'ゲームの 8 段きざみの色'}（3 倍）") for raw in (True, False)])
    return grid(out)


def jobs():
    out = {f"idea-{k}": (lambda k=k, t=t: idea(k, t)) for k, t in (
        ("A", "屋根の無いホーム A: 今の屋根の端のまま"), ("B", "屋根の無いホーム B: 短いガラスの庇"),
        ("1", "待合室のあるホーム 1: 柱の間の小さな囲い"), ("2", "待合室のあるホーム 2: 張り出した長い囲いとガラスの屋根"))}
    for side, name, t in (("pair", "pair", "片側（向かい合わせ）"), ("both", "both", "両側のホーム")):
        for a, d in (WAYS[:1] if side == "pair" else WAYS[1:]):      # もう一方の向きは small-* の図で見る
            out[f"row-{name}-{a.lower()}"] = lambda a=a, d=d, side=side, t=t: label(label(stacked(a, side, rows()), LEGEND), f"{t}・{d}・10 升（等倍。屋根なし B・待合室 2）", 24)
        out[f"small-{name}"] = lambda side=side, t=t: small(side, t)
    out.update({
        "combos": combos,
        "joint-open": lambda: joints("AB"),
        "joint-wait": lambda: joints("12"),
        "train-close": trains,
        "train-row": lambda: grid([[label(strip("EW", "pair", MIX2, train=6.4), "③ に電車 4 両が停まった所（片側・東西、等倍）", 22)]]),
        "night": lambda: label(label(stacked("EW", "pair", rows()[1:], night=True), LEGEND), "夜（片側・東西・10 升、等倍。灯の下の床の光は入れていない）", 24),
        "night-close": nights,
        "snow": lambda: label(label(stacked("NS", "pair", rows()[1:], snow=True), LEGEND), "雪（片側・南北・10 升、等倍）", 24),
        "island": island,
        "steps": steps,
    })
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("names", nargs="*", help="書く画像（省くと全部）")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    todo = jobs()
    for name in a.names or todo:
        im = todo[name]()
        im.save(os.path.join(a.out, f"{name}.png"))
        print(name, im.size, flush=True)


if __name__ == "__main__":
    main()
