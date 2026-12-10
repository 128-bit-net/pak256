"""尾根（1 段・2 段）をまたぐ高架の線路・道路・モノレールと、地面の道路・線路を、温暖と雪で撮る（#426 の ②）。MIT License。
2 段の尾根の高架のモノレールには車両を走らせて、続けて撮る（#333 の 18 の残り）。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-10_ingame-shots-screens/shoot_ridge.py <検証環境> <出力のフォルダ> <ポート>
橋脚（線路・道路）を先に敷いてから、高架を通しで敷く。尾根は南北に長くする（y±20）。短いと、高架の道路は尾根をよけて斜めに
回り道する。敷いた後に、各升の高架の z と向きを読んで、まっすぐつながっていることを確かめる。
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-10_ingame-shots-screens")
from lib426 import SNOW, Shoot, dirs, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
extra = paks("rail.pak256_rail", "rail.pak256_rail_elev", "rail.pak256_rail_pier",
             "road.pak256_road_city", "road.pak256_road_elev", "road.pak256_road_pier",
             "monorail.pak256_monorail_track", "monorail.pak256_monorail_track_elev", "monorail.pak256_monorail_depot")
# 高架のモノレール（z=2）の両端に駅と車庫を置いて 1 編成を往復させる
RUN = """local pl = player_x(0); local s = "";
local dd = null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "pak256_monorail_depot") dd = d;
local car = null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_monorail)) if (v.get_name() == "pak256_monorail") car = v;
if (dd == null || car == null) return "no depot/car";
local r;
foreach (x in [%(x0)d + 2, %(x1)d - 4]) for (local i = 0; i < 3; i++) {
  r = command_x(tool_build_station).work(pl, coord3d(x + i, %(y)d, 2), "pak256_monorail_station_elev"); if (r != null) s += "stn=" + r + " ";
}
r = command_x.build_depot(pl, coord3d(%(x0)d, %(y)d, 2), dd); if (r != null) s += "depot=" + r + " ";
local depot = depot_x(%(x0)d, %(y)d, 2);
depot.append_vehicle(pl, convoy_x(0), car); depot.append_vehicle(pl, convoy_x(0), car);
local list = depot.get_convoy_list(); local cnv = list[list.len() - 1];
cnv.change_schedule(pl, schedule_x(wt_monorail, [schedule_entry_x(coord3d(%(x0)d + 3, %(y)d, 2), 0, 0), schedule_entry_x(coord3d(%(x1)d - 3, %(y)d, 2), 0, 0)]));
depot.start_convoy(pl, cnv);
return s == "" ? "ok" : s + "failed";"""
# (種類, 橋脚, 高架, 道の種類)。橋脚の無い種類は None
KINDS = (("rail", "pak256_rail_pier", "pak256_rail_elev", "wt_rail"),
         ("road", "pak256_road_pier", "pak256_road_elev", "wt_road"),
         ("mono", None, "pak256_monorail_track_elev", "wt_monorail"),
         ("ground_road", None, "pak256_road_city", "wt_road"),
         ("ground_rail", None, "pak256_rail", "wt_rail"))
ROW, HALF = 45, 20
X0, X1 = 76, 102       # 敷く範囲。尾根は x=88〜90 の格子点（升は 88・89）

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    scenes, bad = [], []
    for dx in (0, SNOW):
        y = 40
        for steps in (1, 2):
            for kind, pier, elev, wt in KINDS:
                s.grid(88 + dx, 90 + dx, y - HALF, y + HALF, times=steps)
                if pier:
                    s.way(pier, X0 + dx, y, X1 + dx, y)
                s.way(elev, X0 + dx, y, X1 + dx, y)
                got = [dirs(s, x + dx, y, wt) for x in range(X0, X1 + 1)]
                print(f"[{kind} 段={steps} dx={dx}] z/向き: {' '.join(v or '-' for v in got)}", flush=True)
                # 両端のほかは、東西につながる（向き 10）
                if not all(v.endswith("/10") for v in got[1:-1]):
                    bad.append((kind, steps, dx))
                if dx == 0:
                    scenes.append((f"ridge{steps}_{kind}", y))
                y += ROW
    time.sleep(2)
    for name, y in scenes:
        s.both(name, 89, y, zooms=((3, ""), (0, "_2x")))
    y = dict(scenes)["ridge2_mono"]
    print("run", s.sq(RUN % dict(x0=X0, x1=X1, y=y), quiet=True), flush=True)
    s.sq("debug.set_game_speed(1); return 1", quiet=True)
    n, t0 = 0, time.time()
    while n < 8 and time.time() - t0 < 180:
        x = s.sq('local r = ""; foreach (c in world.get_convoy_list()) if (c.get_state() != 0) r += c.get_pos().x; return r', quiet=True)
        if x and 86 <= int(x) <= 93:
            s.shoot(f"ridge2_run_{n}", 89, y, 3)
            print("frame", n, x, flush=True)
            n += 1
        time.sleep(0.4)
    print("frames", n)
    print("つながっていない場面:", bad)
    print("done")
