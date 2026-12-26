"""見本の数字を出す（#1316）。MIT License。

    python -X utf8 docs/records/2026-12-26_plain-quay-ideas/measure.py --cells <render_plain.py が書いた cells>
- つながり: 今の岸壁と見本の、升の境の帯（t の両端の内側 0.5〜1.2m）の色の差。上屋・荷・影の無い s 0.45〜1.0 と、上屋の影の入る s 0.03〜0.42 に分ける。
- くり返し: 9 升の列で、隣の升と色の差が 8 以下の画素の割合（床を含む）と、隣と違う画素の割合。
- 8 段の色: 床の広い面が、8 段へ切り捨てた後に何色に分かれるか・赤紫や緑に寄る画素の割合。
"""
import argparse

import numpy as np

import compose as C


def points(way, s0, s1, t0, t1, n=60, m=6, z=1.0):
    """(s, t) の範囲の、敷き面（高さ z m）の画素。"""
    out = []
    for s in np.linspace(s0, s1, n):
        for t in np.linspace(t0, t1, m):
            u, v = {0: (t, s), 1: (s, t), 2: (t, 1 - s), 3: (1 - s, t)}[way]
            out.append((round(128 + (u - v) * 128), round(128 + (u + v) * 64 - z * 5.94 - 0.5)))
    return sorted(set(out))


def values(im, pts):
    a = np.asarray(im)
    v = np.array([a[y, x] for x, y in pts if 0 <= x < 256 and a[y, x, 3] == 255])
    return v[:, :3].astype(int)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", required=True)
    art = C.Art(ap.parse_args().cells)
    k = 1 / 26.4
    print("升の境の帯の明るさ（緑の平均）")
    for way in range(4):
        for name, s0, s1 in (("荷の側 s 0.45〜0.86", 0.45, 0.86), ("縁 s 0.91〜0.99", 0.91, 0.99), ("上屋の側 s 0.03〜0.42", 0.03, 0.42)):
            row = []
            for kind in "Aab":
                for side, t0, t1 in (("始", 0.5 * k, 1.2 * k), ("終", 1 - 1.2 * k, 1 - 0.5 * k)):
                    row.append(f"{kind}{side} {values(art.quay(kind, way, False), points(way, s0, s1, t0, t1))[:, 1].mean():.1f}")
            print(f"  向き{way} {name}: " + "  ".join(row))
    print("縁・黄色の線・係船柱の帯（s 0.86〜1.0）の、今の岸壁との画素の差。見本 2 は t の全部、灯の無い見本 1 は灯と影の無い t 0.01〜0.68")
    for way in range(4):
        for kind, end in (("b", 0.99), ("a", 0.68)):
            a, b = (np.asarray(art.quay(k, way, False)).astype(int) for k in ("A", kind))
            pts = [(x, y) for x, y in points(way, 0.86, 0.995, 0.01, end, 60, 300) if 0 <= x < 256 and a[y, x, 3] and b[y, x, 3]]
            d = np.array([np.abs(a[y, x] - b[y, x]).max() for x, y in pts])
            print(f"  向き{way} {kind}: 平均 {d.mean():.2f}、最大 {d.max()}、差が 8 を超える画素 {(d > 8).sum()}/{len(d)}")
    print("隣の升と違う画素の割合（9 升の 8 つの隣どうしの平均。差が 8 を超える画素）")
    for w, _ in C.WAYS:
        for m, t, kinds in (*C.ROWS, ("勧", "両方を混ぜる", C.BEST)):
            got = []
            for p, q in zip(kinds, kinds[1:]):
                a, b = (np.asarray(art.quay(x, w, False)).astype(int) for x in (p, q))
                on = (a[..., 3] > 0) | (b[..., 3] > 0)
                got.append((np.abs(a - b).max(axis=2) > 8)[on].mean())
            print(f"  向き{w} {m} {t}: {100 * np.mean(got):.1f}%（同じ絵が続く隣 {sum(p == q for p, q in zip(kinds, kinds[1:]))}/8）")
    for w in range(4):
        a, b, base = (np.asarray(art.quay(k, w, False)).astype(int) for k in "abA")
        on = base[..., 3] > 0
        diff = lambda p, q: 100 * (np.abs(p - q).max(axis=2) > 8)[on].mean()      # noqa: E731
        print(f"  向き{w} 今の岸壁と 見本1 {diff(base, a):.1f}% 見本2 {diff(base, b):.1f}%、見本1と見本2 {diff(a, b):.1f}%")
    print("床（s 0.03〜0.86、t 0.02〜0.98）の 8 段の色")
    for kind in "Aab":
        for way in (0, 3):
            v = values(art.quay(kind, way, False), points(way, 0.03, 0.86, 0.02, 0.98, 200, 200)) >> 3
            floor = v[(v.max(1) - v.min(1) <= 2) & (v[:, 1] >= 19)]
            c, n = np.unique(floor * 8, axis=0, return_counts=True)
            top = " ".join(f"{tuple(int(i) for i in c[j])}:{100 * n[j] / n.sum():.0f}%" for j in np.argsort(-n)[:4])
            pink = ((floor[:, 0] > floor[:, 1]) & (floor[:, 2] >= floor[:, 1])).mean()
            green = ((floor[:, 1] > floor[:, 0]) & (floor[:, 1] > floor[:, 2])).mean()
            print(f"  {kind}{way}: {top}  赤紫 {100 * pink:.2f}% 緑 {100 * green:.2f}%")


if __name__ == "__main__":
    main()
