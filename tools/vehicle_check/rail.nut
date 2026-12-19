// 線路の列車の確かめ（#46）。MIT License。tools/vehicle_check/rail_run.py が Game.sq で流す。
// 先頭に足す変数: OX, OY（線路の西の端）, WAY（線路の名前）, CITIES（1 なら街を 2 つ置く）, CARS（編成の数）, TRAILER（1 なら気動車に付随車をつなぐ）, HEAD（先頭の車両の名前）, COACH（つなぐ客車の名前）, COACHES（客車の両数）, CATENARY（1 なら架線を張る。省くと 0）。
// 東西の直線の線路を敷き、両端の近くに 3 タイルの駅を置き、中ほどの南の脇に車庫を置く。気動車 + 付随車の 1 編成が 2 つの駅の間を往復する。
// 線路の上に置いた駅は、tool_build_station で名前を渡す（道路の停留所と同じ）。
// HEAD・COACH・COACHES は、渡さない呼び出し元（balance_run.py・sound_run.py）のために既定を持つ。
if (!("HEAD" in getroottable())) HEAD <- "pak256_railcar";
if (!("COACH" in getroottable())) COACH <- "pak256_railcar_trailer";
if (!("COACHES" in getroottable())) COACHES <- TRAILER;
// 広軌の確かめ（balance_run.py の wide の場面。#726）は WT（wt_maglev）・STATION・DEPOT を替える。
if (!("WT" in getroottable())) WT <- wt_rail;
if (!("STATION" in getroottable())) STATION <- "pak256_train_station";
if (!("DEPOT" in getroottable())) DEPOT <- "pak256_rail_depot";
if (!("CATENARY" in getroottable())) CATENARY <- 0;  // 1 なら線路と車庫に pak256_rail_catenary を張る（電気機関車の確かめ。#669）
local pl = player_x(0);
local s = "";
function r(name, v) { if (v != null) s += name + "=[" + v + "]\n"; }
local L = 60;
r("track", command_x(tool_build_way).work(pl, coord3d(OX, OY, 0), coord3d(OX + L, OY, 0), WAY));
local cat = function(x1, y1, x2, y2) { return command_x.build_wayobj(pl, coord3d(x1, y1, 0), coord3d(x2, y2, 0), wayobj_desc_x("pak256_rail_catenary")); };
if (CATENARY == 1) r("cat_track", cat(OX, OY, OX + L, OY));
if (CITIES == 1) {
  r("cityA", command_x(tool_add_city).work(pl, coord3d(OX + 8, OY - 4, 0)));
  r("cityB", command_x(tool_add_city).work(pl, coord3d(OX + L - 8, OY - 4, 0)));
  foreach (c in city_list_x()) c.change_size(300);
}
// 駅: 各端から 6〜8 タイル目（3 タイル）
local A = OX + 6, B = OX + L - 8;
foreach (x0 in [A, B]) {
  for (local i = 0; i < 3; i++) {
    local e = command_x(tool_build_station).work(pl, coord3d(x0 + i, OY, 0), STATION);
    if (e != null) return s + "station " + (x0 + i) + ": " + e;
  }
}
// 車庫: 中ほどの南の脇
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) {
  if (d.get_waytype() != WT) continue;
  if (d.get_name() == DEPOT) { depot_desc = d; break; }
}
if (depot_desc == null) return s + "no rail depot";
local dx = OX + L / 2;
r("depot_way", command_x(tool_build_way).work(pl, coord3d(dx, OY + 1, 0), coord3d(dx, OY, 0), WAY));
local e = command_x.build_depot(pl, coord3d(dx, OY + 1, 0), depot_desc);
if (e != null) return s + "depot: " + e;
if (CATENARY == 1) r("cat_depot", cat(dx, OY + 1, dx, OY));
local depot = depot_x(dx, OY + 1, 0);
local pick = function(name) { foreach (v in vehicle_desc_x.get_available_vehicles(WT)) if (v.get_name() == name) return v; return null; };
local car = pick(HEAD), tr = pick(COACH);
if (car == null || tr == null) return s + "no vehicles";
for (local n = 0; n < CARS; n++) {
  depot.append_vehicle(pl, convoy_x(0), car);
  local list = depot.get_convoy_list();
  local cnv = list[list.len() - 1];
  for (local k = 0; k < COACHES; k++) depot.append_vehicle(pl, cnv, tr);
  cnv.change_schedule(pl, schedule_x(WT, [schedule_entry_x(coord3d(A + 1, OY, 0), 0, 0), schedule_entry_x(coord3d(B + 1, OY, 0), 0, 0)]));
  depot.start_convoy(pl, cnv);
  s += "[convoy]\n";
}
return s + "ok";
