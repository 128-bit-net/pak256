"""石畳の案（#1329）のシートを数える（numpy と Pillow）。MIT License。先に draw_ideas.py で描いておく。

    python -X utf8 docs/records/2026-12-27_cobblestone-road-ideas/check.py

- 形: 透明でない範囲が、今の街の道路のシートと同じか（描いたセルだけ）。
- 縁: 縁石と側溝の明るさが、今の街の道路とどれだけ違うか（升の境でつながるか）。
- 縮小: まっすぐの道を並べた面で、いちばん強い 1 つの周期の振れ幅（しま）と、画素ごとの明るさの散らばり（標準偏差）。
- 色: 赤紫（赤が緑より上で、青が緑以上）の画素の割合。昼と、夜の深さ 1〜4。
"""
import numpy as np

import compose as K

CELLS = {(int(c), int(r)) for (key, _, s), (c, r) in K.C.way(K.C.ROAD).items()}


def cell(kind, col, row):
    return K.road_sheet(kind)[row * 512:row * 512 + 512, col * 512:col * 512 + 512]


def floor(kind, ew):
    """道だけを長く並べた面（路面の内側だけを切り出す）"""
    roads = {(i, 0) if ew else (0, i): kind for i in range(-12, 13)}
    im = np.asarray(K.Scene(1024, 640, 512, 256, roads).render())[..., 1].astype(float)
    y, x = np.mgrid[:640, :1024]
    u = (x + 0.5 - 512) / 128 * (-1 if ew else 1) + (y + 0.5 - 320) / 64  # 道の中心の線からのずれ（升の半分が 1）
    return im, (np.abs(u) < 0.60) & (np.abs(u) > 0.05)  # 今の街の道路の白線は除く


def stripes(im, mask, den):
    h, w = im.shape[0] // den * den, im.shape[1] // den * den
    small = lambda v: v[:h, :w].reshape(h // den, den, w // den, den).mean((1, 3))
    v, m = np.floor(small(im) / 8) * 8, small(mask.astype(float)) > 0.999
    v = np.where(m, v - v[m].mean(), 0)
    power = np.abs(np.fft.fft2(v)) * 2 / m.sum()
    fy, fx = np.abs(np.fft.fftfreq(v.shape[0]))[:, None], np.abs(np.fft.fftfreq(v.shape[1]))[None]
    power[np.hypot(fy, fx) < 0.06] = 0  # わだちなどの広い濃淡は、しまに数えない
    return power.max(), v[m].std()


def main():
    base = K.road_sheet("city")
    for kind in "abc":
        sheet = K.road_sheet(kind)
        drawn = [(c, r) for c, r in sorted(CELLS) if cell(kind, c, r)[..., 3].any()]
        wrong = sum(int((cell(kind, c, r)[..., 3] != cell("city", c, r)[..., 3]).sum()) for c, r in drawn)
        a, b = sheet[:512, 1024:1536], base[:512, 1024:1536]
        ys, xs = np.mgrid[:512, :512]
        u = np.abs((xs + 0.5 - 256) / 128 + (ys + 0.5 - 256) / 64) * 13.2  # 南北のまっすぐの、中心からの距離（m）
        edge = (u > 8.3) & (u < 9.0) & (b[..., 3] > 0)
        print(f"案 {kind}: 描いたセル {len(drawn)}、透明の範囲の違い {wrong} 画素、縁石と側溝の明るさの差 {np.abs(a[edge][:, 1].astype(int) - b[edge][:, 1]).mean():.1f}（平均、0〜255）")
        ground = a[(u < 8.0) & (a[..., 3] > 0)][:, :3].astype(int)
        tint = [((q[:, 0] > q[:, 1]) & (q[:, 2] >= q[:, 1])).mean() for q in [ground] + [K.night(ground[None].astype(np.uint8), n, False)[0].astype(int) for n in (1, 2, 3, 4)]]
        print("    路面の明るさ", round(ground[:, 1].mean()), " 赤紫の割合 昼・夜 1〜4:", " ".join(f"{t:.1%}" for t in tint))
    for kind in ("city", "a", "b", "c"):
        for ew in (True, False):
            im, mask = floor(kind, ew)
            print(f"{kind} {'東西' if ew else '南北'}: しま・散らばり", "  ".join(f"1/{d}: {p:.1f}・{s:.1f}" for d in (1, 2, 4) for p, s in [stripes(im, mask, d)]))


main()
