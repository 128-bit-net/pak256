import sys
from PIL import Image, ImageDraw, ImageFont
KINDS = [("road_city", "踏切: 街の道路"), ("road_inter", "踏切: 街どうしの道路"), ("canal", "跳ね橋: 運河"), ("rail", "交差: 標準軌と狭軌")]
COLS = [("std", "ew", "標準軌・線路が東西"), ("std", "ns", "標準軌・線路が南北"), ("narrow", "ew", "狭軌・線路が東西"), ("narrow", "ns", "狭軌・線路が南北")]
BOX = (468, 540, 1068, 880); W, H = BOX[2] - BOX[0], BOX[3] - BOX[1]
font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 22)
for season, sname in (("plain", "温帯"), ("snow", "雪")):
    sheet = Image.new("RGB", (W * 4 + 5 * 8, (H + 34) * 4 + 5 * 8), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    for ri, (kind, kname) in enumerate(KINDS):
        for ci, (v, o, label) in enumerate(COLS):
            x, y = 8 + ci * (W + 8), 8 + ri * (H + 34 + 8)
            try:
                im = Image.open(f"work/cross/{kind}_{season}_{v}_{o}.png").convert("RGB").crop(BOX)
            except FileNotFoundError:
                im = Image.new("RGB", (W, H), (235, 235, 235))
                label += "（無し）"
            sheet.paste(im, (x, y + 34))
            d.text((x + 4, y + 3), f"{sname} / {kname} / {label}", fill=(0, 0, 0), font=font)
    sheet.save(f"work/cross_{season}.png")
    print(sheet.size)
