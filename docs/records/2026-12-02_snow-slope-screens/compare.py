"""#233: shoot.py の画面を並べ、雪の面と各気候の坂の画素を数える。MIT License。

リポジトリの直下で（Pillow が要る。フォントを指定するので Windows 用）:
    python -X utf8 docs/records/2026-12-02_snow-slope-screens/compare.py <出力の親フォルダ>
<出力の親フォルダ> には、shoot.py の出力を shots233_<案>（案は before・147・152・snowonly・lightonly）、
climates の出力を others233_<案>（before・147・152）の名前で置く。snowonly・lightonly が無ければ、雪の案の比べは作らない
（options_*.png と count.txt の該当の行を残さない）。
出力はこのフォルダの compare_*.png・count.txt・brightness.txt。画面の上の道具の帯と下の帯は切る。
count.txt は雪の面の多角形の中の画素。真っ白 = (248, 248, 248)、「1 色でも上限」は赤・緑・青のどれかが 248。
brightness.txt は気候ごとの丘の「平ら（丘の上の面）・1 段と 2 段の光の面・1 段と 2 段の陰の面」の明るさ
（0.299R + 0.587G + 0.114B の平均）。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(sys.argv[1])
NAMES = {"before": "前", "147": "147（初めの案）", "152": "152（後）", "snowonly": "雪だけの案", "lightonly": "光だけの案"}
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
FULL = (0, 60, 1600, 878)  # 道具の帯と状態の帯を除いた画面
CLIMATES = (("snow", "雪"), ("temp", "温帯"), ("desert", "砂漠"), ("tropic", "熱帯"), ("mediterran", "地中海"),
            ("tundra", "ツンドラ"), ("rocky", "岩"))
# 面の多角形（画面の座標）。丘は左が光の当たる面、凹みは右
LIT1 = [(256, 448), (896, 128), (896, 224), (512, 416), (896, 608), (896, 768)]
LIT2 = [(128, 384), (768, 64), (768, 128), (384, 320), (768, 512), (768, 704)]
TOP1 = [(512, 416), (896, 224), (1280, 416), (896, 608)]
TOP2 = [(384, 320), (768, 128), (1152, 320), (768, 512)]
SHADE1 = [(1536, 448), (896, 128), (896, 224), (1280, 416), (896, 608), (896, 768)]
SHADE2 = [(768, 64), (1408, 384), (768, 704), (768, 512), (1152, 320), (768, 128)]
FACES = {
    "1 段の丘の光の面": ("snow_hill1", LIT1),
    "2 段の丘の光の面": ("snow_hill2", LIT2),
    "2 段の凹みの光の面": ("snow_pit2", [(896, 128), (1536, 448), (896, 768), (896, 704), (1280, 512), (896, 320)]),
    "平らな面（2 段の丘の上）": ("snow_hill2", TOP2),
    "2 段の丘の陰の面": ("snow_hill2", SHADE2),
}


def folder(kind, climate="snow"):
    return os.path.join(BASE, ("shots233_" if climate in ("snow", "temp") else "others233_") + kind)


def load(path, name):
    return Image.open(os.path.join(path, name + ".png")).convert("RGB")


def pixels(path, name, poly):
    mask = Image.new("1", (1600, 900), 0)
    ImageDraw.Draw(mask).polygon(poly, fill=1)
    inner, px = mask.load(), load(path, name).load()
    return [px[x, y] for y in range(900) for x in range(1600) if inner[x, y]]


def write(name, lines):
    with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def count(kinds):
    lines = []
    for label, (name, poly) in FACES.items():
        for kind in kinds:
            got = pixels(folder(kind), name, poly)
            white = sum(1 for p in got if p == (248, 248, 248)) / len(got)
            clipped = sum(1 for p in got if 248 in p) / len(got)
            mean = [round(sum(p[c] for p in got) / len(got)) for c in range(3)]
            lines.append(f"{label}\t{NAMES[kind]}\t真っ白 {white:.1%}\t1 色でも上限 {clipped:.1%}"
                         f"\t色の数 {len(set(got))}\t平均 {mean}")
    write("count.txt", lines)


def luma(got):
    return sum(0.299 * r + 0.587 * g + 0.114 * b for r, g, b in got) / len(got)


def brightness():
    lines = ["気候\t案\t平ら\t1 段の光\t2 段の光\t1 段 − 平ら\t2 段 − 平ら\t2 段 − 1 段\t1 段の陰\t2 段の陰\t陰の差"]
    for climate, jp in CLIMATES:
        for kind in ("before", "147", "152"):
            path = folder(kind, climate)
            flat = luma(pixels(path, f"{climate}_hill1", TOP1))
            one = luma(pixels(path, f"{climate}_hill1", LIT1))
            two = luma(pixels(path, f"{climate}_hill2", LIT2))
            dark1 = luma(pixels(path, f"{climate}_hill1", SHADE1))
            dark2 = luma(pixels(path, f"{climate}_hill2", SHADE2))
            lines.append(f"{jp}\t{NAMES[kind]}\t{flat:.1f}\t{one:.1f}\t{two:.1f}\t{one - flat:+.1f}"
                         f"\t{two - flat:+.1f}\t{two - one:+.1f}\t{dark1:.1f}\t{dark2:.1f}\t{dark2 - dark1:+.1f}")
    write("brightness.txt", lines)


def panel(path, name, box, scale, title):
    im = load(path, name).crop(box)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, d.textlength(title, font=FONT) + 14, 28], fill=(0, 0, 0))
    d.text((7, 2), title, font=FONT, fill=(255, 255, 255))
    return im


def sheet(out, rows, kinds=("before", "152"), box=FULL, scale=0.5):
    """rows は (画面の名前, 見出し) の列。1 行に kinds の画面を並べる。"""
    panels = [[panel(folder(k, name.split("_")[0] if name.split("_")[0] in dict(CLIMATES) else "snow"),
                     name, box, scale, f"{NAMES[k]}: {title}") for k in kinds] for name, title in rows]
    w, h = panels[0][0].size
    im = Image.new("RGB", (w * len(kinds) + 6 * (len(kinds) - 1), h * len(rows) + 6 * (len(rows) - 1)), (255, 0, 255))
    for j, row in enumerate(panels):
        for i, p in enumerate(row):
            im.paste(p, (i * (w + 6), j * (h + 6)))
    im.save(os.path.join(HERE, out), optimize=True)


for climate, jp in CLIMATES:
    sheet(f"compare_steps_{climate}.png", [(f"{climate}_hill1", f"{jp}・1 段"), (f"{climate}_hill2", f"{jp}・2 段")],
          kinds=("before", "147", "152"), scale=0.4)
for band, jp, y in (("snow", "雪", 210), ("temp", "温帯", 160)):
    sheet(f"compare_pits_{band}.png", [(f"{band}_pit1", f"{jp}・1 段の凹み (202,{y + 22})"),
                                       (f"{band}_pit2", f"{jp}・2 段の凹み (215,{y + 21})")])
sheet("compare_forest.png", [("forest1", "雪の林・1 段の丘 (226,230)"), ("forest2", "雪の林・2 段の丘 (239,230)")])
sheet("compare_border.png", [("border", "雪と温帯の境をまたぐ丘 (213,196)")])
sheet("compare_plateau.png", [("plateau", "14 段の台地（縮小表示）(43,153)")])
options = all(os.path.isdir(folder(k)) for k in ("snowonly", "lightonly"))
if options:
    cols = ("before", "snowonly", "lightonly", "152")
    sheet("options_snow.png", [("snow_hill1", "雪・1 段"), ("snow_hill2", "雪・2 段"), ("forest1", "雪の林")], cols, scale=0.3)
    sheet("options_temp.png", [("temp_hill1", "温帯・1 段"), ("temp_hill2", "温帯・2 段")], cols, scale=0.3)
count(("before", "147", "152") + (("snowonly", "lightonly") if options else ()))
brightness()
