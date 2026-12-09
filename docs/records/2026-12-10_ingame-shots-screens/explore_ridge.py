"""2 段の尾根をまたぐ高架（線路・道路）を敷けるかの探り（#426）。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-10_ingame-shots-screens/explore_ridge.py <検証環境> <出力のフォルダ> <ポート> <段数>
橋脚を先に敷き、高架を重ねる。敷いた後に z=0〜9 の升の道を列挙する。
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
import lib421  # noqa: E402
from lib421 import Shoot, game, paks  # noqa: E402

env, out, port, steps = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
extra = paks("rail.pak256_rail", "rail.pak256_rail_elev", "rail.pak256_rail_pier",
             "road.pak256_road_city", "road.pak256_road_elev", "road.pak256_road_pier")

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    for kind, pier, elev, y, wt in (("rail", "pak256_rail_pier", "pak256_rail_elev", 40, "wt_rail"),
                                    ("road", "pak256_road_pier", "pak256_road_elev", 60, "wt_road")):
        s.grid(88, 90, y - 3, y + 4, times=steps)
        for x in range(80, 99):
            print(x, "ground z:", s.sq(f"return square_x({x},{y}).get_ground_tile().z", quiet=True))
        s.way(pier, 80, y, 98, y)
        s.way(elev, 80, y, 98, y)
        for x in range(80, 99):
            print(kind, x, "pier:", s.ways_at(x, y, "wt_monorail"), "| elev:", s.ways_at(x, y, wt))
    time.sleep(2)
    s.shoot("ridge_rail", 89, 40)
    s.shoot("ridge_road", 89, 60)
    print("done")
