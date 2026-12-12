"""#518: shoot.py の直す前と後の画面を、向きごとに上下に並べて札を焼き込む。MIT License。

    python -X utf8 docs/records/2026-12-13_truck-width-screens/compose.py <前の出力フォルダ> <後の出力フォルダ> <まとめの出力先>
"""
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

BEFORE, AFTER, OUT = sys.argv[1:4]
F = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
W, H, HEAD = 640, 440, 28  # zoom の画面（2 倍）の真ん中を切る大きさと、札の高さ
NAMES = {"log": "長物用", "furniture": "混載用"}
LABEL = {"before": "直す前（幅22px）", "after": "直した後（幅24px）"}


def crop(path):
    im = Image.open(path).convert("RGB")
    cx, cy = im.width // 2, im.height // 2
    return im.crop((cx - W // 2, cy - H // 2, cx + W // 2, cy + H // 2))


def grid(rows, out):
    """rows = [(札, [画像の path か None, ...]), ...]。"""
    n = max(len(c) for _, c in rows)
    im = Image.new("RGB", (n * W, len(rows) * (H + HEAD)), (32, 32, 32))
    d = ImageDraw.Draw(im)
    for r, (label, cells) in enumerate(rows):
        y = r * (H + HEAD)
        for c, (title, path) in enumerate(cells):
            d.text((c * W + 6, y + 2), f"{label} {title}", font=F, fill=(255, 255, 0))
            if path:
                im.paste(crop(path), (c * W, y + HEAD))
            d.line([(c * W, y), (c * W, y + H + HEAD)], fill=(255, 255, 255), width=2)
    im.save(out)
    print(out)


os.makedirs(OUT, exist_ok=True)
for veh, jp in NAMES.items():
    for part, dirs in (("straight", ("e", "w", "n", "s", "corner_nw", "corner_sw")), ("diagonal", ("ne", "nw", "se", "sw"))):
        rows = []
        for key, folder in (("before", BEFORE), ("after", AFTER)):
            rows.append((f"{jp} {LABEL[key]}", [(d, os.path.join(folder, f"loop_{veh}_{d}_zoom.png")) for d in dirs]))
        grid(rows, os.path.join(OUT, f"loop_{veh}_{part}.png"))
for name, jp in (("pass_ns", "南北のすれ違い"), ("pass_ew", "東西のすれ違い")):
    rows = []
    for key, folder in (("before", BEFORE), ("after", AFTER)):
        shots = sorted(glob.glob(os.path.join(folder, name + "_*_zoom.png")))
        rows.append((LABEL[key], [(f"{jp} {i + 1}", p) for i, p in enumerate(shots)]))
    grid(rows, os.path.join(OUT, name + ".png"))
