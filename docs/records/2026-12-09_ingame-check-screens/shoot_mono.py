"""自前の運河・モノレール（#333）を、温暖と雪の両方で撮る。船とモノレールの走行も撮る。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-09_ingame-check-screens/shoot_mono.py <検証環境> <出力のフォルダ> <ポート>
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
import lib421  # noqa: E402
from lib421 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
CAN, CD = "pak256_canal", "pak256_canal_depot"
M, ME, MT, RI = "pak256_monorail_track", "pak256_monorail_track_elev", "pak256_monorail_track_tunnel", "pak256_road_inter"
extra = paks("canal.pak256_canal", "canal.pak256_canal_depot", "monorail.pak256_monorail_track",
             "monorail.pak256_monorail_track_elev", "monorail.pak256_monorail_track_tunnel", "monorail.pak256_monorail_depot",
             "road.pak256_road_inter", "road.pak256_road_city", "rail.pak256_rail",
             "crossing.pak256_crossing_road_inter_canal", "crossing.pak256_crossing_road_city_canal")

RUN_SHIP = """local pl = player_x(0); local s = "";
local dd = null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "%(CD)s") dd = d;
local ferry = null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_water)) if (v.get_name() == "pak256_ferry") ferry = v;
if (dd == null || ferry == null) return "no depot/ferry";
local r = command_x(tool_build_way).work(pl, coord3d(%(x0)d, %(y)d, 0), coord3d(%(x1)d, %(y)d, 0), "%(CAN)s"); if (r != null) s += "canal=" + r + " ";
r = command_x(tool_build_way).work(pl, coord3d(%(xm)d, %(y)d, 0), coord3d(%(xm)d, %(y1)d, 0), "%(CAN)s"); if (r != null) s += "branch=" + r + " ";
foreach (x in [%(x0)d + 4, %(x1)d - 5]) for (local i = 0; i < 2; i++) {
  r = command_x(tool_build_station).work(pl, coord3d(x + i, %(y)d, 0), "pak256_canal_wharf"); if (r != null) s += "wharf=" + r + " ";
}
r = command_x.build_depot(pl, coord3d(%(xm)d, %(y1)d, 0), dd); if (r != null) s += "depot=" + r + " ";
local depot = depot_x(%(xm)d, %(y1)d, 0);
depot.append_vehicle(pl, convoy_x(0), ferry);
local list = depot.get_convoy_list(); local cnv = list[list.len() - 1];
cnv.change_schedule(pl, schedule_x(wt_water, [schedule_entry_x(coord3d(%(x0)d + 4, %(y)d, 0), 0, 0), schedule_entry_x(coord3d(%(x1)d - 4, %(y)d, 0), 0, 0)]));
depot.start_convoy(pl, cnv);
return s == "" ? "ok" : s + "failed";"""

RUN_MONO = """local pl = player_x(0); local s = "";
local dd = null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "pak256_monorail_depot") dd = d;
local car = null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_monorail)) if (v.get_name() == "pak256_monorail") car = v;
if (dd == null || car == null) return "no depot/car";
local r;
foreach (x in [%(x0)d + 2, %(x1)d - 4]) for (local i = 0; i < 3; i++) {
  r = command_x(tool_build_station).work(pl, coord3d(x + i, %(y)d, 2), "pak256_monorail_station"); if (r != null) s += "stn=" + r + " ";
}
r = command_x.build_depot(pl, coord3d(%(x0)d, %(y)d, 2), dd); if (r != null) s += "depot=" + r + " ";
local depot = depot_x(%(x0)d, %(y)d, 2);
depot.append_vehicle(pl, convoy_x(0), car); depot.append_vehicle(pl, convoy_x(0), car);
local list = depot.get_convoy_list(); local cnv = list[list.len() - 1];
cnv.change_schedule(pl, schedule_x(wt_monorail, [schedule_entry_x(coord3d(%(x0)d + 3, %(y)d, 2), 0, 0), schedule_entry_x(coord3d(%(x1)d - 3, %(y)d, 2), 0, 0)]));
depot.start_convoy(pl, cnv);
return s == "" ? "ok" : s + "failed";"""

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    for dx in (0, SNOW):
        # 運河: 直線・曲がり・T 字
        s.way(CAN, 40 + dx, 40, 56 + dx, 40)
        s.way(CAN, 56 + dx, 40, 56 + dx, 48)
        s.way(CAN, 64 + dx, 40, 80 + dx, 40)
        s.way(CAN, 72 + dx, 40, 72 + dx, 48)
        # 運河の斜め（行き止まり → 直線 → 斜め）
        s.way(CAN, 88 + dx, 44, 94 + dx, 50)
        s.way(CAN, 82 + dx, 44, 88 + dx, 44)
        # 運河の坂
        s.grid(112 + dx, 114 + dx, 37, 44)
        s.way(CAN, 104 + dx, 40, 122 + dx, 40)
        # 運河と道路の踏切
        s.way(CAN, 40 + dx, 60, 56 + dx, 60)
        s.way(RI, 48 + dx, 54, 48 + dx, 66)
        # モノレール: 地上の直線・曲がり・T 字・斜め
        s.way(M, 40 + dx, 80, 56 + dx, 80)
        s.way(M, 56 + dx, 80, 56 + dx, 88)
        s.way(M, 64 + dx, 80, 80 + dx, 80)
        s.way(M, 72 + dx, 80, 72 + dx, 88)
        s.way(M, 88 + dx, 84, 94 + dx, 90)
        s.way(M, 82 + dx, 84, 88 + dx, 84)
        # 高架: 道路と鉄道の線をまたぐ直線・斜め・坂
        s.way(RI, 48 + dx, 94, 48 + dx, 106)
        s.way(ME, 40 + dx, 100, 56 + dx, 100)
        s.way(ME, 68 + dx, 92, 68 + dx, 110)
        s.way(RI, 62 + dx, 101, 74 + dx, 101)
        s.way(ME, 86 + dx, 100, 92 + dx, 106)
        s.way(ME, 80 + dx, 100, 86 + dx, 100)
        s.grid(108 + dx, 110 + dx, 97, 104)
        s.way(ME, 100 + dx, 100, 118 + dx, 100)
        # 行き止まりの隣で細い門が 2 つ並ぶ・直線と斜めの境（PR 391 の残りの ②③）
        s.way(ME, 40 + dx, 120, 52 + dx, 120)
        s.way(ME, 60 + dx, 120, 66 + dx, 126)
        s.way(ME, 54 + dx, 120, 60 + dx, 120)
        # 台地の際（隠れた脚が崖の左に出る。PR 391 の残りの ①）
        s.grid(88 + dx, 96 + dx, 117, 124, times=2)
        s.way(ME, 80 + dx, 120, 104 + dx, 120)
        # トンネル（東西・南北）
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
    for x, y in ((48, 100), (68, 100), (89, 120), (109, 100), (109, 140), (115, 140), (100, 169), (100, 175)):
        print((x, y), s.ways_at(x, y, "wt_monorail"))
    # 走行の場面（温暖の側だけ。雪の側は静止画）
    s.way(CAN, 140, 200, 164, 200)
    print(s.sq(RUN_SHIP % dict(CD=CD, CAN=CAN, x0=140, x1=164, y=200, y1=201, xm=152), quiet=True))
    # モノレールの走行: 台地の上の地上の線と高架（x=140〜166, y=230）
    for x in range(160, 168):
        for z in (0, 1):
            s.sq(f"return command_x.set_slope(player_x(0), coord3d({x},230,{z}), slope.all_up_slope)", quiet=True)
    s.way(ME, 140, 230, 159, 230)
    s.way(M, 159, 230, 167, 230, z=2)
    print(s.sq(RUN_MONO % dict(x0=140, x1=166, y=230), quiet=True))
    s.sq("debug.set_game_speed(8); return 1", quiet=True)
    time.sleep(2)
    s.sq("debug.set_game_speed(1); return 1", quiet=True)
    for tag, x, y in (("canal_straight", 48, 40), ("canal_curve", 56, 41), ("canal_tee", 72, 41), ("canal_diag", 91, 47),
                      ("canal_slope", 113, 40), ("canal_road_cross", 48, 60),
                      ("mono_straight", 48, 80), ("mono_curve", 56, 81), ("mono_tee", 72, 81), ("mono_diag", 91, 87),
                      ("elev_over_road", 48, 100), ("elev_over_road_ns", 68, 101), ("elev_diag", 89, 103),
                      ("elev_slope", 109, 100), ("elev_deadend", 46, 120), ("elev_diag_join", 60, 120), ("elev_plateau", 92, 120),
                      ("portal_w", 109, 140), ("portal_e", 115, 140), ("portal_n", 100, 169), ("portal_s", 100, 175)):
        s.both(tag, x, y)
    # 走行の撮影（温暖のみ）: 船は運河の中ほど、モノレールは高架の中ほど。数秒おきに 3 枚
    for i in range(3):
        for tag, x, y in (("ship_run", 152, 200), ("mono_run", 150, 230)):
            s.shoot(f"{tag}_{i}", x, y, 3)
        time.sleep(4)
    print("done")
