"""#445 の前後の見本をまとめる。shoot445.py の出力 2 つ（前・後）から、場面ごとに左が前・右が後で、見出しを焼き込む。MIT License。

使い方: python -X utf8 compose445.py <前のフォルダ> <後のフォルダ> <出力のフォルダ>
mouths.png は雪の等倍（全部の口）、warm.png は温暖の等倍、zoom.png は手前を向く口の雪の 2 倍、seam.png はその道との境をさらに 5 倍。
"""
import sys

from PIL import Image, ImageDraw, ImageFont

before, after, out = sys.argv[1:]
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 20)
BAR = 32
NAMES = {"road_e": "道路 東の口", "road_s": "道路 南の口", "road_w": "道路 西の口（奥向き）", "road_n": "道路 北の口（奥向き）",
         "rail_e": "線路 東の口", "rail_w": "線路 西の口（奥向き）", "mono_e": "モノレール 東の口", "mono_w": "モノレール 西の口（奥向き）"}


def sheet(path, rows, size):
    """rows は (見出し, 前の画像, 後の画像)。"""
    w, h = size
    im = Image.new("RGB", (w * 2 + 6, len(rows) * (h + BAR)), "white")
    d = ImageDraw.Draw(im)
    for r, (label, a, b) in enumerate(rows):
        y = r * (h + BAR)
        for i, (tag, part) in enumerate((("前", a), ("後", b))):
            x = i * (w + 6)
            im.paste(part, (x, y + BAR))
            d.rectangle((x, y, x + w, y + BAR), fill=(30, 30, 30))
            d.text((x + 8, y + 3), f"{tag}｜{label}", font=FONT, fill="white")
    im.save(path)
    print(path, im.size)


def centre(folder, name, w, h, dx=0, dy=0):
    im = Image.open(f"{folder}/{name}.png").convert("RGB")
    cx, cy = im.width // 2 + dx, im.height // 2 + dy
    return im.crop((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2))


def pair(label, name, w, h, scale=1, dx=0, dy=0):
    parts = [centre(f, name, w, h, dx, dy) for f in (before, after)]
    return (label, *(p.resize((w * scale, h * scale), Image.NEAREST) for p in parts))


sheet(f"{out}/mouths.png", [pair(f"{n}・雪・等倍", f"{k}_snow", 560, 340) for k, n in NAMES.items()], (560, 340))
sheet(f"{out}/warm.png", [pair(f"{n}・温暖・等倍", f"{k}_warm", 560, 340) for k, n in NAMES.items()], (560, 340))
sheet(f"{out}/zoom.png", [pair(f"{NAMES[k]}・雪・2 倍", f"{k}_snow_2x", 640, 440) for k in ("road_e", "road_s", "rail_e", "mono_e")],
      (640, 440))
# 道との境。値は 2 倍の画面の中央 640×440 の中の左上（x, y）で、180×100 を切り出して 5 倍にする
SEAMS = {"road_e": (400, 230), "road_s": (0, 240), "rail_e": (320, 270), "mono_e": (340, 270)}
rows = []
for k, (x, y) in SEAMS.items():
    parts = [centre(f, f"{k}_snow_2x", 640, 440).crop((x, y, x + 180, y + 100)).resize((900, 500), Image.NEAREST)
             for f in (before, after)]
    rows.append((f"{NAMES[k]}・雪・2 倍の境を 5 倍", *parts))
sheet(f"{out}/seam.png", rows, (900, 500))
