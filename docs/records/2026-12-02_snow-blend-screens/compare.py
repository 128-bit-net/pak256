"""#267: shoot.py が撮った前（#233 の前の地面）と後（今の main）を並べる。MIT License。

リポジトリの直下で:
    python -X utf8 docs/records/2026-12-02_snow-blend-screens/compare.py <shoot.py の出力フォルダ> <並べた画像の出力フォルダ>
- overview_<場面>.png: 前（左）と後（右）を半分の大きさで並べた全体
- zoom_<場面>.png: 見てほしい所を最近傍で拡大した切り抜き（上が前、下が後）
- stats.txt: 雪の地面と、雪の付いた絵の色と明るさ（明るさは 0.299R + 0.587G + 0.114B）
  絵の色は、前後で変わらない固定色（歩道 224,224,232・産業の敷地 232,232,240・雪の屋根 232,240,248。切り抜きの画素で確かめた）。
  川の岸だけは、地面と同じく模様があるので、明るさの上位 2% の画素の平均を取る。
撮った画面の上端（ツールバー）と下端（状態の帯）は切る。
"""
import collections
import os
import sys

from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
TOP, BOTTOM = 60, 878
FONT = ImageFont.truetype("C:/Windows/Fonts/YuGothM.ttc", 15)
# (場面の画像, 見出し, 地面の箱, 絵の種類, 拡大する範囲)。箱と範囲は切った画面の座標 (左, 上, 右, 下)
SPOTS = (
    ("river", "川の岸（直線）", (1000, 10, 1300, 120), "top", (640, 500, 960, 700)),
    ("river_bend", "川の岸（曲がり）", (200, 100, 500, 250), "top", (200, 600, 520, 820)),
    ("roads3", "AMI 一般道の路肩の雪", (300, 700, 600, 800), (224, 224, 232), (700, 400, 1020, 600)),
    ("roads2", "AMI 生活道路の路肩の雪", (300, 600, 700, 780), (224, 224, 232), (900, 450, 1220, 650)),
    ("roads", "街の家の屋根", (1000, 100, 1300, 200), None, (560, 180, 720, 310)),
    ("town", "街の家の屋根", (200, 100, 600, 250), (232, 240, 248), (700, 230, 860, 380)),
    ("industry", "産業の敷地（植林地・製材所）", (900, 356, 1300, 476), (232, 232, 240), (360, 130, 680, 330)),
    ("industry2", "産業の敷地（家具工場・家具店）", (900, 40, 1300, 200), (232, 232, 240), (300, 160, 620, 360)),
    ("industry3", "産業の敷地（炭鉱・発電所）", (900, 40, 1300, 200), None, (200, 300, 520, 500)),
    ("plateau_far", "台地の全体", (700, 100, 1100, 220), None, (400, 200, 1200, 700)),
    ("town2", "街の建物", (200, 100, 600, 250), None, (500, 300, 900, 600)),
    ("plateau", "台地の上の歩道（2 段持ち上げた高さ）", (700, 100, 1100, 220), (224, 224, 232), (900, 380, 1220, 580)),
)


def load(name, tag):
    path = os.path.join(src, f"{name}_{tag}.png")
    return Image.open(path).convert("RGB").crop((0, TOP, 1600, BOTTOM))


def lum(p):
    return 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]


def pixels(im, box):
    w, h = im.crop(box).size
    c = im.crop(box)
    return [c.getpixel((x, y)) for y in range(h) for x in range(w)]


def mean(px):
    n = len(px)
    return tuple(sum(p[i] for p in px) / n for i in range(3))


def feature(im, box, kind, ground_px):
    if kind == "top":
        px = pixels(im, box)
        px = sorted(px, key=lum)[-max(1, len(px) // 50):]
        return mean(px), None
    return kind, None  # 絵の固定色（絵は前後で同じ。歩道 224,224,232・敷地 232,232,240・雪の屋根 232,240,248）


def titled(im, text):
    bar = Image.new("RGB", (im.width, 24), (255, 255, 255))
    ImageDraw.Draw(bar).text((4, 3), text, fill=(0, 0, 0), font=FONT)
    out_im = Image.new("RGB", (im.width, im.height + 24), (255, 255, 255))
    out_im.paste(bar, (0, 0))
    out_im.paste(im, (0, 24))
    return out_im


lines = ["| 場面 | 画像 | 地面の色（明るさ） | 絵の色（明るさ） | 絵 − 地面 |", "|---|---|---|---|---|"]
for name, label, ground_box, kind, zoom_box in SPOTS:
    if not os.path.exists(os.path.join(src, f"{name}_before.png")):
        continue
    before, after = load(name, "before"), load(name, "after")
    half = (before.width // 2, before.height // 2)
    both = Image.new("RGB", (half[0] * 2 + 8, half[1] + 24), (255, 255, 255))
    both.paste(titled(before.resize(half, Image.LANCZOS), "前（#233 の前の地面）"), (0, 0))
    both.paste(titled(after.resize(half, Image.LANCZOS), "後（今の main）"), (half[0] + 8, 0))
    both.save(os.path.join(out, f"overview_{name}.png"))
    scale = 4 if zoom_box[2] - zoom_box[0] <= 400 else 3
    crops = []
    for im, tag in ((before, "前"), (after, "後")):
        c = im.crop(zoom_box)
        c = c.resize((c.width * scale, c.height * scale), Image.NEAREST)
        crops.append(titled(c, f"{tag}  {label}（{scale} 倍）"))
    stack = Image.new("RGB", (crops[0].width, crops[0].height * 2 + 8), (255, 255, 255))
    stack.paste(crops[0], (0, 0))
    stack.paste(crops[1], (0, crops[0].height + 8))
    stack.save(os.path.join(out, f"zoom_{name}.png"))
    if kind is None:  # 雪の付いていない絵（灰色の屋根）は画像だけ
        continue
    for tag, im in (("前", before), ("後", after)):
        gpx = pixels(im, ground_box)
        g = mean(gpx)
        f, share = feature(im, zoom_box, kind, gpx)
        f = tuple(round(v) for v in f)
        lines.append(f"| {label} | {tag} | {g[0]:.0f},{g[1]:.0f},{g[2]:.0f}（{lum(g):.1f}） | {f[0]},{f[1]},{f[2]}（{lum(f):.1f}） | {lum(f) - lum(g):+.1f} |")
with open(os.path.join(out, "stats.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
print("\n".join(lines))
