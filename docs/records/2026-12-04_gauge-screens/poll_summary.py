"""check.py の poll.tsv（2 編成の位置と速さ）をまとめる。MIT License。
使い方: python -X utf8 docs/records/2026-12-04_gauge-screens/poll_summary.py work/360/poll.tsv
重ねた区間（x 62..72、y 240）に 2 編成が同時にいた読み・同じタイルにいた読み・編成ごとの速さの範囲を出す。
"""
import collections
import sys

rows = [l.rstrip("\n").split("\t") for l in open(sys.argv[1], encoding="utf-8")][1:]
by_t = collections.defaultdict(dict)
speeds = collections.defaultdict(lambda: collections.defaultdict(list))
for t, cid, x, y, v, st in rows:
    x, y, v = int(x), int(y), int(v)
    by_t[t][cid] = (x, y, v, st)
    zone = "重ねた区間" if (y == 240 and 62 <= x <= 72) else ("線路だけ" if y == 240 else "狭軌だけ")
    if v > 0:
        speeds[cid][zone].append(v)
both = same = 0
examples = []
for t, d in by_t.items():
    if len(d) < 2:
        continue
    (a, b) = list(d.values())[:2]
    ina = a[1] == 240 and 62 <= a[0] <= 72
    inb = b[1] == 240 and 62 <= b[0] <= 72
    if ina and inb:
        both += 1
        if abs(a[0] - b[0]) <= 1 and a[1] == b[1]:
            same += 1
            examples.append((t, a, b))
print("読みの数", len(by_t))
print("2 編成が同時に重ねた区間にいた読み", both, "うち 1 タイル以内", same)
for e in examples[:5]:
    print("  例", e)
for cid, z in speeds.items():
    print("編成", cid, {k: (min(v), max(v), len(v)) for k, v in z.items()})
