"""#1697 の場面。使い方（リポジトリの直下）: ENV1697=<検証環境> python -X utf8 scene1697.py <出力先> [curve stop trestle narrow]"""
import os, sys, time
sys.path.insert(0, "tools")
from game import Game

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
what = sys.argv[2:] or ["curve", "stop", "trestle"]
PORT = int(os.environ.get("PORT1697", "47801"))


def curve(g, x, y, z, way, builder=None):
    """東へ 3 升、南へ 3 升の曲がりと、逆向きの曲がり。"""
    build = lambda a, b, c, d: g.road(a, b, c, d, way, z=z)
    for a, b, c, d in ((x, y, x + 3, y), (x + 3, y, x + 3, y + 3), (x, y + 2, x, y + 5), (x, y + 5, x + 3, y + 5)):
        build(a, b, c, d)


with Game(os.environ["ENV1697"], "flat_1024_left_3", PORT,
          simuconf_extra=["show_names = 0"], drive="right", pak_dir=os.environ.get("PAK1697")) as g:
    if "curve" in what:
        for sx, z in ((0, 0), (512, 8)):
            tag = "snow" if z else "summer"
            for i, way in enumerate(("pak256_road_cobble", "pak256_road_dirt", "pak256_tram_track_cobble", "pak256_road_city")):
                curve(g, 60 + sx + i * 8, 200, z, way)
                for zoom, zn in ((3, "x1"), (0, "x2")):
                    g.capture_at(f"{out}/curve_{way.replace('pak256_','')}_{tag}_{zn}.png", 63 + sx + i * 8, 200, zoom)
    if "stop" in what:
        stops = ("pak256_bus_stop", "pak256_truck_stop")
        for sx, z in ((0, 0), (512, 8)):
            tag = "snow" if z else "summer"
            for i, way in enumerate(("pak256_road_dirt", "pak256_road_cobble", "pak256_road_city")):
                y = 240 + i * 8
                x = 60 + sx
                if way == "pak256_road_city":
                    g.city_road(x, y, x + 11, y, way, z=z)
                else:
                    g.road(x, y, x + 11, y, way, z=z)
                for k, st in enumerate(stops):
                    print(st, g.station(x + 2 + k * 3, y, st, z=z))
                g.wait_built()
                g.capture_at(f"{out}/stop_{way.replace('pak256_road_','')}_{tag}_x1.png", x + 5, y, 3)
    for narrow, y in ((False, 100), (True, 140)):
        if ("narrow" if narrow else "trestle") not in what:
            continue
        x = 60
        pre = "pak256_narrow_rail" if narrow else "pak256_rail"
        print(g.sq(f'local p = player_x(1); for (local x = 68; x <= 70; x++) for (local y = {y-5}; y <= {y+6}; y++) '
                   'for (local i = 0; i < 3; i++) command_x.grid_lower(p, coord3d(x, y, -i)); return ""', player_nr=1))
        for a, b in (((x, y), (x + 4, y)), ((x + 16, y), (x + 20, y))):
            print(g.sq(f'return "" + command_x.build_way(player_x(0), coord3d({a[0]},{a[1]},0), coord3d({b[0]},{b[1]},0), way_desc_x("{pre}_elev"), true)'))
        print(g.sq(f'return "" + command_x.build_bridge(player_x(0), coord3d({x+4},{y},2), coord3d({x+16},{y},2), bridge_desc_x("{pre}_bridge_trestle"))'))
        g.wait_month(6)
        g.settle(20)
        nm = "narrow" if narrow else "std"
        g.capture_at(f"{out}/trestle_{nm}_summer_x1.png", 70, y + 1, 3)
        g.capture_at(f"{out}/trestle_{nm}_summer_x2.png", 66, y, 0)
    g.check_fatal()
