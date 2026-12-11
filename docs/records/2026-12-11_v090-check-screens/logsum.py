# MIT License。読み込みのログの Warning・ERROR のうち、v0.8.0 の zip で読んだときに無い行を数える。
import collections
import re

for name in ("load_ci_land", "load_ci_ship", "load_ci_freight"):
    c = collections.Counter()
    base = collections.Counter()
    for tag, out in ((name.replace("ci", "v070"), base), (name, c)):
        for l in open(f"work/337/src/work/a08/{tag}.log", encoding="utf-8", errors="replace"):
            if re.search("warning|error", l, re.I):
                out[re.sub(r"\d+", "N", l.strip())[:150]] += 1
    print("=====", name)
    for k, v in (c - base).most_common():
        print(v, k)
