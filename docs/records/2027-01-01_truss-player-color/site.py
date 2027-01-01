"""サイトの画像 site/public/spec/bridge-trestle.jpg: 深い谷に並べて架けた鉄道橋（トレッスル）と気動車。
リポジトリの直下で、先に tools/build.py を流してから: python -X utf8 docs/records/2027-01-01_truss-player-color/site.py <検証環境> <ポート> <出力.png> """
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
with Game(env, "flat_1024_left_3", port, drive="right", simuconf_extra=["show_names = 0"]) as g:
    print(g.sq('local p = player_x(1); for (local x = 68; x <= 70; x++) for (local y = 92; y <= 120; y++) '
               'for (local i = 0; i < 3; i++) command_x.grid_lower(p, coord3d(x, y, -i)); return "ok"', player_nr=1))
    for y, cars in ((100, ["pak256_railcar"]), (106, ["pak256_railcar", "pak256_railcar_trailer"])):
        print(g.sq(f'''
local pl = player_x(0); local way = way_desc_x("pak256_rail");
command_x.build_way(pl, coord3d(52,{y},0), coord3d(60,{y},0), way, true);
command_x.build_way(pl, coord3d(80,{y},0), coord3d(88,{y},0), way, true);
command_x.build_way(pl, coord3d(56,{y},0), coord3d(56,{y+1},0), way, true);
local err = command_x.build_bridge(pl, coord3d(60,{y},0), coord3d(80,{y},0), bridge_desc_x("pak256_rail_bridge_trestle"));
command_x.build_depot(pl, coord3d(56,{y+1},0), building_desc_x("pak256_rail_depot"));
local d = depot_x(56, {y+1}, 0);
local pick = function(n) {{ foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) if (v.get_name() == n) return v; return null; }};
d.append_vehicle(pl, convoy_x(0), pick("{cars[0]}"));
local l = d.get_convoy_list(); local c = l[l.len() - 1];
foreach (n in {cars[1:]!r}.len() > 0 ? {cars[1:]!r} : []) d.append_vehicle(pl, c, pick(n));
c.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(coord3d(53,{y},0), 0, 0), schedule_entry_x(coord3d(87,{y},0), 0, 0)]));
d.start_convoy(pl, c); return "" + err;'''.replace("'", '"')), flush=True)
    g.wait_month(6)
    g.settle(15)
    g.sq("debug.set_game_speed(1); return 1")
    # 2 本とも橋の上にいる時に撮る
    for _ in range(200):
        xs = [int(v) for v in g.sq('local s = ""; foreach (c in world.get_convoy_list()) s += c.get_pos().x + " "; return s').split()]
        if len(xs) == 2 and all(66 <= v <= 76 for v in xs):
            break
        time.sleep(0.5)
    print("convoys", xs, flush=True)
    g.sq("debug.set_game_speed(0); return 1")
    g.capture_at(out, 71, 103, 3)
