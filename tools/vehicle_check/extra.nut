// 版を出すときの確かめ（tools/release_check.py）の extra の場面の旅客の線。MIT License。Game.sq_file で流す。借り物は無し。
// α0.19 で足した物のうち、ゲームで運んだ記録の無かった旅客の物を置いて運ぶ。西暦 2000 年の地図で流す（高速の電車は 1990 年から）。
// - 高速の電車（先頭車 + 中間車 2 両 + 後ろの先頭車。先頭車を入れると次の中間車が車庫で自動で足されるので 4 両になる）: 東西の線路（y=250、x=100〜180）。西は両側にホームのある駅、東は跨線橋の駅。
// - ディーゼル機関車 2 形 + 客車 2 形: 東西の線路（y=300、x=100〜180）。両端の升は行き止まりの駅。
// 街は駅の北に置き、人口を change_size(300) で足す。
local pl = player_x(0);
local s = "";
local rdesc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "pak256_rail_depot") rdesc = d;
if (rdesc == null) return "no rail depot";

local line = function(y, west, east, names, cars) {
  local w = command_x(tool_build_way).work(pl, coord3d(100, y, 0), coord3d(180, y, 0), "pak256_rail");
  if (w != null) return "way " + y + ": " + w;
  command_x(tool_add_city).work(pl, coord3d(108, y - 4, 0));
  command_x(tool_add_city).work(pl, coord3d(172, y - 4, 0));
  foreach (row in [[west[0], west[1]], [east[0], east[1]]]) {
    foreach (i, x in row[1]) {
      local name = row[0] == "pak256_train_station_terminus" && i > 0 ? "pak256_train_station" : row[0];
      local e = command_x(tool_build_station).work(pl, coord3d(x, y, 0), name);
      if (e != null) return "station " + x + "," + y + " " + name + ": " + e;
    }
  }
  command_x(tool_build_way).work(pl, coord3d(140, y + 1, 0), coord3d(140, y, 0), "pak256_rail");
  local cat = wayobj_desc_x("pak256_rail_catenary");  // 高速の電車は電気の車両
  local e1 = command_x.build_wayobj(pl, coord3d(100, y, 0), coord3d(180, y, 0), cat);
  local e2 = command_x.build_wayobj(pl, coord3d(140, y + 1, 0), coord3d(140, y, 0), cat);
  if (e1 != null || e2 != null) return "catenary " + y + ": " + e1 + " " + e2;
  local e = command_x.build_depot(pl, coord3d(140, y + 1, 0), rdesc);
  if (e != null) return "depot " + y + ": " + e;
  local depot = depot_x(140, y + 1, 0);
  local pick = function(name) { foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) if (v.get_name() == name) return v; return null; };
  local cnv = null;
  foreach (n in names) {
    local v = pick(n);
    if (v == null) return "no vehicle " + n;
    depot.append_vehicle(pl, cnv == null ? convoy_x(0) : cnv, v);
    local list = depot.get_convoy_list();
    cnv = list[list.len() - 1];
  }
  if (cnv.get_vehicles().len() != cars) return "cars " + cnv.get_vehicles().len() + " at " + y;
  cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(coord3d(west[1][1], y, 0), 0, 0), schedule_entry_x(coord3d(east[1][1], y, 0), 0, 0)]));
  depot.start_convoy(pl, cnv);
  return "";
};

s = line(250, ["pak256_train_station_both", [106, 107, 108]], ["pak256_train_station_bridge", [172, 173, 174]],
         ["pak256_express_emu_lead", "pak256_express_emu_middle", "pak256_express_emu_tail"], 4);
if (s != "") return s;
s = line(300, ["pak256_train_station_terminus", [100, 101, 102]], ["pak256_train_station_terminus", [180, 179, 178]],
         ["pak256_diesel_loco_2", "pak256_passenger_coach_2", "pak256_passenger_coach_2"], 3);
if (s != "") return s;
foreach (c in city_list_x()) c.change_size(300);
return "ok";
