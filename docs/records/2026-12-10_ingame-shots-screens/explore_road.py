"""尾根をまたぐ高架の道路が敷けない理由の探り（#426）。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-10_ingame-shots-screens/explore_road.py <検証環境> <出力のフォルダ> <ポート>
行ごとに条件を変えて高架の道を敷き、z=0〜9 の升の道を数える（1 段・2 段 × 橋脚あり・なし × 逆向き）。
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
import lib421  # noqa: E402
from lib421 import Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
extra = paks("rail.pak256_rail", "road.pak256_road_city", "road.pak256_road_elev", "road.pak256_road_pier")
PIER, ELEV = "pak256_road_pier", "pak256_road_elev"


def count(s, y):
    got = []
    for x in range(80, 99):
        t = s.ways_at(x, y, "wt_road")
        if t:
            got.append(f"{x}:{t.strip()}")
    return " ".join(got)


with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    rows = (("1step_pier", 40, 1, True, False), ("1step_nopier", 50, 1, False, False),
            ("2step_pier", 60, 2, True, False), ("2step_nopier", 70, 2, False, False),
            ("1step_pier_rev", 80, 1, True, True))
    for tag, y, steps, pier, rev in rows:
        s.grid(88, 90, y - 3, y + 4, times=steps)
        if pier:
            s.way(PIER, 80, y, 98, y)
        a, b = (98, 80) if rev else (80, 98)
        s.way(ELEV, a, y, b, y)
        print(tag, "->", count(s, y), flush=True)
    time.sleep(2)
    for tag, y, steps, pier, rev in rows:
        s.shoot(tag, 89, y)
    print("done")
