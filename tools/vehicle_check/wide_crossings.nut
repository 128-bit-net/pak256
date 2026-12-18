// 広軌の踏切の確かめの場面（#658）。MIT License。wide_run.py の --crossings が Game.sq_file(path, head=…) で流す。
// head に足す変数: OX, OY（西北の角）, Z（地面の高さ。温帯 0、雪の台地 8）。
// 4 か所。どれも道（相手）を先に敷き、広軌の線を 1 升ずつ敷いて踏切にする。車庫は広軌の線の端の外、駅は踏切のすぐ先（1 升）。
// 列車は駅の先の端で止まり、後ろの車体が踏切の升にかかる（広軌の気動車 2 両 = length 30 で約 1.9 升）。
//   C1: 東西の広軌 y=OY、街の道路（南北）が x=OX+12。踏切 pak256_crossing_wide_road_city。駅は x=OX+11。
//   C2: 同じ並びで y=OY+10、街どうしの道路（pak256_road_inter）。踏切 pak256_crossing_wide_road_inter。
//   C3: 南北の広軌 x=OX+40、街の道路（東西）が y=OY+10。駅は y=OY+11。
//   C4: 東西の広軌 y=OY+20、標準軌（南北）が x=OX+12。踏切 pak256_crossing_wide_rail（列車は標準軌には出さない）。
local pl = player_x(0);
local s = "";
function r(name, v) { if (v != null && v != "") s += name + "=[" + v + "]\n"; }
local WAY = "pak256_wide_rail", STOP = "pak256_wide_train_station";
function lay(x0, y0, x1, y1, way) {
  local dx = x1 > x0 ? 1 : (x1 < x0 ? -1 : 0), dy = y1 > y0 ? 1 : (y1 < y0 ? -1 : 0);
  local x = x0, y = y0;
  while (x != x1 || y != y1) {
    r("way " + x + "," + y, command_x(tool_build_way).work(pl, coord3d(x, y, Z), coord3d(x + dx, y + dy, Z), way));
    x += dx; y += dy;
  }
}
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "pak256_wide_rail_depot") depot_desc = d;
if (depot_desc == null) return s + "no wide depot";
// 東西の広軌: 相手の道を x=OX+12 の南北に先に敷き、広軌を OX..OX+32 に敷く
function ew(y, other) {
  lay(OX + 12, y - 4, OX + 12, y + 4, other);
  lay(OX, y, OX + 32, y, WAY);
  r("station " + y, command_x(tool_build_station).work(pl, coord3d(OX + 11, y, Z), STOP));
  r("depot " + y, command_x.build_depot(pl, coord3d(OX + 32, y, Z), depot_desc));
}
ew(OY, "pak256_road_city");
ew(OY + 10, "pak256_road_inter");
ew(OY + 20, "pak256_rail");
// 南北の広軌: 道（東西）を y=OY+10 に先に敷き、広軌を OY-1..OY+22 に敷く
lay(OX + 36, OY + 10, OX + 44, OY + 10, "pak256_road_city");
lay(OX + 40, OY - 1, OX + 40, OY + 22, WAY);
r("station c3", command_x(tool_build_station).work(pl, coord3d(OX + 40, OY + 11, Z), STOP));
r("depot c3", command_x.build_depot(pl, coord3d(OX + 40, OY - 1, Z), depot_desc));
return s + "ok";
