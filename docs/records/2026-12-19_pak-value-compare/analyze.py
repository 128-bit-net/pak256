"""collect.py の CSV を、年代・waytype・貨物の種類ごとに比べて、表（Markdown）と画像（JPEG）にする（#707。記録の時点の道具）。MIT License。

    python -X utf8 analyze.py --csv values.csv --goods goods.csv --out <画像と表の出力先>

- 採算の指標（仮。#705 の子 1 で決まるまで）: I1 = 定員 × 速さ ÷ 運行費（runningcost）。積み降ろしと運賃を含まない車両の値だけの指標で、
  値が大きいほど、同じ運行費で多くの定員を速く運べる。収入の側（運賃・速さの係数・貨物の値）は入っていない。
- I2 = 定員 × 貨物の value ÷ 運行費。満員で 1 タイル走ったときの収入の目安 ÷ 運行費（goods の value は各 pak の値。距離・速さの係数・積載率・
  運賃の式は入っていない）。1 より大きいかではなく、pak どうしの比べに使う。
- 価格 ÷ 資金 = 車両の価格 ÷ その年の開始資金（simuconf.tab の starting_money を 1930 年と 2030 年の間で直線に補う。pak64 は 2000 万 → 3500 万、
  pak128・pak256 は 5000 万 → 1.5 億）。
- 対象: 定員が 1 以上で、運行費が 1 以上の車両。線路は、機関車（定員 0）が入らないので、自走する車両（動力が 1 以上）と客車・貨車（動力 0）を分ける。
- 年代は登場年（intro）で、区切りは 1900 年未満・1900〜1929・1930〜1959・1960〜1989・1990〜2019・2020 年以降。
- 画像は Pillow だけで描く（matplotlib は使わない）。
"""
import argparse
import csv
import math
import os
import statistics

from PIL import Image, ImageDraw, ImageFont

ERAS = [(0, 1900, "〜1899"), (1900, 1930, "1900〜29"), (1930, 1960, "1930〜59"), (1960, 1990, "1960〜89"), (1990, 2020, "1990〜2019"), (2020, 9999, "2020〜")]
FONT = "C:/Windows/Fonts/meiryo.ttc"
COLORS = {"pak64": (40, 110, 200), "pak128": (230, 130, 20), "pak256": (200, 30, 40)}


def load(path):
    rows = []
    for r in csv.DictReader(open(path, encoding="utf-8")):
        for k in ("payload", "speed", "power", "gear", "weight_t", "cost", "runningcost", "fixed_cost", "intro", "length"):
            r[k] = float(r[k] or 0)
        r["retire"] = float(r["retire"]) if r["retire"] else None
        rows.append(r)
    return rows


MONEY = {"pak64": ((1930, 20000000), (2030, 35000000)), "pak128": ((1930, 50000000), (2030, 150000000)),
         "pak256": ((1930, 50000000), (2030, 150000000))}


def money(pak, y):
    (y0, m0), (y1, m1) = MONEY[pak]
    t = min(max((y - y0) / (y1 - y0), 0), 1)
    return m0 + (m1 - m0) * t


def load_goods(path):
    g = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        g[(r["pak"], r["name"])] = float(r["value"])
    return g


GOODS = {}


def i2(r):
    v = GOODS.get((r["pak"], r["freight"]))
    return None if not v else r["payload"] * v / r["runningcost"]


def category(r):
    if r["freight"] == "Passagiere":
        return "旅客"
    if r["freight"] == "Post":
        return "郵便"
    return "貨物"


def group(r):
    """比べる単位の名前。線路は自走する車両と客車・貨車を分ける。"""
    cat = category(r)
    if r["waytype"] == "track":
        return f"track {'自走' if r['power'] > 0 else '客車・貨車'} {cat}"
    return f"{r['waytype']} {cat}"


def era(y):
    for a, b, name in ERAS:
        if a <= y < b:
            return name
    return ERAS[-1][2]


def i1(r):
    return r["payload"] * r["speed"] / r["runningcost"]


def usable(rows):
    return [r for r in rows if r["payload"] >= 1 and r["runningcost"] >= 1 and r["speed"] > 0 and i2(r)]


def med(xs):
    return statistics.median(xs) if xs else None


def table(rows, min_n=3):
    """(group, era) → pak ごとの件数と中央値。"""
    cells = {}
    for r in usable(rows):
        cells.setdefault((group(r), era(r["intro"])), {}).setdefault(r["pak"], []).append(r)
    out = []
    for (g, e), by in sorted(cells.items(), key=lambda kv: (kv[0][0], [x[2] for x in ERAS].index(kv[0][1]))):
        a, b = by.get("pak64", []), by.get("pak128", [])
        if len(a) < min_n or len(b) < min_n:
            continue
        m = lambda rs, f: med([f(x) for x in rs])
        out.append(dict(group=g, era=e, n64=len(a), n128=len(b),
                        i64=m(a, i1), i128=m(b, i1), ratio_i1=m(b, i1) / m(a, i1),
                        j64=m(a, i2), j128=m(b, i2), ratio_i2=m(b, i2) / m(a, i2),
                        share64=m(a, lambda x: 100 * x["cost"] / money("pak64", x["intro"])),
                        share128=m(b, lambda x: 100 * x["cost"] / money("pak128", x["intro"])),
                        speed64=m(a, lambda x: x["speed"]), speed128=m(b, lambda x: x["speed"]),
                        pay64=m(a, lambda x: x["payload"]), pay128=m(b, lambda x: x["payload"]),
                        run64=m(a, lambda x: x["runningcost"]), run128=m(b, lambda x: x["runningcost"]),
                        cost64=m(a, lambda x: x["cost"]), cost128=m(b, lambda x: x["cost"])))
    return out


def md_table(tab):
    lines = ["| 種類 | 登場年 | 件数 64 / 128 | I1 の中央値 64 / 128 | 比 I1 | I2 の中央値 64 / 128 | 比 I2 | 価格 ÷ 資金（%）64 / 128 |", "|---|---|---|---|---|---|---|---|"]
    for t in tab:
        lines.append(f"| {t['group']} | {t['era']} | {t['n64']} / {t['n128']} | {t['i64']:.1f} / {t['i128']:.1f} | **{t['ratio_i1']:.2f}** | "
                     f"{t['j64']:.2f} / {t['j128']:.2f} | **{t['ratio_i2']:.2f}** | {t['share64']:.1f} / {t['share128']:.1f} |")
    raw = ["| 種類 | 登場年 | 速さ 64 / 128 | 定員 64 / 128 | 運行費 64 / 128 | 価格 64 / 128（千） |", "|---|---|---|---|---|---|"]
    for t in tab:
        raw.append(f"| {t['group']} | {t['era']} | {t['speed64']:.0f} / {t['speed128']:.0f} | {t['pay64']:.0f} / {t['pay128']:.0f} | "
                   f"{t['run64']:.0f} / {t['run128']:.0f} | {t['cost64'] / 1000:.0f} / {t['cost128'] / 1000:.0f} |")
    return "\n".join(lines) + "\n\n" + "\n".join(raw)


def pak256_table(rows):
    """pak256 の車両ごとの I1・I2 と、同じ種類・同じ年代の pak64・pak128 の中央値。"""
    lines = ["| 車両 | 種類 | 登場年 | I1 | I2 | 同じ種類・年代の I1 の中央値 64 / 128 | I2 の中央値 64 / 128 |", "|---|---|---|---|---|---|---|"]
    use = usable(rows)
    for r in sorted((x for x in use if x["pak"] == "pak256"), key=lambda x: (group(x), x["intro"], x["name"])):
        g, e = group(r), era(r["intro"])
        def m(pak, f):
            v = [f(x) for x in use if x["pak"] == pak and group(x) == g and era(x["intro"]) == e]
            return f"{med(v):.1f} ({len(v)})" if len(v) >= 3 else "-"
        lines.append(f"| {r['name'].replace('pak256_', '')} | {g} | {r['intro']:.0f} | {i1(r):.1f} | {i2(r):.2f} | {m('pak64', i1)} / {m('pak128', i1)} | "
                     f"{m('pak64', i2)} / {m('pak128', i2)} |")
    return "\n".join(lines)


def font(size):
    return ImageFont.truetype(FONT, size)


def scatter(rows, groups, path, title, f=i1, ncols=2, cell=(780, 520)):
    """登場年 × I1（対数）の散布図。groups は (名前, 絞る関数) の並び。青 = pak64、橙 = pak128、赤の × = pak256、線は年代ごとの中央値。"""
    nrows = math.ceil(len(groups) / ncols)
    W, H = cell[0] * ncols, cell[1] * nrows + 70
    im = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.text((16, 12), title, font=font(30), fill=(0, 0, 0))
    for gi, (name, pred) in enumerate(groups):
        ox, oy = (gi % ncols) * cell[0], 70 + (gi // ncols) * cell[1]
        sel = [r for r in usable(rows) if pred(r)]
        if not sel:
            continue
        xs = [r["intro"] for r in sel]
        x0, x1 = max(1850, min(xs) - 5), max(xs) + 5
        vals = [f(r) for r in sel]
        ly0, ly1 = math.log10(min(vals)) - 0.15, math.log10(max(vals)) + 0.15
        L, R, T, B = ox + 80, ox + cell[0] - 30, oy + 50, oy + cell[1] - 60
        d.rectangle((L, T, R, B), outline=(120, 120, 120))
        d.text((L, oy + 8), name, font=font(24), fill=(0, 0, 0))
        px = lambda x: L + (x - x0) / (x1 - x0) * (R - L)
        py = lambda v: B - (math.log10(v) - ly0) / (ly1 - ly0) * (B - T)
        for dec in range(math.ceil(ly0), math.floor(ly1) + 1):
            y = py(10 ** dec)
            d.line((L, y, R, y), fill=(225, 225, 225))
            d.text((ox + 14, y - 10), f"{10 ** dec:g}", font=font(16), fill=(80, 80, 80))
        for yr in range(int(x0 // 20 * 20 + 20), int(x1), 20):
            d.line((px(yr), T, px(yr), B), fill=(235, 235, 235))
            d.text((px(yr) - 18, B + 6), str(yr), font=font(16), fill=(80, 80, 80))
        for pak in ("pak64", "pak128"):
            for r in sel:
                if r["pak"] == pak:
                    x, y = px(r["intro"]), py(f(r))
                    c = COLORS[pak]
                    d.ellipse((x - 3, y - 3, x + 3, y + 3), outline=c, width=2)
        for pak in ("pak64", "pak128"):
            pts = []
            for a, b, _ in ERAS:
                v = [f(r) for r in sel if r["pak"] == pak and a <= r["intro"] < b]
                if len(v) >= 3:
                    pts.append((px((max(a, x0) + min(b, x1)) / 2), py(med(v))))
            for p, q in zip(pts, pts[1:]):
                d.line((p, q), fill=COLORS[pak], width=3)
            for p in pts:
                d.rectangle((p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4), fill=COLORS[pak])
        for r in sel:
            if r["pak"] == "pak256":
                x, y = px(r["intro"]), py(f(r))
                d.line((x - 6, y - 6, x + 6, y + 6), fill=COLORS["pak256"], width=3)
                d.line((x - 6, y + 6, x + 6, y - 6), fill=COLORS["pak256"], width=3)
        n = {p: sum(1 for r in sel if r["pak"] == p) for p in COLORS}
        d.text((L + 190, oy + 14), f"青 pak64 {n['pak64']}・橙 pak128 {n['pak128']}・赤× pak256 {n['pak256']} 件", font=font(15), fill=(60, 60, 60))
    im.save(path, quality=90)
    return im


def ratio_bars(tab, path, title):
    """比（128 ÷ 64）の横棒（対数。1 が同じ）。上の棒 = I1、下の棒 = I2。"""
    rowh = 38
    W, H = 1600, 100 + rowh * len(tab)
    im = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.text((16, 12), title, font=font(28), fill=(0, 0, 0))
    cx, scale = 1100, 250
    d.line((cx, 70, cx, H - 30), fill=(0, 0, 0), width=2)
    for v in (0.25, 0.5, 2, 4, 8, 16):
        x = cx + math.log10(v) * scale
        if x < W - 20:
            d.line((x, 70, x, H - 30), fill=(220, 220, 220))
            d.text((x - 14, 52), f"{v:g}", font=font(14), fill=(100, 100, 100))
    for i, t in enumerate(tab):
        y = 80 + i * rowh
        d.text((16, y + 6), f"{t['group']}　{t['era']}（{t['n64']}/{t['n128']}）", font=font(16), fill=(0, 0, 0))
        for k, (key, col) in enumerate((("ratio_i1", (90, 150, 220)), ("ratio_i2", (230, 130, 20)))):
            x = cx + math.log10(t[key]) * scale
            x = min(max(x, 360), W - 60)
            d.rectangle((min(cx, x), y + 2 + k * 15, max(cx, x), y + 15 + k * 15), fill=col)
            d.text((max(cx, x) + 6, y + k * 15), f"{t[key]:.2f}", font=font(13), fill=(0, 0, 0))
    d.text((16, H - 26), "水色の棒 = I1（定員 × 速さ ÷ 運行費）・橙の棒 = I2（定員 × 貨物の value ÷ 運行費）。1 より右は pak128 のほうが大きい", font=font(14), fill=(80, 80, 80))
    im.save(path, quality=90)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--goods", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    GOODS.update(load_goods(a.goods))
    os.makedirs(a.out, exist_ok=True)
    rows = load(a.csv)
    tab = table(rows)
    open(os.path.join(a.out, "table.md"), "w", encoding="utf-8").write(md_table(tab) + "\n\n" + pak256_table(rows) + "\n")
    land = [
        ("道路 旅客", lambda r: r["waytype"] == "road" and category(r) == "旅客"),
        ("道路 貨物", lambda r: r["waytype"] == "road" and category(r) == "貨物"),
        ("路面電車 旅客", lambda r: r["waytype"] == "tram" and category(r) == "旅客"),
        ("線路 自走 旅客", lambda r: r["waytype"] == "track" and r["power"] > 0 and category(r) == "旅客"),
        ("線路 客車 旅客", lambda r: r["waytype"] == "track" and r["power"] == 0 and category(r) == "旅客"),
        ("線路 貨車 貨物", lambda r: r["waytype"] == "track" and r["power"] == 0 and category(r) == "貨物"),
    ]
    sea_air = [
        ("船 旅客", lambda r: r["waytype"] == "water" and category(r) == "旅客"),
        ("船 貨物", lambda r: r["waytype"] == "water" and category(r) == "貨物"),
        ("飛行機 旅客", lambda r: r["waytype"] == "air" and category(r) == "旅客"),
        ("飛行機 貨物・郵便", lambda r: r["waytype"] == "air" and category(r) != "旅客"),
    ]
    scatter(rows, land, os.path.join(a.out, "scatter_land_i1.jpg"), "I1（定員 × 速さ ÷ 運行費）の登場年ごとの分布（陸）")
    scatter(rows, land, os.path.join(a.out, "scatter_land_i2.jpg"), "I2（定員 × 貨物の value ÷ 運行費）の登場年ごとの分布（陸）", f=i2)
    scatter(rows, sea_air, os.path.join(a.out, "scatter_sea_air_i1.jpg"), "I1 の登場年ごとの分布（水・空）")
    scatter(rows, sea_air, os.path.join(a.out, "scatter_sea_air_i2.jpg"), "I2 の登場年ごとの分布（水・空）", f=i2)
    ratio_bars(tab, os.path.join(a.out, "ratio_bars.jpg"), "中央値の比（pak128 ÷ pak64）。種類 × 登場年（件数 64/128）")
    print(f"表 {len(tab)} 行、画像 5 枚を {a.out} に書いた")


if __name__ == "__main__":
    main()
