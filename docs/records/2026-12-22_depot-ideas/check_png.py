"""描いた案の絵（#944）を見る（Pillow だけ）。MIT License。

    python -X utf8 docs/records/2026-12-22_depot-ideas/check_png.py     # draw_ideas.py の後

- 会社の色（色1・色2）の画素の数と、ほかの特別な色（夜に光る色など）が無いこと。昼に真っ白に近い点（R・G・B とも 250 以上）の数（夏だけ。雪は数えない）。
- 口の位置: 入口が手前の向き（0・1）で、今の手前の絵の口（建物の輪郭の中で透けている所）のうち、案の手前の絵が塗っている画素の数。
- はみ出し: タイルの菱形の下の 2 辺より外に出た画素の数（今の絵と並べる）と、絵の上の端の高さ（足元の菱形の上の角から何 px 上か）。
- 灰色の面: 8 段に落としたとき、赤紫（R と B が G より 1 段以上高い）になる灰色の画素の割合。
"""
import os
import sys

from PIL import Image

import compose as c

sys.path.insert(0, os.path.join(c.ROOT, "tools"))
from specialcolors import PLAYER1, PLAYER2, SPECIAL, TRANSPARENT  # noqa: E402


def frame(art, w=256, h=256):
    """升の中心を (128, 192) に置いた 256 四方の画素 {(x, y): 色}（透明は無し）。"""
    im, (ax, ay) = art
    px = im.load()
    return {(x - ax + 128, y - ay + 192): px[x, y][:3] for y in range(im.height) for x in range(im.width) if px[x, y][3]}


def opening(front):
    """手前の絵の、列ごとに塗った画素の最も上と、足元の線の間で透けている所。"""
    hole = set()
    for x in range(256):
        ys = COL.get(x, [])
        if not ys:
            continue
        bottom = int(256 - abs(x + 0.5 - 128) / 2) - 2       # タイルの下の 2 辺
        have = set(ys)
        hole |= {(x, y) for y in range(min(ys), bottom) if y not in have}
    return hole


for key in ("rail_a", "rail_b", "road_a", "road_b", "canal", "tram", "narrow", "wide", "monorail"):
    kind = key.split("_")[0]
    seasons = (False, True) if "_" in key else (False,)
    for snow in seasons:
        for layout in range(4 if "_" in key else 1):
            f, b = frame(c.idea(key, layout, "f", snow)), frame(c.idea(key, layout, "b", snow))
            nf, nb = frame(c.now(kind, layout, "f", snow)), frame(c.now(kind, layout, "b", snow))
            both = {**b, **f}
            code = [r << 16 | g << 8 | q for r, g, q in both.values()]
            other = sum(1 for v in code if v in SPECIAL and v not in PLAYER1 | PLAYER2 | {TRANSPARENT})
            p1, p2 = sum(v in PLAYER1 for v in code), sum(v in PLAYER2 for v in code)
            white = sum(min(v) >= 250 for v in both.values())
            grey = [v for v in both.values() if max(v) - min(v) <= 16]
            purple = sum((v[0] >> 3) > (v[1] >> 3) and (v[2] >> 3) > (v[1] >> 3) for v in grey)
            out = lambda d: sum(y > 256 - abs(x + 0.5 - 128) / 2 + 1 for x, y in d)
            text = f"{key} 向き{layout}{'雪' if snow else '夏'}: 色1 {p1}・色2 {p2}・ほかの特別な色 {other}・上の端 {128 - min(y for _, y in both)}px（今 {128 - min(y for _, y in {**nb, **nf})}）" \
                   f"・下へのはみ出し {out(both)}（今 {out({**nb, **nf})}）・赤紫の灰 {purple}/{len(grey)}"
            if not snow:
                text += f"・白い点 {white}"
            if layout < 2:
                COL = {}
                for x, y in nf:
                    COL.setdefault(x, []).append(y)
                hole = opening(nf)
                text += f"・今の口 {len(hole)}px のうち塗った所 {len(hole & set(f))}"
            print(text, flush=True)
