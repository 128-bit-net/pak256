// 保存データ gauge360.sve を読み直したゲームで、重ね・信号・駅・架線・高架・トンネル・編成が残ったかを読む（#360）。MIT License。
// 開いたゲームに tools/game.py --send-file で流す。
local s = "";
function wy(t) {
  local r = "";
  if (t.has_way(wt_rail)) r += "R(" + t.get_way(wt_rail).get_desc().get_name() + ")";
  if (t.has_way(wt_narrowgauge)) r += "N(" + t.get_way(wt_narrowgauge).get_desc().get_name() + ")";
  if (t.has_way(wt_maglev)) r += "M";
  if (t.has_way(wt_road)) r += "D";
  if (t.find_object(mo_signal)) r += "+信号";
  if (t.get_halt() != null) r += "+駅";
  if (t.find_object(mo_wayobj)) r += "+架線";
  return r == "" ? "-" : r;
}
foreach (p in [[66,60],[66,66],[63,84],[65,84],[68,84],[66,84],[65,90],[75,90],[90,92],[71,108],[102,120],[104,120],[65,100],[66,140],[66,156],[66,162],[66,168],[66,176],[71,188],[67,240]])
  s += p[0] + "," + p[1] + "=" + wy(square_x(p[0], p[1]).get_ground_tile()) + " ";
for (local z = 0; z <= 3; z++) { local t = tile_x(66, 204, z); if (t.is_valid()) s += "| 66,204,z" + z + "=" + wy(t); }
foreach (id in [1, 2]) { local c = convoy_x(id); local q = c.get_pos(); s += " | 編成" + id + ":" + q.x + "," + q.y + " st=" + c.get_state(); }
return s;
