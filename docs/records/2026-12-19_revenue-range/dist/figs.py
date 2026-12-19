"""lstar.py の結果（lstar.csv・lstar_lines.csv・lstar_summary.csv）から図 1〜3 を描く（#708）。PIL だけを使う。

    python -I figs.py <出力のフォルダ>
"""
import csv
import math
import os
import statistics
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else HERE
FONT = "C:/Windows/Fonts/BIZ-UDGothicR.ttc"
FONTB = "C:/Windows/Fonts/BIZ-UDGothicB.ttc"

C64 = (52, 101, 180)
C128 = (230, 130, 20)
C256 = (200, 20, 50)
GRID = (215, 215, 215)
BLACK = (30, 30, 30)

CLASSES = ["道路旅客", "道路貨物", "線路旅客", "線路貨物", "路面電車", "船", "飛行機", "モノレール"]
ERAS = [("〜1929", -9999, 1930), ("1930〜59", 1930, 1960), ("1960〜89", 1960, 1990), ("1990〜", 1990, 99999)]
YMIN, YMAX = 1.0, 500.0
CIRC = " ①②③④⑤⑥⑦⑧⑨⑩"


def font(sz, bold=False):
    return ImageFont.truetype(FONTB if bold else FONT, sz)


def load():
    rows = list(csv.DictReader(open(os.path.join(HERE, "lstar.csv"), encoding="utf-8-sig")))
    out = []
    for r in rows:
        if r["waytype"] == "air" and r["air_mode"] != ("avg" if r["pak"] == "pak256" else "row"):
            continue
        r["L"] = float(r["lstar"]) * 100
        r["intro"] = float(r["intro"])
        out.append(r)
    return out


SHORT = {"pak256_airliner": "小型旅客機", "pak256_airliner_jet": "ジェット", "pak256_airliner_large": "大型機",
         "pak256_airliner_prop": "プロペラ機", "pak256_monorail": "モノレール", "pak256_diesel_loco": "DL",
         "pak256_diesel_loco_2": "DL2形", "pak256_electric_loco": "EL", "pak256_railcar": "気動車",
         "pak256_steam_loco": "SL", "pak256_bus": "バス", "pak256_city_bus": "市バス",
         "pak256_coal_truck": "石炭トラック", "pak256_furniture_truck": "家具トラック",
         "pak256_log_truck": "丸太トラック", "pak256_sample_bus": "見本バス", "pak256_city_tram": "市電",
         "pak256_tram": "路面電車", "pak256_cargo_ship": "貨物船", "pak256_ferry": "フェリー",
         "pak256_large_ferry": "大型フェリー", "pak256_liner": "客船"}


def short(r):
    s = SHORT.get(r["name"], r["name"].replace("pak256_", ""))
    if r["kind"].startswith("機関車"):
        s += "+客車" if r["cargo"] == "旅客" else "+貨車"
    return s


def ylog(v, top, bottom):
    v = min(max(v, YMIN), YMAX)
    t = (math.log10(v) - math.log10(YMIN)) / (math.log10(YMAX) - math.log10(YMIN))
    return bottom - t * (bottom - top)


def yaxis(d, x0, x1, top, bottom, f, label=True):
    for v in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000):
        if v > YMAX:
            continue
        y = ylog(v, top, bottom)
        d.line([(x0, y), (x1, y)], fill=(120, 120, 120) if v == 100 else GRID, width=1)
        if label:
            t = f"{v}%"
            w = d.textlength(t, font=f)
            d.text((x0 - 8 - w, y - f.size / 2 - 2), t, fill=BLACK, font=f)
    y = ylog(100, top, bottom)
    dashed(d, x0, x1, y, C256, 3)


def dashed(d, x0, x1, y, col, w, on=14, off=8):
    x = x0
    while x < x1:
        d.line([(x, y), (min(x + on, x1), y)], fill=col, width=w)
        x += on + off


def quart(xs):
    q = statistics.quantiles(xs, n=4, method="inclusive")
    return q[0], q[1], q[2]


def legend(d, x, y, f, items):
    for col, txt, shape in items:
        if shape == "box":
            d.rectangle([x, y + 4, x + 28, y + 26], fill=col + (90,) if len(col) == 3 else col, outline=col, width=3)
        elif shape == "dot":
            d.ellipse([x + 6, y + 7, x + 22, y + 23], fill=col)
        elif shape == "diamond":
            dia(d, x + 14, y + 15, 10, col)
        elif shape == "line":
            d.line([(x, y + 15), (x + 28, y + 15)], fill=col, width=4)
        elif shape == "dash":
            dashed(d, x, x + 28, y + 15, col, 3, 8, 5)
        d.text((x + 36, y), txt, fill=BLACK, font=f)
        x += 36 + d.textlength(txt, font=f) + 34


def dia(d, x, y, r, col, outline=(255, 255, 255)):
    d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=col, outline=outline)


def spread(ys, gap, lo, hi):
    """ラベルの y を重ならないように押し広げる。ys は (y, i) の並び。"""
    ys = sorted(ys)
    out = []
    for y, i in ys:
        if out and y < out[-1][0] + gap:
            y = out[-1][0] + gap
        out.append([y, i])
    # 下にはみ出したら上へ戻す
    if out and out[-1][0] > hi:
        shift = out[-1][0] - hi
        for o in out:
            o[0] -= shift
        for k in range(len(out) - 2, -1, -1):
            if out[k][0] > out[k + 1][0] - gap:
                out[k][0] = out[k + 1][0] - gap
    return {i: y for y, i in out}


def fig1(rows):
    W, H = 1600, 1600
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img, "RGBA")
    ft, fp, fa, fl, fs = font(34, True), font(25, True), font(19), font(18), font(16)
    d.text((30, 14), "図 1　損益分岐の乗車率 L*（登場年の基準の速さで計算。縦は対数。赤の破線 = 100%（満員でも赤字））", fill=BLACK, font=font(28, True))
    legend(d, 40, 62, font(21), [(C64, "pak64", "box"), (C128, "pak128", "box"), (C256, "pak256 の車両（番号 = 見出しの名前）", "diamond"),
                                   ((90, 90, 90), "箱 = 25〜75%・線 = 中央値・ひげ = 最小〜最大（3 台未満は点）", "line")])
    d.text((40, 94), "飛行機は κ = 1.8（走った升 ÷ 運賃の升）。基準の速さは pak64・pak128 = speedbonus.tab の air= の行（本家）、pak256 = その月に買える機の平均（OTRP の今）。", fill=(60, 60, 60), font=font(19))
    cols, rws = 2, 4
    left, top0 = 20, 126
    pw, ph = (W - left - 20) // cols, (H - top0 - 40) // rws
    for k, c in enumerate(CLASSES):
        cx, cy = left + (k % cols) * pw, top0 + (k // cols) * ph
        x0, x1 = cx + 78, cx + pw - 14
        top, bottom = cy + 62, cy + ph - 40
        d.text((cx + 78, cy + 2), c, fill=BLACK, font=fp)
        # pak256 の車両に番号を振り、見出しの横に名前を並べる
        p256 = []
        for (en, a, b) in ERAS:
            p256 += sorted([r for r in rows if r["pak"] == "pak256" and r["class"] == c and a <= r["intro"] < b], key=lambda r: -r["L"])
        num = {id(r): i + 1 for i, r in enumerate(p256)}
        hx, hy = cx + 78 + d.textlength(c, font=fp) + 18, cy + 6
        for r in p256:
            t = f"{CIRC[num[id(r)]]}{short(r)} {r['L']:.0f}%"
            w = d.textlength(t, font=fl)
            if hx + w > x1:
                hx, hy = cx + 78, hy + 26
            d.text((hx, hy), t, fill=C256, font=fl)
            hx += w + 16
        d.rectangle([x0, top, x1, bottom], outline=(150, 150, 150))
        yaxis(d, x0, x1, top, bottom, fa)
        gw = (x1 - x0) / len(ERAS)
        for j, (en, a, b) in enumerate(ERAS):
            gx = x0 + j * gw
            if j:
                d.line([(gx, top), (gx, bottom)], fill=(170, 170, 170), width=1)
            tw = d.textlength(en, font=fa)
            d.text((gx + gw / 2 - tw / 2, bottom + 6), en, fill=BLACK, font=fa)
            for m, (p, col) in enumerate((("pak64", C64), ("pak128", C128))):
                xs = [r["L"] for r in rows if r["pak"] == p and r["class"] == c and a <= r["intro"] < b]
                bx = gx + 14 + m * 50
                bw = 38
                if not xs:
                    continue
                d.text((bx + bw / 2 - d.textlength(str(len(xs)), font=fs) / 2, top + 2), str(len(xs)), fill=col, font=fs)
                if len(xs) < 3:
                    for v in xs:
                        y = ylog(v, top, bottom)
                        d.ellipse([bx + bw / 2 - 6, y - 6, bx + bw / 2 + 6, y + 6], fill=col)
                    continue
                q1, q2, q3 = quart(xs)
                lo, hi = min(xs), max(xs)
                xm = bx + bw / 2
                d.line([(xm, ylog(lo, top, bottom)), (xm, ylog(q1, top, bottom))], fill=col, width=3)
                d.line([(xm, ylog(q3, top, bottom)), (xm, ylog(hi, top, bottom))], fill=col, width=3)
                for v in (lo, hi):
                    d.line([(xm - 8, ylog(v, top, bottom)), (xm + 8, ylog(v, top, bottom))], fill=col, width=3)
                d.rectangle([bx, ylog(q3, top, bottom), bx + bw, ylog(q1, top, bottom)], fill=col + (70,), outline=col, width=3)
                d.line([(bx, ylog(q2, top, bottom)), (bx + bw, ylog(q2, top, bottom))], fill=col, width=5)
            pts = sorted([r for r in rows if r["pak"] == "pak256" and r["class"] == c and a <= r["intro"] < b], key=lambda r: r["L"])
            if pts:
                px = gx + 14 + 2 * 50 + 8
                lab = spread([(ylog(r["L"], top, bottom), i) for i, r in enumerate(pts)], 22, top, bottom - 10)
                for i, r in enumerate(pts):
                    y = ylog(r["L"], top, bottom)
                    dia(d, px, y, 9, C256)
                    ly = lab[i]
                    d.line([(px + 9, y), (px + 16, ly)], fill=C256, width=1)
                    d.text((px + 18, ly - 12), CIRC[num[id(r)]], fill=C256, font=font(21, True))
    d.text((30, H - 30), "機関車は同じ pak の ±10 年の客車・貨車の中央値 4 両の編成（pak256 は客車・石炭車 4 両）。貨物は石炭（Kohle）の値。郵便は除く。1% 未満・500% 超は端に寄せた。",
           fill=(80, 80, 80), font=font(18))
    img.save(os.path.join(OUT, "dist_fig1.jpg"), quality=90)


LABEL_AT = {"気動車": (1985, "下"), "ディーゼル機関車 2 形 + 客車 2 両": (2020, "下"), "バス": (2010, "下"), "小型旅客機": (2000, "下")}


def fig2(rows):
    global YMAX
    YMAX = 2000.0
    W, H = 1600, 1600
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img, "RGBA")
    fp, fa, fl = font(25, True), font(19), font(19)
    d.text((30, 14), "図 2　登場年と L*（各車両を登場年に走らせたとき）と、pak256 の数台を 1930〜2040 年に走らせたときの L*(y)", fill=BLACK, font=font(26, True))
    legend(d, 40, 60, font(21), [(C64, "pak64", "dot"), (C128, "pak128", "dot"), (C256, "pak256", "diamond"),
                                   ((20, 140, 90), "pak256 の L*(y)（実線 = 買える年・破線 = 登場前・引退後）", "line")])
    lines = {}
    for r in csv.DictReader(open(os.path.join(HERE, "lstar_lines.csv"), encoding="utf-8-sig")):
        lines.setdefault(r["label"], []).append((int(r["year"]), float(r["lstar"]) * 100, r["buyable"] == "1"))
    line_panel = {"気動車": "線路旅客", "ディーゼル機関車 2 形 + 客車 2 両": "線路旅客", "バス": "道路旅客", "小型旅客機": "飛行機"}
    line_col = {"気動車": (20, 140, 90), "ディーゼル機関車 2 形 + 客車 2 両": (120, 60, 170), "バス": (20, 140, 90), "小型旅客機": (20, 140, 90)}
    XMIN, XMAX = 1880, 2045
    cols, rws = 2, 4
    left, top0 = 20, 105
    pw, ph = (W - left - 20) // cols, (H - top0 - 40) // rws
    for k, c in enumerate(CLASSES):
        cx, cy = left + (k % cols) * pw, top0 + (k // cols) * ph
        x0, x1 = cx + 78, cx + pw - 14
        top, bottom = cy + 42, cy + ph - 44
        d.text((cx + 78, cy + 4), c + ("（κ=1.8。64・128 は air= の行、256 と線は買える機の平均）" if c == "飛行機" else ""),
               fill=BLACK, font=fp if c != "飛行機" else font(21, True))
        d.rectangle([x0, top, x1, bottom], outline=(150, 150, 150))
        yaxis(d, x0, x1, top, bottom, fa)

        def xm(y):
            y = min(max(y, XMIN), XMAX)
            return x0 + (y - XMIN) / (XMAX - XMIN) * (x1 - x0)
        for yr in range(1900, 2041, 20):
            x = xm(yr)
            d.line([(x, top), (x, bottom)], fill=GRID)
            t = str(yr)
            d.text((x - d.textlength(t, font=fa) / 2, bottom + 6), t, fill=BLACK, font=fa)
        for p, col in (("pak128", C128), ("pak64", C64)):
            for r in rows:
                if r["pak"] == p and r["class"] == c:
                    x, y = xm(r["intro"]), ylog(r["L"], top, bottom)
                    d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=col + (170,))
        labs = []
        for name, panel in line_panel.items():
            if panel != c:
                continue
            col = line_col[name]
            pts = lines[name]
            for (y0, l0, b0), (y1, l1, b1) in zip(pts, pts[1:]):
                p0, p1 = (xm(y0), ylog(l0, top, bottom)), (xm(y1), ylog(l1, top, bottom))
                if b0 and b1:
                    d.line([p0, p1], fill=col, width=4)
                elif y0 % 2 == 0:
                    d.line([p0, p1], fill=col, width=3)
            # ラベルは線の 2000 年あたり
            ay, where = LABEL_AT[name]
            yy = [l for (y, l, b) in pts if y == ay][0]
            labs.append((name, col, xm(ay), ylog(yy, top, bottom), where))
        for i, (name, col, lx, ly, where) in enumerate(labs):
            t = name + " の L*(y)"
            ff = font(20, True)
            w = d.textlength(t, font=ff)
            tx = min(lx - w / 2, x1 - w - 10)
            ty = ly - 34 if where == "上" else ly + 12
            d.rectangle([tx - 4, ty - 2, tx + w + 4, ty + 24], fill=(255, 255, 255, 230), outline=col)
            d.text((tx, ty), t, fill=col, font=ff)
        p256 = [r for r in rows if r["pak"] == "pak256" and r["class"] == c]
        for r in p256:
            dia(d, xm(r["intro"]), ylog(r["L"], top, bottom), 10, C256)
    d.text((30, H - 34), "機関車の点は ±10 年の客車・貨車の中央値 4 両の編成（DL2形の線は客車 2 両なので 1960 年の点（4 両）より高い）。気動車は単車（付随車なし）。1880 年より前は左端に寄せた。",
           fill=(80, 80, 80), font=font(18))
    img.save(os.path.join(OUT, "dist_fig2.jpg"), quality=90)


def fig3():
    rows = list(csv.DictReader(open(os.path.join(HERE, "lstar_summary.csv"), encoding="utf-8-sig")))
    cell = {(r["class"], r["era"]): r for r in rows}
    W, H = 1600, 1060
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.text((30, 14), "図 3　L* の中央値の比（1 より大きい = 分子の pak のほうが L* が高い = 黒字にしにくい）", fill=BLACK, font=font(28, True))
    fh, fv, fn = font(22, True), font(30, True), font(17)
    titles = ["左: pak128 ÷ pak64", "右: pak256 ÷ pak128"]
    panel_w = 760
    rowh = 102
    for pi in range(2):
        px = 30 + pi * (panel_w + 30)
        py = 120
        d.text((px, 64), titles[pi], fill=BLACK, font=font(26, True))
        cw = (panel_w - 150) / 4
        for j, (en, a, b) in enumerate(ERAS):
            t = en
            d.text((px + 150 + j * cw + cw / 2 - d.textlength(t, font=fh) / 2, py - 10), t, fill=BLACK, font=fh)
        for i, c in enumerate(CLASSES):
            y = py + 24 + i * rowh
            d.text((px, y + rowh / 2 - 14), c, fill=BLACK, font=fh)
            for j, (en, a, b) in enumerate(ERAS):
                x = px + 150 + j * cw
                r = cell.get((c, en))
                num = den = None
                nn = nd = 0
                if r:
                    if pi == 0:
                        num, den, nn, nd = r["med128"], r["med64"], int(r["n128"]), int(r["n64"])
                    else:
                        num, den, nn, nd = r["med256"], r["med128"], int(r["n256"]), int(r["n128"])
                box = [x + 3, y + 3, x + cw - 3, y + rowh - 3]
                if not num or not den or float(den) == 0:
                    d.rectangle(box, fill=(245, 245, 245), outline=(220, 220, 220))
                    d.text((x + cw / 2 - 10, y + rowh / 2 - 12), "—", fill=(160, 160, 160), font=fh)
                    continue
                ratio = float(num) / float(den)
                few = (nn < 3 or nd < 3) if pi == 0 else (nd < 3)
                d.rectangle(box, fill=heat(ratio, few), outline=(200, 200, 200))
                t = f"{ratio:.2f}"
                d.text((x + cw / 2 - d.textlength(t, font=fv) / 2, y + 12), t, fill=(150, 150, 150) if few else BLACK, font=fv)
                s = (f"{nn} / {nd} 台" if pi == 0 else f"{nn} 台 / {nd} 台") + ("（少）" if few else "")
                d.text((x + cw / 2 - d.textlength(s, font=fn) / 2, y + 58), s, fill=(90, 90, 90), font=fn)
    d.text((30, H - 78), "色: 赤 = 比 > 1（分子が黒字にしにくい）、青 = 比 < 1。灰の文字 = どちらかが 3 台未満（左は 64・128、右は 128）。下の数は台数（分子 / 分母）。",
           fill=(60, 60, 60), font=font(20))
    d.text((30, H - 46), "飛行機は pak64・pak128 = air= の行、pak256 = 買える機の平均（OTRP の今）。右の飛行機の比が大きいのは、主にこの基準の違いによる。",
           fill=(60, 60, 60), font=font(20))
    img.save(os.path.join(OUT, "dist_fig3.jpg"), quality=90)


def heat(r, few):
    t = max(-1.0, min(1.0, math.log2(r) / 2))  # 4 倍で飽和
    if t >= 0:
        col = (255, int(255 - 140 * t), int(255 - 150 * t))
    else:
        col = (int(255 + 150 * t), int(255 + 90 * t), 255)
    if few:
        col = tuple(int(c * 0.35 + 240 * 0.65) for c in col)
    return col


if __name__ == "__main__":
    rows = load()
    fig1(rows)
    fig2(rows)
    fig3()
    print("図 →", OUT)
