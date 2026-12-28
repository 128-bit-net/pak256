"""道と線路の速さの種類の表（docs/speed-classes.md と記録）の元の数字を、markdown の表で出す。MIT License。

    python -X utf8 docs/records/2026-12-29_speed-classes/collect.py <pak128 のリポジトリのフォルダ>

pak256 の値は、この作業ツリーの infra/ と objects/ の dat・表から読む。pak128 の値は、引数のフォルダの Makefile が組む
infrastructure/ の dat から読む（docs/balance.md の 1.4 の手本の決まり）。
"""
import glob
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vehicle_list as v  # noqa: E402

WAYS = {"track": "線路（標準軌）", "road": "道路", "narrowgauge_track": "狭軌", "maglev_track": "広軌", "tram_track": "路面軌道",
        "monorail_track": "モノレール", "water": "運河・川", "air": "空"}
PICKS = ["Rail_080_Tracks", "Rail_240_Tracks", "Rail_240_Bridge", "Rail_240_Tunnel", "Rail_240_Elevated", "Rail_120B_Tracks",
         "Road_070", "road_040_bridge"]


def pak128_objects(root):
    with open(os.path.join(root, "Makefile"), encoding="utf-8", errors="replace") as f:
        dirs = re.findall(r"^DIRS128 \+= (infrastructure/\S+)", f.read(), re.M)
    found = {}
    for d in dirs:
        for path in glob.glob(os.path.join(root, d, "*.dat")):
            with open(path, encoding="utf-8", errors="replace") as f:
                for block in re.split(r"^-{2,}.*$", f.read(), flags=re.M):
                    for o in v.parse_dat(block):
                        found[o.get("name")] = o
    return found


def cells(name):
    """地上の道・橋などの dat が引く絵のセルの数（アイコンとカーソルを除く。夏と雪を合わせた数）。"""
    path = glob.glob(os.path.join(ROOT, "infra", "*", name, name + ".dat"))[0]
    refs = set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            m = re.match(r"\s*(?:> )?([\w./]+\.\d+\.\d+)", value.strip())
            if m and not key.startswith(("icon", "cursor")):
                refs.add(m.group(1))
    return len(refs)


def table(header, rows):
    print("| " + " | ".join(header) + " |")
    print("|" + "---|" * len(header))
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")
    print()


def main():
    objs, names = v.load_objects(), v.load_names()
    kinds = {"way": "地上", "bridge": "橋", "tunnel": "トンネル"}
    ways = []
    for o in objs:
        if o.get("obj") in kinds and o.get("waytype") in WAYS and o["waytype"] != "air" and o.get("system_type", "0") not in ("7", "255"):
            kind = "高架" if o.get("obj") == "way" and o.get("system_type") == "1" else kinds[o["obj"]]
            ways.append((list(WAYS).index(o["waytype"]), WAYS[o["waytype"]], names.get(o["name"], o["name"]), kind, int(o["topspeed"]),
                         o.get("intro_year", "-"), o.get("cost"), o.get("maintenance"), cells(o["name"])))
    print("## A. 今の道と線路\n")
    table(("種類", "名前", "形", "最高速度", "登場年", "建設費 cost", "維持費 maintenance", "絵のセル"), [r[1:] for r in sorted(ways, key=lambda r: (r[0], r[4], r[2]))])

    vehicles = [o for o in objs if o.get("obj") == "vehicle" and o.get("speed")]
    rows = []
    for wt, label in WAYS.items():
        if wt == "air" or not any(o.get("waytype") == wt for o in vehicles):
            continue
        row = [label]
        for year in (1900, 1930, 1960, 1990, 2020, 2040):
            now = [int(o["speed"]) for o in vehicles if o.get("waytype") == wt and int(o.get("intro_year", 0)) <= year < int(o.get("retire_year", 2999))]
            row.append(max(now) if now else "-")
        rows.append(row)
    print("## B. その年に買える車両の、いちばん速い最高速度（km/h）\n")
    table(("種類", "1900", "1930", "1960", "1990", "2020", "2040"), rows)

    with open(os.path.join(ROOT, "config", "speedbonus.tab"), encoding="utf-8") as f:
        lines = [l.strip() for l in f if l.strip() and not l.startswith("#")]
    print("## C. 運賃の基準の速さ（config/speedbonus.tab の行のまま。年,km/h の並び）\n")
    table(("乗り物", "年,速さ"), [l.split("=", 1) for l in lines if not l.startswith("air")])

    p128 = pak128_objects(sys.argv[1])
    print("## D. 計画で値を借りる pak128 の物\n")
    table(("pak128 の名前", "最高速度", "登場年", "引退年", "建設費 cost", "維持費 maintenance"),
          [(n, p128[n]["topspeed"], p128[n].get("intro_year", "-"), p128[n].get("retire_year", "-"), p128[n]["cost"], p128[n]["maintenance"]) for n in PICKS])

    trains = 0
    for n in ("express_emu_lead", "express_emu_middle", "express_emu_tail"):
        with open(os.path.join(ROOT, "objects", "vehicle", "rail", n, n + ".yaml"), encoding="utf-8") as f:
            trains += len(set(re.findall(n + r"\.\d+\.\d+", f.read())))
    print("## E. 高速の電車（3 両）の絵のセル\n\n%d\n" % trains)


if __name__ == "__main__":
    main()
