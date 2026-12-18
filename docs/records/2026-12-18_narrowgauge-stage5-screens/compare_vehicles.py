"""狭軌の車両と、標準軌の対応する車両の絵を、4 方向（sw・se・ne・nw）で並べて 1 枚にする（#637 の見本。MIT License）。

    python -X utf8 docs/records/2026-12-18_narrowgauge-stage5-screens/compare_vehicles.py <書き出す PNG>

上から、ディーゼル機関車・気動車・混載貨車の順に、標準軌の行と狭軌の行を交互に並べる。パネルごとに名前・軌間・向きを焼き込む（最近傍で 2 倍）。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
R = os.path.join(ROOT, "objects", "vehicle")
PAIRS = [("ディーゼル機関車", "rail/diesel_loco/diesel_loco.png", "narrow/diesel_loco/diesel_loco.png"),
         ("気動車", "rail/railcar/railcar.png", "narrow/railcar/railcar.png"),
         ("混載貨車", "rail/mixed_wagon/mixed_wagon.png", "narrow/mixed_wagon/mixed_wagon.png")]
DIRS = [("sw", 2), ("se", 3), ("ne", 6), ("nw", 7)]  # シートの向きの並び（tools/vehicles.py の DIRECTIONS）
CELL, SC = 512, 2
FONT = "C:/Windows/Fonts/meiryo.ttc"


def main(out):
    font = ImageFont.truetype(FONT, 22)
    box = [CELL, CELL, 0, 0]
    for _, a, b in PAIRS:
        for rel in (a, b):
            im = Image.open(os.path.join(R, rel)).convert("RGBA")
            for _, i in DIRS:
                bb = im.crop((i * CELL, 0, (i + 1) * CELL, CELL)).getchannel("A").getbbox()
                box = [min(box[0], bb[0]), min(box[1], bb[1]), max(box[2], bb[2]), max(box[3], bb[3])]
    w, h = box[2] - box[0], box[3] - box[1]
    pw, ph = w * SC, h * SC + 30
    sheet = Image.new("RGB", (pw * len(DIRS), ph * len(PAIRS) * 2), (150, 170, 140))
    d = ImageDraw.Draw(sheet)
    for r, (name, a, b) in enumerate(PAIRS):
        for k, (rel, label) in enumerate(((a, "標準軌"), (b, "狭軌"))):
            im = Image.open(os.path.join(R, rel)).convert("RGBA")
            for c, (dn, i) in enumerate(DIRS):
                cell = im.crop((i * CELL + box[0], box[1], i * CELL + box[2], box[3])).resize((w * SC, h * SC), Image.NEAREST)
                x, y = c * pw, (r * 2 + k) * ph
                sheet.paste(cell, (x, y + 30), cell)
                d.rectangle((x, y, x + pw, y + 28), fill=(40, 40, 40))
                d.text((x + 6, y + 2), f"{name} {label} {dn}", fill=(255, 255, 255), font=font)
    sheet.save(out)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main(sys.argv[1])
