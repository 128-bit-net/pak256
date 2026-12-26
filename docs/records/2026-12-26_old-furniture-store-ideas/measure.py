"""#1330 の見本のシートを数で確かめる（numpy と Pillow）。MIT License。

    python -X utf8 docs/records/2026-12-26_old-furniture-store-ideas/measure.py

- 昼の絵に残ってはいけない色（会社の色・光る色）、α の半端な画素、敷地の下の辺の抜け（今の家具店・家具工場と比べる）。
- 8 段きざみの色で、灰色の面に出る赤紫・緑のまだらの割合（今の家具店・家具工場と比べる）。
- 夜に光る画素の数（今の家具店と比べる）。
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compose as K  # noqa: E402
import specialcolors  # noqa: E402


def code(v):
    return v[..., 0].astype(int) << 16 | v[..., 1].astype(int) << 8 | v[..., 2]


def whole(key, snow, front):
    """敷地の全体（色と α）。セルを元の位置に戻す"""
    out = np.zeros((384, 512, 4), np.uint8)
    for x, y, b, f in K.site_cells(key, snow):
        c = f if front else b
        oy, ox = (x + y) * 64 - 64, (x - y + 1) * 128
        a = c[max(0, -oy):, :]
        part = out[max(0, oy):max(0, oy) + a.shape[0], ox:ox + 256]
        a = a[:part.shape[0]]
        on = a[..., 3] > 0
        part[on] = a[on]
    return out


def edge_holes(v):
    """敷地の手前の 2 辺で、菱形の中なのに透ける画素（すぐ上は塗られている）"""
    on = v[..., 3] > 0
    h, w = on.shape
    n = 0
    for x in range(w):
        y = 192 + min(x, w - 1 - x) // 2                 # 敷地の下の辺（敷地の中心の高さは 192、下の角は 320）
        if y < h and not on[y, x] and on[y - 1, x]:
            n += 1
    return n


def main():
    special = np.array(sorted(specialcolors.SPECIAL))
    for key in ("a", "b", "now", "factory"):
        for snow in (0, 1):
            v, f = whole(key, snow, False), whole(key, snow, True)
            on = v[..., 3] > 0
            half = int(((v[..., 3] > 0) & (v[..., 3] < 255)).sum())
            hit = np.isin(code(v), special) & on
            q = v[..., :3].astype(int) >> 3
            grey = on & (np.ptp(v[..., :3].astype(int), axis=2) <= 16)
            pink = grey & (q[..., 0] > q[..., 1]) & (q[..., 2] > q[..., 1])
            green = grey & (q[..., 1] > q[..., 0]) & (q[..., 1] > q[..., 2])
            print(f"{key:8} {'雪' if snow else '夏'} 塗った画素 {on.sum():6} 半透明 {half} 特別な色 {hit.sum():4} {sorted({hex(c) for c in code(v)[hit]})} "
                  f"灰色の中の赤紫 {100 * pink.sum() / grey.sum():.1f}% 緑 {100 * green.sum() / grey.sum():.1f}% 光る画素 {(f[..., 3] > 0).sum()} 下の辺の抜け {edge_holes(v)}")


if __name__ == "__main__":
    main()
