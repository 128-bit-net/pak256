"""自前の道路・線路・運河の地上の坂（1 段・2 段）を、温暖と雪で撮る（#421）。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-09_ingame-check-screens/shoot_slope.py <検証環境> <出力のフォルダ> <ポート>
坂は set_slope の all_up_slope を 3 升（1 段）、または 2 回（2 段）重ねて作る。道・線は坂をまたいで東西に敷く。
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
import lib421  # noqa: E402
from lib421 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
C, I, R, CAN = "pak256_road_city", "pak256_road_inter", "pak256_rail", "pak256_canal"
extra = paks("road.pak256_road_city", "road.pak256_road_inter", "rail.pak256_rail", "canal.pak256_canal")

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    rows = {}
    for dx in (0, SNOW):
        y = 40
        for tag, way, steps in (("road1", C, 1), ("road2", C, 2), ("inter1", I, 1), ("inter2", I, 2),
                                ("rail1", R, 1), ("rail2", R, 2), ("canal1", CAN, 1), ("canal2", CAN, 2)):
            for x in range(112, 115):
                for z in range(steps):
                    s.sq(f"return command_x.set_slope(player_x(0), coord3d({x + dx},{y},{z}), slope.all_up_slope)", quiet=True)
            s.way(way, 104 + dx, y, 122 + dx, y)
            rows[tag] = y
            print(tag, dx, "道", s.ways_at(113 + dx, y, "wt_water" if way == CAN else "wt_road" if way != R else "wt_rail"))
            y += 10
    time.sleep(2)
    for tag, y in rows.items():
        s.both(f"slope_{tag}", 113, y, zooms=((3, ""),))
    print("done")
