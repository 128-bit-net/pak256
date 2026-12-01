"""work/a06 の撮影から、記録と Release の説明に載せる画像を作る。MIT License。

使い方（リポジトリの直下から。先に make_save.py・load_save.py・run_ci.py・run_extra.py・run_shipsmoke.py・title_shot.py を流す）:
  python -X utf8 docs/records/2026-12-01_v060-check-screens/compose.py
"""
import os

from PIL import Image, ImageDraw, ImageFont

V = "work/a06"
OUT = os.path.dirname(os.path.abspath(__file__))
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 20)


def crop(name, cx, cy, w, h, size):
    im = Image.open(f"{V}/{name}.png").convert("RGB").crop((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2))
    return im.resize(size, Image.LANCZOS if w > size[0] else Image.NEAREST)


def save(name, im):
    im.convert("P", palette=Image.ADAPTIVE, colors=256).save(os.path.join(OUT, name), optimize=True)
    print(name, im.size, os.path.getsize(os.path.join(OUT, name)))


def sheet(name, cols, size, items):
    """items は (見出し, 画像の名前, 中心 x, 中心 y, 幅, 高さ)。"""
    w, h = size
    rows = (len(items) + cols - 1) // cols
    out = Image.new("RGB", (cols * w + (cols - 1) * 8, rows * (h + 30)), "white")
    d = ImageDraw.Draw(out)
    for i, (label, src, cx, cy, cw, ch) in enumerate(items):
        x, y = (i % cols) * (w + 8), (i // cols) * (h + 30)
        d.text((x + 4, y + 2), label, fill="black", font=FONT)
        out.paste(crop(src, cx, cy, cw, ch, size), (x, y + 30))
    save(name, out)


save("title.png", Image.open(f"{V}/title.png").convert("RGB"))
save("demo_loaded.png", Image.open(f"{V}/demo_loaded.png").convert("RGB").resize((1200, 675), Image.LANCZOS))
sheet("town.png", 2, (640, 400), [
    ("街の車 3 種（右側通行）", "ci_citycars0", 896, 575, 640, 400),
    ("少し後（右下へ 2 台、左上へ 1 台）", "ci_citycars2", 896, 575, 640, 400),
    ("歩行者（道の端の小さな人）とバス", "ci_land_v2", 896, 520, 640, 400),
])
sheet("smoke.png", 3, (480, 300), [
    ("発電所の煙突の煙", "ci_plant03", 896, 380, 480, 300),
    ("気動車の煙", "ci_land_smoke_rail1", 896, 575, 480, 300),
    ("旅客船の煙（船首の側から出る）", "ci_shipsmoke02", 896, 520, 640, 400),
])
sheet("tram_signal.png", 2, (640, 400), [
    ("架線を張った路面電車と停留所", "ci_land_v5", 896, 575, 640, 400),
    ("信号は進む向き（左上）の右に立つ", "ci_land_v6", 896, 540, 640, 400),
])
sheet("transport.png", 3, (480, 300), [
    ("バス", "ci_land_v2", 896, 575, 480, 300),
    ("石炭のトラック", "ci_land_v3", 896, 575, 480, 300),
    ("気動車", "ci_land_v4", 896, 575, 640, 400),
    ("旅客機", "ci_land_v1", 896, 575, 480, 300),
    ("モノレール（地上）", "ci_land_v8", 896, 575, 640, 400),
    ("モノレール（高架）", "ci_land_v9", 896, 575, 640, 400),
    ("旅客船と岸壁", "ci_ship_v1", 896, 575, 768, 480),
    ("旅客船（運河）", "ci_ship_v3", 896, 575, 640, 400),
    ("桟橋と旅客船・貨物船", "ci_ship_smoke_ship2", 896, 575, 768, 480),
])
sheet("load_v050.png", 2, (640, 400), [
    ("v0.5.0 の保存データを今の zip で読んだ直後（路面電車は停まる）", "load_ci_land_tram_stop", 896, 575, 960, 600),
    ("軌道と車庫の前に架線を張った後", "load_ci_land_after_catenary", 896, 575, 960, 600),
])
sheet("tool_ship.png", 1, (532, 71), [("船のツールバー", "tool_ship", 268, 730, 532, 71)])
