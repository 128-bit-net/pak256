"""#595: 直線の道路の画面で、線の位置と車両の画素の端を、道の中心線からの距離 u（m、南の側が正）で測る。MIT License。

使い方（shoot.py を流した後、リポジトリの直下から）:
    python -X utf8 docs/records/2026-12-16_road-view-pak256-screens/measure.py work/595/city_empty_late.png work/595/city_mail_truck_3_6.png
1 つ目は車両のいない直線の画面、2 つ目からは車両が 1 両だけ写った同じ場所の画面（1 つ目との差の画素を測る）。
車両の絵のセルは、`objects/vehicle/road/mail_truck/mail_truck.png` の 6 列目（e）を同じ式（中心は (128, 192)）で測った。
画面の点 = 中心 + t*(2,1) + u*(-128, 64)/26.4 なので、u = (2*dy - dx) * 26.4 / 256。
"""
import sys

from PIL import Image, ImageChops

CX, CY = 896, 575  # 飛んだ升の中心（拡大 3）


def u_of(x, y, cx=CX, cy=CY):
    return (2 * (y - cy) - (x - cx)) * 26.4 / 256


def lines(path):
    im = Image.open(path).convert("RGB")
    hits = {}
    for x in range(CX - 150, CX + 150):
        for y in range(CY - 110, CY + 110):
            r, g, b = im.getpixel((x, y))
            if min(r, g, b) > 110 and max(r, g, b) - min(r, g, b) < 30:
                u = round(u_of(x, y), 1)
                hits[u] = hits.get(u, 0) + 1
    print(path, "明るい灰〜白の画素の u:画素数", {u: n for u, n in sorted(hits.items()) if n > 40})


def vehicle(path, empty):
    a, b = Image.open(path).convert("RGB"), Image.open(empty).convert("RGB")
    left, top = CX - 300, CY - 200
    box = (left, top, CX + 300, CY + 200)
    diff = ImageChops.difference(a.crop(box), b.crop(box)).convert("L").point(lambda v: 255 if v > 12 else 0)
    us = [u_of(x + left, y + top) for x in range(600) for y in range(400) if diff.getpixel((x, y))]
    print(path, "画素", len(us), "u 最小", round(min(us), 2), "最大", round(max(us), 2))


lines(sys.argv[1])
for p in sys.argv[2:]:
    vehicle(p, sys.argv[1])
