// #1467 の見本の場面: 大型の空港 2 つと小型の空港 2 つに、T 字・十字・曲がり・滑走路の口を作り、旅客機を 1 機ずつ往復させる。
local pl = player_x(0);
local s = "";
function w(x1, y1, x2, y2, name) {
  local e = command_x(tool_build_way).work(player_x(0), coord3d(x1, y1, 0), coord3d(x2, y2, 0), name);
  return e == null ? "" : "[" + name + " " + x1 + "," + y1 + ": " + e + "]";
}
// 大型（原点 = 滑走路の西の端）
foreach (a in [[100, 100], [100, 140]]) {
  local x = a[0], y = a[1];
  s += w(x, y, x + 20, y, "pak256_runway_large");
  s += w(x + 2, y + 4, x + 18, y + 4, "pak256_taxiway_large");
  s += w(x + 2, y + 4, x + 2, y, "pak256_taxiway_large");
  s += w(x + 18, y + 4, x + 18, y, "pak256_taxiway_large");
  s += w(x + 10, y, x + 10, y + 6, "pak256_taxiway_large");
  s += w(x + 14, y + 4, x + 14, y + 6, "pak256_taxiway_large");
  // 駐機場（中央 x+6, y+7）と誘導線の輪
  s += w(x + 6, y + 4, x + 6, y + 7, "pak256_apron_line");
  s += w(x + 6, y + 6, x + 5, y + 6, "pak256_apron_line");
  s += w(x + 5, y + 6, x + 5, y + 8, "pak256_apron_line");
  s += w(x + 5, y + 8, x + 7, y + 8, "pak256_apron_line");
  s += w(x + 7, y + 8, x + 7, y + 6, "pak256_apron_line");
  s += w(x + 7, y + 6, x + 6, y + 6, "pak256_apron_line");
}
// 小型（原点 = 滑走路の西の端）
foreach (a in [[160, 100], [160, 130]]) {
  local x = a[0], y = a[1];
  s += w(x, y, x + 18, y, "pak256_runway");
  s += w(x + 2, y + 3, x + 16, y + 3, "pak256_taxiway");
  s += w(x + 2, y + 3, x + 2, y, "pak256_taxiway");
  s += w(x + 16, y + 3, x + 16, y, "pak256_taxiway");
  s += w(x + 6, y + 1, x + 6, y + 5, "pak256_taxiway");
  s += w(x + 11, y + 3, x + 11, y + 5, "pak256_taxiway");
}
// 追加: 滑走路の口が 2 升続く所（大型は x+12・x+13、小型は x+8・x+9）と、T 字の脇の一方通行の矢印
s += w(112, 104, 112, 100, "pak256_taxiway_large");
s += w(113, 104, 113, 100, "pak256_taxiway_large");
s += w(168, 103, 168, 100, "pak256_taxiway");
s += w(169, 103, 169, 100, "pak256_taxiway");
foreach (p in [[114, 104], [115, 104], [171, 103], [172, 103]]) {
  local e = command_x(tool_build_roadsign).work(player_x(0), coord3d(p[0], p[1], 0), "pak256_taxiway_oneway");
  s += "[sign " + p[0] + "," + p[1] + " " + e + "]";
}
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "pak256_hangar") depot_desc = d;
function stop(x, y, name) {
  local e = command_x(tool_build_station).work(player_x(0), coord3d(x, y, 0), name);
  return e == null ? "" : "[stop " + x + "," + y + ": " + e + "]";
}
foreach (a in [[100, 100], [100, 140]]) {
  s += stop(a[0] + 6, a[1] + 7, "pak256_airport_large");
  local e = command_x.build_depot(pl, coord3d(a[0] + 14, a[1] + 6, 0), depot_desc);
  if (e != null) s += "[depot " + e + "]";
}
foreach (a in [[160, 100], [160, 130]]) {
  s += stop(a[0] + 6, a[1] + 5, "pak256_airport");
  local e = command_x.build_depot(pl, coord3d(a[0] + 11, a[1] + 5, 0), depot_desc);
  if (e != null) s += "[depot " + e + "]";
}
local plane = null;
foreach (v in vehicle_desc_x.get_available_vehicles(wt_air)) if (v.get_name() == "pak256_airliner") plane = v;
function fly(dx, dy, ax, ay, sx, sy) {
  local depot = depot_x(dx, dy, 0);
  local p = null;
  foreach (v in vehicle_desc_x.get_available_vehicles(wt_air)) if (v.get_name() == "pak256_airliner") p = v;
  depot.append_vehicle(player_x(0), convoy_x(0), p);
  local list = depot.get_convoy_list();
  local cnv = list[list.len() - 1];
  cnv.change_schedule(player_x(0), schedule_x(wt_air, [schedule_entry_x(coord3d(ax, ay, 0), 0, 0), schedule_entry_x(coord3d(sx, sy, 0), 0, 0)]));
  depot.start_convoy(player_x(0), cnv);
}
fly(114, 106, 106, 107, 106, 147);
fly(171, 105, 166, 105, 166, 135);
return s + "ok";
