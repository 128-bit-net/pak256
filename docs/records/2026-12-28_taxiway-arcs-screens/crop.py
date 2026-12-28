"""#1467: 撮り直した画面を切り出して site/public/spec/ に書く（air-heliport 以外）。MIT License。撮り方は ../2026-12-28_taxiway-arcs.md。"""
from PIL import Image, ImageDraw, ImageFont
import sys
src, SITE = sys.argv[1], "site/public/spec"
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
BOLD = ImageFont.truetype("C:/Windows/Fonts/meiryob.ttc", 18)
def crop(n, box): return Image.open(f"{src}/{n}.png").convert("RGB").crop(box)
def save(n, im): im.save(f"{SITE}/{n}.png", optimize=True); print(n, im.size)
save("air-airport", crop("air/airport", (180, 60, 1580, 840)))
parts = [(crop("air/parked", (500, 440, 980, 760)), "駅に停まった旅客機"), (crop("air/fly_2", (850, 405, 1330, 725)), "離陸した直後（下の黒い形が影）")]
out = Image.new("RGB", (980, 356), (250, 250, 248)); d = ImageDraw.Draw(out); x = 0
for im, label in parts:
    out.paste(im, (x, 36)); d.text((x + 240, 6), label, font=FONT, fill=(30, 30, 30), anchor="ma"); x += 500
save("air-plane", out)
save("air-large", crop("air/airlarge/air_large", (0, 58, 1600, 870)))
save("air-apron", crop("air/apron", (0, 58, 1600, 878)))
save("air-large-airliner", crop("air/mixed", (0, 58, 1600, 878)))
