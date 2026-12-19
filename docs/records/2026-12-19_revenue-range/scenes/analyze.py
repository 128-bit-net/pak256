"""#708 の測定結果（balance_run_scenes.py の JSON）を、運賃の式（docs/revenue.md）と並べる。使い方: python -I analyze.py <json> <速さ> <表の種類> <距離> [<距離>...] [--avg <速さ,...>]
種類 = track / road / tram_track / monorail_track / air。air は --avg（買える機の平均の速さ）を付けると今の動き、付けないと air= の行（air_wt= を足した写し）で基準を取る。
旅客用（value・speed_bonus を 14・18 に固定）なので、石炭・木材などの貨物の「式の収入」は意味のない値になる（貨物は表の運賃で見る）。
"""
import json
import sys

TAB = {
    "track": [(1903, 48), (1950, 85), (2040, 210)],
    "road": [(1920, 30), (1950, 50), (1970, 70), (2020, 100)],
    "tram_track": [(1940, 50), (1970, 70), (1986, 76), (2025, 108)],
    "monorail_track": [(1949, 50), (1950, 60), (1984, 70), (1985, 85), (2012, 85), (2032, 105)],
    "air": [(1925, 150), (1942, 220), (1966, 400), (1978, 600), (2020, 670), (2021, 790)],
}


def ref_tab(wt, my):
    b = [(y * 12, s) for y, s in TAB[wt]]
    i = 0
    while i < len(b) and my >= b[i][0]:
        i += 1
    if i == len(b):
        return b[-1][1]
    if i == 0:
        return b[0][1]
    return (b[i][1] - b[i - 1][1]) * (my - b[i - 1][0]) // (b[i][0] - b[i - 1][0]) + b[i - 1][1]


def fac(kmh, ref, sb=18, val=14):
    k = 100 * kmh // ref - 100
    return val * max(125, 1000 + k * sb)


def analyze(path, kmh, wt, dists, ref_mode="tab", avg_ref=None, cap=None, cost_per=None):
    r = json.load(open(path, encoding="utf-8"))
    Y = r["year"]
    print(f"== {path} scene={r['scene']} year={Y} halts={r.get('halts')}")
    print("consists:", r["consists"])
    for name, ms in r["months"].items():
        n = len(ms)
        pax = sum(v["transported"] for v in ms.values())
        rev = sum(v["revenue"] for v in ms.values())
        cost = sum(v["cost"] for v in ms.values())
        dist = sum(v["distance"] for v in ms.values())
        load = r["load"].get(name)
        print(f"[{name}] months={n} pax={pax:.0f} revenue={rev:.0f} cost={cost:.0f} distance_tiles={dist:.0f} load_avg={load:.1f}")
        for d in dists:
            prv = 0
            for m, v in ms.items():
                my = Y * 12 + int(m)
                ref = avg_ref if ref_mode == "avg" else ref_tab(wt, my)
                prv += fac(kmh, ref) * d * v["transported"] / 3000 / 100
            fare_meas = rev / pax / d if pax else float("nan")
            fare_form = prv / pax / d if pax else float("nan")
            trips = dist / d if d else 0
            print(f"  d={d}: 式の収入={prv:.0f} 実測の収入={rev:.0f} 運賃(実測)={fare_meas:.4f} 運賃(式,実効)={fare_form:.4f} 走ったタイル/d={dist / d:.1f}")
        if pax and dist:
            print(f"  費用/タイル(実測)={-cost / dist:.3f}  (cost/rev={-cost / rev if rev else float('nan'):.2f})")
    pm = [v["maintenance"] for v in r["player"].values()]
    pi = [v["income"] for v in r["player"].values()]
    pv = [v["vehicle_maint"] for v in r["player"].values()]
    print(f"player: months={len(pm)} maintenance mean={sum(pm) / len(pm):.1f} (base={r['base_maintenance']}) vehicle_maint mean={sum(pv) / len(pv):.1f} income sum={sum(pi):.0f}")


if __name__ == "__main__":
    a = sys.argv[1:]
    mode = "tab"
    avg = None
    if "--avg" in a:
        i = a.index("--avg")
        mode, avg = "avg", int(a[i + 1])
        del a[i:i + 2]
    path, kmh, wt = a[0], int(a[1]), a[2]
    analyze(path, kmh, wt, [int(x) for x in a[3:]], mode, avg)
