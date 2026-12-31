"""街を 4 つ足して「産業を増やす」を目安の 32 まで押し、産業の数を数える（#1608）。MIT License。

    python -X utf8 docs/records/2026-12-31_food-chain-balance/industry_count.py --env <検証環境> --port 47843 --runs 6

#1603 の数え方と同じく、4 回続けて増えなければ「止まった」とする。地図は flat_512_left_v64。
"""
import argparse
import collections
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import game  # noqa: E402

TARGET = 32
CITIES = ((128, 128), (384, 128), (128, 384), (384, 384))


def increase_button(menuconf):
    """toolbar[0][1] を「産業を増やす」(simple_tool[3]) のボタンにする（作業フォルダの写しだけ）。"""
    with open(menuconf, "rb") as f:
        data = f.read()
    data, n = re.subn(rb"(?m)^toolbar\[0\]\[1\][^\r\n]*", b"toolbar[0][1]=simple_tool[3]", data)
    assert n == 1
    data = re.sub(rb"(?m)^simple_tool\[3\][^\r\n]*\r?\n", b"", data) + b"\nsimple_tool[3] = 2,\n"
    with open(menuconf, "wb") as f:
        f.write(data)


game.add_step_year_button = increase_button

NAMES = ('local s = ""; foreach (f in factory_list_x()) s += f.get_name() + ","; return s')


def count(g):
    return [n for n in g.sq(NAMES, timeout=60).split(",") if n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", required=True)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--pak", help="build/pak の代わりに使う pak のフォルダ")
    args = ap.parse_args()
    for run in range(args.runs):
        with game.Game(args.env, "flat_512_left_v64", args.port, step_year=True, pak_dir=args.pak) as g:
            for x, y in CITIES:
                g.sq(f"return command_x(tool_add_city).work(player_x(1), coord3d({x},{y},0))", player_nr=1, timeout=60)
            names, stuck = count(g), 0
            while len(names) < TARGET and stuck < 4:
                g.sq(f"gui.click({game.STEP_YEAR_POS[0]}, {game.STEP_YEAR_POS[1]}); return 1")
                time.sleep(1.5)
                now = count(g)
                stuck = stuck + 1 if len(now) == len(names) else 0
                names = now
            kinds = collections.Counter(n for n in names)
            print(f"[count] run={run} total={len(names)} stopped={stuck >= 4}", dict(sorted(kinds.items())), flush=True)


if __name__ == "__main__":
    main()
