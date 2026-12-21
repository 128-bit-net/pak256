"""slope_run.py の JSON から、編成ごとの区間（52 升）の通過時間と、平ら比の遅れの表を書く（#811）。MIT License。

    python -X utf8 tools/vehicle_check/slope_table.py <JSON> [<JSON> ...]
"""
import json
import sys

SEG = 52


def mean(xs):
    return sum(xs) / len(xs)


def rows(path):
    d = json.load(open(path, encoding="utf-8"))
    by = {}
    for l in d["lines"]:
        t = l["east_ticks"] + l["west_ticks"]
        if t:
            by.setdefault(l["name"], {})[l["hill"]] = (mean(t), l["ticks_per_month"], l["ridge_min"], l["flat_max"], len(t))
    return d["gauge"], by


def main():
    print("| 軌道 | 編成 | 平ら（升/月） | 1 段（升/月） | 2 段（升/月） | 1 段の遅れ | 2 段の遅れ | 丘での最低速（1 段・2 段 km/h） |")
    print("|---|---|---|---|---|---|---|---|")
    for path in sys.argv[1:]:
        gauge, by = rows(path)
        for name, h in by.items():
            if not all(k in h for k in (0, 1, 2)):
                continue
            speed = {k: SEG / (h[k][0] / h[k][1]) for k in h}
            print(f"| {gauge} | {name} | {speed[0]:.1f} | {speed[1]:.1f} | {speed[2]:.1f} | +{h[1][0]/h[0][0]*100-100:.0f}% | +{h[2][0]/h[0][0]*100-100:.0f}% | {h[1][2]}・{h[2][2]} |")


if __name__ == "__main__":
    main()
