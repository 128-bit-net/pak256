"""work/a07 の撮影から、記録と Release の説明に載せる画像を作る。MIT License。

使い方（リポジトリの直下から。先に make_save.py・load_save.py・run_ci.py・demo_load.py・freight_shoot.py・wood_shoot.py・
tools/title_shot.py を流す）:
  python -X utf8 docs/records/2026-12-02_v070-check-screens/compose.py
"""
import os

from PIL import Image, ImageDraw, ImageFont

V = "work/a07"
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
sheet("transport.png", 3, (480, 300), [
    ("バス", "ci_land_v2", 896, 575, 480, 300),
    ("石炭のトラック", "ci_land_v3", 896, 575, 480, 300),
    ("気動車", "ci_land_v4", 896, 575, 640, 400),
    ("旅客機", "ci_land_v1", 896, 575, 480, 300),
    ("モノレール（地上）", "ci_land_v8", 896, 575, 640, 400),
    ("路面電車（架線）", "ci_land_v5", 896, 575, 640, 400),
    ("旅客船と岸壁", "ci_ship_v1", 896, 575, 768, 480),
    ("旅客船（運河）", "ci_ship_v3", 896, 575, 640, 400),
    ("旅客船（沖）", "ci_ship_smoke_ship2", 896, 575, 768, 480),
])
sheet("load_v060.png", 2, (640, 400), [
    ("v0.6.0 の保存データを今の zip で読んだ直後（路面電車の停留所）", "load_ci_land_tram_stop", 896, 575, 960, 600),
    ("同じ（旅客船と岸壁）", "load_ci_ship_ship", 896, 575, 960, 600),
])
save("freight_lines.png", Image.open(f"{V}/freight/lines_overview.png").convert("RGB").resize((1200, 675), Image.LANCZOS))
sheet("freight_loaded.png", 2, (640, 400), [
    ("貨物の駅と、丸太を積んだ機関車 + 長物用の貨車", "freight/lines_loaded_0_135_136", 800, 500, 960, 600),
    ("製材所と荷役所（長物用のトラックが木材を降ろす）", "wood/summer_overview", 480, 450, 960, 600),
])
sheet("wood_trucks.png", 3, (480, 300), [
    ("長物用のトラック（木材を積んで製材所へ）", "wood/summer_Holz_loaded_straight_0_zoom", 512, 320, 1024, 640),
    ("長物用のトラック（板を積んで荷役所）", "wood/summer_Bretter_loaded_stop_0_zoom", 512, 320, 1024, 640),
    ("混載用のトラック（家具）", "wood/summer_Moebel_loaded_straight_0_zoom", 512, 320, 1024, 640),
])
