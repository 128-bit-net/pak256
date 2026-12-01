"""#221: shoot.py の 2 つの出力で、同じ名前の画像の画素の差を数える（切り出し全体。1 画素でも違えば数える）。MIT License。

    python -X utf8 docs/records/2026-12-01_signal-right-side-screens/compare.py <出力 A> <出力 B>
A と B の両方にある `d?-s?_*.png`（設定の窓の画像を除く）を比べる。
"""
import glob
import os
import sys

from PIL import Image, ImageChops

a, b = sys.argv[1], sys.argv[2]
names = sorted(os.path.basename(p) for p in glob.glob(os.path.join(a, "d?-s?_?w_*.png")))
names = [n for n in names if os.path.isfile(os.path.join(b, n))]
differ, total = [], 0
for n in names:
    x, y = (Image.open(os.path.join(d, n)).convert("RGB") for d in (a, b))
    r, g, bl = ImageChops.difference(x, y).split()
    count = ImageChops.lighter(ImageChops.lighter(r, g), bl).point(lambda v: 255 if v else 0).histogram()[255]
    total += count
    if count:
        differ.append((n, count))
print(f"比べた枚数 {len(names)}、差のある枚数 {len(differ)}、違う画素の合計 {total}")
for n, count in differ[:10]:
    print(" ", n, count)
