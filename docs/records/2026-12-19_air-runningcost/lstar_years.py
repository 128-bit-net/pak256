"""飛行機 4 機の運行費を下げた後（#731）の L*（90 升）を、年ごとに出す。κ は #723 の実測（90 升）。
python -X utf8 docs/records/2026-12-19_air-runningcost/lstar_years.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "2026-12-19_air-kappa"))
import analyze as a  # noqa: E402

KAPPA90 = {"small": 1.74, "prop": 1.87, "jet": 2.06, "large": 2.05}
NEW = {"small": 55, "prop": 560, "jet": 1250, "large": 1440}
END = 2040  # 引退年の無い機の見る範囲の端


def lstar(p, rc, ym):
    return KAPPA90[p["key"]] * rc / 100 / (a.fare(p["speed"], ym)[0] * p["cap"])


def main():
    print("| 機 | 運行費 前 → 後 | 登場年の L*（前 → 後） | 現役の間の最大 L*（前 → 後）（年） | 100% を超え始める年（後） | 80% を超え始める年（後） |")
    print("|---|---|---|---|---|---|")
    for p in a.PLANES.values():
        k, end = p["key"], p["retire"] or END
        yms = range(p["intro"] * 12, end * 12 + 12)
        old_rc, new_rc = p["rc"], NEW[k]
        l0o, l0n = lstar(p, old_rc, p["intro"] * 12), lstar(p, new_rc, p["intro"] * 12)
        mx = max(yms, key=lambda ym: lstar(p, new_rc, ym))
        first = lambda lim: next((f"{ym // 12} 年 {ym % 12 + 1} 月" for ym in yms if lstar(p, new_rc, ym) > lim), "なし")
        print(f"| {k} | {old_rc} → {new_rc} | {l0o * 100:.0f}% → {l0n * 100:.0f}% | {max(lstar(p, old_rc, ym) for ym in yms) * 100:.0f}% → {lstar(p, new_rc, mx) * 100:.0f}%（{mx // 12}） | {first(1.0)} | {first(0.8)} |")
    print()
    print("| 年 | " + " | ".join(f"{k}" for k in KAPPA90) + " |")
    print("|---|---|---|---|---|")
    for y in (1930, 1940, 1947, 1950, 1957, 1958, 1960, 1965, 1970, 1978, 1990, 1998, 2000, 2010, 2020, 2021, 2040):
        cells = []
        for p in a.PLANES.values():
            end = p["retire"] or END
            cells.append(f"{lstar(p, NEW[p['key']], y * 12) * 100:.0f}%" if p["intro"] <= y <= end else "—")
        print(f"| {y} | " + " | ".join(cells) + " |")


main()
