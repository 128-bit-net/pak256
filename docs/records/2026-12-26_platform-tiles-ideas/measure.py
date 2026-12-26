"""ホームの見本（#1341）が今の駅とそろうか、屋根の帯がどれだけ切れるか、電車がどれだけ隠れるかを数える。MIT License。

    python -X utf8 docs/records/2026-12-26_platform-tiles-ideas/measure.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compose as C  # noqa: E402
from playercolor import PC1  # noqa: E402（tools/ の道は compose が足す）

BLUE = set(PC1)


def opaque(im):
    px = im.load()
    return {(x, y) for y in range(im.height) for x in range(im.width) if px[x, y][3]}


def blue(im):
    px = im.load()
    return {(x, y) for y in range(im.height) for x in range(im.width) if px[x, y][3] and px[x, y][:3] in BLUE}


def yellow(im):
    """黄色い線（点字ブロック）の画素。"""
    px = im.load()
    return {(x, y) for y in range(im.height) for x in range(im.width) if px[x, y][3] and px[x, y][0] - px[x, y][2] > 60}


def main():
    print("## 今の駅とのそろい（手前のホーム、夏。違う画素の数 / 今の駅の画素の数）")
    for q in "AB12":
        for i in range(6):
            (b0,), (f0,) = C.station(".", "near", i, False)
            (b1,), (f1,) = C.station(q, "near", i, False)
            line = f"{q} 向き {i}: 床の外形 {len(opaque(b0) ^ opaque(b1))}/{len(opaque(b0))}、黄色い線 {len(yellow(b0) ^ yellow(b1))}/{len(yellow(b0))}"
            if q in "12":
                line += f"、屋根の縁の帯 {len(blue(f0) ^ blue(f1))}/{len(blue(f0))}"
            if q == "B":
                line += f"、庇の帯が今の帯から外れる画素（先の端の帯を除けば 0 に近い） {len(blue(f1) - blue(f0))}/{len(blue(f1))}"
            print(line)
    print("## 隣の升と違う画素の割合（片側の手前、東西。中ほどの升どうし）")
    for q in "AB12":
        a, b = ([im for part in C.station(k, "near", 1, False) for im in part] for k in (".", q))
        full = []
        for ims in (a, b):
            v = C.Image.new("RGBA", (256, 256))
            for im in ims:
                v.alpha_composite(im)
            full.append(v)
        pa, pb = (v.load() for v in full)
        area = opaque(full[0]) | opaque(full[1])
        diff = sum(1 for p in area if pa[p][3] != pb[p][3] or max(abs(m - n) for m, n in zip(pa[p][:3], pb[p][:3])) > 24)
        print(f"{q}: {100 * diff / len(area):.1f}%")
    print("## 停まった電車のうち、駅の手前の絵に隠れる割合（5 升の中ほどの 1 升、東西）")
    for q in ".AB12":
        kinds = f"..{q}.."
        shots = []
        for layers in ("", "c", "cf"):       # 駅の手前の絵が無い時の電車と、ある時
            v = C.View(256 * 3, 420, (128 * 3 - 2 * 128, 210 - 2 * 64), ground=False)
            v.line("EW", "near", kinds, train=3.35, layers=layers)
            shots.append(v.im.load())
        no, car, both = shots
        # 中ほどの升の範囲（線路に沿って 1 升）の電車の画素
        seen = [(x, y) for y in range(420) for x in range(256 * 3) if no[x, y] != car[x, y] and abs((x - 384) / 256 + (y - 200) / 128) < 0.5]
        hid = sum(1 for p in seen if both[p] != car[p])
        print(f"{q}: {100 * hid / len(seen):.1f}%（電車 {len(seen)} 画素）")


if __name__ == "__main__":
    main()
