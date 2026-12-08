"""高架のモノレールの雪の絵・坂の上・車両の走行を撮る（#333）。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-08_monorail-gate-screens/shoot_run.py <検証環境> <出力のフォルダ> <ポート>
"""
import sys
import time

sys.path.insert(0, "tools")
import game  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
W, G = "pak256_monorail_track_elev", "pak256_monorail_track"
extra = [f"build/pak_infra/monorail.{n}.pak" for n in (W, G, "pak256_monorail_depot")]

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right") as g:
    def sq(code):
        print(code[:150], "->", g.sq(code))

    def way(name, x1, y1, x2, y2, z=0):
        print("way", name, (x1, y1, x2, y2, z), repr(g.road(x1, y1, x2, y2, way=name, z=z)))

    def raise2(x, y):
        for z in (0, 1):
            sq(f"return command_x.set_slope(player_x(0), coord3d({x},{y},{z}), slope.all_up_slope)")

    # 雪の側（x が大きい側）: 直線と曲がり
    way(W, 410, 100, 424, 100)
    way(W, 424, 100, 424, 108)

    # 線の向きの坂: 線をまたぐ 1 段の尾根（格子の点を上げた形）
    sq("for (local x = 88; x <= 90; x++) for (local y = 117; y <= 124; y++) command_x.grid_raise(player_x(0), coord3d(x, y, 0)); return 1")
    way(W, 80, 120, 98, 120)
    for x in range(86, 93):
        sq(f"local r = \"\"; for (local z = 0; z <= 6; z++) {{ local t = tile_x({x},120,z); if (t.is_valid() && t.has_way(wt_monorail)) r += z + \" \" }} return \"x={x} way z=\" + r")

    # 走行: 高架の西の端に車庫、台地の地上の線へ往復
    for x in range(101, 111):
        raise2(x, 140)
    way(W, 80, 140, 100, 140)
    way(G, 100, 140, 110, 140, z=2)
    sq("""local pl = player_x(0); local dp = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "pak256_monorail_depot") dp = d;
local car = null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_monorail)) if (v.get_name() == "pak256_monorail") car = v;
local e = "";
foreach (x0 in [82, 106]) for (local i = 0; i < 3; i++) { local r = command_x(tool_build_station).work(pl, coord3d(x0 + i, 140, 2), "pak256_monorail_station"); if (r != null) e += r }
local r = command_x.build_depot(pl, coord3d(80, 140, 2), dp); if (r != null) e += r;
local depot = depot_x(80, 140, 2);
depot.append_vehicle(pl, convoy_x(0), car);
local list = depot.get_convoy_list(); local cnv = list[list.len() - 1];
depot.append_vehicle(pl, cnv, car);
cnv.change_schedule(pl, schedule_x(wt_monorail, [schedule_entry_x(coord3d(83, 140, 2), 0, 0), schedule_entry_x(coord3d(107, 140, 2), 0, 0)]));
depot.start_convoy(pl, cnv);
return "run " + e""")
    time.sleep(2)
    for name, x, y in (("snow", 417, 100), ("snow_curve", 423, 101), ("ramp", 89, 120)):
        for suffix, zoom in (("", 3), ("_2x", 0)):
            g.jump(x, y, zoom)
            time.sleep(1)
            g.capture(f"{out}/{name}{suffix}.png")
    g.jump(98, 140, 3)
    for i in range(24):
        time.sleep(2)
        g.capture(f"{out}/run_{i:02}.png")
