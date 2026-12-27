"""#1399: measure.py の出力（JSON）を表にする。最初の 1 か月を捨てて 12 か月を足す。MIT License。

python -X utf8 docs/records/2026-12-27_station-coverage/summarize.py <json のフォルダ>

ファイル名は <条件>-r<回>.json。条件ごとに「平均（最小〜最大）」を出す。
"""
import collections
import glob
import json
import os
import re
import sys


def one_run(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    months = d["months"][1:13]
    if len(months) != 12:
        raise ValueError(f"{path}: 月が {len(months)}")
    total = collections.Counter()
    unhappy = collections.Counter()
    for m in months:
        rows = [r.split(";") for r in m.split("#") if r]
        lines = [r for r in rows if r[0] == "L"]
        player = next(r for r in rows if r[0] == "P")
        rail = next(r for r in lines if r[1] == "2")
        road = [r for r in lines if r[1] == "1"]
        bus, truck = [r for r in road if r[2].endswith(",596")]
        coal = next(r for r in road if r[2].endswith(",365"))
        total["bus_pax"] += int(bus[4])
        total["rail_pax"] += int(player[1]) - int(bus[4])
        total["truck_mail"] += int(truck[4])
        total["rail_mail"] += int(player[2]) - int(truck[4])
        total["goods"] += int(player[3])
        for name, r in (("rail", rail), ("bus", bus), ("truck", truck), ("coal", coal)):
            total[name + "_rev"] += int(r[5])
            total[name + "_cost"] += -int(r[6])
        for r in rows:
            if r[0] == "H":
                unhappy[r[1]] += int(r[3])
                total["unhappy"] += int(r[3])
    out = {k: v for k, v in total.items()}
    for name in ("rail", "bus", "truck", "coal"):
        out[name + "_ratio"] = total[name + "_rev"] / total[name + "_cost"] if total[name + "_cost"] else 0
    # 駅ごとの 待ち÷定員。客・郵便・石炭の順。鉄道の駅（「駅」）・バス停・荷役所に分ける
    ratios = collections.defaultdict(list)
    waits = collections.defaultdict(list)
    loading = collections.defaultdict(list)
    over, bus_samples = 0, 0
    for s in d["samples"]:
        if s[0] < 1 or s[0] > 12:
            continue
        for h in s[1].split("#"):
            if not h:
                continue
            name, w, c = h.split(":")
            w = [int(x) for x in w.split(",")]
            c = [int(x) for x in c.split(",")]
            if name.endswith(" 駅"):
                kinds = (("rail_pax", 0), ("rail_mail", 1))
            elif "発電所" in name or "炭鉱" in name:
                kinds = (("cargo", 2),)
            else:
                kinds = (("bus_pax", 0), ("bus_mail", 1))
            if kinds[0][0] == "bus_pax":
                bus_samples += 1
                over += w[0] > c[0]
            for key, i in kinds:
                ratios[key].append(w[i] / c[i])
                waits[key].append(w[i])
        for item in s[2].split(";"):
            if item:
                wt, lv = item.split(",")
                loading[wt].append(int(lv))
    for key, v in ratios.items():
        out[key + "_fill_max"] = max(v) * 100
        out[key + "_fill_avg"] = sum(v) / len(v) * 100
        out[key + "_wait_max"] = max(waits[key])
    out["rail_load"] = sum(loading["2"]) / len(loading["2"])
    out["road_load"] = sum(loading["1"]) / len(loading["1"])
    out["bus_over_capacity_pct"] = 100 * over / bus_samples
    bus = collections.Counter()
    for m in months:
        for r in m.split("#"):
            x = r.split(";")
            if x[0] == "H" and x[1].endswith(" 停") and "発電所" not in x[1] and "炭鉱" not in x[1]:
                bus.update(happy=int(x[2]), unhappy=int(x[3]), noroute=int(x[4]))
    out["bus_unhappy_pct"] = 100 * bus["unhappy"] / max(1, sum(bus.values()))
    out["buildings"] = d["buildings"]
    return out


def fmt(values, digits=0):
    avg = sum(values) / len(values)
    if len(values) == 1:
        return f"{avg:,.{digits}f}"
    return f"{avg:,.{digits}f}（{min(values):,.{digits}f}〜{max(values):,.{digits}f}）"


def main():
    folder = sys.argv[1]
    groups = collections.defaultdict(list)
    for path in sorted(glob.glob(os.path.join(folder, "*.json"))):
        m = re.match(r"(.+)-r\d+\.json$", os.path.basename(path))
        if m:
            groups[m.group(1)].append(one_run(path))
    keys = [k for k in next(iter(groups.values()))[0] if k != "buildings"]
    order = sorted(groups, key=lambda g: (int(re.search(r"\d+", g).group()), g))
    print("| 項目 | " + " | ".join(order) + " |")
    print("|---|" + "---|" * len(order))
    for k in keys:
        digits = 2 if k.endswith("_ratio") else 1 if "fill" in k or k.endswith(("_load", "_pct")) else 0
        print(f"| {k} | " + " | ".join(fmt([r[k] for r in groups[g]], digits) for g in order) + " |")
    for g in order:
        print(g, "建物:", " / ".join(r["buildings"].strip() for r in groups[g]))


if __name__ == "__main__":
    main()
