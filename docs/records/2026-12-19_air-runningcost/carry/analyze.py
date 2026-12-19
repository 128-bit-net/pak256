"""work/b731/out/*.json から κ・運賃・走る費用・L* を出す（#723）。python -X utf8 work/b731/analyze.py"""
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
# config/speedbonus.tab の air_wt= の行（air= と同じ値）
AIR = [(1925, 150), (1942, 220), (1966, 400), (1978, 600), (2020, 670), (2021, 790)]
VALUE, BONUS, BASEFACTOR = 14, 18, 125  # Passagiere
PLANES = {  # dat（work/b731/build/dat）から
    "pak256_airliner": dict(key="small", speed=211, rc=55, cap=18, intro=1930, retire=1957),
    "pak256_airliner_prop": dict(key="prop", speed=507, rc=560, cap=102, intro=1947, retire=1965),
    "pak256_airliner_jet": dict(key="jet", speed=880, rc=1250, cap=179, intro=1958, retire=None),
    "pak256_airliner_large": dict(key="large", speed=905, rc=1440, cap=450, intro=1998, retire=None),
}
AX = 60


def v_ref(ym):
    """vehikelbauer.cc get_speedbonus: 年は ×12、整数の直線。ym = year*12 + month（0 始まり）"""
    b = [(y * 12, s) for y, s in AIR]
    i = 0
    while i < len(b) and ym >= b[i][0]:
        i += 1
    if i == len(b):
        return b[-1][1]
    if i == 0:
        return b[0][1]
    ds, dy = b[i][1] - b[i - 1][1], b[i][0] - b[i - 1][0]
    return int(ds * (ym - b[i - 1][0]) / dy) + b[i - 1][1]  # C の整数の割り算（正の数なので切り捨て）


def fare(speed, ym):
    kmh_base = 100 * speed // v_ref(ym) - 100
    factor = max(BASEFACTOR, 1000 + kmh_base * BONUS)
    return VALUE * factor / 3000 / 100, factor


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def one(path):
    r = load(path)
    p = PLANES[r["options"]["plane"]]
    (name, months), = r["months"].items()
    hm = r["halt_months"]
    xs = sorted(hm, key=int)
    nmonths = sorted(months, key=int)
    tiles = sum(m["distance"] for m in months.values())
    pax = sum(m["transported"] for m in months.values())
    rev = sum(m["revenue"] for m in months.values())
    cost = -sum(m["cost"] for m in months.values())
    arr = {x: sum(v["convoys"] for v in hm[x].values()) for x in xs}
    trips = sum(arr.values())
    d = r["bx"] - AX  # 停留所の真ん中の升どうし（どちらも 3 升並び）
    kappa = tiles / (trips * d)
    # 式の運賃（月ごとの v_ref）で、運んだ人数に掛けた収入
    rev_formula_per_tile = sum(months[n]["transported"] * fare(p["speed"], r["start_ym"] + int(n))[0] for n in nmonths)
    r_meas = rev / (pax * d) if pax else float("nan")
    r_form = rev_formula_per_tile / pax if pax else float("nan")
    d_eff = rev / rev_formula_per_tile if pax else float("nan")
    cost_formula = tiles * p["rc"] / 100
    loadpct = r["load"][name]
    trips_inv = pax / (loadpct / 100 * p["cap"]) if loadpct else float("nan")
    # 月ごとの升 ÷ 片道（揃い方）
    per = []
    for n in nmonths:
        t = sum(hm[x].get(n, {}).get("convoys", 0) for x in xs)
        if t:
            per.append(months[n]["distance"] / t)
    return dict(run=os.path.basename(path)[:-5], plane=p["key"], year=r["year"], dist=d, months=len(nmonths),
                speed=r["options"]["speed"], trips=trips, arr_a=arr[xs[0]], arr_b=arr[xs[1]], tiles=tiles,
                tiles_per_trip=tiles / trips, kappa=kappa, kappa_err=kappa / trips, pax=pax, rev=rev, cost=cost,
                cost_formula=cost_formula, r_meas=r_meas, r_form=r_form, d_eff=d_eff, load=loadpct,
                trips_inv=trips_inv, kappa_inv=tiles / (trips_inv * d) if trips_inv == trips_inv else float("nan"),
                per_month_min=min(per) if per else None, per_month_max=max(per) if per else None,
                houses=r["checks"].get("cities"), problems=r["checks"].get("problems"))


def lstar(kappa, p, year):
    R, factor = fare(p["speed"], year * 12)
    return kappa * p["rc"] / 100 / (R * p["cap"]), R, factor


def main():
    rows = [one(p) for p in sorted(glob.glob(os.path.join(HERE, "out", "*.json"))) if not os.path.basename(p).startswith(("try_", "summary"))]
    with open(os.path.join(HERE, "out", "summary.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    order = {"small": 0, "prop": 1, "jet": 2, "large": 3}
    rows.sort(key=lambda r: (order[r["plane"]], r["speed"] != 64, r["dist"]))
    print("| 機 | 速さ | 距離 | 月 | 片道（A/B） | 走った升 | 升/片道 | κ（±1 片道） | 月ごとの升/片道 | 人数 | 収入 | 運賃 実測/式 | 式で合う距離 | 走る費用 実測/式 | 積載率 | 逆算の片道 | 逆算の κ |")
    print("|" + "---|" * 17)
    for r in rows:
        print(f"| {r['plane']} {r['year']} | {r['speed']} | {r['dist']} | {r['months']} | {r['trips']:.0f}（{r['arr_a']:.0f}/{r['arr_b']:.0f}） | {r['tiles']:.0f} | "
              f"{r['tiles_per_trip']:.1f} | {r['kappa']:.2f}（±{r['kappa_err']:.2f}） | {r['per_month_min']:.0f}〜{r['per_month_max']:.0f} | {r['pax']:.0f} | {r['rev']:.0f} | "
              f"{r['r_meas']:.4f} / {r['r_form']:.4f} | {r['d_eff']:.1f} | {r['cost']:.0f} / {r['cost_formula']:.0f} | {r['load']:.1f}% | {r['trips_inv']:.1f} | {r['kappa_inv']:.2f} |")
    print()
    # L* の表（登場年 1 月の R。κ は距離ごと）
    kap = {(r["plane"], r["dist"]): r["kappa"] for r in rows if r["speed"] == 64}
    dists = sorted({d for _, d in kap})
    years = {"small": [1930, 1950], "prop": [1947, 1950], "jet": [1958, 1970, 1990, 2010], "large": [1998, 2010]}
    print("| 機 | 年 | v_ref | 係数 | R | C | 定員 | " + " | ".join(f"L*（{d} 升）" for d in dists) + " | L*（κ=1.8） |")
    print("|" + "---|" * (8 + len(dists)))
    for name, p in sorted(PLANES.items(), key=lambda kv: order[kv[1]["key"]]):
        for y in years[p["key"]]:
            _, R, factor = lstar(1, p, y)
            cells = []
            for d in dists:
                k = kap.get((p["key"], d))
                cells.append(f"{lstar(k, p, y)[0] * 100:.0f}%（κ {k:.2f}）" if k else "—")
            print(f"| {p['key']} | {y} | {v_ref(y * 12)} | {factor} | {R:.4f} | {p['rc'] / 100:.2f} | {p['cap']} | " + " | ".join(cells)
                  + f" | {lstar(1.8, p, y)[0] * 100:.0f}% |")
    print()
    # 升/片道 = a + b × 距離 の当てはめ（55・90・140 升。30 升は外れるので別に並べる）
    print("| 機 | a（固定の升） | b（距離 1 升あたり） | 30 升の升/片道 実測 / 当てはめ |")
    print("|---|---|---|---|")
    for key in order:
        pts = sorted((r["dist"], r["tiles_per_trip"]) for r in rows if r["plane"] == key and r["speed"] == 64)
        fit = [(d, t) for d, t in pts if d >= 55]
        if len(fit) < 2:
            continue
        n = len(fit)
        mx, my = sum(d for d, _ in fit) / n, sum(t for _, t in fit) / n
        b = sum((d - mx) * (t - my) for d, t in fit) / sum((d - mx) ** 2 for d, _ in fit)
        a = my - b * mx
        t30 = dict(pts).get(30)
        print(f"| {key} | {a:.1f} | {b:.3f} | {t30 and f'{t30:.1f}'} / {a + b * 30:.1f} |")


if __name__ == "__main__":
    main()
