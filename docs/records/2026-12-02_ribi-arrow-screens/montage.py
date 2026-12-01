"""#237: shoot.py の直す前と後の画面を、区画の座標の見出しを付けて並べる。MIT License。

リポジトリの直下で（Pillow が要る）:
    python -X utf8 docs/records/2026-12-02_ribi-arrow-screens/montage.py <直す前の出力> <直した後の出力>
出力はこのフォルダの PNG と、サイトの site/public/spec/gui-screen-arrow.png。見出しの文字は Windows のメイリオ。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

BEFORE, AFTER = (os.path.abspath(a) for a in sys.argv[1:3])
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
CX, CY = 896, 575               # gui.jump で飛んだタイルの画面の位置
BAR = 28
GAP = 8
WHITE = (255, 255, 255)
SEASONS = (("summer", 0, "夏"), ("snow", 220, "雪の気候"))
NAMES = {1: "北", 2: "東", 4: "南", 8: "西"}


def crop(folder, name, w, h):
    return Image.open(os.path.join(folder, name + ".png")).convert("RGB").crop((CX - w // 2, CY - h // 2, CX + w // 2, CY + h // 2))


def labelled(im, label):
    out = Image.new("RGB", (im.width, im.height + BAR), (0, 0, 0))
    out.paste(im, (0, BAR))
    ImageDraw.Draw(out).text((7, 2), label, font=FONT, fill=WHITE)
    return out


def pair(name, w, h, label):
    a, b = crop(BEFORE, name, w, h), crop(AFTER, name, w, h)
    out = Image.new("RGB", (w * 2 + 2, h), (255, 0, 0))
    out.paste(a, (0, 0))
    out.paste(b, (w + 2, 0))
    return labelled(out, f"{label}  左: 直す前 / 右: 直した後")


def grid(cells, cols, path):
    w, h = cells[0].size
    rows = (len(cells) + cols - 1) // cols
    out = Image.new("RGB", (w * cols + GAP * (cols - 1), h * rows + GAP * (rows - 1)), WHITE)
    for i, c in enumerate(cells):
        out.paste(c, ((i % cols) * (w + GAP), (i // cols) * (h + GAP)))
    out.save(path, optimize=True)


for tag, ox, ja in SEASONS:
    cells = []
    for r in range(1, 16):
        x, y = 40 + 6 * ((r - 1) % 5) + ox, 40 + 6 * ((r - 1) // 5)
        dirs = "".join(v for k, v in NAMES.items() if r & k)
        cells.append(pair(f"{tag}_star{r:02d}", 520, 280, f"{ja} 番号 {r}（{dirs}） 中心 ({x},{y})"))
    grid(cells, 2, os.path.join(HERE, f"stars_{tag}.png"))

    scenes = (("block", "3×3 の道（中心 (41,71)）", 41, 71),
              ("straight_ew", "二方向の直線 東西 (52,71)", 52, 71),
              ("straight_ns", "二方向の直線 南北 (60,71)", 60, 71),
              ("oneway_ew", "一方通行 東向き y=82・西向き y=84 (43,83)", 43, 83),
              ("oneway_ns", "一方通行 南向き x=50・北向き x=52 (51,83)", 51, 83),
              ("oneway_bend", "一方通行の曲がり (59,83)", 59, 83),
              ("slope", "坂を越える二方向の道 (73,71)", 73, 71))
    cells = [pair(f"{tag}_{n}", 720, 460, f"{ja} {t.replace(f'({x},{y})', f'({x + ox},{y})')}") for n, t, x, y in scenes]
    grid(cells, 1, os.path.join(HERE, f"scenes_{tag}.png"))

grid([pair("summer_rail", 720, 460, "夏 道路と線路 (52,75)")], 1, os.path.join(HERE, "rail.png"))
grid([labelled(crop(AFTER, "summer_car", 720, 460), "直した後 街の車と矢印 一方通行 (43,83)")], 1, os.path.join(HERE, "car.png"))

grid([labelled(crop(AFTER, "summer_block", 600, 340), "交差点と曲がり（夏）"),
      labelled(crop(AFTER, "snow_oneway_bend", 600, 340), "一方通行の曲がり（雪の気候）")],
     2, os.path.join("site", "public", "spec", "gui-screen-arrow.png"))
print("OK")
