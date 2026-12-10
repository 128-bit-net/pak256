"""車庫（道路・線路・モノレール・路面軌道・運河）の 4 向きを、温暖と雪で撮る（#426。#410・#333 の 15 の残り）。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-10_ingame-shots-screens/shoot_depot.py <検証環境> <出力のフォルダ> <ポート>
車庫の戸口は、つながる道の向き（南・東は手前、北・西は奥）。道を先に敷いて、行き止まりの升に車庫を置く。
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-10_ingame-shots-screens")
from lib426 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
# (名前, 道, 車庫)
KINDS = (("road", "pak256_road_city", "pak256_road_depot"), ("rail", "pak256_rail", "pak256_rail_depot"),
         ("mono", "pak256_monorail_track", "pak256_monorail_depot"), ("tram", "pak256_tram_track", "pak256_tram_depot"),
         ("canal", "pak256_canal", "pak256_canal_depot"))
# 戸口の向き（道が伸びる向き）。車庫の升から道の向こう端への (dx, dy)
EXITS = (("s", 0, 3), ("e", 3, 0), ("n", 0, -3), ("w", -3, 0))
extra = paks("road.pak256_road_city", "road.pak256_road_depot", "rail.pak256_rail", "rail.pak256_rail_depot",
             "monorail.pak256_monorail_track", "monorail.pak256_monorail_depot", "tram.pak256_tram_track",
             "tram.pak256_tram_depot", "canal.pak256_canal", "canal.pak256_canal_depot")

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    for dx0 in (0, SNOW):
        for k, (name, way, depot) in enumerate(KINDS):
            y = 40 + 12 * k
            for i, (tag, ex, ey) in enumerate(EXITS):
                x = 60 + 8 * i + dx0
                s.way(way, x, y, x + ex, y + ey)
                r = s.sq(f'local d = null; foreach (b in building_desc_x.get_building_list(building_desc_x.depot)) '
                         f'if (b.get_name() == "{depot}") d = b; if (d == null) return "no desc"; '
                         f'return command_x.build_depot(player_x(0), coord3d({x},{y},0), d)', quiet=True)
                built = s.sq(f'return tile_x({x},{y},0).find_object(mo_depot_{"water" if name == "canal" else name if name != "mono" else "monorail"}) != null', quiet=True)
                print(name, tag, dx0, "->", repr(r), "built=", built, flush=True)
    time.sleep(2)
    for k, (name, way, depot) in enumerate(KINDS):
        y = 40 + 12 * k
        # 4 向きを 1 枚に収めるのは無理なので、向きごとに撮る
        for i, (tag, ex, ey) in enumerate(EXITS):
            s.both(f"depot_{name}_{tag}", 60 + 8 * i, y, zooms=((3, ""), (0, "_2x")))
    print("done")
