// 旅客の駅の周りに街の建物を並べる（#771）。MIT License。narrow_run.py・wide_run.py・release_check.py が公共のプレーヤーで流す。
// 街が建てる建物は駅の範囲（station_coverage。検証の地図に入っている値は 2 升）にほとんど入らず、客も行き先も無くて運んだ数が 0 になるため（air_run.py の HOUSES と同じ考え）。
// 先頭に足す変数: BOX（[西, 北, 東, 南]。最初の升がこの中にある旅客の停留所だけを扱う）。街が 1 つ以上あること。
// 建物は駅の奥側（東西の駅は北、南北の駅は西）の 2 列に置き、駅と車両を隠さない（4 軒に満たないときだけ反対側にも置く）。置けない升は飛ばし、停留所ごとに、置けた数と先に建っていた建物の升を合わせた数を出す。
local pl = player_x(1);
local s = "";
local found = 0, few = 0;
foreach (h in halt_list_x()) {
  local tiles = h.get_tile_list();
  local first = tiles[0];
  if (first.x < BOX[0] || first.y < BOX[1] || first.x > BOX[2] || first.y > BOX[3]) continue;
  if (h.get_capacity(good_desc_x.passenger) == 0) continue;
  found++;
  local x0 = first.x, x1 = first.x, y0 = first.y, y1 = first.y;
  foreach (t in tiles) {
    if (t.x < x0) x0 = t.x;
    if (t.x > x1) x1 = t.x;
    if (t.y < y0) y0 = t.y;
    if (t.y > y1) y1 = t.y;
  }
  local ew = (x1 - x0) >= (y1 - y0);
  local n = 0;
  // 奥側の 2 列。街の役場や道で 4 軒に満たないときだけ、反対側の 2 列も使う
  foreach (side in [0, 1]) {
    if (n >= 4) break;
    local ax = ew ? x0 - 1 : (side == 0 ? x0 - 2 : x1 + 1), bx = ew ? x1 + 1 : (side == 0 ? x0 - 1 : x1 + 2);
    local ay = ew ? (side == 0 ? y0 - 2 : y1 + 1) : y0 - 1, by = ew ? (side == 0 ? y0 - 1 : y1 + 2) : y1 + 1;
    for (local x = ax; x <= bx; x++) for (local y = ay; y <= by; y++) {
      if (!world.is_coord_valid(coord(x, y))) continue;
      local z = square_x(x, y).get_ground_tile().z;
      local e = command_x(tool_build_house).work(pl, coord3d(x, y, z), "00pak256_apartment");
      // 街が先に建てた建物がある升は置けないが、客は出るので数に入れる（役場・駅・駅の拡張・車庫・産業は除く。#1531）
      local b = e == null ? null : square_x(x, y).get_ground_tile().find_object(mo_building);
      local t = b == null ? null : b.get_desc().get_type();
      if (e == null || (b != null && t != building_desc_x.townhall && t != building_desc_x.station && t != building_desc_x.station_extension && t != building_desc_x.depot && t != building_desc_x.factory)) n++;
    }
  }
  s += first.x + "," + first.y + ":" + n + " ";
  if (n == 0) few++;
}
if (found == 0) return s + "no passenger halt in BOX";
if (few > 0) return s + "no house at " + few + " halt(s)";
return s + "ok";
