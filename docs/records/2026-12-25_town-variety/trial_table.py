"""#1120: 長屋・集合住宅の色違いの試し（仮の写し）の表。now は before_*、写しを足した組は trial_*。 MIT License。

count.py が書く `run_*` は足した後の値で、`before_*` は足す前の結果を同じ形で置き直した物。"""
import collections
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = ("res", "com", "ind")


def dat_info(name):
    info = {}
    for path in glob.glob(os.path.join(HERE, "mix", name, "dat", "*.dat")):
        with open(path, encoding="utf-8") as f:
            d = dict(line.split("=", 1) for line in f.read().splitlines() if "=" in line)
        w, h = (d.get("dims") or "1,1").split(",")[:2]
        info[d["name"]] = (d["type"], int(d.get("level", 0)), int(w) * int(h))
    return info


def one(name, year, run):
    folder = f"before_{year}_{run}" if name == "now" else f"trial_{name}_{year}_{run}"
    info = dat_info(name)
    with open(os.path.join(HERE, folder, f"y{year}__{run}.tiles"), encoding="utf-8") as f:
        data = json.load(f)
    grid = {(x, y): (n, i) for x, y, n, i in data["tiles"]
            if any(abs(x - px) <= 70 and abs(y - py) <= 70 for px, py, _ in data["places"])}
    total = len(grid)
    use = collections.Counter(info[n][0] for n, _ in grid.values())
    res = collections.Counter(info[n][1] for n, _ in grid.values() if info[n][0] == "res")
    big = sum(1 for n, _ in grid.values() if info[n][2] > 1)
    noind = sum(1 for px, py, _ in data["places"]
                if not any(info[n][0] == "ind" for (x, y), (n, _) in grid.items() if abs(x - px) <= 70 and abs(y - py) <= 70))
    stem = lambda n: re.sub(r"_b$", "", n)
    same = collections.Counter()
    cross = collections.Counter()
    for (x, y), (a, _) in grid.items():
        for key in ((x + 1, y), (x, y + 1)):
            if key not in grid:
                continue
            b = grid[key][0]
            s = stem(a).replace("pak256_", "")
            if s in ("row_house", "apartment_tile") and stem(a) == stem(b):
                (same if a == b else cross)[s] += 1
    count = collections.Counter(stem(n).replace("pak256_", "") for n, _ in grid.values())
    copies = collections.Counter(n.replace("pak256_", "") for n, _ in grid.values() if n.endswith("_b"))
    out = {"住宅%": 100 * use["res"] / total, "商業%": 100 * use["com"] / total, "工業%": 100 * use["ind"] / total,
           "res1%": 100 * res[1] / total, "res2%": 100 * res[2] / total, "res3%": 100 * res[3] / total,
           "大きな建物の升%": 100 * big / total, "工業0の都市": noind}
    for k in ("row_house", "apartment_tile"):
        out[f"{k} 棟"] = count[k]
        out[f"{k}_b 棟"] = copies[k + "_b"]
        out[f"{k} 同じ色の組"] = same[k]
        out[f"{k} 色違いの組"] = cross[k]
    return out


rows = collections.defaultdict(list)
for year in ("1955", "1990", "2010"):
    for name in ("now", "at", "rh", "both"):
        for run in (1, 2):
            folder = f"before_{year}_{run}" if name == "now" else f"trial_{name}_{year}_{run}"
            if os.path.isdir(os.path.join(HERE, folder)):
                rows[(year, name)].append(one(name, year, run))
keys = list(next(iter(rows.values()))[0])
print("| 項目 | " + " | ".join(f"{y} {n}" for y, n in rows) + " |")
print("|---|" + "---|" * len(rows))
for k in keys:
    fmt = "{:.1f}" if k.endswith("%") else "{:.0f}"
    print(f"| {k} | " + " | ".join(fmt.format(sum(r[k] for r in v) / len(v)) for v in rows.values()) + " |")
print({f"{y} {n}": len(v) for (y, n), v in rows.items()})
