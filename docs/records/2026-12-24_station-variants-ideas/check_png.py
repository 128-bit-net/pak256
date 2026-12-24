"""描いた案の絵（#1072）を見る（Pillow だけ）。MIT License。draw_ideas.py の後に流す。

- 会社の色（色1・色2）の画素の数と、会社の色でも `tools/lights.py` の灯りの色でもない特別な色の画素の数（0 が正しい）。半透明の画素（0 が正しい。シートは RGB）。
- ホームと屋根のつながり: 今の駅の奥のホームの絵（向き 8〜15）と、案の奥の絵（向き 0〜7）で、奥のホームの床と屋根の画素が同じか（輪郭の違う画素の数。跨線橋は階段と柱の分だけ違う）。
- 車止め: 線路の絵が持つ車止めの画素のうち、案の車止めが覆っていない画素の数。
- 灰色の面: 8 段に落としたとき赤紫（R と B が G より 1 段以上高い）になる灰色の画素の数。
- 車両の隠れ方: 手前の絵が、升の真ん中に停まる電車の画素を隠す割合（今の手前の駅と比べる）。
"""
import os
import sys

from PIL import Image

import compose as c

sys.path.insert(0, os.path.join(c.ROOT, "tools"))
from specialcolors import PLAYER1, PLAYER2, SPECIAL, TRANSPARENT  # noqa: E402

GLOW = {0xC9C9C9, 0x57656F, 0x4D4D4D, 0xFF211D}


def frame(art):
    im, (ax, ay) = art
    px = im.load()
    return {(x - ax + 128, y - ay + 192): px[x, y][:3] for y in range(im.height) for x in range(im.width) if px[x, y][3]}


def code(p):
    return p[0] << 16 | p[1] << 8 | p[2]


def report(name, both):
    v = [code(p) for p in both.values()]
    bad = sum(1 for q in v if q in SPECIAL and q not in PLAYER1 | PLAYER2 | GLOW | {TRANSPARENT})
    grey = [p for p in both.values() if max(p) - min(p) <= 16]
    purple = sum(p[0] >> 3 > p[1] >> 3 and p[2] >> 3 > p[1] >> 3 for p in grey)
    print(f"{name}: 色1 {sum(q in PLAYER1 for q in v)}・色2 {sum(q in PLAYER2 for q in v)}・灯り {sum(q in GLOW for q in v)}・ほかの特別な色 {bad}・赤紫の灰 {purple}/{len(grey)}")


for key, n in (("terminus", 4), ("both_a", 8), ("both_b", 8), ("bridge", 8)):
    for s in (False, True):
        for i in range(n):
            b, f = frame(c.idea(key, i, False, s)), frame(c.idea(key, i, True, s))
            report(f"{key} {i}{'雪' if s else '夏'}", {**b, **f})
for key in ("house_small", "house_large"):
    for s in (False, True):
        for i in range(4):
            report(f"{key} {i}{'雪' if s else '夏'}", frame(c.house(key, i, s)))

for key in ("both_a", "both_b", "bridge"):
    r = []
    for i in range(8):
        a, b = frame(c.now(i + 8, False)), frame(c.idea(key, i, False))
        only = [q for q in a if q not in b]
        far = [q for q in a if q in b and max(abs(u - w) for u, w in zip(a[q], b[q])) > 24]
        r.append(f"{len(only)}/{len(far)}")
    print(f"{key}: 今の奥のホームとの違い（今だけにある画素/色が 24 より違う画素、向き 0〜7） {' '.join(r)}")

for i in range(4):
    full, plain = frame(c.way(c.TERM_WAY[i])), frame(c.way(2 + i % 2))
    stop = {q for q, p in full.items() if q not in plain or max(abs(u - w) for u, w in zip(p, plain[q])) > 40}
    up = {q for q in stop if q not in plain or q[1] < 192}         # 線路の面より上に出る所
    cover = {**frame(c.idea("terminus", i, False)), **frame(c.idea("terminus", i, True))}
    dark = {q for q in stop if sum(full[q]) < 150}
    print(f"terminus {i}: 線路の絵の車止めの暗い画素 {len(dark)} のうち覆っていない {len(dark - set(cover))}")

for ew in (1, 0):
    d, dx, dy = ("e", 0.4, 0) if ew else ("s", 0, 0.4)
    im, (ax, ay) = c.car(c.EMU, d)
    ox, oy = round((dx - dy) * 128), round((dx + dy) * 64)
    body = {(x - ax + 128 + ox, y - ay + 192 + oy) for y in range(im.height) for x in range(im.width) if im.getpixel((x, y))[3]}
    r = [f"{t} {100 * len(body & set(frame(a))) / len(body):.0f}%" for t, a in (("今の手前の駅", c.now(6 + ew, True)), ("A", c.idea("both_a", 6 + ew, True)), ("B", c.idea("both_b", 6 + ew, True)), ("跨線橋", c.idea("bridge", 6 + ew, True)))]
    print(f"手前の絵が隠す電車の画素（{'東西' if ew else '南北'}）: {'・'.join(r)}")
