"""#281: shoot.py が撮った前（SNOW 232,237,244）と後（213,218,224）を並べる。MIT License。

リポジトリの直下で:
    python -X utf8 docs/records/2026-12-02_industry-snow-screens/compare.py <shoot.py の出力フォルダ> <並べた画像の出力フォルダ>
- overview_<場面>.png: 前（左）と後（右）を半分の大きさで並べた全体
- zoom_<場面>.png: 敷地を最近傍で拡大した切り抜き（上が前、下が後）
- stats.txt: 地面の平均色と、敷地の雪の色（pak の絵は各色 5 ビットなので、前 232,232,240・後 208,216,224）。
  明るさは 0.299R + 0.587G + 0.114B。切り抜きの中でその色の画素を数え、「画素数」の列に出す（少なければ止まる）。
撮った画面の上端（ツールバー）と下端（状態の帯）は切る。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
TOP, BOTTOM = 60, 878
FONT = ImageFont.truetype("C:/Windows/Fonts/YuGothM.ttc", 15)
BEFORE_SNOW, AFTER_SNOW = (232, 232, 240), (208, 216, 224)
# (場面の画像, 見出し, 地面の箱, 雪の気候か, 拡大する範囲)。箱と範囲は切った画面の座標 (左, 上, 右, 下)
SPOTS = (
    ("industry", "雪: 植林地・製材所", (900, 356, 1300, 476), True, (360, 130, 680, 330)),
    ("industry2", "雪: 家具工場・家具店", (900, 40, 1300, 200), True, (300, 160, 620, 360)),
    ("industry3", "雪: 炭鉱・発電所（冬の絵なし）", (900, 40, 1300, 200), True, (200, 300, 520, 500)),
    ("summer", "夏: 植林地・製材所", (900, 356, 1300, 476), False, (360, 130, 680, 330)),
    ("summer2", "夏: 家具工場・家具店", (900, 40, 1300, 200), False, (300, 160, 620, 360)),
)


def load(name, tag):
    return Image.open(os.path.join(src, f"{name}_{tag}.png")).convert("RGB").crop((0, TOP, 1600, BOTTOM))


def lum(p):
    return 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]


def pixels(im, box):
    c = im.crop(box)
    w, h = c.size
    return [c.getpixel((x, y)) for y in range(h) for x in range(w)]


def mean(px):
    return tuple(sum(p[i] for p in px) / len(px) for i in range(3))


def titled(im, text):
    out_im = Image.new("RGB", (im.width, im.height + 24), (255, 255, 255))
    ImageDraw.Draw(out_im).text((4, 3), text, fill=(0, 0, 0), font=FONT)
    out_im.paste(im, (0, 24))
    return out_im


lines = ["| 場面 | 画像 | 地面の色（明るさ） | 敷地の雪の色（明るさ） | 敷地 − 地面 |", "|---|---|---|---|---|"]
for name, label, ground_box, snow, zoom_box in SPOTS:
    before, after = load(name, "before"), load(name, "after")
    half = (before.width // 2, before.height // 2)
    both = Image.new("RGB", (half[0] * 2 + 8, half[1] + 24), (255, 255, 255))
    both.paste(titled(before.resize(half, Image.LANCZOS), "前（SNOW 232,237,244）"), (0, 0))
    both.paste(titled(after.resize(half, Image.LANCZOS), "後（SNOW 213,218,224）"), (half[0] + 8, 0))
    both.save(os.path.join(out, f"overview_{name}.png"))
    crops = []
    for im, tag in ((before, "前"), (after, "後")):
        c = im.crop(zoom_box)
        c = c.resize((c.width * 4, c.height * 4), Image.NEAREST)
        crops.append(titled(c, f"{tag}  {label}（4 倍）"))
    stack = Image.new("RGB", (crops[0].width, crops[0].height * 2 + 8), (255, 255, 255))
    stack.paste(crops[0], (0, 0))
    stack.paste(crops[1], (0, crops[0].height + 8))
    stack.save(os.path.join(out, f"zoom_{name}.png"))
    if not snow or name == "industry3":
        # 夏と、冬の絵の無い敷地は、前後の画素が同じかを数える
        same = sum(1 for a, b in zip(pixels(before, (0, 0, 1600, 818)), pixels(after, (0, 0, 1600, 818))) if a == b)
        lines.append(f"| {label} | 前後 | 画面の 1600×818 のうち、前後で同じ画素 {same} / {1600 * 818} | | |")
        continue
    for tag, im, colour in (("前", before, BEFORE_SNOW), ("後", after, AFTER_SNOW)):
        g = mean(pixels(im, ground_box))
        n = sum(1 for p in pixels(im, zoom_box) if p == colour)
        if n < 200:
            raise SystemExit(f"{colour} の画素が {n} しか無い（切り抜き {zoom_box} が絵からずれている）")
        lines.append(f"| {label} | {tag} | {g[0]:.0f},{g[1]:.0f},{g[2]:.0f}（{lum(g):.1f}） | {colour[0]},{colour[1]},{colour[2]}（{lum(colour):.1f}、{n} 画素） | {lum(colour) - lum(g):+.1f} |")
with open(os.path.join(out, "stats.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
print("\n".join(lines))
