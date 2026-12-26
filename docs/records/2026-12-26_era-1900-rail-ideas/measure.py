"""見本（#1328）の数字を測る: 外接の大きさ・連結のすき間・集電装置と架線の高さ・縮めた輪郭の違い・色の検査。MIT License。

    python -X utf8 docs/records/2026-12-26_era-1900-rail-ideas/measure.py
"""
import os
import sys
import unittest

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compose as K  # noqa: E402

C, V = K.C, K.V
sys.path.insert(0, os.path.join(K.ROOT, "tools"))
import playercolor  # noqa: E402
import specialcolors  # noqa: E402
import test_vehicle_gap as gap  # noqa: E402
import vehicle_testlib as lib  # noqa: E402

ALL = ("loco_a", "loco_b", "steam", "coach", "coal_wagon", "tram_a", "tram_b", "tram_now")


def origin(im):
    return (256, 320) if im.shape[0] == 512 else (128, 192)


def size(n, d):
    v = C.cell(n, d)
    x0, y0, x1, y1 = C.trim(v)
    ox, oy = origin(v)
    return x1 - x0, y1 - y0, y0 - oy, y1 - oy


def main():
    print("== 外接（幅 x 高さ px。上端・下端は基準点から）")
    for n in ALL:
        print(f"  {n:11s} length {C.length(n):2d} ", " ".join("{}:{}x{}({},{})".format(d, *size(n, d)) for d in ("sw", "s", "se", "e")))
    print("== 連結のすき間（px。tools/test_vehicle_gap.py の数え方。sw・ne）")
    for n in ALL:
        print(f"  {n:11s}", [round(float(gap.joint_gap(Image.fromarray(C.cell(n, d)), C.length(n))), 1) for d in ("sw", "ne")])
    print("== 集電装置の先と架線の高さ（真横の向き sw・ne の、絵の上の端。架線は基準点の 36px 上）")
    for n in ("tram_a", "tram_b", "tram_now"):
        print(f"  {n:11s}", {d: int(-size(n, d)[2]) for d in ("sw", "ne")})
    print("== 会社の色1 の画素（s w sw se n e ne nw）と、絵に出る特別な色")
    pc = {c for c in playercolor.PC1}
    pc = {(c[0] << 16 | c[1] << 8 | c[2]) if isinstance(c, tuple) else c for c in pc}
    for n in ("loco_a", "loco_b", "tram_a", "tram_b"):
        cnt, other = [], {}
        for d in V.DIRECTIONS:
            v = C.cell(n, d)
            assert set(np.unique(v[..., 3])) <= {0, 255}
            code = (v[..., 0].astype(int) << 16 | v[..., 1].astype(int) << 8 | v[..., 2])[v[..., 3] > 0]
            cnt.append(int(np.isin(code, list(pc)).sum()))
            for c in np.unique(code):
                if int(c) in specialcolors.SPECIAL and int(c) not in pc:
                    other[f"{int(c):06X}"] = other.get(f"{int(c):06X}", 0) + int((code == c).sum())
        print(f"  {n:11s}", cnt, other)
    print("== 夜の灯り（今の車両の検査と同じ見方）")
    case = unittest.TestCase()
    for n in ("loco_a", "loco_b", "tram_a", "tram_b"):
        for d in V.DIRECTIONS:
            im = Image.fromarray(C.cell(n, d))
            wins = len(lib.lit_windows(im))
            try:
                if d in ("sw", "ne"):
                    lib.assert_no_lamps(case, im, f"{n} {d}")
                else:
                    lib.assert_lamps_by_direction(case, im, d, n, windows=wins > 0, rear_windows=False)
                lib.assert_even_windows(case, im, f"{n} {d}")
            except AssertionError as e:
                print("  NG", n, d, str(e).splitlines()[0][:150])
            if n.startswith("tram"):
                print(f"  {n} {d}: 灯る窓 {wins}")
    print("== 8 段きざみの色ずれ: 彩度の低い画素（元の R・G・B の差が 12 以下）のうち、落とした後の差が 8 を超える割合")
    for n in ALL:
        bad = tot = 0
        for d in V.DIRECTIONS:
            v = C.cell(n, d)
            rgb = v[v[..., 3] > 0][:, :3].astype(int)
            grey = rgb[np.ptp(rgb, axis=1) <= 12] & 0xF8
            tot += len(grey)
            bad += int((np.ptp(grey, axis=1) > 8).sum())
        print(f"  {n:11s} {100 * bad / tot:.1f}% / {tot}px")
    print("== 今の物との輪郭の重なり（IoU。1 = 同じ形。1/1・1/2・1/4。sw と s）")
    for now, ideas in (("steam", ("loco_a", "loco_b")), ("tram_now", ("tram_a", "tram_b"))):
        for n in ideas:
            out = []
            for den in (1, 2, 4):
                for d in ("sw", "s"):
                    ms = []
                    for q in (now, n):
                        im, ax, ay = K.shrink(C.cell(q, d), den) if den > 1 else (C.cell(q, d), 0, 0)
                        m = np.zeros((600, 600), bool)
                        oy = 150 if den > 1 else (0 if im.shape[0] == 512 else 128)
                        ox = 150 if den > 1 else (0 if im.shape[0] == 512 else 128)
                        m[oy + ay:oy + ay + im.shape[0], ox + ax:ox + ax + im.shape[1]] = im[..., 3] > 0
                        ms.append(m)
                    out.append(round(float((ms[0] & ms[1]).sum() / (ms[0] | ms[1]).sum()), 2))
            print(f"  {n:11s}", out)


if __name__ == "__main__":
    main()
