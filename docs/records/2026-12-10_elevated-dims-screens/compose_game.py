"""#434: ゲームの撮影の前｜後を、日本語のラベル付きで並べる。使い方: compose-game-434.py <前のフォルダ> <後のフォルダ> <出力> <ラベルの前の文> <名前>...
名前は「<場面>_<気候>」（_2x が付く物は 2 倍）。気候 warm=温暖・snow=雪。"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

before, after, out, prefix = sys.argv[1:5]
names = sys.argv[5:]
FONT = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 26)
SCENE = {"ew": "東西", "ns": "南北", "diag": "斜め", "slope": "坂"}
CLIM = {"warm": "温暖", "snow": "雪"}


def label(n):
    parts = n.split("_")
    clim = [p for p in parts if p in CLIM][0]
    zoom = "2 倍" if parts[-1] == "2x" else "等倍"
    extra = {"head": "橋の端", "mid": "橋の途中"}.get([p for p in parts if p in ("head", "mid")][0], "") if any(p in ("head", "mid") for p in parts) else ""
    return f"{prefix}・{SCENE.get(parts[1], parts[1])}{extra and '・' + extra}・{CLIM[clim]}・{zoom}"


rows = []
for n in names:
    box = (250, 170, 1150, 720) if n.endswith("_2x") else (400, 230, 1200, 680)  # 画面の中ほどだけ（道具の帯は外す）
    b = Image.open(os.path.join(before, n + ".png")).convert("RGB").crop(box)
    a = Image.open(os.path.join(after, n + ".png")).convert("RGB").crop(box)
    rows.append((n, b, a))
W = max(r[1].width for r in rows)
H = max(r[1].height for r in rows)
sheet = Image.new("RGB", (W * 2 + 10, (H + 40) * len(rows)), (255, 255, 255))
d = ImageDraw.Draw(sheet)
for i, (n, b, a) in enumerate(rows):
    y = i * (H + 40)
    d.text((6, y + 6), label(n) + "　前（2b4ed58）", fill=(0, 0, 0), font=FONT)
    d.text((W + 16, y + 6), label(n) + "　後", fill=(0, 0, 0), font=FONT)
    sheet.paste(b, (0, y + 40))
    sheet.paste(a, (W + 10, y + 40))
sheet.save(out)
print(out, sheet.size)
