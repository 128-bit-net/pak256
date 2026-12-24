"""#1120: count.py の結果（.tiles）から表を作る。python -X utf8 work/1120/table.py MIT License。"""
import collections
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DAT = os.path.join(HERE, "mix", "now", "dat")
IMG = re.compile(r"(?im)^backimage\[(\d+)\]\[(\d+)\]\[(\d+)\]\[0\]\[0\](?:\[(\d+)\])?=(\S+)")


def read_dats():
    info = {}
    for path in glob.glob(os.path.join(DAT, "*.dat")):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        d = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
        dims = [int(v) for v in (d.get("dims") or "1,1,1").split(",")]
        w, h = dims[:2]
        layouts = dims[2] if len(dims) > 2 else 1
        images = {}
        for l, y, x, season, ref in IMG.findall(text):
            if season in ("", "0"):
                images[(int(l), int(y), int(x))] = ref.split(",")[0]
        info[d["name"]] = {"key": os.path.basename(path)[:-4], "w": w, "h": h, "layouts": layouts,
                           "images": images, "type": d["type"], "level": int(d.get("level", 0))}
    return info


def analyze(data, info):
    grid = {}
    for x, y, name, idx in data["tiles"]:
        i = info[name]
        layout, rest = divmod(idx, i["w"] * i["h"])
        width = i["w"] if layout % 2 == 0 else i["h"]
        ty, tx = divmod(rest, width)
        image = i["images"].get((layout, ty, tx))
        if image is None:
            raise RuntimeError(f"絵が引けない: {name} {idx}")
        # town_mix と同じ範囲（都市の中心から 70 升）
        if any(abs(x - px) <= 70 and abs(y - py) <= 70 for px, py, _ in data["places"]):
            grid[(x, y)] = (name, layout, (x - tx, y - ty), image)
    buildings = collections.Counter()
    for name, layout, origin, _ in {v for v in ((n, l, o, None) for n, l, o, _ in grid.values())}:
        buildings[(name, layout)] += 1
    tile_pairs = old_same = out_pairs = out_same_pic = 0
    near = collections.defaultdict(set)   # 名前 → 同じ名前・向きで接する棟の組
    any_near = collections.defaultdict(set)   # 名前 → 同じ名前で接する棟の組
    for (x, y), a in grid.items():
        for key in ((x + 1, y), (x, y + 1)):
            b = grid.get(key)
            if not b:
                continue
            tile_pairs += 1
            old_same += a[0] == b[0]
            if a[:3] == b[:3]:
                continue
            out_pairs += 1
            out_same_pic += a[3] == b[3]
            if a[0] == b[0]:
                pair = frozenset([(a[1], a[2]), (b[1], b[2])])
                any_near[a[0]].add(pair)
                if a[1] == b[1]:
                    near[a[0]].add(pair)
    return {"buildings": buildings, "near": {k: len(v) for k, v in near.items()},
            "any_near": {k: len(v) for k, v in any_near.items()},
            "old": 100 * old_same / tile_pairs, "pic": 100 * out_same_pic / out_pairs, "tiles": len(grid)}


def main():
    info = read_dats()
    years = collections.defaultdict(list)
    for path in sorted(glob.glob(os.path.join(HERE, "run_*", "*.tiles"))):
        year = os.path.basename(path)[1:5]
        with open(path, encoding="utf-8") as f:
            years[year].append(analyze(json.load(f), info))
    ys = sorted(years)
    mean = lambda y, get: sum(get(r) for r in years[y]) / len(years[y])
    print("## 全体\n\n| 年 | 回数 | 升 | 隣が同じ絵（前と同じ式） | 同じ絵（別の棟どうしだけ） |\n|---|---|---|---|---|")
    for y in ys:
        print(f"| {y} | {len(years[y])} | {mean(y, lambda r: r['tiles']):.0f} | {mean(y, lambda r: r['old']):.1f}% | {mean(y, lambda r: r['pic']):.1f}% |")
    names = sorted({n for y in ys for r in years[y] for n, _ in r["buildings"]})

    print("\n## 建物ごと・向きごとの棟数（8 都市の合計、2 回の平均）\n")
    print("| 建物 | 段 | 大きさ | 向きの数 | " + " | ".join(f"{y}: 棟数（最多の向きの割合・向き別）" for y in ys) + " |")
    print("|---|---|---|---|" + "---|" * len(ys))
    total = lambda n: sum(mean(y, lambda r: sum(c for (m, _), c in r["buildings"].items() if m == n)) for y in ys)
    for n in sorted(names, key=lambda n: -total(n)):
        i = info[n]
        cells = []
        for y in ys:
            per = [mean(y, lambda r: r["buildings"].get((n, l), 0)) for l in range(i["layouts"])]
            s = sum(per)
            if not s:
                cells.append("0")
                continue
            top = 100 * max(per) / s
            flag = "**▲** " if top >= 70 and s >= 3 else ""
            cells.append(f"{s:.0f}（{flag}{top:.0f}%: " + "/".join(f"{p:.0f}" for p in per) + "）")
        print(f"| {i['key']} | {i['type']}{i['level']} | {i['w']}×{i['h']} | {i['layouts']} | " + " | ".join(cells) + " |")

    print("\n## 同じ物が隣り合う棟の組（8 都市の合計、2 回の平均。同じ向き / 向きを問わず）\n")
    print("| 建物 | " + " | ".join(ys) + " | 同じ向きの計 |")
    print("|---|" + "---|" * (len(ys) + 1))
    same = lambda n, y: mean(y, lambda r: r["near"].get(n, 0))
    for n in sorted(names, key=lambda n: -sum(same(n, y) for y in ys)):
        anys = [mean(y, lambda r: r["any_near"].get(n, 0)) for y in ys]
        if not sum(anys):
            continue
        print(f"| {info[n]['key']} | " + " | ".join(f"{same(n, y):.0f} / {a:.0f}" for y, a in zip(ys, anys))
              + f" | {sum(same(n, y) for y in ys):.0f} |")


main()
