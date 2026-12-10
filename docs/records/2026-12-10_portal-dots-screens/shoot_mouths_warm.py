"""#431: モノレール・線路・道路の口（手前を向く 2 つ）を温暖・雪、拡大 0〜3 で撮る。
MIT License。

使い方（リポジトリの直下）: python -X utf8 docs/records/2026-12-10_portal-dots-screens/shoot_mouths_warm.py <環境> <出力> <ポート> <口の pak のフォルダ か "build">"""
import glob
import sys

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
sys.path.insert(0, "tools")
import lib421  # noqa: E402
from lib421 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port, src = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
KINDS = (("monorail", "pak256_monorail_track", "pak256_monorail_track_tunnel", 140),
         ("rail", "pak256_rail", "pak256_rail_tunnel", 200),
         ("road", "pak256_road_inter", "pak256_road_tunnel", 260))
tunnels = paks("monorail.pak256_monorail_track_tunnel", "rail.pak256_rail_tunnel", "road.pak256_road_tunnel") \
    if src == "build" else sorted(glob.glob(src + "/*.pak"))
extra = tunnels + paks("monorail.pak256_monorail_track", "rail.pak256_rail", "road.pak256_road_inter", "road.pak256_road_city")

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    for kind, way, tun, base in KINDS:
        for dx in (0, SNOW):
            ox, oy = 100 + dx, base
            s.grid(ox + 10, ox + 15, oy - 2, oy + 3, times=2)
            s.way(way, ox, oy, ox + 9, oy)
            s.sq(f'return command_x(tool_build_tunnel).work(player_x(0), coord3d({ox + 9},{oy},0), "{tun}")')
            s.way(way, ox + 15, oy, ox + 26, oy)
            ox, oy = 100 + dx, base + 20
            s.grid(ox - 2, ox + 3, oy + 10, oy + 15, times=2)
            s.way(way, ox, oy, ox, oy + 9)
            s.sq(f'return command_x(tool_build_tunnel).work(player_x(0), coord3d({ox},{oy + 9},0), "{tun}")')
            s.way(way, ox, oy + 15, ox, oy + 26)
    for kind, way, tun, base in KINDS:
        for tag, x, y in (("x", 115, base), ("y", 100, base + 35)):
            for climate, dx in (("warm", 0), ("snow", SNOW)):
                for zoom in (3, 0, 1, 2):
                    s.shoot(f"{kind}_{tag}_{climate}_z{zoom}", x + dx, y, zoom, wait=0.7)
    print("done")
