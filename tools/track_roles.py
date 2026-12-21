"""軌道の種類ごとの役割に合わせた値の案と、同じ 52 升の区間での月の収支の見込み（docs/balance.md の「軌道の役割」・#811）。MIT License。

    python -X utf8 tools/track_roles.py <slope_run.py の JSON>... [--set now|proposal]

走る速さ（升/月）は tools/vehicle_check/slope_run.py の実測（平ら・坂 1 段・坂 2 段）。収入と費用は、tools/lstar.py と同じ式
（運賃 R = value × 速さの係数 ÷ 3000 ÷ 100、費用 C = runningcost の和 ÷ 100、どちらも 1 升あたり）で出す。基準の速さは 1960 年 1 月。
積み荷の重さで下がる運賃用の速さは lstar.speed_kmh と同じ（旅客は満員、貨物は乗車率の分）。道の制限（topspeed）で運賃用の速さも頭打ちにする。
"""
import argparse
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lstar  # noqa: E402

YM = 1960 * 12
P = "pak256_"
# 軌道の種類 → (線路・高架・橋・トンネル・車庫の（cost, maintenance, topspeed）)。dat の値（1/100 クレジット）。今の値は infra/ から読む
WAYS = {"narrow": "narrow_rail", "std": "rail", "wide": "wide_rail", "mono": "monorail_track"}

# 案（2026-12-21 に承認され、infra/ と objects/ に入った）。値を入れた後に `--set proposal` を流すと、入った値にもう一度掛かる。入れる前の比べ用。
PROPOSAL = {
    # 広軌: 線路・橋・高架・トンネル・車庫を 1.5 倍、最高速度を 160 → 120
    "way_scale": {"wide": 1.5},
    "way_topspeed": {"wide": 120},
    # 広軌の客車・貨車・気動車: 定員 1.2 倍、購入費 1.44 倍（定員あたり 1.2 倍）、走る費用はそのまま（定員あたり 0.83 倍）
    "vehicle_payload_scale": {"wide": 1.2},
    "vehicle_cost_scale": {"wide": 1.44},
    "vehicle_speed_cap": {"wide": 120},
}


def load_way(root, key):
    import glob
    out = {}
    for path in glob.glob(os.path.join(root, "infra", "*", f"pak256_{WAYS[key]}", "way.json")):
        out = json.load(open(path, encoding="utf-8"))["dat"]
    return out


def apply_proposal(vehicles, ways):
    vehicles = copy.deepcopy(vehicles)
    ways = copy.deepcopy(ways)
    for g, k in PROPOSAL["way_scale"].items():
        ways[g]["cost"] = int(ways[g]["cost"] * k)
        ways[g]["maintenance"] = int(ways[g]["maintenance"] * k)
    for g, v in PROPOSAL["way_topspeed"].items():
        ways[g]["topspeed"] = v
    for v in vehicles.values():
        if not v["name"].startswith(P + "wide_"):
            continue
        if v.get("payload", 0):
            v["payload"] = round(v["payload"] * PROPOSAL["vehicle_payload_scale"]["wide"])
            v["cost"] = int(v["cost"] * PROPOSAL["vehicle_cost_scale"]["wide"])
        v["speed"] = min(v["speed"], PROPOSAL["vehicle_speed_cap"]["wide"])
    return vehicles, ways


def fare_speed(goods, members, load, top_limit):
    top = min(min(v["speed"] for v, _ in members), top_limit)
    power = sum(v.get("power", 0) * (v.get("gear", 100) * 64 // 100) * n for v, n in members)
    weight = 0
    for v, n in members:
        unit = int(v.get("weight", 0) * 1000 + 0.5)
        if v.get("payload", 0):
            good = goods[v["freight"]]
            cargo = v["payload"] * good["weight_per_unit"]
            unit += cargo if good.get("catg", 0) == 0 else int(cargo * load)
        weight += unit * n
    return (lstar.max_speed(power, weight, top * 64 // 5) * 5 + 31) >> 6


# 場面: (表の名前, 軌道, 編成, slope_run.py の編成の名前, 積み荷の乗車率)
SCENES = [
    ("狭軌 貨物（家具で代用）: 機関車 + 貨車 4", "narrow", ["narrow_diesel_loco"] + ["narrow_mixed_wagon"] * 4, "loco+4wagon", 0.8),
    ("標準軌 同じ貨物: 機関車 2 形 + 貨車 4", "std", ["diesel_loco_2"] + ["mixed_wagon"] * 4, "diesel_2+4mixed", 0.8),
    ("広軌 貨物: 機関車 2 形 + 貨車 3", "wide", ["wide_diesel_loco_2"] + ["wide_mixed_wagon"] * 3, "diesel_2+3wagon", 0.8),
    ("広軌 貨物（大量）: 機関車 2 形 + 貨車 9", "wide", ["wide_diesel_loco_2"] + ["wide_mixed_wagon"] * 9, "diesel_2+9wagon", 0.8),
    ("狭軌 旅客: 気動車", "narrow", ["narrow_railcar"], "railcar", 0.5),
    ("標準軌 旅客: 気動車 2 形", "std", ["railcar_2"], "railcar_2", 0.5),
    ("標準軌 旅客: 機関車 2 形 + 客車 3", "std", ["diesel_loco_2"] + ["passenger_coach_2"] * 3, "diesel_2+3coach", 0.5),
    ("広軌 旅客（大量）: 機関車 2 形 + 客車 3", "wide", ["wide_diesel_loco_2"] + ["wide_passenger_coach"] * 3, "diesel_2+3coach", 0.5),
    ("モノレール 旅客: 1 両", "mono", ["monorail"], "1car", 0.5),
    ("モノレール 旅客: 3 両", "mono", ["monorail"] * 3, "3car", 0.5),
]
LINE = 52  # 升
TRAINS = 3  # 路線に走らせる編成の数（元が取れる月の数に使う）


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("json", nargs="+")
    ap.add_argument("--set", choices=("now", "proposal"), default="now")
    args = ap.parse_args()
    root = os.path.dirname(HERE)
    vehicles, goods, sb = lstar.load_vehicles(root), lstar.load_goods(root), lstar.load_speedbonus(root)
    ways = {g: load_way(root, g) for g in WAYS}
    if args.set == "proposal":
        vehicles, ways = apply_proposal(vehicles, ways)
    speeds = {}
    for path in args.json:
        d = json.load(open(path, encoding="utf-8"))
        for l in d["lines"]:
            t = l["east_ticks"] + l["west_ticks"]
            if t:
                speeds.setdefault((d["gauge"], l["name"]), {})[l["hill"]] = LINE / (sum(t) / len(t) / l["ticks_per_month"])
    print(f"### {args.set}（1960 年 1 月の基準の速さ。{LINE} 升の線に {TRAINS} 編成）\n")
    print("| 場面 | 定員 | 購入費（1 編成） | 運賃用の速さ km/h | 平ら 月の運行益 | 1 段 | 2 段 | 線路の建設費 | 線路の月の維持費 | 元が取れる月（平ら・1 段・2 段） |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for name, gauge, names, case, load in SCENES:
        members = []
        for n in names:
            if members and members[-1][0]["name"] == P + n:
                members[-1] = (members[-1][0], members[-1][1] + 1)
            else:
                members.append((vehicles[P + n], 1))
        carrier = next(v for v, _ in members if v.get("payload", 0))
        good = goods[carrier["freight"]]
        cap = sum(v.get("payload", 0) * n for v, n in members)
        run = sum(v.get("runningcost", 0) * n for v, n in members) / 100
        price = sum(v["cost"] * n for v, n in members) / 100
        w = ways[gauge]
        base = lstar.v_ref(sb["monorail_track" if gauge == "mono" else {"narrow": "narrowgauge_track", "std": "track", "wide": "maglev_track"}[gauge]], YM)
        v = fare_speed(goods, members, load, w["topspeed"])
        factor = max(125, 1000 + (100 * v // base - 100) * good.get("speed_bonus", 0))
        fare = good["value"] * factor / 3000 / 100
        per_tile = cap * load * fare - run
        sp = speeds.get((gauge, case))
        if not sp or len(sp) < 3:
            print(f"| {name} | 測りなし |")
            continue
        month = [sp[h] * per_tile for h in (0, 1, 2)]
        build = LINE * w["cost"] / 100
        maint = LINE * w["maintenance"] / 100
        pay = [(TRAINS * price + build) / (TRAINS * m - maint) if TRAINS * m > maint else float("inf") for m in month]
        fmt = lambda x: f"{x:,.0f}"  # noqa: E731
        print(f"| {name} | {cap} | {fmt(price)} | {v} | {fmt(month[0])} | {fmt(month[1])} | {fmt(month[2])} | {fmt(build)} | {fmt(maint)} | "
              + "・".join("—" if p == float("inf") else f"{p:.0f}" for p in pay) + " |")


if __name__ == "__main__":
    main()
