// 軌道の種類ごとの坂の確かめ（#811）。MIT License。tools/vehicle_check/slope_run.py が Game.sq_file で流す。
// 先頭に足す変数: OX, OY（線の西の端）, HILL（0 平ら・1 坂 1 段・2 坂 2 段）, WT（waytype の定数）, WAY・STATION・DEPOT（名前）,
// NAMES（編成の車両の名前の並び。先頭が動力車）, CATENARY（1 なら架線を張る）。
// 東西の直線の線を 80 升敷く。OX+18 から 9 升おきに 5 つ（slope_run.py の HUMPS）の丘（HILL の高さ、線の幅の南北 7 升。slope_run.py が先に作る）を越える（降りる側・上る側の斜面は 1 升で、
// HILL 2 のときは 2 段の坂）。両端の近くに 3 タイルの駅、西寄り（OX+11）の南の脇に車庫を置き、編成が 2 つの駅の間を往復する。
local pl = player_x(0);
local s = "";
function r(name, v) { if (v != null) s += name + "=[" + v + "]\n"; }
local L = 80;
// 丘は slope_run.py が先に別の呼び出しで作る（同じ呼び出しの中で上げてすぐ線を敷くと、線が途切れることがあった）
// 丘を越える線は、一度に敷くと途切れることがあった（両端だけ敷かれる。#811）ので、10 升ずつ敷く
local gz = function(x) { return square_x(x, OY).get_ground_tile().z; };  // 丘の上の升は高さが 0 でない（端点の z がずれると敷けない）
for (local x = OX; x < OX + L; x += 10) r("track" + x, command_x(tool_build_way).work(pl, coord3d(x, OY, gz(x)), coord3d(x + 10, OY, gz(x + 10)), WAY));
local cat = function(x1, y1, x2, y2) { return command_x.build_wayobj(pl, coord3d(x1, y1, square_x(x1, y1).get_ground_tile().z), coord3d(x2, y2, square_x(x2, y2).get_ground_tile().z), wayobj_desc_x("pak256_rail_catenary")); };
if (CATENARY == 1) for (local x = OX; x < OX + L; x += 10) r("cat_track" + x, cat(x, OY, x + 10, OY));
local A = OX + 6, B = OX + L - 8;
foreach (x0 in [A, B]) {
  for (local i = 0; i < 3; i++) {
    local e = command_x(tool_build_station).work(pl, coord3d(x0 + i, OY, 0), STATION);
    if (e != null) return s + "station " + (x0 + i) + ": " + e;
  }
}
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) {
  if (d.get_waytype() != WT) continue;
  if (d.get_name() == DEPOT) { depot_desc = d; break; }
}
if (depot_desc == null) return s + "no depot";
local dx = OX + 11;
r("depot_way", command_x(tool_build_way).work(pl, coord3d(dx, OY + 1, 0), coord3d(dx, OY, 0), WAY));
local e = command_x.build_depot(pl, coord3d(dx, OY + 1, 0), depot_desc);
if (e != null) return s + "depot: " + e;
if (CATENARY == 1) r("cat_depot", cat(dx, OY + 1, dx, OY));
local depot = depot_x(dx, OY + 1, 0);
local pick = function(name) { foreach (v in vehicle_desc_x.get_available_vehicles(WT)) if (v.get_name() == name) return v; return null; };
local cnv = null;
foreach (n in NAMES) {
  local v = pick(n);
  if (v == null) return s + "no vehicle " + n;
  if (cnv == null) {
    depot.append_vehicle(pl, convoy_x(0), v);
    local list = depot.get_convoy_list();
    cnv = list[list.len() - 1];
  } else {
    depot.append_vehicle(pl, cnv, v);
  }
}
cnv.change_schedule(pl, schedule_x(WT, [schedule_entry_x(coord3d(A + 1, OY, 0), 0, 0), schedule_entry_x(coord3d(B + 1, OY, 0), 0, 0)]));
depot.start_convoy(pl, cnv);
// 丘の高さ（確かめ用）: 丘の上の升の地面の高さ
local sq = square_x(OX + 38, OY);
return s + "top_z=[" + sq.get_ground_tile().z + "] ok";
