"""本体の訳の名前のうち「リニア」「マグレブ」「ナロー」を含む物を、pak の text/ja.tab・en.tab が上書きしているか確かめる（#367）。MIT License。

pak256 は、本体の maglev の枠を「広軌」、narrowgauge の枠を「狭軌」として使う（#360）。本体の訳は「リニア」「ナローゲージ」と
表示するので、pak の text/*.tab で訳の名前ごとに上書きしている。本体の訳が増えると、上書きが漏れる。
その漏れを、本体の ja.tab を読んで見つける。

見つけるもの（終了コード 1）:
- 本体の ja.tab の訳に「リニア」「マグレブ」「ナロー」を含む名前で、pak の ja.tab に無い物・上書きの訳にまだ「リニア」「マグレブ」「ナロー」が残る物
- 同じ名前が pak の en.tab に無い物
- pak の ja.tab・en.tab で、同じ名前が 2 回以上ある物

使い方（本体の ja.tab は OTRP の simutrans/text/ja.tab。--base を省くと gh で 128na/simutrans の OTRP-KUTAv6 から読む。gh のログインが要る。
--base は何度でも渡せる。航送の品物の名前（SHIPPING_MAGLEV・SHIPPING_NARROWGAUGE）は本体の documentation/ja.OTRP.tab にあり、
pak256 はその品物をまだ定義していないので、ja.OTRP.tab を足すと、この 2 つが漏れとして出る。品物を足すときに訳も足す）:
    python -X utf8 tools/check_gauge_names.py
    python -X utf8 tools/check_gauge_names.py --base <本体の ja.tab> --base <documentation/ja.OTRP.tab>
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORDS = ("リニア", "マグレブ", "ナロー")
MIN_AFFECTED = 27  # 2026-12-18 の本体の ja.tab の対象の数。読み違えて 0 件で通るのを防ぐ
BASE_URL = "repos/128na/simutrans/contents/simutrans/text/ja.tab?ref=OTRP-KUTAv6"


def read_pairs(text):
    """tab の文から (名前, 訳) の並びを返す。先頭の § と # で始まる行は飛ばす（本体の translator.cc と同じ、名前と訳の行が交互）。"""
    lines = text.lstrip("﻿").split("\n")
    lines = [l.rstrip("\r") for l in lines]
    i = 0
    while i < len(lines) and (lines[i].startswith("§") or lines[i].startswith("#")):
        i += 1
    pairs = []
    while i + 1 < len(lines):
        if lines[i].startswith("#"):
            i += 1
            continue
        pairs.append((lines[i], lines[i + 1]))
        i += 2
    return pairs


def affected(base_pairs):
    """本体の訳に WORDS のどれかを含む名前の一覧。"""
    return [k for k, v in base_pairs if any(w in v for w in WORDS)]


def check(base_pairs, ja_pairs, en_pairs):
    """問題の文の一覧。空なら漏れなし。"""
    problems = []
    for label, pairs in (("ja.tab", ja_pairs), ("en.tab", en_pairs)):
        seen = set()
        for k, _ in pairs:
            if k in seen:
                problems.append(f"{label} に同じ名前が 2 回ある: {k!r}")
            seen.add(k)
    ja, en = dict(ja_pairs), dict(en_pairs)
    for k in affected(base_pairs):
        if k not in ja:
            problems.append(f"ja.tab に無い（本体の訳が「リニア」「マグレブ」「ナロー」）: {k!r}")
        elif any(w in ja[k] for w in WORDS):
            problems.append(f"ja.tab の訳にまだ「リニア」「マグレブ」「ナロー」が残る: {k!r} → {ja[k]!r}")
        if k not in en:
            problems.append(f"en.tab に無い: {k!r}")
    return problems


def read_base(path):
    if path:
        with open(path, encoding="utf-8") as f:
            return f.read()
    r = subprocess.run(["gh", "api", "-H", "Accept: application/vnd.github.raw", BASE_URL], capture_output=True, timeout=120)
    if r.returncode != 0:
        raise ValueError("gh で本体の ja.tab を読めない: " + r.stderr.decode(errors="replace").strip())
    return r.stdout.decode("utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", action="append", help="本体の ja.tab（省くと gh で OTRP-KUTAv6 から読む。何度でも渡せる）")
    args = ap.parse_args(argv)
    base = [p for path in (args.base or [None]) for p in read_pairs(read_base(path))]
    ja = read_pairs(open(os.path.join(ROOT, "text", "ja.tab"), encoding="utf-8").read())
    en = read_pairs(open(os.path.join(ROOT, "text", "en.tab"), encoding="utf-8").read())
    problems = check(base, ja, en)
    if len(affected(base)) < MIN_AFFECTED:
        problems.append(f"対象が {len(affected(base))} 個しか無い（{MIN_AFFECTED} 個以上のはず）。本体の ja.tab を読み違えている")
    for p in problems:
        print(p)
    print(f"本体の訳 {len(base)} 個のうち対象 {len(affected(base))} 個、問題 {len(problems)} 件")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
