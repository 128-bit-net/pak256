"""道路の車線の数の見直し（#381）で、2 倍にした pak128 の道路・停留所の断面と、車両の横の位置を測る。MIT License。

pak128 の絵は許諾が違うので、このリポジトリに置かない。2 倍にした pak128 のソース（tools/poc_upscale_pak128.py の出す src/）を
引数で渡す。値は道路の中心から南（画面の左下）への m（タイルを 26.4m と見る）。2 倍の最近傍なので約 0.4m 刻み。

使い方:
    python -X utf8 docs/records/2026-12-08_road-lanes-screens/measure.py <2 倍の pak128 の src>
"""
import glob
import os
import re
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
TRANSP = (231, 255, 255)
SECTIONS = [  # (png, 行, 列)。どれも東西の向き
    ("infrastructure/roads/road_050.png", 1, 6),
    ("infrastructure/roads/road_090.png", 1, 6),
    ("infrastructure/roads/highway_110.png", 1, 6),
    ("infrastructure/road_stops/bus_stops_22.png", 1, 2),
    ("infrastructure/road_stops/cargohighstop.png", 1, 4),
]


def cell(path, r, c):
    return Image.open(path).convert("RGBA").crop((c * 256, r * 256, c * 256 + 256, r * 256 + 256))


def kind(p):
    if p[3] == 0 or p[:3] == TRANSP:
        return "."  # 透明
    r, g, b = p[:3]
    if r > 180 and g > 150 and b < 90:
        return "Y"  # 黄
    if min(r, g, b) > 170:
        return "W"  # 白・明るい灰
    if max(r, g, b) < 75:
        return "K"  # 暗い（縁の影）
    if g > r + 5:
        return "G"  # 緑がかる（敷石・草）
    return "a"  # 舗装


def section(im, along):
    """道路の中心線の上の点（along タイル）から南北へ、色の種類が変わる所の u を並べる。"""
    bx, by = 128 + 128 * along, 192 + 64 * along
    out, prev = [], None
    for i in range(-132, 133):
        u = i / 10
        x = min(255, max(0, round(bx - 128 * u / 26.4)))
        y = min(255, max(0, round(by + 64 * u / 26.4)))
        k = kind(im.getpixel((x, y)))
        if k != prev:
            out.append(f"{u:+.1f}{k}")
            prev = k
    return " ".join(out)


def bottom_u(im):
    """東へ向かう車両の絵の、真ん中の半分の列の不透明な画素のいちばん下を、高さ 0 の地面の点として u に直した中央値。"""
    px = im.load()

    def op(x, y):
        return px[x, y][3] > 0 and px[x, y][:3] != TRANSP
    xs = [x for x in range(256) if any(op(x, y) for y in range(256))]
    if not xs:
        return None
    us = sorted(((max(y for y in range(256) if op(x, y)) - 192) / 64 - (x - 128) / 128) / 2 * 26.4
                for x in xs[len(xs) // 4: len(xs) * 3 // 4])
    return us[len(us) // 2]


def east_image(dat):
    for line in open(dat, encoding="latin-1"):
        m = re.match(r"\s*emptyimage\[e\](?:\[0\])?\s*=\s*([^\s,]+)", line, re.I)
        if m:
            name, r, c = m.group(1).split(".")[:3]
            return os.path.join(os.path.dirname(dat), name + ".png"), int(r), int(c)
    return None


def main():
    src = sys.argv[1]
    print("== 断面（. 透明、a 舗装、W 白、Y 黄、K 暗い、G 敷石・草）")
    for png, r, c in SECTIONS:
        im = cell(os.path.join(src, png), r, c)
        print(png)
        for along in (-0.3, 0.1):
            print(f"  along {along:+.1f}: {section(im, along)}")
    print("== 車両の車体の下の縁（東へ向かう絵）")
    ref = bottom_u(cell(os.path.join(ROOT, "objects/vehicle/road/bus/bus.png"), 0, 5))
    print(f"pak256 のバス（確かめ）: {ref:.2f}（中心の見積もり {ref - 1.55:.2f}、決まり 4.95）")
    us = []
    for d in ("vehicles/road-psg+mail", "vehicles/road-cargo"):
        for dat in sorted(glob.glob(os.path.join(src, d, "*.dat"))):
            e = east_image(dat)
            if e and os.path.exists(e[0]):
                u = bottom_u(cell(*e))
                if u is not None:
                    us.append(u)
    us.sort()
    print(f"2 倍の pak128: {len(us)} 台、中央値 {us[len(us) // 2]:.2f}、最小 {us[0]:.2f}、最大 {us[-1]:.2f}")


if __name__ == "__main__":
    main()
