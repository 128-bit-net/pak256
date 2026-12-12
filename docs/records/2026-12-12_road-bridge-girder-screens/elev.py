"""高架の道路（内寄せ 1.2）と、道路の橋の今・案を並べる（#519）。引数はリポジトリの根。MIT License。"""
import sys
from PIL import Image, ImageDraw, ImageFont

wt = sys.argv[1]
C = 512
font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 20)


def cell(path, row, col):
    c = Image.open(path).convert("RGBA").crop((col * C, row * C, (col + 1) * C, (row + 1) * C))
    c.putdata([(0, 0, 0, 0) if p[:3] == (231, 255, 255) else p for p in c.get_flattened_data()])
    return c


srcs = [("高架の道路（内寄せ1.2）", wt + "/infra/road/pak256_road_elev/pak256_road_elev.png"),
        ("橋 今（内寄せ0）", wt + "/work/519/before.png"),
        ("橋 案（内寄せ1.2）", wt + "/work/519/after.png")]
out = Image.new("RGB", (3 * 2 * 300 + 40, 2 * 2 * 110 + 80), (255, 255, 255))
d = ImageDraw.Draw(out)
for y, col in enumerate((2, 3)):
    for x, (label, p) in enumerate(srcs):
        img = Image.new("RGBA", (C, C), (90, 120, 80, 255))
        img.alpha_composite(cell(p, 0, col))
        img.alpha_composite(cell(p, 4, col))
        crop = img.crop((106, 225, 406, 335)).resize((600, 220), Image.NEAREST)
        top = y * 260
        d.text((x * 612 + 4, top + 4), label + ("　南北" if col == 2 else "　東西"), fill=(0, 0, 0), font=font)
        out.paste(crop, (x * 612, top + 34))
out.save(wt + "/docs/records/2026-12-12_road-bridge-girder-screens/elev_vs_bridge.png")
