"""2 つの配布の zip の大きさを、pak のグループごと（展開後と圧縮後）に比べる（#1133）。MIT License。

  python -X utf8 docs/records/2026-12-25_v0190-rehearsal-screens/pak_size.py <前の zip> <今の zip>
"""
import collections
import sys
import zipfile


def group(name):
    base = name.split("/", 1)[1]
    if not base.endswith(".pak"):
        return "pak 以外"
    parts = base[:-4].split(".")
    return ".".join(parts[:2]) if parts[0] in ("vehicle", "city", "industry", "station") else parts[0]


def sizes(path):
    out = collections.defaultdict(lambda: [0, 0])
    with zipfile.ZipFile(path) as z:
        for i in z.infolist():
            if not i.is_dir():
                g = out[group(i.filename)]
                g[0] += i.file_size
                g[1] += i.compress_size
    return out


old, new = sizes(sys.argv[1]), sizes(sys.argv[2])
total = [[sum(v[i] for v in d.values()) for i in (0, 1)] for d in (old, new)]
print(f"合計（MB）: 展開後 {total[0][0] / 1e6:.1f} → {total[1][0] / 1e6:.1f}、zip の中の圧縮後 {total[0][1] / 1e6:.1f} → {total[1][1] / 1e6:.1f}")
print("| グループ | 展開後 前 | 展開後 今 | 増えた分 |")
print("|---|---:|---:|---:|")
rows = sorted(((new.get(k, [0, 0])[0] - old.get(k, [0, 0])[0], k) for k in set(old) | set(new)), reverse=True)
for diff, k in rows:
    if abs(diff) >= 500_000:
        print(f"| {k} | {old.get(k, [0])[0] / 1e6:.1f} | {new.get(k, [0])[0] / 1e6:.1f} | {diff / 1e6:+.1f} |")
rest = sum(d for d, _ in rows if abs(d) < 500_000)
print(f"| そのほか | | | {rest / 1e6:+.1f} |")
