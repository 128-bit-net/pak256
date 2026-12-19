"""広軌の客車（#733）の損益分岐の乗車率 L*（%）の表（docs/records/2026-12-19_wide-coach.md。式は docs/balance.md の 5.1）。MIT License。
実行: python -X utf8 lstar_coach.py
運行費は広軌の値（客車 90・125 人、機関車 世代 1 が 220・2 形が 161）、速さは機関車の最高速さ（世代 1 が 90・2 形が 120）。
気動車 2 形の引退年ごとの最大 L*（運行費 165・70 人・100km/h。引退年の 12 月まで数える）も出す。
"""
import math


def vref(y):
    pts = [(1903, 48), (1950, 85), (2040, 210)]
    for (a, b), (c, d) in zip(pts, pts[1:]):
        if a <= y <= c:
            return b + (d - b) * (y - a) / (c - a)
    return 48 if y < 1903 else 210


def R(v, y):  # 運賃（人・升）。旅客の値 14・速さの係数 18
    return 14 * max(125, 1000 + (math.floor(100 * v / vref(y)) - 100) * 18) / 3000 / 100


def L(rc, cap, v, y):
    return rc / 100 / (R(v, y) * cap) * 100


YEARS = (1951, 1960, 1970, 1980, 1985, 1990, 2000, 2020, 2040)
print(" " * 24 + " ".join(f"{y:5d}" for y in YEARS))
for name, loco_rc, v, first, last, n in (("機関車(世代1)+客車4両", 220, 90, 1951, 1968, 4), ("機関車2形+客車4両", 161, 120, 1960, 2040, 4),
                                          ("機関車2形+客車2両", 161, 120, 1960, 2040, 2), ("機関車2形+客車8両", 161, 120, 1960, 2040, 8)):
    print(f"{name:20s}" + " ".join(f"{L(loco_rc + 90 * n, 125 * n, v, y):5.0f}" if first <= y <= last else "    –" for y in YEARS))
for retire in (1980, 1985, 1987, 1990):
    print("気動車 2 形の引退年", retire, "最大", round(max(L(165, 70, 100, y) for y in range(1953, retire + 1))))
