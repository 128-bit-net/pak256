"""#867 の比べの絵を作る（Pillow だけ）。MIT License。

使い方（リポジトリの直下で。先に render_ideas.py で forest_a.png・forest_b.png を描く）:
    python -X utf8 docs/records/2026-12-22_forest-plantation-ideas/compose.py
- current.png: 今の絵（タイルごとのセル）を敷地の全体の 1 枚に組んだ物。
- compare_1x.png・compare_2x.png: 今・案 A・案 B。2 倍は、今の絵は等倍を 2 倍に広げ、案は 3 倍の描画を 2 倍に縮めた絵。
- lineup.png: 発電所・製材所（今の本番の絵）と、案 A・案 B を同じ地面に並べた物（等倍）。
透明色 #E7FFFF は、見やすいように草の緑（敷地の菱形）と灰（その外）に替える。組み方は #790 の compose.py の部品を読む。
"""
import importlib.util
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
_spec = importlib.util.spec_from_file_location("compose790", os.path.join(ROOT, "docs", "records", "2026-12-21_industry-ideas", "compose.py"))
c790 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(c790)
FONTS = ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", "meiryo.ttc", "ipag.ttf")   # クラウドの Linux・Windows の日本語の書体


def font_of(size):
    for f in FONTS:
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    raise SystemExit(f"日本語の書体が無い: {FONTS}")


IND = os.path.join(ROOT, "objects", "industry")


def label(img, text, size):
    d = ImageDraw.Draw(img)
    font = font_of(size)
    x0, y0, x1, y1 = d.textbbox((10, 8), text, font=font)
    d.rectangle((0, 0, x1 + 10, y1 + 8), fill=(0, 0, 0))
    d.text((10, 8), text, fill=(255, 255, 255), font=font)


def on_ground(img, scale=1):
    """敷地（3x3）の菱形を草の色で塗った上に置く"""
    base = Image.new("RGBA", (768 * scale, 512 * scale), c790.BG + (255,))
    ImageDraw.Draw(base).polygon([(x * scale, y * scale) for x, y in ((384, 128), (768, 320), (384, 512), (0, 320))], fill=c790.GRASS)
    base.alpha_composite(img)
    return base.convert("RGB")


def row(tiles, gap=8):
    h = max(t.height for t in tiles)
    out = Image.new("RGB", (sum(t.width for t in tiles) + gap * (len(tiles) - 1), h), (24, 25, 27))
    x = 0
    for t in tiles:
        out.paste(t, (x, h - t.height))
        x += t.width + gap
    return out


def named(img, text, size):
    label(img, text, size)
    return img


def main():
    def load(*p):
        return Image.open(os.path.join(*p))
    now = c790.assemble(load(IND, "wood_chain", "forest_plantation.png").convert("RGB"), 3)
    now.save(os.path.join(HERE, "current.png"))
    names = ("今の絵", "案 A 区画のそろった植林地", "案 B 伐り出しの場面")
    one = [now] + [c790.to_rgba(load(HERE, f"forest_{v}.png")) for v in "ab"]
    row([named(on_ground(t), n, 18) for t, n in zip(one, names)]).save(os.path.join(HERE, "compare_1x.png"))
    two = [now.resize((1536, 1024), Image.NEAREST)] + [c790.to_rgba(load(HERE, f"forest_{v}_2x.png")) for v in "ab"]
    row([named(on_ground(t, 2), n, 34) for t, n in zip(two, names)]).save(os.path.join(HERE, "compare_2x.png"))
    plant = c790.on_ground(c790.assemble(load(IND, "coal_chain", "coal_power_plant.png").convert("RGB"), 3), 3)
    saw = c790.on_ground(c790.assemble(load(IND, "wood_chain", "sawmill.png").convert("RGB"), 2), 2)
    top = row([named(plant, "石炭火力発電所（今の本番の絵）", 18), named(saw, "製材所（今の本番の絵）", 18)])
    low = row([named(on_ground(t), n, 18) for t, n in zip(one[1:], names[1:])])
    out = Image.new("RGB", (max(top.width, low.width), top.height + low.height + 8), (24, 25, 27))
    out.paste(top, (0, 0))
    out.paste(low, (0, top.height + 8))
    out.save(os.path.join(HERE, "lineup.png"))


if __name__ == "__main__":
    main()
