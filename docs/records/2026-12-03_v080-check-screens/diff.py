"""load_save.py の v070 と ci の出力を並べて、違う値を出す。MIT License。
使い方（リポジトリの直下から）: python -X utf8 docs/records/2026-12-03_v080-check-screens/diff.py
ログは作業フォルダの名前を消してから Warning・ERROR の行を比べる。
"""
import collections
import json
import re

for kind in ("land", "ship", "freight"):
    a, b = (json.load(open(f"work/a08/load_{s}_{kind}.json", encoding="utf-8")) for s in ("v070", "ci"))
    print(f"==== {kind}")
    for key in ("drive_left", "maintenance", "signals", "loading", "positions", "end_loading", "end_maintenance"):
        print(f"{key}: v070={a[key]} | ci={b[key]}")
    ha, hb = ({row.split("|")[0]: row for row in d["halts"]} for d in (a, b))
    print("halts (x,y|建物|升の数|旅客|郵便|貨物)", len(ha), len(hb))
    for pos in sorted(set(ha) | set(hb)):
        print("  ", ha.get(pos), "=>", "同じ" if ha.get(pos) == hb.get(pos) else hb.get(pos))
    print("vehicles (名前:定員:最高速度:走る費用)")
    for va, vb in zip(a["vehicles"], b["vehicles"]):
        print("  ", va, "=>", "同じ" if va == vb else vb)
    print("end v070:", a["end"])
    print("end ci  :", b["end"])
    logs = []
    for s in ("v070", "ci"):
        with open(f"work/a08/load_{s}_{kind}.log", encoding="utf-8", errors="replace") as f:
            lines = [re.sub(r"load_(v070|ci)_", "load_X_", re.sub(r"a08[\\/](v070|ci)[\\/]", "a08/X/", ln.strip()))
                     for ln in f if re.search(r"warning|error", ln, re.I)]
        logs.append(collections.Counter(lines))
    print("log Warning/ERROR 行数", sum(logs[0].values()), sum(logs[1].values()))
    for ln, n in (logs[0] - logs[1]).items():
        print("   v070 だけ", n, ln[:200])
    for ln, n in (logs[1] - logs[0]).items():
        print("   ci だけ", n, ln[:200])
