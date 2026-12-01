// #221: 4 方向の直線に、車庫・信号・駅（1 タイル）を置く。信号は駅の 2 タイル手前。編成（4 両・約 3 タイル）が駅で満載待ちになると、信号の脇に車体が掛かる。
local pl = player_x(0);
local s = "";
local sig = null;
foreach (d in sign_desc_x.get_available_signs(wt_rail)) if (d.get_name() == "pak256_rail_signal") sig = d;
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "ami_rail_depot") depot_desc = d;
local pick = function(name) { foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) if (v.get_name() == name) return v; return null; };
local car = pick("pak256_railcar"), tr = pick("pak256_railcar_trailer");
// [車庫, 反対の端, 信号, 駅, 信号を置く回数]
local lines = [
  [[82, 60], [56, 60], [66, 60], [64, 60], 2],
  [[56, 70], [82, 70], [70, 70], [72, 70], 3],
  [[90, 56], [90, 82], [90, 70], [90, 72], 2],
  [[100, 82], [100, 56], [100, 66], [100, 64], 3]
];
local at = function(p) { return coord3d(p[0], p[1], 0); };
foreach (l in lines) {
  local e = command_x(tool_build_way).work(pl, at(l[0]), at(l[1]), "ami_rail_ballast");
  if (e != null) s += "way: " + e + "; ";
  e = command_x(tool_build_station).work(pl, at(l[3]), "pak256_train_station");
  if (e != null) s += "station: " + e + "; ";
  e = command_x.build_depot(pl, at(l[0]), depot_desc);
  if (e != null) s += "depot: " + e + "; ";
  for (local i = 0; i < l[4]; i++) {
    e = command_x.build_sign_at(pl, at(l[2]), sig);
    if (e != null) s += "signal: " + e + "; ";
  }
  local depot = depot_x(l[0][0], l[0][1], 0);
  depot.append_vehicle(pl, convoy_x(0), car);
  local list = depot.get_convoy_list();
  local cnv = list[list.len() - 1];
  foreach (v in [tr, car, tr]) depot.append_vehicle(pl, cnv, v);
  cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(at(l[3]), 100, 0), schedule_entry_x(at(l[1]), 0, 0)]));
}
return s + "ok";
