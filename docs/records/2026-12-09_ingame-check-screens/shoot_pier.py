"""自前の高架（線路・道路）を、橋脚（pak256_rail_pier・pak256_road_pier）を先に敷いてから重ねて、直線・南北・斜め・坂を温暖と雪で撮る（#421）。MIT License。

高架の柱は別の物で、先に地上へ敷いた柱の上に高架を敷く（docs/records/2026-12-04_rail-set.md の「高架の柱の種類の試し」）。
使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-09_ingame-check-screens/shoot_pier.py <検証環境> <出力のフォルダ> <ポート>
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
import lib421  # noqa: E402
from lib421 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
extra = paks("rail.pak256_rail", "rail.pak256_rail_elev", "rail.pak256_rail_pier",
             "road.pak256_road_city", "road.pak256_road_elev", "road.pak256_road_pier")
KINDS = (("rail", "pak256_rail_pier", "pak256_rail_elev", 0), ("road", "pak256_road_pier", "pak256_road_elev", 60))

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)

    def both_ways(pier, elev, x1, y1, x2, y2, dx, dy):
        s.way(pier, x1 + dx, y1 + dy, x2 + dx, y2 + dy)
        s.way(elev, x1 + dx, y1 + dy, x2 + dx, y2 + dy)

    for dx in (0, SNOW):
        for kind, pier, elev, dy in KINDS:
            both_ways(pier, elev, 40, 40, 58, 40, dx, dy)          # 東西の直線
            both_ways(pier, elev, 70, 32, 70, 50, dx, dy)          # 南北の直線
            both_ways(pier, elev, 46, 60, 52, 66, dx, dy)          # 斜め（先に敷く）
            both_ways(pier, elev, 40, 60, 46, 60, dx, dy)
            s.grid(88 + dx, 90 + dx, 37 + dy, 44 + dy)             # 尾根をまたぐ坂
            both_ways(pier, elev, 80, 40, 98, 40, dx, dy)
            for x, y in ((49, 40), (70, 41), (49, 63), (89, 40)):
                print(kind, dx, (x, y + dy), "pier:", s.ways_at(x + dx, y + dy, "wt_monorail"),
                      "elev:", s.ways_at(x + dx, y + dy, "wt_rail" if kind == "rail" else "wt_road"))
    time.sleep(2)
    for kind, pier, elev, dy in KINDS:
        for tag, x, y, two in (("ew", 49, 40, True), ("ns", 70, 41, False), ("diag", 49, 63, False), ("slope", 89, 40, True)):
            s.both(f"pier_{kind}_{tag}", x, y + dy, zooms=((3, ""), (0, "_2x")) if two else ((3, ""),))
    print("done")
