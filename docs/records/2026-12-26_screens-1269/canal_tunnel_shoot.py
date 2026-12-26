"""canal-tunnel-ferry.png の撮影（#1269）。大型フェリーが運河のトンネルの口を通る所を撮り続ける。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-26_screens-1269/canal_tunnel_shoot.py <検証環境> <ポート> <出力フォルダ>
場面: flat_1024_left_3 の写し（右側通行）に、高さ 2 段の台地を作り、東西の運河を台地の下のトンネル（pak256_canal_tunnel）で通し（反対の口は画面の外）、
大型フェリーを両端の船着き場の間で往復させる。出力のうち口の近くのコマから、前の画像と同じ向き（右下の口から船首が左上へ抜ける）を選ぶ。
切り出しは 720×360。
"""
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(out, exist_ok=True)
Y = 104

SCENE = r"""
local pu = player_x(1), pl = player_x(0);
local s = "";
function r(name, v) { if (v != null) s += name + "=[" + v + "]\n"; }
for (local k = 0; k < 2; k++) for (local x = 84; x <= 91; x++) for (local y = 96; y <= 114; y++)
  r("raise", command_x.grid_raise(pu, coord3d(x, y, 0)));
r("canalW", command_x(tool_build_way).work(pl, coord3d(70, 104, 0), coord3d(82, 104, 0), "pak256_canal"));
r("canalE", command_x(tool_build_way).work(pl, coord3d(92, 104, 0), coord3d(110, 104, 0), "pak256_canal"));
r("tunnel", command_x(tool_build_tunnel).work(pl, coord3d(91, 104, 0), "pak256_canal_tunnel"));
foreach (x in [72, 107]) for (local i = 0; i < 2; i++)
  r("wharf" + (x + i), command_x(tool_build_station).work(pl, coord3d(x + i, 104, 0), "pak256_canal_wharf"));
r("branch", command_x(tool_build_way).work(pl, coord3d(80, 104, 0), coord3d(80, 105, 0), "pak256_canal"));
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "pak256_canal_depot") depot_desc = d;
r("depot", command_x.build_depot(pl, coord3d(80, 105, 0), depot_desc));
local ferry = null;
foreach (v in vehicle_desc_x.get_available_vehicles(wt_water)) if (v.get_name() == "pak256_large_ferry") ferry = v;
if (ferry == null) return s + "no large ferry";
local depot = depot_x(80, 105, 0);
depot.append_vehicle(pl, convoy_x(0), ferry);
local list = depot.get_convoy_list();
local cnv = list[list.len() - 1];
cnv.change_schedule(pl, schedule_x(wt_water, [schedule_entry_x(coord3d(72, 104, 0), 0, 0), schedule_entry_x(coord3d(108, 104, 0), 0, 0)]));
depot.start_convoy(pl, cnv);
gui.close_all_windows();
return s + "ok";
"""

with Game(env, "flat_1024_left_3", port, work=os.path.join(out, "_w"), drive="right",
          simuconf_extra=["show_names = 0"]) as g:
    g.wait_month(6, timeout=520)
    print(g.sq(SCENE, timeout=200), flush=True)
    g.settle(25)
    g.wait_month(6, timeout=520)
    g.sq("gui.set_zoom(3); gui.close_all_windows(); gui.jump(coord3d(93,104,0)); debug.set_game_speed(2); return 1")
    n, end = 0, time.monotonic() + 420
    while time.monotonic() < end and n < 40:
        time.sleep(0.8)
        p = g.sq('local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); s+=p.x+" "+p.y+" "+p.z; } return s').split()
        x = int(p[0])
        if 84 <= x <= 102:
            g.sq("debug.pause(); return 1")
            time.sleep(0.5)
            g.capture(os.path.join(out, f"c_{n:02d}_{x}.png"))
            print(n, p, flush=True)
            n += 1
            g.sq("debug.set_game_speed(2); return 1")
if g.left_over:
    sys.exit(1)
