"""#883 の比べの絵を作り、組み直しと明るさを確かめる（Pillow だけ）。MIT License。

使い方（リポジトリの直下で。先に render_forest_plantation.py を流す。3 倍の描画 build/blender/forest_plantation/ を読む）:
    python -X utf8 docs/records/2026-12-22_forest-plantation-redraw/compose.py
- fig1_compare_1x.png・fig1_compare_2x.png: 今の仮の絵・夏・雪。2 倍は、仮の絵は等倍を広げ、新しい絵は 3 倍の描画を 2 倍に縮めた絵。
- fig2_details.png: 積み場と木の拡大（3 倍の描画のまま。夏と雪）。
- fig3_with_sawmill_coal_mine.png: 製材所・炭鉱（今の本番の絵）と並べた物（等倍。夏と雪）。
透明色は草の緑（雪の絵は雪の地面の色）と、敷地の外の灰に替える。部品は #867 の compose.py を読む。
"""
import importlib.util
import os
import statistics

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
IDEAS = os.path.join(ROOT, "docs", "records", "2026-12-22_forest-plantation-ideas")


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


c = load_module("compose867", os.path.join(IDEAS, "compose.py"))
draw2 = load_module("render867", os.path.join(IDEAS, "render_ideas.py")).double
IND, WORK = os.path.join(ROOT, "objects", "industry"), os.path.join(ROOT, "build", "blender", "forest_plantation")
SEASONS = (("summer", "夏", c.c790.GRASS), ("winter", "雪", (196, 201, 208)))


def half(path, n, s):
    """シート（夏の n 行の下に雪の n 行）の片方を、敷地の 1 枚（RGBA）に組む"""
    im = Image.open(os.path.join(IND, path)).convert("RGB")
    return c.c790.assemble(im.crop((0, 256 * n * s, 256 * n, 256 * n * (s + 1))), n)


def ground(img, n, color, k=1):
    w, h = img.size
    out = Image.new("RGBA", (w, h), c.c790.BG + (255,))
    x, y = w // 2, h - 128 * n * k
    ImageDraw.Draw(out).polygon([(x, y), (w, y + 64 * n * k), (x, h), (0, y + 64 * n * k)], fill=color)
    out.alpha_composite(img)
    return out.convert("RGB")


def main():
    now = Image.open(os.path.join(IDEAS, "current.png")).convert("RGBA")
    one, two, det = [c.named(ground(now, 3, SEASONS[0][2]), "今の仮の絵（夏）", 18)], [c.named(
        ground(now.resize((1536, 1024), Image.NEAREST), 3, SEASONS[0][2], 2), "今の仮の絵（夏）", 34)], []
    for s, (key, ja, col) in enumerate(SEASONS):
        a = half("wood_chain/forest_plantation.png", 3, s)
        full = c.c790.to_rgba(Image.open(os.path.join(WORK, f"full_{key}.png")).convert("RGB").crop((0, 0, 768, 512)))
        same = a.size == full.size and all(p == q or (p[3] == 0 and q[3] == 0) for p, q in zip(a.getdata(), full.getdata()))
        print(f"{ja}: 書き出した PNG のセルを戻した絵と全体の絵が同じ = {same}")
        one.append(c.named(ground(a, 3, col), f"新しい絵（{ja}）", 18))
        raw = Image.open(os.path.join(WORK, key, f"{key}_raw.png")).convert("RGBA")
        two.append(c.named(ground(c.c790.to_rgba(draw2(raw).crop((0, 0, 1536, 1024))), 3, col, 2), f"新しい絵（{ja}）", 34))
        for name, box in (("積み場", (240, 305, 525, 475)), ("木", (240, 85, 525, 230))):
            p = Image.new("RGBA", ((box[2] - box[0]) * 3, (box[3] - box[1]) * 3), c.c790.BG + (255,))
            p.alpha_composite(raw.crop(tuple(v * 3 for v in box)))
            det.append(c.named(p.convert("RGB"), f"{name}（{ja}・3 倍）", 26))
    c.row(one).save(os.path.join(HERE, "fig1_compare_1x.png"))
    c.row(two).save(os.path.join(HERE, "fig1_compare_2x.png"))

    def column(rows):
        out = Image.new("RGB", (max(r.width for r in rows), sum(r.height for r in rows) + 8 * (len(rows) - 1)), (24, 25, 27))
        y = 0
        for r in rows:
            out.paste(r, (0, y))
            y += r.height + 8
        return out
    column([c.row(det[0::2]), c.row(det[1::2])]).save(os.path.join(HERE, "fig2_details.png"))
    lines = []
    for s, (key, ja, col) in enumerate(SEASONS):
        cells = []
        for name, path, n in (("製材所", "wood_chain/sawmill.png", 2), ("植林地", "wood_chain/forest_plantation.png", 3), ("炭鉱", "coal_chain/coal_mine.png", 2)):
            a = half(path, n, s)
            px = [p for p in a.getdata() if p[3]]
            lum = [0.299 * r + 0.587 * g + 0.114 * b for r, g, b, _ in px]
            bright = [v for v in lum if v > 190]          # 雪の地面・屋根（日向）
            print(f"{ja} {name}: 明るさの平均 {statistics.mean(lum):.1f}" + (f"、190 を超える画素の中央値 {statistics.median(bright):.1f}（{len(bright) * 100 // len(px)}%）" if s else ""))
            cells.append(c.named(ground(a, n, col), f"{name}（{ja}）", 18))
        lines.append(c.row(cells))
    column(lines).save(os.path.join(HERE, "fig3_with_sawmill_coal_mine.png"))


if __name__ == "__main__":
    main()
