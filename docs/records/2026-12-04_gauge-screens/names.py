"""#360（MIT License） 本体の ja.tab から「リニア」「ナロー」を含む訳を集め、置き換えた行を pak の ja.tab の写しに足す。
使い方: python -X utf8 names.py <本体の ja.tab> <元の pak の ja.tab> <書く ja.tab> <一覧の出力>
"""
import sys

base, pak_in, pak_out, listing = sys.argv[1:5]
lines = open(base, encoding="utf-8").read().split("\n")
pairs = []
i = 0
# 先頭の行（§ と注釈）を飛ばし、キーと訳の 2 行ずつ
while i < len(lines) and (lines[i].startswith("§") or lines[i].startswith("#")):
    i += 1
while i + 1 < len(lines):
    k, v = lines[i], lines[i + 1]
    if k.startswith("#"):
        i += 1
        continue
    pairs.append((k, v))
    i += 2
REPL = [("ナローゲージ", "狭軌"), ("ナロー", "狭軌"), ("リニア", "広軌")]
hits = []
for k, v in pairs:
    if any(a in v for a, _ in REPL):
        nv = v
        for a, b in REPL:
            nv = nv.replace(a, b)
        hits.append((k, v, nv))
with open(listing, "w", encoding="utf-8") as f:
    for k, v, nv in hits:
        f.write(f"{k}\t{v}\t{nv}\n")
src = open(pak_in, encoding="utf-8").read()
if not src.endswith("\n"):
    src += "\n"
src += "".join(f"{k}\n{nv}\n" for k, _, nv in hits)
open(pak_out, "w", encoding="utf-8", newline="\n").write(src)
print(len(pairs), "pairs;", len(hits), "hits")
