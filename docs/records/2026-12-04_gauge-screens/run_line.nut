// 軌間の割り当て（#360）の走らせる線。MIT License。check.py が Game.sq_file で流す。
// 東西の線（y = 240）: 普通の線路 50..60・試しの路面軌道の扱いの標準軌（TS）60..74・普通の線路 74..84。架線は全部。
// 狭軌（AMI）は 62..72 を TS に重ね、両端で北・南へ折れる（重ねた区間の両外に狭軌だけの区間がある）。
// 重ねたタイル 67 に線路の信号を置く。気動車（線路）は駅 52..54 と 80..82 を、試しの狭軌の車両は (62,243) と (72,237) を往復する。
local pl = player_x(0);
local TS = "trial_dual_std";
local NG = "ami_narrow_ballast";
local RL = "ami_rail_ballast";
local Y = 240;
local out = "";
function g(x, y) { return square_x(x, y).get_ground_tile(); }
function p(x, y) { local t = g(x, y); return coord3d(x, y, t.z); }
function rs(r) { return r == null ? "ok" : "NG[" + r + "]"; }
function sw(x0, y0, x1, y1, name) {
  local dx = x1 > x0 ? 1 : (x1 < x0 ? -1 : 0);
  local dy = y1 > y0 ? 1 : (y1 < y0 ? -1 : 0);
  local x = x0, y = y0, bad = "";
  while (x != x1 || y != y1) {
    local r = command_x(tool_build_way).work(player_x(0), p(x, y), p(x + dx, y + dy), name);
    if (r != null) bad += "(" + x + "," + y + ")";
    x += dx; y += dy;
  }
  return bad == "" ? "ok" : ("NG" + bad);
}
out += "線 " + sw(50,Y,60,Y,RL) + sw(74,Y,84,Y,RL) + sw(60,Y,74,Y,TS) + " 狭軌 " + sw(62,Y+5,62,Y,NG) + sw(62,Y,72,Y,NG) + sw(72,Y,72,Y-4,NG) + "\n";
foreach (x in [52,53,54,80,81,82]) { local r = command_x(tool_build_station).work(pl, p(x,Y), "pak256_train_station"); if (r != null) out += "駅" + x + rs(r); }
out += "車庫 " + sw(56,Y,56,Y+1,RL) + rs(command_x(tool_build_depot).work(pl, p(56,Y+1), "ami_rail_depot"))
     + " 狭軌の車庫 " + rs(command_x(tool_build_depot).work(pl, p(62,Y+5), "ami_narrow_depot")) + "\n";
out += "架線 " + rs(command_x(tool_build_wayobj).work(pl, p(50,Y), p(84,Y), "ami_tram_catenary")) + "\n";
out += "信号 " + rs(command_x(tool_build_roadsign).work(pl, p(67,Y), "pak256_rail_signal")) + "\n";
local pick = function(wt, name) { foreach (v in vehicle_desc_x.get_available_vehicles(wt)) if (v.get_name() == name) return v; return null; };
local car = pick(wt_rail, "pak256_railcar");
local nc = pick(wt_narrowgauge, "trial_narrow_car");
if (car == null || nc == null) return out + "車両が無い";
local d1 = depot_x(56, Y + 1, 0);
d1.append_vehicle(pl, convoy_x(0), car);
local l1 = d1.get_convoy_list();
local c1 = l1[l1.len() - 1];
c1.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(coord3d(53, Y, 0), 0, 0), schedule_entry_x(coord3d(81, Y, 0), 0, 0)]));
d1.start_convoy(pl, c1);
local d2 = depot_x(62, Y + 5, 0);
d2.append_vehicle(pl, convoy_x(0), nc);
local l2 = d2.get_convoy_list();
local c2 = l2[l2.len() - 1];
c2.change_schedule(pl, schedule_x(wt_narrowgauge, [schedule_entry_x(coord3d(62, Y + 3, 0), 0, 0), schedule_entry_x(coord3d(72, Y - 3, 0), 0, 0)]));
d2.start_convoy(pl, c2);
return out + "編成 " + c1.id + " " + c2.id;
