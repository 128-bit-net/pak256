# MIT License。v0.8.0 と今の zip で読んだ結果の比べ（work/337/src の出力を読む）。
import json
import re

for kind in ("land", "ship", "freight"):
    a, b = (json.load(open(f"work/337/src/work/a08/load_{s}_{kind}.json", encoding="utf-8")) for s in ("v070", "ci"))
    print("=====", kind)
    for k in ("drive_left", "maintenance", "signals", "end_maintenance", "positions"):
        print(k, "| old:", a[k], "| new:", b[k], "" if a[k] == b[k] else "  <-- DIFF")
    for k in ("halts", "vehicles"):
        print(k, "same" if a[k] == b[k] else ("DIFF old-only %s new-only %s" % (set(a[k]) - set(b[k]), set(b[k]) - set(a[k]))))
    for s, d in (("old", a), ("new", b)):
        goods = re.findall(r"\((\d+)\) (\S+) pos=\S+ speed=\S+ load=\S+ goods=(\d+)/(\d+) revenue=(\d+)/(\d+)", d["end"])
        print(s, " ".join(f"{i}{n}:{int(g0)+int(g1)}" for i, n, g0, g1, r0, r1 in goods))
    for s in ("v070", "ci"):
        lines = [re.sub(r"load_(v070|ci)_\w+", "X", l) for l in open(f"work/337/src/work/a08/load_{s}_{kind}.log", encoding="utf-8", errors="replace") if re.search("warning|error", l, re.I)]
        globals()["L_" + s] = lines
    print("log lines", len(L_v070), len(L_ci), "diff:")
    for l in sorted(set(L_ci) - set(L_v070))[:25]:
        print("  +", l.strip()[:170])
