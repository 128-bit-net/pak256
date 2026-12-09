"""#424: 高架のモノレールの駅（前の駅の絵）を撮る。リポジトリの直下から: python -X utf8 <このファイル> <検証環境> <出力> <ポート>"""
import sys

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
import lib421  # noqa: E402
from lib421 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
ME = "pak256_monorail_track_elev"
extra = paks("monorail.pak256_monorail_track_elev", "road.pak256_road_inter", "road.pak256_road_city")

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    for dx in (0, SNOW):
        s.way(ME, 40 + dx, 100, 56 + dx, 100)
        s.way(ME, 60 + dx, 100, 60 + dx, 112)
    print(s.ways_at(48, 100, "wt_monorail"), s.ways_at(60, 106, "wt_monorail"))
    for dx in (0, SNOW):
        for i in range(3):
            s.sq(f'return command_x(tool_build_station).work(player_x(0), coord3d({46 + i + dx},100,2), "pak256_monorail_station")')
        for i in range(2):
            s.sq(f'return command_x(tool_build_station).work(player_x(0), coord3d({60 + dx},{104 + i},2), "pak256_monorail_station")')
    s.both("stn_ew", 47, 100, zooms=((3, ""), (0, "_2x")))
    s.both("stn_ns", 60, 105, zooms=((3, ""), (0, "_2x")))
    print("done")
