"""#435: 橋脚の頭の梁を温暖と雪で撮る。リポジトリの直下で流す。
使い方: python -X utf8 435-shoot.py <検証環境> <出力> <ポート> <pak_infra のフォルダ> <road|both>
"""
import os
import sys
import time

env, out, port, infra, what = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5]
os.environ["INFRA_DIR"] = infra
sys.path.insert(0, os.path.abspath("docs/records/2026-12-10_rail-rest-screens"))
sys.path.insert(0, os.path.abspath("tools"))
from lib371 import SNOW, Shoot, game, paks  # noqa: E402

names = ["road.pak256_road_elev", "road.pak256_road_pier", "road.pak256_road_bridge"]
if what == "both":
    names += ["rail.pak256_rail", "rail.pak256_rail_elev", "rail.pak256_rail_pier"]
SETS = [("road", "pak256_road_pier", "pak256_road_elev", 0, "wt_road")]
if what == "both":
    SETS.append(("rail", "pak256_rail_pier", "pak256_rail_elev", 90, "wt_rail"))

with game.Game(env, "flat_512_left_v64", port, extra_paks=paks(*names), drive="right",
               simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    for tag, pier, elev, oy, wt in SETS:
        for dx in (0, SNOW):
            for x1, y1, x2, y2 in ((40, 40, 58, 40), (70, 32, 70, 50)):   # 高架を重ねる直線（東西・南北）
                s.way(pier, x1 + dx, y1 + oy, x2 + dx, y2 + oy)
                s.way(elev, x1 + dx, y1 + oy, x2 + dx, y2 + oy)
            for x1, y1, x2, y2 in ((40, 80, 58, 80), (92, 32, 92, 50)):   # 柱だけ（東西・南北）
                s.way(pier, x1 + dx, y1 + oy, x2 + dx, y2 + oy)
            print(tag, dx, "elev pier:", s.ways_at(49 + dx, 40 + oy, "wt_monorail"), "elev:", s.ways_at(49 + dx, 40 + oy, wt),
                  "only:", s.ways_at(49 + dx, 80 + oy, "wt_monorail"))
    time.sleep(2)
    for tag, pier, elev, oy, wt in SETS:
        for name, x, y in (("elev_ew", 49, 40), ("elev_ns", 70, 41), ("elev_end", 58, 40),
                           ("only_ew", 49, 80), ("only_ns", 92, 41)):
            s.both(f"{tag}_{name}", x, y + oy, zooms=((3, ""), (0, "_2x")))
    print("done")
