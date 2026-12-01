"""#233: shoot.py の画面を並べ、雪の面の画素を数える。MIT License。

リポジトリの直下で（Pillow が要る。フォントを指定するので Windows 用）:
    python -X utf8 docs/records/2026-12-02_snow-slope-screens/compare.py <前> <後> <雪だけの案> <光だけの案>
各引数は shoot.py の出力フォルダ。出力はこのフォルダの compare_*.png と count.txt。画面の上の道具の帯と下の帯は切る。
第 5・第 6 引数に shoot.py の climates の出力（前・後）を渡すと、ほかの気候の丘も並べる（compare_climates.png）。
数えるのは、等倍の画面の、丘と凹みの光の当たる面（と平らな面・陰の面）の多角形の中の画素。
真っ白 = (248, 248, 248)（本体の 5bit の上限）。「1 色でも上限」は、赤・緑・青のどれかが 248 の画素。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDERS = [os.path.abspath(a) for a in sys.argv[1:5]]
NAMES = ["前", "後", "雪だけの案", "光だけの案"]
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
FULL = (0, 60, 1600, 878)  # 道具の帯と状態の帯を除いた画面
# 面の多角形（画面の座標）。丘は左が光の当たる面、凹みは右
FACES = {
    "1 段の丘の光の面": ("snow_hill1", [(256, 448), (896, 128), (896, 224), (512, 416), (896, 608), (896, 768)]),
    "2 段の丘の光の面": ("snow_hill2", [(128, 384), (768, 64), (768, 128), (384, 320), (768, 512), (768, 704)]),
    "2 段の凹みの光の面": ("snow_pit2", [(896, 128), (1536, 448), (896, 768), (896, 704), (1280, 512), (896, 320)]),
    "平らな面（2 段の丘の上）": ("snow_hill2", [(384, 320), (768, 128), (1152, 320), (768, 512)]),
    "2 段の丘の陰の面": ("snow_hill2", [(768, 64), (1408, 384), (768, 704), (768, 512), (1152, 320), (768, 128)]),
}


def load(folder, name):
    return Image.open(os.path.join(folder, name + ".png")).convert("RGB")


def count():
    lines = []
    for label, (name, poly) in FACES.items():
        mask = Image.new("1", (1600, 900), 0)
        ImageDraw.Draw(mask).polygon(poly, fill=1)
        inner = mask.load()
        for folder, who in zip(FOLDERS, NAMES):
            px = load(folder, name).load()
            got = [px[x, y] for y in range(900) for x in range(1600) if inner[x, y]]
            white = sum(1 for p in got if p == (248, 248, 248)) / len(got)
            mean = [round(sum(p[c] for p in got) / len(got)) for c in range(3)]
            clipped = sum(1 for p in got if 248 in p) / len(got)
            lines.append(f"{label}\t{who}\t真っ白 {white:.1%}\t1 色でも上限 {clipped:.1%}\t色の数 {len(set(got))}\t平均 {mean}")
    with open(os.path.join(HERE, "count.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def panel(folder, name, box, scale, title):
    im = load(folder, name).crop(box)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, d.textlength(title, font=FONT) + 14, 28], fill=(0, 0, 0))
    d.text((7, 2), title, font=FONT, fill=(255, 255, 255))
    return im


def sheet(out, rows, cols=(0, 1), box=FULL, scale=0.5):
    """rows は (画面の名前, 見出し) の列。1 行に FOLDERS の cols の画面を並べる。"""
    panels = [[panel(FOLDERS[i], name, box, scale, f"{NAMES[i]}: {title}") for i in cols] for name, title in rows]
    w, h = panels[0][0].size
    im = Image.new("RGB", (w * len(cols) + 6 * (len(cols) - 1), h * len(rows) + 6 * (len(rows) - 1)), (255, 0, 255))
    for j, row in enumerate(panels):
        for i, p in enumerate(row):
            im.paste(p, (i * (w + 6), j * (h + 6)))
    im.save(os.path.join(HERE, out), optimize=True)


for band, climate, y in (("snow", "雪", 210), ("temp", "温帯", 160)):
    sheet(f"compare_hills_{band}.png", [(f"{band}_hill1", f"{climate}・1 段の丘 (202,{y + 2})"),
                                         (f"{band}_hill2", f"{climate}・2 段の丘 (217,{y + 2})")])
    sheet(f"compare_pits_{band}.png", [(f"{band}_pit1", f"{climate}・1 段の凹み (202,{y + 22})"),
                                        (f"{band}_pit2", f"{climate}・2 段の凹み (215,{y + 21})")])
sheet("compare_forest.png", [("forest1", "雪の林・1 段の丘 (226,230)"), ("forest2", "雪の林・2 段の丘 (239,230)")])
sheet("compare_border.png", [("border", "雪と温帯の境をまたぐ丘 (213,196)")])
sheet("compare_plateau.png", [("plateau", "14 段の台地（縮小表示）(43,153)")])
sheet("options_snow.png", [("snow_hill1", "雪・1 段の丘"), ("snow_hill2", "雪・2 段の丘"), ("forest1", "雪の林")],
      cols=(0, 2, 3, 1), scale=0.3)
sheet("options_temp.png", [("temp_hill1", "温帯・1 段の丘"), ("temp_hill2", "温帯・2 段の丘")], cols=(0, 2, 3, 1), scale=0.3)
if len(sys.argv) > 6:
    FOLDERS[:] = [os.path.abspath(a) for a in sys.argv[5:7]]
    names = (("desert", "砂漠"), ("tropic", "熱帯"), ("mediterran", "地中海"), ("tundra", "ツンドラ"), ("rocky", "岩"))
    sheet("compare_climates.png", [(f"{n}_hill{k}", f"{jp}・{k} 段の丘") for n, jp in names for k in (1, 2)], scale=0.3)
    FOLDERS[:] = [os.path.abspath(a) for a in sys.argv[1:5]]
count()
