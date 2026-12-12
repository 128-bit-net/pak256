"""shoot.py の画面から、信号の周りを切り出して 3 倍にし、ラベルを付けて並べる。MIT License。

使い方（リポジトリの直下から）:
    python -X utf8 docs/records/2026-12-12_signal-types-screens/compose.py <shoot.py の出力先> <shoot_dirs.py の出力先>
このフォルダに yellow.png・green.png・others.png・toolbar.png・directions.png と、サイトの site/public/spec/signal-screen.png を書く。
"""
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SHOTS = sys.argv[1]
F = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 16)
BG = (248, 248, 246)
W, H, SCALE = 100, 90, 3


def shot(name):
    return Image.open(os.path.join(SHOTS, name + ".png")).convert("RGB")


def crop(name, x, center=66):
    """画面の中心が升 center のとき、升 x の信号の周りを切り出す。"""
    sx, sy = 875 + (x - center) * 128, 540 + (x - center) * 64
    return shot(name).crop((sx - W // 2, sy - H + 14, sx + W // 2, sy + 14)).resize((W * SCALE, H * SCALE), Image.NEAREST)


def grid(out, title, rows, height=H):
    """rows: [(行の名前, [(見出し, 画像)...])]"""
    cols = max(len(r[1]) for r in rows)
    pw, ph = W * SCALE, height * SCALE
    img = Image.new("RGB", (16 + cols * (pw + 8), 36 + len(rows) * (ph + 52)), BG)
    d = ImageDraw.Draw(img)
    d.text((8, 6), title, font=F, fill=(0, 0, 0))
    for j, (name, cells) in enumerate(rows):
        y = 36 + j * (ph + 52)
        for i, (label, part) in enumerate(cells):
            x = 8 + i * (pw + 8)
            d.text((x, y), name, font=F, fill=(160, 40, 30))
            d.text((x, y + 22), label, font=F, fill=(0, 0, 0))
            img.paste(part, (x, y + 46))
    img.save(os.path.join(HERE, out), optimize=True)


# 黄
grid("yellow.png", "黄の表示（ゲーム、右側通行。西へ進む列車向け。3 倍）", [
    (label, [("出発前（手前の信号）", crop(key + "_red", 70)), ("後の編成が来た（手前の信号が黄）", crop(key + "_yellow", 70)),
             ("その先の信号（先の駅に列車）", crop(key + "_yellow", 62))])
    for key, label in (("light_pre", "色灯式の先行"), ("light_priority", "色灯式の優先"),
                       ("arm_pre", "腕木式の先行"), ("arm_priority", "腕木式の優先"))])

# 青。state.txt から、その信号が青になった最初の画面を選ぶ
green = {}
for line in open(os.path.join(SHOTS, "state.txt"), encoding="utf-8"):
    m = re.match(r"(\w+?)_green_\d+: y=\d+ x=\[([\d, ]+)\] 状態=\[([\d, ]+)\]", line)
    if m:
        for x, v in zip(m.group(2).split(","), m.group(3).split(",")):
            if int(v) == 1:
                green.setdefault((m.group(1), int(x)), line.split(":")[0])

GROUPS = (
    ("light_types", "色灯式", ((70, "閉塞"), (66, "長閉塞"), (62, "選択"))),
    ("arm_types", "腕木式", ((70, "閉塞"), (66, "長閉塞"), (62, "選択"))),
    ("light_3", "色灯式", ((70, "先行"), (66, "優先"))),
    ("arm_3", "腕木式", ((70, "先行"), (66, "優先"))),
    ("tram", "路面電車", ((70, "閉塞"),)),
    ("monorail", "モノレール", ((70, "閉塞"),)),
)
rows, cells = [], []
for key, shape, kinds in GROUPS:
    for x, kind in kinds:
        cells += [(f"{shape}の{kind}: 赤", crop(key + "_red", x)), (f"{shape}の{kind}: 青", crop(green[(key, x)], x))]
rows = [("", cells[i:i + 4]) for i in range(0, len(cells), 4)]
grid("green.png", "赤と青の表示（ゲーム、右側通行。西へ進む列車向け。3 倍）", rows)

grid("others.png", "選択の終わりの標識（ゲーム。両側を向いた 2 本。3 倍）", [
    # 2 本は線路の両脇に離れて立つので、両方が入る枠で切る
    ("", [(label, shot(key).crop((590, 368, 690, 492)).resize((100 * SCALE, 124 * SCALE), Image.NEAREST))
          for key, label in (("light_end_of_choose", "色灯式の線"), ("arm_end_of_choose", "腕木式の線"))])], height=124)

shot("light_pre_yellow").crop((300, 200, 1450, 820)).save(os.path.join(REPO, "site", "public", "spec", "signal-screen.png"), optimize=True)
# ツールバーの窓は開くたびに場所が違うので、見出し帯（橙）の上の端を探す
bar = shot("toolbar_rail")
top = next(y for y in range(56, 800) if bar.getpixel((1000, y))[0] > 180 and bar.getpixel((1000, y))[2] < 40)
bar.crop((304, top, 1600, top + 70)).save(os.path.join(HERE, "toolbar.png"), optimize=True)

# 4 向きと斜め。shoot_dirs.py の画面の中の、信号の位置（画面の座標。飛ぶ升が決まっているので毎回同じ）
DIRS_SHOTS = sys.argv[2]
SPOTS = (
    ("東西の線", "ew", ((620, 396, "色灯式・西へ"), (663, 468, "色灯式・東へ"), (1265, 716, "腕木式・西へ"), (1300, 786, "腕木式・東へ"))),
    ("南北の線", "ns", ((1220, 420, "色灯式・北へ"), (1079, 442, "色灯式・南へ"), (582, 742, "腕木式・北へ"), (437, 762, "腕木式・南へ"))),
    ("斜め（画面の縦）", "diag_se", ((982, 292, "色灯式・北西へ"), (937, 316, "色灯式・南東へ"), (985, 736, "腕木式・北西へ"), (935, 760, "腕木式・南東へ"))),
    ("斜め（画面の横）", "diag_ne", ((360, 578, "色灯式・南西へ"), (408, 602, "色灯式・北東へ"), (1262, 578, "腕木式・南西へ"), (1304, 602, "腕木式・北東へ"))),
)


def around(name, x, y):
    im = Image.open(os.path.join(DIRS_SHOTS, name + ".png")).convert("RGB")
    return im.crop((x - W // 2, y - H // 2, x + W // 2, y + H // 2)).resize((W * SCALE, H * SCALE), Image.NEAREST)


grid("directions.png", "4 向きと斜めの線路（ゲーム。赤。3 倍）",
     [(line, [(label, around(name, x, y)) for x, y, label in spots]) for line, name, spots in SPOTS])
