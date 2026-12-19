"""κ（距離ごと）と登場年〜引退年（無ければ 2040 年）の R から、飛行機 4 機の L* の最大と、帯に入れる運行費を出す（#723）。
python -X utf8 docs/records/2026-12-19_air-kappa/lstar_years.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as a  # noqa: E402

KAPPA = {"small": {90: 1.74, 140: 1.46}, "prop": {90: 1.87, 140: 1.57},
         "jet": {90: 2.06, 140: 1.67}, "large": {90: 2.05, 140: 1.68}}
END = 2040  # 引退年の無い機の見る範囲の端（引退年を決める前の仮）


def lstar(p, k, ym):
    return k * p["rc"] / 100 / (a.fare(p["speed"], ym)[0] * p["cap"])


print("| 機 | 距離 | 登場年の L* | 現役の間の最大 L*（年） | 運行費の今 | 最大を 100% に | 最大を 80% に | 登場年を 80% に |")
print("|---|---|---|---|---|---|---|---|")
for name, p in a.PLANES.items():
    end = p["retire"] or END
    for d in (90, 140):
        k = KAPPA[p["key"]][d]
        yms = range(p["intro"] * 12, end * 12)
        mx_ym = max(yms, key=lambda ym: lstar(p, k, ym))
        l0, lm = lstar(p, k, p["intro"] * 12), lstar(p, k, mx_ym)
        print(f"| {p['key']} | {d} | {l0 * 100:.0f}% | {lm * 100:.0f}%（{mx_ym // 12}） | {p['rc']} | "
              f"{p['rc'] / lm:.0f} | {p['rc'] * 0.8 / lm:.0f} | {p['rc'] * 0.8 / l0:.0f} |")
