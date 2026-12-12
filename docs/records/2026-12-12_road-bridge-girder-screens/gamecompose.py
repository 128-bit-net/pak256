"""ゲームの画面（今・案）を切り抜いて並べる（#519）。引数はリポジトリの根。MIT License。"""
import sys

from PIL import Image, ImageDraw, ImageFont

root = sys.argv[1]
out_dir = root + "/docs/records/2026-12-12_road-bridge-girder-screens/"
font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 20)
# 橋のある所だけ（道具の帯と下の帯を除く）
CROPS = {"ew": (370, 290, 1110, 850), "ns": (430, 200, 1180, 800)}
NAMES = {"ew": "東西の橋", "ns": "南北の橋"}
CLIMATE = {"warm": "温暖", "snow": "雪"}

for tag, crop in CROPS.items():
    w, h = crop[2] - crop[0], crop[3] - crop[1]
    out = Image.new("RGB", (w * 2 + 12, (h + 36) * 2), (255, 255, 255))
    d = ImageDraw.Draw(out)
    for i, climate in enumerate(("warm", "snow")):
        for j, (name, note) in enumerate((("shot_before", "今（内寄せ 0）"), ("shot_after", "案（内寄せ 1.2）"))):
            img = Image.open(f"{root}/work/519/{name}/{tag}_{climate}.png").convert("RGB").crop(crop)
            x, top = j * (w + 12), i * (h + 36)
            d.text((x + 6, top + 4), f"{NAMES[tag]}（{CLIMATE[climate]}）　{note}", fill=(0, 0, 0), font=font)
            out.paste(img, (x, top + 36))
    out.save(out_dir + f"game_{tag}.png")
