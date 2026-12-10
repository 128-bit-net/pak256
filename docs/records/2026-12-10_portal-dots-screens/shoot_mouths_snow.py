"""#431: 本当の雪の口（丘も雪の気候）と、外の道が違う・無い口を撮る。
MIT License。

使い方（リポジトリの直下）: python -X utf8 docs/records/2026-12-10_portal-dots-screens/shoot_mouths_snow.py <環境> <出力> <ポート> <口の pak のフォルダ か "build">"""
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

    def mouth(way, tun, ox, oy, outway):
        s.grid(ox + 10, ox + 15, oy - 2, oy + 3, times=2)
        s.way(way, ox, oy, ox + 9, oy)
        s.sq(f'return command_x(tool_build_tunnel).work(player_x(0), coord3d({ox + 9},{oy},0), "{tun}")')
        if outway:
            s.way(outway, ox + 15, oy, ox + 26, oy)

    for kind, way, tun, base in KINDS:
        ox, oy = 100 + SNOW, base
        mouth(way, tun, ox, oy, way)
        print(g.climate(ox + 8, oy - 4, ox + 18, oy + 4, "arctic"), flush=True)
    mouth("pak256_road_inter", "pak256_road_tunnel", 100, 320, "pak256_road_city")
    mouth("pak256_monorail_track", "pak256_monorail_track_tunnel", 100, 340, None)
    mouth("pak256_rail", "pak256_rail_tunnel", 100, 360, None)
    for zoom in (3, 0, 1, 2):
        for kind, way, tun, base in KINDS:
            s.shoot(f"{kind}_realsnow_z{zoom}", 115 + SNOW, base, zoom, wait=0.7)
        for kind, y in (("roadcity", 320), ("mononoway", 340), ("railnoway", 360)):
            s.shoot(f"{kind}_warm_z{zoom}", 115, y, zoom, wait=0.7)
    print("done")
