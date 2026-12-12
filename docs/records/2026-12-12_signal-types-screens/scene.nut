// #500 信号の表示の切り替わりの場面。MIT License。shoot.py が流す。
// 東西の線路（x = 40〜90）を 10 本敷き、東の端の車庫から西へ 1 編成ずつ出す。信号は西向きの一方通行（2 回置く）。
// lead がある線は、先に出した編成を x = 55 の駅に満載待ちで止め、後の編成の信号を黄にする。
local pl = player_x(0);
local s = "";
function chk(n, v) { if (v != null) s += n + "=[" + v + "] "; }
local rail = { way = "pak256_rail", wt = wt_rail, sign_wt = wt_rail, stop = "pak256_train_station", depot = "pak256_rail_depot", car = "pak256_railcar" };
local tram = { way = "pak256_tram_track", wt = wt_tram, sign_wt = wt_rail, stop = "pak256_tram_stop", depot = "pak256_tram_depot", car = "pak256_tram", cat = "pak256_tram_catenary" };
local mono = { way = "pak256_monorail_track", wt = wt_monorail, sign_wt = wt_monorail, stop = "pak256_monorail_station", depot = "pak256_monorail_depot", car = "pak256_monorail" };
local S = "pak256_rail_";
local lines = [
  [200, rail, [[70, S + "presignal"], [62, S + "signal"]], true],
  [208, rail, [[70, S + "prioritysignal"], [62, S + "signal"]], true],
  [216, rail, [[70, S + "semaphore_presignal"], [62, S + "semaphore"]], true],
  [224, rail, [[70, S + "semaphore_prioritysignal"], [62, S + "semaphore"]], true],
  [232, rail, [[70, S + "signal"], [66, S + "longblocksignal"], [62, S + "choosesignal"], [50, S + "end_of_choose"]], false],
  [240, rail, [[70, S + "semaphore"], [66, S + "semaphore_longblocksignal"], [62, S + "semaphore_choosesignal"], [50, S + "end_of_choose"]], false],
  [248, rail, [[70, S + "presignal"], [66, S + "prioritysignal"], [62, S + "signal"]], false],
  [256, rail, [[70, S + "semaphore_presignal"], [66, S + "semaphore_prioritysignal"], [62, S + "semaphore"]], false],
  [264, tram, [[70, "pak256_tram_signal"], [62, "pak256_tram_signal"]], false],
  [272, mono, [[70, "pak256_monorail_signal"], [62, "pak256_monorail_signal"]], false]
];
local stop_x = [44, 55, 84];
foreach (l in lines) {
  local y = l[0], k = l[1];
  // 1 升ずつ敷く。端から端を 1 回で敷くと、近くの線路を使う回り道になる
  for (local x = 40; x < 90; x++) chk("way" + y, command_x(tool_build_way).work(pl, coord3d(x, y, 0), coord3d(x + 1, y, 0), k.way));
  if ("cat" in k) for (local x = 40; x < 90; x++) chk("cat" + y, command_x(tool_build_wayobj).work(pl, coord3d(x, y, 0), coord3d(x + 1, y, 0), k.cat));
  foreach (x in stop_x) chk("stop" + y + "_" + x, command_x(tool_build_station).work(pl, coord3d(x, y, 0), k.stop));
  local dd = null;
  foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == k.wt && d.get_name() == k.depot) dd = d;
  if (dd == null) return s + "no depot " + k.depot;
  chk("depot" + y, command_x.build_depot(pl, coord3d(90, y, 0), dd));
  foreach (p in l[2]) {
    local sig = null;
    foreach (d in sign_desc_x.get_available_signs(k.sign_wt)) if (d.get_name() == p[1]) sig = d;
    if (sig == null) return s + "no sign " + p[1];
    for (local n = 0; n < 2; n++) chk("sign" + y + "_" + p[0], command_x.build_sign_at(pl, coord3d(p[0], y, 0), sig));
  }
  local car = null;
  foreach (v in vehicle_desc_x.get_available_vehicles(k.wt)) if (v.get_name() == k.car) car = v;
  if (car == null) return s + "no vehicle " + k.car;
  local depot = depot_x(90, y, 0);
  // 1 つめが lead（あれば）、次が後続。後続の時刻表は、lead の駅を通り越した西の駅
  local plans = l[3] ? [[[55, 100], [44, 0]], [[44, 0], [84, 0]]] : [[[44, 100], [84, 0]]];
  foreach (i, plan in plans) {
    depot.append_vehicle(pl, convoy_x(0), car);
    local list = depot.get_convoy_list();
    local cnv = list[list.len() - 1];
    local entries = [];
    foreach (e in plan) entries.append(schedule_entry_x(coord3d(e[0], y, 0), e[1], 0));
    cnv.change_schedule(pl, schedule_x(k.wt, entries));
  }
  if (l[3]) depot.start_convoy(pl, depot.get_convoy_list()[0]);
}
return s + "ok";
