"""#1697 石畳の曲がりの追加の場面。使い方（リポジトリの直下）: python curves1697.py <検証環境> <pak> <出力先> <ポート>"""
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game

env, pak, out, port = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
os.makedirs(out, exist_ok=True)
Y = 340
W = "pak256_road_cobble"


def build(g, x0, z):
    log = []
    way = lambda a, b, c, d, n=W, p=0: log.append(g.sq(
        'return "" + command_x(tool_build_way).work(player_x(%d), coord3d(%d,%d,%d), coord3d(%d,%d,%d), "%s")'
        % (p, a, b, z, c, d, z, n)))
    stop = lambda x, y, n: log.append(g.station(x, y, n, z=z))
    # A: 歩道つきの街の石畳の輪（曲がり 4 向き）
    for a, b, c, d in ((0, 0, 4, 0), (4, 0, 4, 4), (4, 4, 0, 4), (0, 4, 0, 0)):
        log.append(g.city_road(x0 + a, Y + b, x0 + c, Y + d, z=z))
    for a, b, c, d in ((0, 0, 4, 0), (4, 0, 4, 4), (4, 4, 0, 4), (0, 4, 0, 0)):
        way(x0 + a, Y + b, x0 + c, Y + d, W, 1)  # 歩道を残して石畳に敷き替える
    # B: 路面軌道を重ねた石畳の輪と、車庫への枝。停留所 2 つ
    bx = x0 + 10
    for a, b, c, d in ((0, 0, 4, 0), (4, 0, 4, 4), (4, 4, 0, 4), (0, 4, 0, 0)):
        way(bx + a, Y + b, bx + c, Y + d)
    for a, b, c, d in ((0, 0, 4, 0), (4, 0, 4, 4), (4, 4, 0, 4), (0, 4, 0, 0)):
        way(bx + a, Y + b, bx + c, Y + d, "pak256_tram_track_cobble")
    way(bx + 2, Y + 4, bx + 2, Y + 6)
    stop(bx + 2, Y, "pak256_bus_stop")
    stop(bx + 4, Y + 2, "pak256_bus_stop")
    # C: 曲がりの隣に停留所と踏切
    cx = x0 + 20
    way(cx, Y + 2, cx + 4, Y + 2)
    way(cx + 4, Y + 2, cx + 4, Y - 2)
    way(cx + 3, Y + 1, cx + 3, Y + 3, "pak256_rail")  # 踏切（曲がりの隣の升）
    stop(cx + 4, Y + 1, "pak256_bus_stop")  # 曲がりの隣の停留所
    way(cx, Y + 6, cx + 4, Y + 6)
    way(cx, Y + 6, cx, Y + 9)
    way(cx - 1, Y + 7, cx + 1, Y + 7, "pak256_rail")
    stop(cx + 1, Y + 6, "pak256_bus_stop")
    return log


def run_vehicles(g, x0, z, name):
    bx = x0 + 10
    code = '''local pl = player_x(0);
local desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "pak256_road_depot") desc = d;
local r = command_x.build_depot(pl, coord3d(%(dx)d, %(dy)d, %(z)d), desc);
if (r != null && r != "Tile not empty.") return "depot " + r;
local depot = depot_x(%(dx)d, %(dy)d, %(z)d);
local v = null;
foreach (d in vehicle_desc_x.get_available_vehicles(wt_road)) if (d.get_name() == "%(name)s") v = d;
if (v == null) return "no vehicle";
depot.append_vehicle(pl, convoy_x(0), v);
local list = depot.get_convoy_list();
local cnv = list[list.len() - 1];
cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(coord3d(%(s1x)d, %(s1y)d, %(z)d), 0, 0), schedule_entry_x(coord3d(%(s2x)d, %(s2y)d, %(z)d), 0, 0)]));
depot.start_convoy(pl, cnv);
gui.close_all_windows();
return "ok";''' % dict(dx=bx + 2, dy=Y + 6, z=z, name=name, s1x=bx + 2, s1y=Y, s2x=bx + 4, s2y=Y + 2)
    return g.sq(code)


def wait_curve(g, x0, shots, tag):
    bx = x0 + 10
    corners = {(bx, Y), (bx + 4, Y), (bx + 4, Y + 4), (bx, Y + 4)}
    cond = " || ".join("(p.x == %d && p.y == %d)" % c for c in sorted(corners))
    seen = set()
    end = time.time() + 150
    g.sq("debug.set_game_speed(1); return 1")
    while len(seen) < shots and time.time() < end:
        res = g.sq('foreach (c in world.get_convoy_list()) { local p = c.get_pos(); if (%s) { return p.x + "," + p.y } } return ""' % cond)
        if res and "," in res and res not in seen:
            seen.add(res)
            x, y = (int(v) for v in res.split(","))
            g.capture_at(f"{out}/{tag}_{len(seen)}_x2.png", x, y, 0)
        time.sleep(0.15)
    g.sq("debug.set_game_speed(1); return 1")
    return seen


with Game(env, "flat_1024_left_3", port, simuconf_extra=["show_names = 0"], drive="right", pak_dir=pak) as g:
    for sx, z, season in ((0, 0, "summer"), (512, 8, "snow")):
        x0 = 60 + sx
        print(season, build(g, x0, z))
        g.settle(3)
        for name, cx, cy, zoom in (("city_x1", x0 + 2, Y + 2, 3), ("city_x2", x0 + 3, Y + 3, 0), ("city_half", x0 + 12, Y + 3, 6),
                                   ("tram_x1", x0 + 12, Y + 2, 3), ("tram_x2", x0 + 13, Y + 3, 0),
                                   ("adj_x1", x0 + 22, Y + 2, 3), ("adj_x2", x0 + 24, Y + 2, 0), ("adj2_x1", x0 + 22, Y + 7, 3)):
            g.capture_at(f"{out}/{season}_{name}.png", cx, cy, zoom)
    for name in ("pak256_bus", "pak256_horse_omnibus"):
        x0 = 60
        print(name, run_vehicles(g, x0, 0, name))
        print(name, wait_curve(g, x0, 3, f"run_{name}"))
        g.sq('local pl = player_x(0); foreach (c in world.get_convoy_list()) c.destroy(pl); return 1')
    g.check_fatal()
