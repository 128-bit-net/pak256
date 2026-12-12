"""道路の橋の桁の内寄せ 0（今）と 1.2（案）の見本。引数はリポジトリの根。MIT License。"""
import sys

from PIL import Image, ImageDraw, ImageFont

wt = sys.argv[1]
out_dir = wt + "/docs/records/2026-12-12_road-bridge-girder-screens/"
C = 512
KEY = (231, 255, 255)
font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 20)
sheets = {"before": Image.open(wt + "/work/519/before.png").convert("RGBA"),
          "after": Image.open(wt + "/work/519/after.png").convert("RGBA"),
          "rail": Image.open(wt + "/infra/rail/pak256_rail_bridge/pak256_rail_bridge.png").convert("RGBA")}


def cell(name, row, col):
    c = sheets[name].crop((col * C, row * C, (col + 1) * C, (row + 1) * C))
    c.putdata([(0, 0, 0, 0) if p[:3] == KEY else p for p in c.get_flattened_data()])
    return c


def scene(name, row, col):
    """奥の行と手前の行（4 行下）を重ねる。柱は重ねない（本体は柱を下の高さに描くので、ゲームの画面で見る）。"""
    img = Image.new("RGBA", (C, C), (90, 120, 80, 255))
    img.alpha_composite(cell(name, row, col))
    img.alpha_composite(cell(name, row + 4, col))
    return img


def blue(img):
    """青い鋼の画素（青が赤より 25 以上大きい）。緑の地は青が赤より小さいので数えない。"""
    return sum(1 for r, g, b, a in img.get_flattened_data() if b - r >= 25 and b >= g)


SCENES = [("直線 南北", 0, 2), ("直線 東西", 0, 3), ("端の坂 n", 1, 0), ("端の坂 w", 1, 1), ("端の坂 2段 n", 1, 5),
          ("坂から始まる端 n", 3, 0), ("坂から始まる端 e", 3, 2)]
print("場面 / 青い画素 温暖 今→案 / 雪 今→案")
for label, row, col in SCENES:
    n = [blue(scene(s, row + up, col)) for up in (0, 8) for s in ("before", "after")]
    print(f"{label} / {n[0]}→{n[1]} / {n[2]}→{n[3]}")
for col, label in ((2, "南北"), (3, "東西")):
    print("線路の橋の直線", label, "青い画素", blue(scene("rail", 0, col)))


def compose(rows, path, crop, zoom=3):
    """rows は (ラベル, 行, 列)。左が今、右が案。"""
    w, h = (crop[2] - crop[0]) * zoom, (crop[3] - crop[1]) * zoom
    out = Image.new("RGB", (w * 2 + 12, (h + 36) * len(rows)), (255, 255, 255))
    d = ImageDraw.Draw(out)
    for i, (label, row, col) in enumerate(rows):
        top = i * (h + 36)
        for j, (name, note) in enumerate((("before", "今（内寄せ 0）"), ("after", "案（内寄せ 1.2）"))):
            x = j * (w + 12)
            d.text((x + 6, top + 4), f"{label}　{note}", fill=(0, 0, 0), font=font)
            out.paste(scene(name, row, col).crop(crop).resize((w, h), Image.NEAREST), (x, top + 36))
    out.save(path)


compose([("直線 南北（温暖）", 0, 2), ("直線 東西（温暖）", 0, 3), ("直線 南北（雪）", 8, 2),
         ("直線 東西（雪）", 8, 3)], out_dir + "flat_x3.png", (120, 240, 392, 340))
compose([("端の坂 n", 1, 0), ("端の坂 w", 1, 1), ("坂から始まる端 e", 3, 2),
         ("端の坂 n（雪）", 9, 0)], out_dir + "ends_x3.png", (120, 210, 392, 340))
