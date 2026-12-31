// 広軌の車両の確かめ（#658）。MIT License。tools/vehicle_check/wide_run.py が Game.sq_file で流す。
// 先頭に足す変数: OX, OY（周回の左上）, Z（地面の高さ。温帯 0、雪の台地 8）, CARS（気動車の数。0 なら出さない）, FREIGHT（機関車が引く貨車の数。0 なら出さない）, EXTRA（機関車 + 貨車 1 両の編成を続けて出す数）, REJECT（1 なら標準軌の機関車を広軌の車庫から出してみる）。
// 広軌の線路（pak256_wide_rail）を横 24・縦 8 の長方形に 1 周敷き、上の辺と下の辺に旅客の駅（3 タイル）、左の辺の西の脇に車庫、
// 下の辺の西寄りに広軌と街の道路の踏切、閉塞信号（色灯式）を上の辺に 2 つ・左の辺に 2 つ置く。
// 気動車（CARS 両）と、機関車 + 混載貨車（FREIGHT 両）の 2 つの編成が、2 つの駅の間を反時計回りに周回する。
// 本体の waytype は maglev（wt_maglev）。アドオンの物の名前ではない。
local pl = player_x(0);
local s = "";
local WAY = "pak256_wide_rail", ROAD = "pak256_road_city", STOP = "pak256_wide_train_station", SIG = "pak256_wide_signal";
function r(name, v) { if (v != null && v != "") s += name + "=[" + v + "]\n"; }
local W = 24, H = 8;
// 道路を先に（下の辺の x=OX+9 を南北に横切る）。線路は 1 升ずつ敷いて踏切にする
for (local y = OY + H - 4; y < OY + H + 4; y++) r("road " + y, command_x(tool_build_way).work(pl, coord3d(OX + 9, y, Z), coord3d(OX + 9, y + 1, Z), ROAD));
function lay(x0, y0, x1, y1) {
  local dx = x1 > x0 ? 1 : (x1 < x0 ? -1 : 0), dy = y1 > y0 ? 1 : (y1 < y0 ? -1 : 0);
  local x = x0, y = y0;
  while (x != x1 || y != y1) {
    r("way " + x + "," + y, command_x(tool_build_way).work(pl, coord3d(x, y, Z), coord3d(x + dx, y + dy, Z), WAY));
    x += dx; y += dy;
  }
}
lay(OX, OY, OX + W, OY);
lay(OX + W, OY, OX + W, OY + H);
lay(OX + W, OY + H, OX, OY + H);
lay(OX, OY + H, OX, OY);
local TA = OX + 5, BA = OX + 15;
foreach (p in [[TA, OY], [BA, OY + H]]) for (local i = 0; i < 3; i++) r("station " + (p[0] + i) + "," + p[1], command_x(tool_build_station).work(pl, coord3d(p[0] + i, p[1], Z), STOP));
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "pak256_wide_rail_depot") depot_desc = d;
if (depot_desc == null) return s + "no wide depot";
r("depot_way", command_x(tool_build_way).work(pl, coord3d(OX - 1, OY + 1, Z), coord3d(OX, OY + 1, Z), WAY));
r("depot", command_x.build_depot(pl, coord3d(OX - 1, OY + 1, Z), depot_desc));
local sig = null;
// 色灯式は 1950 年から。それより前の年の地図では腕木式を置く（#1674）
foreach (name in ["pak256_wide_semaphore", SIG])
  foreach (d in sign_desc_x.get_available_signs(wt_maglev)) if (d.get_name() == name) sig = d;
if (sig == null) return s + "no signal";
// 1 回目は両方向、2 回目は片方向（西か南）。上の辺は西向き、左の辺は南向きにそろえる（signal.nut と同じ）
foreach (p in [[OX + 14, OY], [OX + 20, OY], [OX, OY + 3], [OX, OY + 6]]) {
  r("signal " + p[0] + "," + p[1], command_x.build_sign_at(pl, coord3d(p[0], p[1], Z), sig));
  r("signal " + p[0] + "," + p[1] + " (2)", command_x.build_sign_at(pl, coord3d(p[0], p[1], Z), sig));
}
local pick = function(name) { foreach (v in vehicle_desc_x.get_available_vehicles(wt_maglev)) if (v.get_name() == name) return v; return null; };
local car = pick("pak256_wide_railcar"), loco = pick("pak256_wide_diesel_loco"), wagon = pick("pak256_wide_mixed_wagon");
if (car == null || loco == null || wagon == null) return s + "no vehicle";
local depot = depot_x(OX - 1, OY + 1, Z);
local sched = schedule_x(wt_maglev, [schedule_entry_x(coord3d(TA + 1, OY, Z), 0, 0), schedule_entry_x(coord3d(BA + 1, OY + H, Z), 0, 0)]);
local add = function(first, more) {
  depot.append_vehicle(pl, convoy_x(0), first);
  local list = depot.get_convoy_list();
  local cnv = list[list.len() - 1];
  foreach (v in more) depot.append_vehicle(pl, cnv, v);
  cnv.change_schedule(pl, sched);
  return cnv;
};
if (CARS > 0) {
  local railcars = [];
  for (local i = 1; i < CARS; i++) railcars.append(car);
  depot.start_convoy(pl, add(car, railcars));
}
if (FREIGHT > 0) {
  local ws = [];
  for (local i = 0; i < FREIGHT; i++) ws.append(wagon);
  depot.start_convoy(pl, add(loco, ws));
}
// EXTRA 編成の機関車 + 貨車 1 両を、続けて出す（信号の手前で前の編成を待つ場面を作る）
for (local i = 0; i < EXTRA; i++) depot.start_convoy(pl, add(loco, [wagon]));
// 広軌の車両は標準軌・狭軌の一覧に出ない・標準軌・狭軌の車両は広軌の一覧に出ない（車庫の窓はこの一覧で車両を選ぶ）
local names = "", other_in_wide = 0, wide_in_rail = 0, wide_in_narrow = 0, std = null;
foreach (v in vehicle_desc_x.get_available_vehicles(wt_maglev)) { names += v.get_name() + ","; if (v.get_name().find("wide") == null) other_in_wide++; }
foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) { if (v.get_name().find("wide") != null) wide_in_rail++; if (v.get_name() == "pak256_diesel_loco") std = v; }
foreach (v in vehicle_desc_x.get_available_vehicles(wt_narrowgauge)) if (v.get_name().find("wide") != null) wide_in_narrow++;
s += "wide_list=" + names + " other_in_wide_list=" + other_in_wide + " wide_in_rail_list=" + wide_in_rail + " wide_in_narrow_list=" + wide_in_narrow + " std_loco_found=" + (std != null) + "\n";
// REJECT = 1: スクリプトから標準軌の機関車を広軌の車庫へ入れて、予定表を付けて出す（本体の画面の車庫の窓は一覧に無い車両を選べないが、スクリプトは選べる）。
// 予定表が付いたか（change_schedule の戻りと、get_schedule() の駅の数）と、走り出せるか・車庫の外へ動くかは wide_run.py が見る
if (REJECT == 1 && std != null) {
  depot.append_vehicle(pl, convoy_x(0), std);
  local list = depot.get_convoy_list();
  local cnv = list[list.len() - 1];
  local rc = cnv.change_schedule(pl, sched);
  local entries = 0;
  foreach (e in cnv.get_schedule().entries) entries++;
  s += "std_schedule change_schedule=" + rc + " entries=" + entries + "\n";
  depot.start_convoy(pl, cnv);
  s += "std_convoy_started\n";
}
return s + "ok";
