"""コンクリートの道の案の、見比べる絵を作る（#1530。numpy と Pillow）。ゲームの画面ではなく、リポジトリの絵を重ねた物。MIT License。

    python -X utf8 docs/records/2026-12-29_concrete-road-refine/compose.py [観点の番号 ... | --sets 案 組 ...] [--out フォルダ]

- 番号を渡すと、観点ごとに「土台・案 1・案 2」を横に並べる（省くと、描いてある観点の全部）。--sets は、土台と、渡した案・組を並べる（例 --sets 1=2 "1=2,3=1"）。
- 絵は build/concrete/compare/ に出る。<名前>_1x.png は等倍（交差点と曲がりの道・直線 8 升・雪・坂・石畳と歩道の隣・夜）、<名前>_3x.png は最近傍の 3 倍。
- シートは、先に draw_rounds.py で build/concrete/<名前>/sheet.png に描いておく。
- 色はゲームと同じ 8 段きざみ（各色を 8 の倍数へ切り捨て）。夜は近似（普通の色に 0.75^3、青は 0.83^3。赤・青は 8、緑は 4 の倍数へ切り捨て）。
"""
import functools
import importlib.util
import io
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
import picks  # noqa: E402

_spec = importlib.util.spec_from_file_location("ground_compose", os.path.join(HERE, "..", "2026-12-22_ground-river-redraw", "compose.py"))
W = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(W)
FONT = "C:/Windows/Fonts/meiryo.ttc"
SETTS = "infra/road/pak256_road_cobble/pak256_road_cobble.png"
PLAZA, APRON = "objects/station/station_plaza/station_plaza.png", "objects/airport/apron/apron.png"
# 道の口（n・s・e・w）→ シートの（行, 列）。並びは pak256_road_concrete.dat と同じ。雪は 4 行下
CELL = {"ns": (0, 2), "ew": (0, 3), "sw": (2, 0), "nw": (2, 1), "ne": (2, 2), "se": (2, 3), "nse": (3, 5), "new": (3, 6), "nsw": (3, 7), "sew": (3, 8), "nsew": (3, 9)}
SLOPE = {(0, 0, 1, 1): (12, (1, 0)), (1, 0, 0, 1): (9, (1, 1)), (1, 1, 0, 0): (3, (1, 2)), (0, 1, 1, 0): (6, (1, 3))}
SIDE = {"n": (0, -1), "s": (0, 1), "e": (1, 0), "w": (-1, 0)}
LINK = {(i, 0) for i in range(-6, 5)} | {(0, j) for j in range(-6, 4)} | {(3, 1), (3, 2), (3, 3), (2, 3), (1, 3), (4, -1), (5, -1), (5, -2), (6, -2), (6, -3)}


@functools.lru_cache(maxsize=None)
def sheet(name):
    return W.load(SETTS if name == "石畳" else os.path.join("build", "concrete", picks.folder(name), "sheet.png"))


def scene(name, w, h, ox, oy, roads, snow=False, night=False, height=None, paved={}):
    """升 (i, j) の道を並べる。i は画面の右下（東）、j は左下（南）。roads は升の集まりか {升: シートの名前}、paved は {歩道の地面の升: 上に重ねる絵か None}"""
    roads = roads if isinstance(roads, dict) else dict.fromkeys(roads, name)
    height = height or (lambda x, y: 0)
    cv = W.Canvas(w, h, ox, oy)
    for i, j in sorted(((i, j) for i in range(-16, 17) for j in range(-16, 17)), key=sum):
        x, y = ox + (i - j) * 128, oy + (i + j) * 64
        if not (-200 < x < w + 200 and -260 < y < h + 260):
            continue
        hs = [height(*p) for p in ((i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j))]
        z, corners = min(hs), tuple(v - min(hs) for v in hs)
        if (i, j) in paved:
            cv.put(W.sprite("objects/gui/sidewalk.png", 0, int(snow)), i, j, z)
            if paved[i, j]:
                cv.put(W.sprite(paved[i, j], int(snow), 0), i, j, z)
        else:
            cv.put(W.ground("new", "arctic" if snow else "temperate", corners), i, j, z)
        if (i, j) in roads:
            ways = "".join(d for d in "nsew" if (i + SIDE[d][0], j + SIDE[d][1]) in roads)
            ways = {"n": "ns", "s": "ns", "e": "ew", "w": "ew"}.get(ways, ways)
            row, col = SLOPE[corners][1] if any(corners) else CELL[ways]
            row += 4 * snow
            cv.put(sheet(roads[i, j])[row * 512:row * 512 + 512, col * 512:col * 512 + 512], i, j, z, dx=-128, dy=-64)
    im = cv.im & 0xF8
    if night:
        im = (im * np.array((0.75 ** 3, 0.75 ** 3, 0.83 ** 3))).astype(np.uint8) // (8, 4, 8) * (8, 4, 8)
    return Image.fromarray(im.astype(np.uint8))


def junctions(name, **kw):
    return scene(name, 1120, 620, 440, 190, LINK, **kw)


def straight(name, **kw):
    """直線 8 升あまり"""
    return scene(name, 1120, 600, 48, -40, {(i, 0) for i in range(-3, 12)}, **kw)


def slopes(name, **kw):
    at = lambda x, y: {0: 1, 1: 1}.get(x, 0)
    return scene(name, 1120, 330, 440, 130, {(i, 0) for i in range(-9, 9)}, height=at, **kw)


def beside(name, **kw):
    """左上からコンクリートの道、右下は石畳の道。奥の脇は駅前広場と歩道、手前の脇は空港の舗装と歩道"""
    side = {(i, j): None for i in range(-9, 9) for j in (-1, 1)}
    side.update({(-1, -1): PLAZA, (0, -1): PLAZA, (-2, 1): APRON, (-1, 1): APRON})
    return scene(name, 1120, 330, 440, 90, {(i, 0): name if i < 1 else "石畳" for i in range(-9, 9)}, paved=side, **kw)


def label(im, text, size=20):
    d, f = ImageDraw.Draw(im), ImageFont.truetype(FONT, size)
    b = d.textbbox((10, 6), text, font=f)
    d.rectangle((b[0] - 6, b[1] - 4, b[2] + 6, b[3] + 4), fill=(20, 20, 22))
    d.text((10, 6), text, font=f, fill=(255, 255, 255))
    return im


def grid(rows, gap=6):
    w = max(sum(i.width for i in r) + gap * (len(r) - 1) for r in rows)
    out, y = Image.new("RGB", (w, sum(r[0].height for r in rows) + gap * (len(rows) - 1)), (24, 24, 26)), 0
    for r in rows:
        x = 0
        for i in r:
            out.paste(i, (x, y))
            x += i.width + gap
        y += r[0].height + gap
    return out


def title(name):
    if name == "土台":
        return "土台（ラウンドの始め。案 B の不具合を直した物）"
    chosen = picks.parse(name)
    return name if len(chosen) > 1 else "".join(f"{k}={v} {picks.ASPECT[k]}: {picks.LABEL[k, v]}" for k, v in chosen.items())


def compare(names, out, stem):
    views = [("交差点・曲がり", junctions, {}), ("直線", straight, {}), ("雪", junctions, dict(snow=True)), ("坂", slopes, {}),
             ("石畳・歩道の隣", beside, {}), ("石畳の隣　雪", beside, dict(snow=True)), ("夜", beside, dict(night=True))]
    rows = [[label(draw(n, **kw), f"{title(n)}　{t}　等倍" if k == 0 else f"{t}　等倍") for n in names] for k, (t, draw, kw) in enumerate(views)]
    save(grid(rows), out, stem + "_1x")
    # 3 倍で見る所
    boxes = [("十字", junctions, {}, (280, 183, 600, 323)), ("丁字と曲がり", junctions, {}, (760, 380, 1080, 580)),
             ("縦の曲がり", junctions, {}, (0, 360, 320, 540)), ("雪", junctions, dict(snow=True), (760, 380, 1080, 580))]
    big = lambda im, box: im.crop(box).resize((3 * (box[2] - box[0]), 3 * (box[3] - box[1])), Image.NEAREST)
    save(grid([[label(big(draw(n, **kw), box), f"{title(n)}　{t}　3 倍" if k == 0 else f"{t}　3 倍", 22) for n in names]
               for k, (t, draw, kw, box) in enumerate(boxes)]), out, stem + "_3x")


def save(im, out, stem):
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, stem + ".png")
    im.save(path, optimize=True)
    print(f"[compose] {path} {im.size}", flush=True)


def drawn(name):
    return os.path.isfile(os.path.join(ROOT, "build", "concrete", picks.folder(name), "sheet.png"))


if __name__ == "__main__":
    args = sys.argv[1:]
    dest = os.path.join(ROOT, "build", "concrete", "compare")
    if "--out" in args:
        k = args.index("--out")
        dest = os.path.abspath(args[k + 1])
        del args[k:k + 2]
    if "--sets" in args:
        args.remove("--sets")
        compare(["土台"] + args, dest, "sets_" + ("_and_".join(picks.folder(a) for a in args)))
    else:
        for aspect in [int(a) for a in args] or list(picks.PICKS):
            names = ["土台"] + [n for n in (f"{aspect}={v}" for v in picks.PICKS[aspect]) if drawn(n)]
            if len(names) > 1:
                compare(names, dest, f"aspect_{aspect}")
            else:
                print(f"[compose] 観点 {aspect} はまだ描いていない", flush=True)
