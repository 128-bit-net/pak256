"""各色を 8 の倍数へ切り捨てた絵で、灰色の面が赤紫・緑に寄る画素と、特別な色を数える。MIT License。Pillow だけ。

    python -X utf8 docs/records/2026-12-24_oil-chain-ideas/check_colors.py <絵.png> ...
赤紫 = 切り捨てた後に R > G かつ B > G、緑 = G > R かつ G > B の画素のうち、元の色の差（最大 − 最小）が 14 以下の灰色の画素。
割合は、見える画素に対する %。今の発電所・炭鉱の絵を物差しにする。
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
from specialcolors import SPECIAL  # noqa: E402


def count(img):
    n = purple = green = special = 0
    for r, g, b, a in img.convert("RGBA").getdata():
        if a != 255 or (r, g, b) == (231, 255, 255):
            continue
        n += 1
        special += (r << 16 | g << 8 | b) in SPECIAL
        if max(r, g, b) - min(r, g, b) <= 14:
            R, G, B = r >> 3, g >> 3, b >> 3
            purple += R > G and B > G
            green += G > R and G > B
    return n, 100 * purple / n, 100 * green / n, special


if __name__ == "__main__":
    for path in sys.argv[1:]:
        n, p, g, s = count(Image.open(path))
        print(f"{os.path.basename(path)}: 画素 {n}、赤紫 {p:.2f}%、緑 {g:.2f}%、特別な色 {s}")
