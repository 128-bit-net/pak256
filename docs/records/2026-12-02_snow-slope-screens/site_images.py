"""#233: サイトの「地面」の画面を、直した後の画面から作り直す。MIT License。

リポジトリの直下で（Pillow が要る。フォントを指定するので Windows 用）:
    python -X utf8 docs/records/2026-12-02_snow-slope-screens/site_images.py <後の shoot.py の出力> <ground の出力>
<ground の出力> は 2026-12-01_spec-tree-ground-screens/shoot.py の ground の出力。
丘と台地は 2026-12-01_hill-corner-screens/site_images.py、気候と海岸は同じ日の crop.py の切り方と同じ。
"""
import os
import runpy
import sys

from PIL import Image, ImageDraw, ImageFont

after, ground = (os.path.abspath(a) for a in sys.argv[1:3])
OUT = os.path.join("site", "public", "spec")
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)

# 丘と台地（#232 の切り方をそのまま使う）
sys.argv = ["site_images.py", after]
runpy.run_path("docs/records/2026-12-01_hill-corner-screens/site_images.py", run_name="__main__")


def crop(name, w, h, center=(800, 470), label=None):
    x, y = center[0] - w // 2, center[1] - h // 2
    im = Image.open(os.path.join(ground, name + ".png")).convert("RGB").crop((x, y, x + w, y + h))
    if label:
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, d.textlength(label, font=FONT) + 14, 28], fill=(0, 0, 0))
        d.text((7, 2), label, font=FONT, fill=(255, 255, 255))
    return im


def grid(name, cells, cols):
    w, h = cells[0].size
    rows = (len(cells) + cols - 1) // cols
    out = Image.new("RGB", (w * cols + 4 * (cols - 1), h * rows + 4 * (rows - 1)), (255, 255, 255))
    for i, c in enumerate(cells):
        out.paste(c, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
    out.save(os.path.join(OUT, name), optimize=True)


flats = (("desert", "砂漠"), ("tropic", "熱帯"), ("mediterran", "地中海"), ("temperate", "温帯"),
         ("tundra", "ツンドラ"), ("rocky", "岩"), ("arctic", "雪（北極）"))
grid("ground-screen-climates.png",
     [crop(f"flat_{n}", 320, 240, center=(896, 575), label=t) for n, t in flats]
     + [crop("flat_border", 320, 240, center=(260, 250), label="気候の境")], 4)
grid("ground-screen-coast.png",
     [crop("coast_temperate", 790, 600, label="温帯の湖"), crop("coast_desert", 790, 600, label="砂漠の湖")], 2)
print("OK")
