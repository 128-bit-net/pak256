"""#1697 停留所の前後の場面。使い方（リポジトリの直下）: python stops1697.py <検証環境> <pak のフォルダ> <出力先> <ポート> [night]"""
import os
import sys

sys.path.insert(0, "tools")
from game import Game

env, pak, out, port = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
night = "night" in sys.argv[5:]
os.makedirs(out, exist_ok=True)
WAYS = ("pak256_road_dirt", "pak256_road_cobble", "pak256_road_city")
STOPS = ("pak256_bus_stop", "pak256_bus_stop", "pak256_truck_stop", "pak256_bus_stop_wood", "pak256_truck_stop_brick")
Y = 260


def build(g, x0, z, way):
    road = g.city_road if way == "pak256_road_city" else g.road
    road(x0, Y, x0 + 11, Y, way, z=z)          # 東西の道
    road(x0 + 13, Y - 5, x0 + 13, Y + 6, way, z=z)  # 南北の道
    for k, st in enumerate(STOPS):
        for x, y in ((x0 + 1 + k * 2, Y), (x0 + 13, Y - 4 + k * 2)):
            print(st, x, y, g.station(x, y, st, z=z))
            if k == 1:  # 2 つ目のバス停は向きを手前に変える
                print("rotate", g.sq('return "" + command_x(tool_rotate_building).work(player_x(0), coord3d(%d,%d,%d))' % (x, y, z)))


with Game(env, "flat_1024_left_3", port, simuconf_extra=["show_names = 0"], drive="right", pak_dir=pak, night=night) as g:
    seasons = (("summer", 0, 0),) if night else (("summer", 0, 0), ("snow", 512, 8))
    for season, sx, z in seasons:
        for i, way in enumerate(WAYS):
            build(g, 60 + sx + i * 20, z, way)
        g.wait_built()
    if night:
        g.pause_at_night(60, Y)
    for season, sx, z in seasons:
        for i, way in enumerate(WAYS):
            x0 = 60 + sx + i * 20
            tag = f"{way.split('_')[-1]}_{season}{'_night' if night else ''}"
            for name, cx, cy, zoom in (("ew_x1", x0 + 5, Y, 3), ("ns_x1", x0 + 13, Y, 3), ("ew_x2", x0 + 3, Y, 0), ("half", x0 + 8, Y, 6)):
                g.capture_at(f"{out}/{tag}_{name}.png", cx, cy, zoom)
    g.check_fatal()
