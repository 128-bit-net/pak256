"""#347: 車両の値を変える前後を、本体の式で静的に並べる。MIT License。

    python -X utf8 docs/records/2026-12-03_vehicle-values/econ347.py

式は docs/records/2026-12-03_balance-policy/econ.py（運賃・走る費用・元が取れる年）と、
OTRP の simconvoi.cc の calc_max_speed（出力と重さで出せる速さ）。値は 2026-12-03 に objects/ の表の前後から写した。
ゲームでは走らせていない（#350 で測る）。
"""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("econ", os.path.join(HERE, "..", "2026-12-03_balance-policy", "econ.py"))
econ = importlib.util.module_from_spec(spec)
import contextlib  # noqa: E402
import io  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):  # econ.py は読み込むと自分の表を書き出す
    spec.loader.exec_module(econ)

WPU = {"Passagiere": 85, "Post": 50, "Kohle": 1000, "Holz": 1000, "Moebel": 300, "None": 1}  # 貨物 1 つの kg
FIELDS = "payload speed power gear weight cost runningcost fixed".split()


def v(*a):
    d = dict(zip(FIELDS, a + (0,) * (len(FIELDS) - len(a))))
    return d


# name: (貨物, 前の値, 後の値)
V = {
    "bus": ("Passagiere", v(70, 60, 205, 80, 11, 661000, 39), v(69, 40, 64, 95, 15, 984000, 90)),
    "sample_bus": ("Passagiere", v(40, 60, 90, 100, 9, 700000, 50), v(40, 45, 54, 45, 4, 839000, 63)),
    "mail_truck": ("Post", v(44, 60, 77, 80, 5, 863000, 38), v(30, 45, 55, 50, 3, 573000, 41)),
    "coal_truck": ("Kohle", v(12, 55, 95, 90, 8, 384000, 24), v(6, 42, 30, 80, 2, 157000, 12)),
    "log_truck": ("Holz", v(18, 60, 169, 80, 6, 1051000, 46), v(9, 50, 45, 100, 4, 364000, 23)),
    "furniture_truck": ("Moebel", v(18, 60, 200, 50, 7, 1651000, 58), v(8, 45, 35, 70, 3, 415000, 30)),
    "railcar": ("Passagiere", v(80, 90, 220, 100, 21, 8959000, 221), v(52, 60, 181, 110, 23, 4468000, 166)),
    "railcar_trailer": ("Passagiere", v(80, 90, 0, 100, 17, 1894000, 28), v(70, 82, 0, 100, 23, 2582000, 43)),
    "diesel_loco": ("None", v(0, 120, 2060, 100, 80, 52555000, 264), v(0, 90, 1000, 100, 89, 26248000, 176)),
    "mail_van": ("Post", v(65, 112, 0, 100, 26, 5294000, 64), v(65, 112, 0, 100, 26, 5294000, 64)),
    "coal_wagon": ("Kohle", v(23, 75, 0, 100, 14, 522000, 9), v(20, 50, 0, 100, 13, 350000, 10)),
    "log_wagon": ("Holz", v(12, 50, 0, 100, 4, 258000, 7), v(12, 50, 0, 100, 4, 258000, 7)),
    "mixed_wagon": ("Moebel", v(20, 90, 0, 100, 16, 999000, 15), v(20, 90, 0, 100, 16, 999000, 15)),
    "tram": ("Passagiere", v(72, 50, 113, 110, 18, 1308000, 55), v(72, 50, 113, 110, 18, 1308000, 55)),
    "ferry": ("Passagiere", v(300, 37, 2400, 100, 70, 800000, 915), v(310, 26, 510, 200, 345, 1507848, 892, 200)),
    "cargo_ship": ("Kohle", v(165, 25, 1050, 100, 122, 2101315, 573), v(200, 20, 3800, 100, 680, 3438700, 764)),
    "monorail": ("Passagiere", v(82, 100, 330, 80, 18, 482000, 29), v(65, 50, 60, 150, 13, 193000, 19)),
    "airliner": ("Passagiere", v(18, 211, 1599, 50, 7, 2110146, 65), v(18, 211, 1599, 50, 7, 2110146, 65)),
}

# 編成: 名前, 種類, 道の制限 km/h（None は無し）, [(車両, 両数)]
UNITS = [
    ("バス", "road", 40, [("bus", 1)]),
    ("見本のバス", "road", 40, [("sample_bus", 1)]),
    ("郵便のトラック", "road", 40, [("mail_truck", 1)]),
    ("石炭のトラック", "road", 120, [("coal_truck", 1)]),
    ("長物用のトラック", "road", 120, [("log_truck", 1)]),
    ("混載用のトラック", "road", 120, [("furniture_truck", 1)]),
    ("気動車 1 両", "track", None, [("railcar", 1)]),
    ("気動車 + 付随車", "track", None, [("railcar", 1), ("railcar_trailer", 1)]),
    ("機関車 + 郵便車 + 付随車", "track", None, [("diesel_loco", 1), ("mail_van", 1), ("railcar_trailer", 1)]),
    ("機関車 + 石炭の貨車 6", "track", None, [("diesel_loco", 1), ("coal_wagon", 6)]),
    ("機関車 + 長物用の貨車 4", "track", None, [("diesel_loco", 1), ("log_wagon", 4)]),
    ("機関車 + 混載用の貨車 4", "track", None, [("diesel_loco", 1), ("mixed_wagon", 4)]),
    ("路面電車", "tram_track", None, [("tram", 1)]),
    ("旅客船", "water", None, [("ferry", 1)]),
    ("貨物船", "water", None, [("cargo_ship", 1)]),
    ("モノレール", "monorail_track", None, [("monorail", 1)]),
    ("旅客機", "air", None, [("airliner", 1)]),
]


def kmh_to_speed(k):
    return (k << 6) // 5


def speed_to_kmh(s):
    return (s * 5 + 31) >> 6


def residual(speed, power, weight):
    return power - ((speed * (weight * speed // 3125 + 1)) // 2048 + weight * 64 // 1000)


def max_speed(power, weight, limit):
    """simconvoi.cc の convoi_t::calc_max_speed（二分法）。power は出力 × gear（64 倍の値）、weight は kg。"""
    sr = kmh_to_speed(limit)
    if residual(sr, power, weight) >= 0:
        return limit
    sl, tol = 1, kmh_to_speed(1) // 2
    pl = residual(sl, power, weight)
    if pl <= 0:
        return 0
    while sr - sl > tol:
        sm = (sl + sr) // 2
        if sm == sl:
            break
        pm = residual(sm, power, weight)
        if pl * pm <= 0:
            sr = sm
        else:
            sl, pl = sm, pm
    return speed_to_kmh(sl)


def unit(name, wt, limit, cars, which):
    items = [(V[k][0], V[k][1 + which], n) for k, n in cars]
    top = min(d["speed"] for _, d, _ in items)
    # makeobj と同じく gear は 64 を 1 倍にした整数にする
    power = sum(d["power"] * (d["gear"] * 64 // 100) * n for _, d, n in items)
    full = sum(d["weight"] * 1000 * n for _, d, n in items) + sum(d["payload"] * WPU[g] * n for g, d, n in items)
    kmh = max_speed(power, full, top)
    # 満載で最高の速さを保つのに要る出力（simconvoi.cc の calc_limited_gear_and_power）に対して、持っている出力の倍率
    sp = kmh_to_speed(top)
    margin = power / ((sp * (full * sp // 3125 + 1)) // 2048 + full * 64 // 1000)
    run = min(kmh, limit) if limit else kmh
    cost = sum(d["cost"] * n for _, d, n in items)
    rc = sum(d["runningcost"] * n for _, d, n in items)
    fixed = sum(d["fixed"] * n for _, d, n in items)
    cap = sum(d["payload"] * n for _, d, n in items)
    rev = sum(econ.factor(g, run, wt, 1930) * d["payload"] * n / 3000 for g, d, n in items if d["payload"])
    tpm = econ.tiles_per_month(run)
    # 乗車率 50%、1 か月の半分を走る
    net = (0.5 * rev - rc) * tpm * 0.5 - fixed
    years = cost / net / 12 if net > 0 else None
    upkeep = (rc * tpm * 0.5 + fixed) * 12  # 1/100 単位
    return dict(cap=cap, top=top, kmh=kmh, margin=margin, cost=cost / 100, upkeep=upkeep / 100,
                rev=rev, rc=rc, be=rc / rev if rev else None, years=years)


def main():
    def f(x, fmt="{:,.0f}"):
        return "赤字" if x is None else fmt.format(x)

    print("| 編成 | 定員 | 最高の速さ km/h | 満載で出る速さ km/h | 出力の余り（要る出力の何倍） | 購入費 | 1 年の維持費 | 運賃 / 走る費用（1 タイル、1/100） | 釣り合う乗車率 | 元が取れる年 |")
    print("|" + "---|" * 10)
    for name, wt, limit, cars in UNITS:
        a, b = (unit(name, wt, limit, cars, i) for i in (0, 1))

        def pair(key, fmt="{:,.0f}"):
            x, y = f(a[key], fmt), f(b[key], fmt)
            return x if x == y else f"{x} → {y}"

        x, y = (f"{u['rev']:.0f} / {u['rc']}" for u in (a, b))
        money = x if x == y else f"{x} → {y}"
        print(f"| {name} | {pair('cap')} | {pair('top')} | {pair('kmh')} | {pair('margin', '{:.1f}')} | {pair('cost')} | {pair('upkeep')} | {money} | {pair('be', '{:.0%}')} | {pair('years', '{:.1f}')} |")


if __name__ == "__main__":
    main()
