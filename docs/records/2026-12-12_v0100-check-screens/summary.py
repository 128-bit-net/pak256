"""MIT License。v0.9.0 の保存データを v0.9.0 の zip（v070）と今の zip（ci）で読んだ値の比べと、今の zip で置いた場面の運んだ数。

使い方（リポジトリの直下から）: python -X utf8 docs/records/2026-12-12_v0100-check-screens/summary.py
"""
import collections
import json
import re

GOODS = re.compile(r"\((\d+)\) (\S+) pos=\S+ speed=\S+ load=\S+ goods=(\d+)/(\d+) revenue=(\d+)/(\d+)")
for kind in ("land", "ship", "freight"):
    a, b = (json.load(open(f"work/a08/load_{s}_{kind}.json", encoding="utf-8")) for s in ("v070", "ci"))
    print("=====", kind)
    for k in ("drive_left", "maintenance", "signals", "end_maintenance", "positions"):
        print(k, "| 前:", a[k], "| 今:", b[k], "" if a[k] == b[k] else "  <-- 違い")
    for k in ("halts", "vehicles"):
        print(k, "同じ" if a[k] == b[k] else f"違い 前だけ {set(a[k]) - set(b[k])} 今だけ {set(b[k]) - set(a[k])}")
    for s, d in (("前", a), ("今", b)):
        print(s, " ".join(f"{i}{n}:{int(g0) + int(g1)}" for i, n, g0, g1, *_ in GOODS.findall(d["end"])))
    count = {}
    for s in ("v070", "ci"):
        # 作業フォルダの名前（load_<版>_<場面>）は版で違うので、そろえてから比べる
        count[s] = collections.Counter(re.sub(r"\d+", "N", l.strip().replace(f"load_{s}_{kind}", "X"))[:150]
                                       for l in open(f"work/a08/load_{s}_{kind}.log", encoding="utf-8", errors="replace")
                                       if re.search("warning|error", l, re.I))
    print("今の zip だけに増えた Warning・ERROR:", dict(count["ci"] - count["v070"]))

print("===== 今の zip で置いた場面: 読みの中で運んだ数の最大")
for kind in ("land", "ship", "freight"):
    best = {}
    for line in open(f"work/logs/new_{kind}.log", encoding="utf-8", errors="replace"):
        for i, n, g0, g1, *_ in GOODS.findall(line):
            best[(int(i), n)] = max(best.get((int(i), n), 0), int(g0) + int(g1))
    print(kind, " ".join(f"({i}){n}:{g}" for (i, n), g in sorted(best.items())))
