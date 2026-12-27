"""建物と産業の向き（配置）の数を、表から数える（docs/directions.md）。MIT License。

    python -X utf8 tools/layouts.py            # 全部の物の表
    python -X utf8 tools/layouts.py --short    # 違う絵が 4 通りに満たない物だけ

数える物は `obj=building`（駅・車庫・名所・街の建物など）と `obj=factory`（産業）。
「違う絵」は、配置ごとの backimage・frontimage の並び（タイル・高さ・コマ・季節の参照）が互いに違う数。
同じ絵を 2 つの配置に使い回しても 1 つと数える。way（インフラ）の車庫の dat は infra/ の下のものを読む。
"""
import argparse
import collections
import glob
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import datgen  # noqa: E402

ROOT = os.path.dirname(HERE)
KINDS = ("building", "factory")
IMAGE = re.compile(r"(back|front)image\[(\d+)\](.*)")


def dats(root=ROOT):
    """(表か dat のパス, dat の文) を、建物と産業の分だけ出す。"""
    for p in sorted(glob.glob(os.path.join(root, "objects", "**", "*.yaml"), recursive=True)):
        with open(p, encoding="utf-8") as f:
            docs = yaml.safe_load(f)
        for d in docs if isinstance(docs, list) else [docs]:
            if isinstance(d, dict) and str(d.get("obj")).lower() in KINDS:
                yield p, datgen.object_to_dat(d, p)
    for p in sorted(glob.glob(os.path.join(root, "infra", "**", "*.dat"), recursive=True)):
        with open(p, encoding="utf-8") as f:
            text = f.read()
        for block in re.split(r"^-+\s*$", text, flags=re.M):
            if re.search(r"^obj=(building|factory)\s*$", block, re.M | re.I):
                yield p, block


def count(text):
    """dat の文 1 つから、(obj, type, name, 大きさ, 配置の数, 違う絵の数) を出す。"""
    kv = {}
    for line in text.splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            kv[k.strip().lower()] = v.strip()
    dims = kv.get("dims", "1,1,1").split(",")
    layouts = int(dims[2]) if len(dims) > 2 else 1
    views = collections.defaultdict(set)
    for k, v in kv.items():
        m = IMAGE.match(k)
        if m:
            views[int(m[2])].add((m[1], m[3], v))
    return (kv.get("obj", "").lower(), kv.get("type", "").lower(), kv.get("name", ""),
            f"{dims[0]}x{dims[1]}", layouts, len({frozenset(x) for x in views.values()}))


def rows(root=ROOT):
    return [count(text) + (os.path.relpath(p, root).replace(os.sep, "/"),) for p, text in dats(root)]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--short", action="store_true", help="違う絵が 4 通りに満たない物だけ")
    args = ap.parse_args()
    print("| 名前 | obj | type | 大きさ | 配置 | 違う絵 |\n|---|---|---|---|---|---|")
    for obj, kind, name, size, layouts, views, _ in rows():
        if not args.short or views < 4:
            print(f"| `{name}` | {obj} | {kind or '-'} | {size} | {layouts} | {views} |")


if __name__ == "__main__":
    main()
