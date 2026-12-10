"""#431: モノレールのトンネルの口 4 方向を温暖・雪、等倍・2 倍で撮る。使い方（リポジトリの直下、tools/build.py の後）: python -X utf8 docs/records/2026-12-10_portal-dots-screens/shoot_portal_dots.py <検証環境> <出力> <ポート>。MIT License。"""
import os
import sys

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
sys.path.insert(0, "tools")
import lib421  # noqa: E402
from lib421 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
M, MT = "pak256_monorail_track", "pak256_monorail_track_tunnel"
extra = paks("monorail.pak256_monorail_track", "monorail.pak256_monorail_track_tunnel", "rail.pak256_rail",
             "road.pak256_road_inter", "road.pak256_road_city")

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    for dx in (0, SNOW):
        ox, oy = 100 + dx, 140
        s.grid(ox + 10, ox + 15, oy - 2, oy + 3, times=2)
        s.way(M, ox, oy, ox + 9, oy)
        s.sq(f'return command_x(tool_build_tunnel).work(player_x(0), coord3d({ox + 9},{oy},0), "{MT}")')
        s.way(M, ox + 15, oy, ox + 26, oy)
        ox, oy = 100 + dx, 160
        s.grid(ox - 2, ox + 3, oy + 10, oy + 15, times=2)
        s.way(M, ox, oy, ox, oy + 9)
        s.sq(f'return command_x(tool_build_tunnel).work(player_x(0), coord3d({ox},{oy + 9},0), "{MT}")')
        s.way(M, ox, oy + 15, ox, oy + 26)
    for tag, x, y in (("x_low", 109, 140), ("x_high", 115, 140), ("y_low", 100, 169), ("y_high", 100, 175)):
        for climate, dx in (("warm", 0), ("snow", SNOW)):
            for zoom, suf in ((3, ""), (0, "_2x")):
                s.shoot(f"{tag}_{climate}{suf}", x + dx, y, zoom)
    print("done")
