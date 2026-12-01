"""#232: shoot.py の前後の画面を、同じ切り方で左（前）右（後）に並べる。MIT License。

リポジトリの直下で（Pillow が要る。フォントを指定するので Windows 用）:
    python -X utf8 docs/records/2026-12-01_hill-corner-screens/compare.py <前の出力> <後の出力>
出力はこのフォルダの compare_*.png。画面の上の道具の帯と下の帯は切る。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
before, after = (os.path.abspath(a) for a in sys.argv[1:3])
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
FULL = (0, 60, 1600, 878)  # 道具の帯と状態の帯を除いた画面


def panel(folder, name, box, scale, title):
    im = Image.open(os.path.join(folder, name + ".png")).convert("RGB").crop(box)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, d.textlength(title, font=FONT) + 14, 28], fill=(0, 0, 0))
    d.text((7, 2), title, font=FONT, fill=(255, 255, 255))
    return im


def sheet(out, rows, box=FULL, scale=0.5):
    """rows は (画面の名前, 見出し) の列。1 行に前と後を並べる。"""
    panels = [[panel(folder, name, box, scale, f"{when}: {title}") for folder, when in ((before, "前"), (after, "後"))]
              for name, title in rows]
    w, h = panels[0][0].size
    im = Image.new("RGB", (w * 2 + 6, h * len(rows) + 6 * (len(rows) - 1)), (255, 0, 255))
    for j, row in enumerate(panels):
        for i, p in enumerate(row):
            im.paste(p, (i * (w + 6), j * (h + 6)))
    im.save(os.path.join(HERE, out), optimize=True)


for band, climate, y in (("temp", "温帯", 160), ("snow", "雪", 210)):
    sheet(f"compare_hills_{band}.png", [(f"{band}_hill1", f"{climate}・1 段の丘 (202,{y + 2})"),
                                         (f"{band}_hill2", f"{climate}・2 段の丘 (217,{y + 2})")])
    sheet(f"compare_points_{band}.png", [(f"{band}_points", f"{climate}・格子点 1 つを 1 段と 2 段 (235,{y + 2})")])
    sheet(f"compare_pits_{band}.png", [(f"{band}_pit1", f"{climate}・1 段の凹み (202,{y + 22})"),
                                        (f"{band}_pit2", f"{climate}・2 段の凹み (215,{y + 21})")])
sheet("compare_plateau.png", [("plateau", "14 段の台地（縮小表示）(43,153)")])
sheet("compare_plateau_corners.png", [("plateau_back", "台地の奥の角・等倍 (36,146)"),
                                      ("plateau_front", "台地の手前の角・等倍 (45,155)"),
                                      ("plateau_left", "台地の左の角・等倍 (36,155)"),
                                      ("plateau_right", "台地の右の角・等倍 (45,146)")])
print("OK")
