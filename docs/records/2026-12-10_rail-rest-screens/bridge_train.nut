// 線路の橋（谷越し）に列車がかかって止まる場面（#371）。MIT License。
// 呼ぶ側が先頭に次を足す（Game.sq_file(path, head=…)）:
//   OX, OY（線路の西か北の端）, AX（1 なら東西、0 なら南北）, H（橋の両端の高さ。段数）。
// 橋は軸に沿って a = 10 から a = 20 まで。両端は高さ H の台（a = 8〜10 と 20〜22）で、橋は台の頂上から 2 段上がった高さ（z = H + 2）で谷を渡る（H=2 で z=4）。
// 橋の東（南）の端のすぐ外（a = 21）に 1 タイルの駅。付随車を 4 両つなぎ、車体が橋にかかって止まる。
local pl = player_x(0);
local s = "";
function chk(n, v) { if (v != null) s += n + "=[" + v + "] "; return v != null; }
function gx(a, b) { return AX == 1 ? OX + a : OX + b; }
function gy(a, b) { return AX == 1 ? OY + b : OY + a; }
function ground(a, b) { local t = square_x(gx(a, b), gy(a, b)).get_ground_tile(); return coord3d(gx(a, b), gy(a, b), t.z); }
// 台: a = 8〜11 と a = 20〜23 の頂点を H 回上げる（8〜10・20〜22 の升が平らな頂上になる）
for (local k = 0; k < H; k++) {
  for (local b = -3; b <= 3; b++) {
    for (local a = 8; a <= 11; a++) command_x.grid_raise(pl, coord3d(gx(a, b), gy(a, b), 0));
    for (local a = 20; a <= 23; a++) command_x.grid_raise(pl, coord3d(gx(a, b), gy(a, b), 0));
  }
}
chk("west", command_x(tool_build_way).work(pl, ground(0, 0), ground(10, 0), "pak256_rail"));
chk("east", command_x(tool_build_way).work(pl, ground(20, 0), ground(30, 0), "pak256_rail"));
chk("bridge", command_x.build_bridge(pl, ground(10, 0), ground(20, 0), bridge_desc_x("pak256_rail_bridge")));
chk("stopE", command_x(tool_build_station).work(pl, ground(21, 0), "pak256_train_station"));
chk("stopW", command_x(tool_build_station).work(pl, ground(3, 0), "pak256_train_station"));
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) {
  if (d.get_waytype() == wt_rail && d.get_name() == "pak256_rail_depot") { depot_desc = d; break; }
}
if (depot_desc == null) return s + "no depot";
if (chk("depot", command_x.build_depot(pl, ground(0, 0), depot_desc))) return s + "failed";
local depot = depot_x(gx(0, 0), gy(0, 0), 0);
local pick = function(name) { foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) if (v.get_name() == name) return v; return null; };
local car = pick("pak256_railcar"), tr = pick("pak256_railcar_trailer");
if (car == null || tr == null) return s + "no vehicles";
depot.append_vehicle(pl, convoy_x(0), car);
local list = depot.get_convoy_list();
local cnv = list[list.len() - 1];
for (local i = 0; i < 4; i++) depot.append_vehicle(pl, cnv, tr);
local e = ground(21, 0), w = ground(3, 0);
cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(e, 100, 0), schedule_entry_x(w, 0, 0)]));
depot.start_convoy(pl, cnv);
if (s != "") return s + "failed";
return "ok";
