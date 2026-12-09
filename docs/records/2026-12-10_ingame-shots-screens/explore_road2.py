"""高架の道路を 1 升ずつ（z を指定して）敷いたら尾根をまたげるかの探り（#426）。MIT License。

使い方: python -X utf8 docs/records/2026-12-10_ingame-shots-screens/explore_road2.py <検証環境> <出力のフォルダ> <ポート>
行 A: 1 升ずつ、始点の z を地面の高さにして敷く（z を +2 にすると何も敷かれない）。行 B: 同じ（橋脚を先に敷く）。行 C: 橋脚だけを敷き、その上に高架を 3 升ずつ。
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
import lib421  # noqa: E402
from lib421 import Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
extra = paks("rail.pak256_rail", "road.pak256_road_city", "road.pak256_road_elev", "road.pak256_road_pier")
PIER, ELEV = "pak256_road_pier", "pak256_road_elev"


def found(s, y):
    got = []
    for x in range(80, 99):
        t = s.ways_at(x, y, "wt_road")
        if t:
            got.append(f"{x}:{t.strip()}")
    return " ".join(got)


with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    for tag, y, pier, size in (("A_tile", 40, False, 1), ("B_tile_pier", 50, True, 1), ("C_three_pier", 60, True, 3)):
        s.grid(88, 90, y - 3, y + 4, times=1)
        if pier:
            s.way(PIER, 80, y, 98, y)
        x = 80
        while x < 98:
            e = min(x + size, 98)
            gz = int(s.sq(f"return square_x({x},{y}).get_ground_tile().z", quiet=True))
            r = s.sq(f"return command_x(tool_build_way).work(player_x(0), coord3d({x},{y},{gz}), coord3d({e},{y},{gz}), \"{ELEV}\")", quiet=True)
            print(tag, x, "->", e, "gz", gz, repr(r), flush=True)
            x = e
        print(tag, "=>", found(s, y), flush=True)
    time.sleep(2)
    for tag, y in (("A_tile", 40), ("B_tile_pier", 50), ("C_three_pier", 60)):
        s.shoot(tag, 89, y)
    print("done")
