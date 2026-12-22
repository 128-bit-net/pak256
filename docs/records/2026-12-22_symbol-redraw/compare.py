"""記号と枠・矢印の、描き直しの前と後を並べる絵（#943）。MIT License。

    python -X utf8 docs/records/2026-12-22_symbol-redraw/compare.py

- list_<組>.png: 「今・新しい絵」。明るい地と暗い地の上に、等倍と 4 倍（64px の絵は 3 倍）。
- rows_light.png・rows_dark.png: 隣に並ぶ物を組ごとに横に並べた絵（明るい地・暗い地。等倍と 3 倍）。
- eight_<組>.png: 新しい絵の、そのままと、各色を 8 の倍数へ切り捨てた絵（本体は 1 色 5 ビットで描く）。
- tiles_<物>.png: 枠と矢印を、草・雪・道路の上に 2 × 2 升で置いた絵（等倍。色は 8 の倍数へ切り捨て）。
前の絵は git の BASE から読む。ゲームの画面ではなく、手元で並べた絵。
"""
import io
import os
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "2026-12-22_icon-ideas"))
import compare as ideas  # noqa: E402  font・ground_tile
from icon_game import ROOT, five_bits  # noqa: E402

BASE = "93f981d"        # 描き直す前の main
PAGE, INK = (250, 250, 250), (30, 30, 30)
LIGHT, DARK = (212, 212, 212), (72, 74, 80)     # 窓の地に見立てた明るい灰・暗い灰
# 組 → [(シート, セルの大きさ, 番号, 名前)]
STOPS = [("sym_trainstop", "列車"), ("sym_carstop", "トラック"), ("sym_busstop", "バス"), ("sym_shipstop", "船"), ("sym_airstop", "飛行機"),
         ("sym_monorailstop", "モノレール"), ("sym_maglevstop", "広軌"), ("sym_narrowgaugestop", "軽便"), ("sym_tramstop", "路面電車")]
GROUPS = {
    "cargo": [(s, 16, 0, n) for s, n in (("sym_passengers", "旅客"), ("sym_mail", "郵便"), ("sym_goods", "貨物"), ("sym_electricity", "電気"), ("sym_intown", "街の中"))],
    "stops": [(s, 16, 0, n) for s, n in STOPS],
    "station_type": [("sym_station_type", 16, i, n) for i, n in ((2, "港"), (4, "空港"), (5, "モノレール"), (6, "路面電車"), (7, "広軌"), (8, "軽便"))],
    "status": [(s, 16, 0, n) for s, n in (("sym_happy", "満足"), ("sym_unhappy", "不満"), ("sym_noroute", "経路なし"), ("sym_timelinesym", "年代"),
                                          ("sym_networksym", "通信"), ("sym_pausesym", "一時停止"), ("sym_fastforwardsym", "早送り"))],
    "seasons": [("sym_seasons", 16, i, n) for i, n in enumerate(("夏", "秋", "冬", "春"))],
    "windows": [("sym_messageoptions", 32, 0, "ティッカー"), ("sym_messageoptions", 32, 1, "自動で閉じる"), ("sym_messageoptions", 32, 2, "窓"),
                ("sym_flags", 32, 0, "言語"), ("sym_coloroptions", 16, 0, "会社の色")],
    "pictures": [("sym_message", 64, 0, "知らせ"), ("sym_newworld", 64, 0, "新しい地図"), ("sym_newyear", 64, 0, "新しい年")],
    "compass_map": [("sym_compassmap", 48, i, f"地図 {i}") for i in range(4)],
    "compass_screen": [("sym_compassiso", 64, i, f"画面 {i}") for i in range(4)],
}


def load(stem, new):
    path = f"objects/gui/{stem}.png"
    if new:
        return Image.open(os.path.join(ROOT, path)).convert("RGBA")
    data = subprocess.run(["git", "show", f"{BASE}:{path}"], cwd=ROOT, capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(data)).convert("RGBA")


def cell(sheet, size, n):
    cols = sheet.width // size
    x, y = n % cols * size, n // cols * size
    return sheet.crop((x, y, x + size, y + size))


def sample(im, k):
    """明るい地・暗い地の上に、等倍（左）と k 倍（右）。"""
    s = im.width
    w, h = s + 12 + s * k + 12, s * k + 12
    out = Image.new("RGB", (w, 2 * h), LIGHT)
    out.paste(DARK, (0, h, w, 2 * h))
    big = im.resize((s * k, s * k), Image.NEAREST)
    for j in range(2):
        out.paste(im, (6, j * h + 6), im)
        out.paste(big, (s + 14, j * h + 6), big)
    return out


def table(rows, names, labels, path):
    """rows（段ごとの絵の並び）を、名前と段の字をつけて並べる。"""
    left, top = 40, 26
    w = [max(max(r[i].width for r in rows), len(n) * 15) + 10 for i, n in enumerate(names)]
    h = max(im.height for im in rows[0]) + 8
    out = Image.new("RGB", (left + sum(w), top + h * len(rows)), PAGE)
    d = ImageDraw.Draw(out)
    x = left
    for i, name in enumerate(names):
        d.text((x, top / 2), name, font=ideas.font(15), fill=INK, anchor="lm")
        for j, row in enumerate(rows):
            out.paste(row[i], (x, top + j * h))
        x += w[i]
    for j, label in enumerate(labels):
        d.text((left / 2, top + j * h + h / 2), label, font=ideas.font(16), fill=INK, anchor="mm")
    out.save(os.path.join(HERE, path), optimize=True)


def lists():
    for group, items in GROUPS.items():
        k = 3 if items[0][1] == 64 else 4
        old, new = ([cell(load(s, v), size, n) for s, size, n, _ in items] for v in (False, True))
        names = [it[3] for it in items]
        table([[sample(im, k) for im in row] for row in (old, new)], names, "今新", f"list_{group}.png")
        table([[sample(im, k) for im in row] for row in (new, [five_bits(im) for im in new])], names, ("元", "8"), f"eight_{group}.png")


def rows(bg, path):
    """組ごとに、間を詰めて横に並べる（等倍と 3 倍。今と新しい絵を、同じ地 bg の上に）。"""
    groups = [("駅の種類", "stops"), ("積み荷", "cargo"), ("季節", "seasons"), ("状態", "status"), ("地図の駅", "station_type")]
    left, h = 100, 126
    out = Image.new("RGB", (left + 9 * 18 + 24 + 9 * 54, h * len(groups)), PAGE)
    d = ImageDraw.Draw(out)
    for g, (label, key) in enumerate(groups):
        items = GROUPS[key][:3] if key == "cargo" else GROUPS[key]
        d.text((6, g * h + h / 2), label, font=ideas.font(16), fill=INK, anchor="lm")
        for j in range(2):
            y = g * h + 4 + j * 58
            out.paste(bg, (left, y, out.width, y + 56))
        for v, new in enumerate((False, True)):
            y = g * h + 4 + v * 58
            d.text((left - 14, y + 28), "今新"[v], font=ideas.font(14), fill=INK, anchor="mm")
            for i, (s, size, n, _) in enumerate(items):
                im = cell(load(s, new), size, n)
                out.paste(im, (left + 6 + i * 18, y + 20), im)
                big = im.resize((48, 48), Image.NEAREST)
                out.paste(big, (left + 186 + i * 54, y + 4), big)
    out.save(os.path.join(HERE, path), optimize=True)


def road_tile():
    """道路（pak256_road_city の十字。image[nsew] = 3.9）を、256px の平らなタイルの位置に切った絵。"""
    with Image.open(os.path.join(ROOT, "infra", "road", "pak256_road_city", "pak256_road_city.png")) as f:
        im = f.convert("RGB").crop((9 * 512 + 128, 3 * 512 + 64, 9 * 512 + 384, 3 * 512 + 320)).convert("RGBA")
    for y in range(256):
        for x in range(256):
            if im.getpixel((x, y))[:3] == (231, 255, 255):      # makeobj の透明の色
                im.putpixel((x, y), (0, 0, 0, 0))
    return im


def tiles():
    grass, snow = ideas.ground_tile(4), ideas.ground_tile(7)
    road = grass.copy()
    road.alpha_composite(road_tile())
    w, h, left, top = 528, 272, 40, 26
    for stem, n, name in (("cursor_marked", 0, "marked"), ("cursor_builder", 0, "builder"), ("ribi_arrow", 15, "arrow")):
        out = Image.new("RGB", (left + 2 * (w + 8), top + 3 * (h + 8)), PAGE)
        d = ImageDraw.Draw(out)
        for v in range(2):
            d.text((left + v * (w + 8) + w / 2, top / 2), ("今", "新しい絵")[v], font=ideas.font(16), fill=INK, anchor="mm")
            mark = cell(load(stem, bool(v)), 256, n)
            for g, (label, tile) in enumerate((("草", grass), ("雪", snow), ("道", road))):
                view = Image.new("RGBA", (w, h), (0, 0, 0, 255))
                at = [((a, b), (136 + (a - b) * 128, -120 + (a + b) * 64)) for a in range(-2, 4) for b in range(-2, 4)]
                for _, (x, y) in at:
                    view.paste(tile, (x, y), tile)
                for (a, b), xy in at:
                    if 0 <= a < 2 and 0 <= b < 2:
                        lay = Image.new("RGBA", view.size)
                        lay.paste(mark, xy)
                        view.alpha_composite(lay)
                out.paste(five_bits(view).convert("RGB"), (left + v * (w + 8), top + g * (h + 8)))
                d.text((left / 2, top + g * (h + 8) + h / 2), label, font=ideas.font(16), fill=INK, anchor="mm")
        out.save(os.path.join(HERE, f"tiles_{name}.png"), optimize=True)


def main():
    lists()
    rows(LIGHT, "rows_light.png")
    rows(DARK, "rows_dark.png")
    tiles()


if __name__ == "__main__":
    main()
