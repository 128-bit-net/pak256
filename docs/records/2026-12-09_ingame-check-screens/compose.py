"""撮った画面（1600x900）を、場面ごとに「温暖 | 雪」×「等倍 / 2 倍」の 1 枚に並べ、ラベルを焼き込む（#421）。MIT License。

使い方: python -X utf8 compose.py <撮った画像のフォルダ> <出力のフォルダ> <場面の名前>...
場面の名前は shoot_*.py の tag（例 ground_straight）。<tag>_warm.png・<tag>_snow.png（等倍、拡大 3）と、
<tag>_warm_2x.png・<tag>_snow_2x.png（2 倍、拡大 0）を読む。無い画像は飛ばす。
等倍は飛んだタイルの中心 (896, 575)、2 倍は (768, C2Y) のまわりの 640x400 を切り出す。C2Y の既定は 512（lib421.py が 1 升南東へ飛んで撮った 2 倍）。
飛び先をずらさずに撮った古い 2 倍は C2Y=700。2 倍を使わないときは NO2X=1。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

W, H, BAR = 640, 400, 30
CENTERS = {"": (896, 575), "_2x": (768, int(os.environ.get("C2Y", "512")))}
LABELS = {"": "等倍（拡大 3）", "_2x": "2 倍（拡大 0）"}
CLIMATES = (("warm", "温暖"), ("snow", "雪"))
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)


def panel(src, suffix, climate, label, title):
    path = f"{src}/{title}_{climate}{suffix}.png"
    if not os.path.exists(path):
        return None
    im = Image.open(path).convert("RGB")
    cx, cy = CENTERS[suffix]
    box = (cx - W // 2, max(60, cy - H // 2), cx + W // 2, max(60, cy - H // 2) + H)
    crop = im.crop(box)
    out = Image.new("RGB", (W, H + BAR), (30, 30, 30))
    out.paste(crop, (0, BAR))
    ImageDraw.Draw(out).text((8, 4), f"{title}  {label}", fill=(255, 255, 255), font=FONT)
    return out


def compose(src, dst, title):
    rows = []
    for suffix in CENTERS:
        if suffix and os.environ.get("NO2X"):
            continue
        row = [panel(src, suffix, c, f"{n}・{LABELS[suffix]}", title) for c, n in CLIMATES]
        if any(row):
            rows.append(row)
    if not rows:
        print("画像なし", title)
        return
    sheet = Image.new("RGB", (W * 2 + 6, (H + BAR) * len(rows) + 6 * (len(rows) - 1)), (255, 255, 255))
    for r, row in enumerate(rows):
        for c, p in enumerate(row):
            if p:
                sheet.paste(p, (c * (W + 6), r * (H + BAR + 6)))
    os.makedirs(dst, exist_ok=True)
    sheet.save(f"{dst}/{title}.png")
    print("compose", title)


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    for t in sys.argv[3:]:
        compose(src, dst, t)
