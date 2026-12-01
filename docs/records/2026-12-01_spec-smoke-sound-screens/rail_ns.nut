// 南北の直線の線路（#212 の記録）。MIT License。tools/vehicle_check/rail.nut を x と y を入れ替えた形。
// 先頭に足す変数: OX, OY（線路の北の端）。気動車 + 付随車の 1 編成が 2 つの駅の間を往復する。車庫は中ほどの東の脇。
local pl = player_x(0);
local s = "";
function r(name, v) { if (v != null) s += name + "=[" + v + "]\n"; }
local L = 60;
r("track", command_x(tool_build_way).work(pl, coord3d(OX, OY, 0), coord3d(OX, OY + L, 0), "ami_rail_ballast"));
local A = OY + 6, B = OY + L - 8;
foreach (y0 in [A, B]) {
  for (local i = 0; i < 3; i++) r("station", command_x(tool_build_station).work(pl, coord3d(OX, y0 + i, 0), "pak256_train_station"));
}
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "ami_rail_depot") depot_desc = d;
local dy = OY + L / 2;
r("depot_way", command_x(tool_build_way).work(pl, coord3d(OX + 1, dy, 0), coord3d(OX, dy, 0), "ami_rail_ballast"));
r("depot", command_x.build_depot(pl, coord3d(OX + 1, dy, 0), depot_desc));
local depot = depot_x(OX + 1, dy, 0);
local pick = function(name) { foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) if (v.get_name() == name) return v; return null; };
depot.append_vehicle(pl, convoy_x(0), pick("pak256_railcar"));
local list = depot.get_convoy_list();
local cnv = list[list.len() - 1];
depot.append_vehicle(pl, cnv, pick("pak256_railcar_trailer"));
cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(coord3d(OX, A + 1, 0), 0, 0), schedule_entry_x(coord3d(OX, B + 1, 0), 0, 0)]));
depot.start_convoy(pl, cnv);
return s + "ok";
