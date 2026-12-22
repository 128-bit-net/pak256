"""#939: 差し替えの前後を、道路・歩道・草・雪の色の上に等倍と 4 倍で並べる（before_after_{cars,people}.png）。MIT License。

リポジトリの直下で:
    python -X utf8 docs/records/2026-12-22_street-redraw/compare.py
「前」は差し替えの前のコミット（BEFORE）の PNG を git show で読む。色はゲームと同じ 8 段きざみに切り捨てる。
"""
import io
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vehicles as V  # noqa: E402

BEFORE = "93f981d2"
FONT = ImageFont.truetype(r"C:/Windows/Fonts/meiryo.ttc", 16)
GROUNDS = (("道路", (40, 40, 44)), ("歩道", (168, 168, 160)), ("草", (88, 120, 56)), ("雪", (232, 236, 244)))


def sheet(path, old):
    if old:
        data = subprocess.run(["git", "show", f"{BEFORE}:{path}"], cwd=ROOT, capture_output=True, check=True).stdout
        return Image.open(io.BytesIO(data)).convert("RGBA")
    return Image.open(os.path.join(ROOT, path)).convert("RGBA")


def piece(img, d, row, size, bg, k):
    i = V.DIRECTIONS.index(d)
    c = img.crop((i * 256, row * 256, i * 256 + 256, row * 256 + 256))
    b = c.getbbox()
    x, y = (b[0] + b[2] - size[0]) // 2, (b[1] + b[3] - size[1]) // 2
    out = Image.new("RGBA", size, bg + (255,))
    out.alpha_composite(c.crop((x, y, x + size[0], y + size[1])))
    return out.convert("RGB").point(lambda v: v & 248).resize((size[0] * k, size[1] * k), 0)


def figure(name, kinds, dirs, size, k):
    """kinds: [(名前, シートのパス, 行)]。横に前・後、縦に地の色ごと。"""
    w, h = size[0] * k, size[1] * k
    block = len(dirs) * (w + 4)
    out = Image.new("RGB", (130 + 2 * (block + 16), 40 + len(GROUNDS) * len(kinds) * (h + 4)), (20, 20, 22))
    dr = ImageDraw.Draw(out)
    for col, (old, title) in enumerate(((True, "前"), (False, "後"))):
        x0 = 130 + col * (block + 16)
        dr.text((x0 + 4, 2), f"{title}（{'等倍' if k == 1 else f'{k} 倍'}）", font=FONT, fill=(255, 230, 120))
        for j, d in enumerate(dirs):
            dr.text((x0 + j * (w + 4) + w // 2, 20), d, font=FONT, fill=(230, 230, 230), anchor="ma")
        y = 40
        for gname, bg in GROUNDS:
            for label, path, row in kinds:
                img = sheet(path, old)
                for j, d in enumerate(dirs):
                    out.paste(piece(img, d, row, size, bg, k), (x0 + j * (w + 4), y))
                if col == 0:
                    dr.text((4, y + h // 2), f"{gname} {label}", font=FONT, fill=(230, 230, 230), anchor="lm")
                y += h + 4
    return out


def stack(name, parts):
    W = max(p.width for p in parts)
    out = Image.new("RGB", (W, sum(p.height + 12 for p in parts)), (20, 20, 22))
    y = 0
    for p in parts:
        out.paste(p, (0, y))
        y += p.height + 12
    out.save(os.path.join(HERE, name), optimize=True)
    print(name, out.size)


DIRS = ("s", "w", "sw", "se", "e")
cars = [(t, f"objects/citycar/citycars/{n}.png", 0) for n, t in (("small", "小型"), ("sedan", "セダン"), ("large", "大型"))]
stack("before_after_cars.png", [figure("cars", cars, ("s", "sw", "e"), (70, 44), k) for k in (4, 1)])
people = [(t, "objects/pedestrian/walkers/walkers.png", r) for r, t in enumerate(("男性", "女性", "子ども"))]
stack("before_after_people.png", [figure("people", people, V.DIRECTIONS, (20, 22), k) for k in (4, 1)])
