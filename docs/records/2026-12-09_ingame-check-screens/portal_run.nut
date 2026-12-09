// 坑口に車両がかかったまま止まる場面（#421。tools/vehicle_check/portal_train.nut を、道の種類・車両・車庫を替えられるようにした物）。MIT License。
// 呼ぶ側が先頭に次を足す（Game.sq_file(path, head=…)）:
//   OX, OY（線路の西の端）, WT（wt_rail か wt_monorail）, WAY, TUN, STOP, DEPOT, CAR, TR（付随車。無ければ ""）。
// 丘（高さ 2）を貫くトンネルの西の口 OX+9、東の口 OX+15。東の口の外（OX+16）に 1 タイルの駅。車両は駅で満載まで待って止まる。
local pl = player_x(0);
local s = "";
function chk(n, v) { if (v != null) s += n + "=[" + v + "] "; return v != null; }
for (local k = 0; k < 2; k++) {
  for (local x = OX + 10; x <= OX + 15; x++) for (local yy = OY - 2; yy <= OY + 3; yy++) command_x.grid_raise(pl, coord3d(x, yy, 0));
}
chk("west", command_x(tool_build_way).work(pl, coord3d(OX, OY, 0), coord3d(OX + 9, OY, 0), WAY));
chk("tunnel", command_x(tool_build_tunnel).work(pl, coord3d(OX + 9, OY, 0), TUN));
chk("east", command_x(tool_build_way).work(pl, coord3d(OX + 15, OY, 0), coord3d(OX + 26, OY, 0), WAY));
chk("stopE", command_x(tool_build_station).work(pl, coord3d(OX + 16, OY, 0), STOP));
chk("stopW", command_x(tool_build_station).work(pl, coord3d(OX + 3, OY, 0), STOP));
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) {
  if (d.get_waytype() == WT && d.get_name() == DEPOT) { depot_desc = d; break; }
}
if (depot_desc == null) return s + "no depot " + DEPOT;
if (chk("depot", command_x.build_depot(pl, coord3d(OX, OY, 0), depot_desc))) return s + "failed";
local depot = depot_x(OX, OY, 0);
local pick = function(name) { foreach (v in vehicle_desc_x.get_available_vehicles(WT)) if (v.get_name() == name) return v; return null; };
local car = pick(CAR), tr = (TR == "") ? null : pick(TR);
if (car == null || (TR != "" && tr == null)) return s + "no vehicles";
depot.append_vehicle(pl, convoy_x(0), car);
local list = depot.get_convoy_list();
local cnv = list[list.len() - 1];
if (tr != null) depot.append_vehicle(pl, cnv, tr);
cnv.change_schedule(pl, schedule_x(WT, [schedule_entry_x(coord3d(OX + 16, OY, 0), 100, 0), schedule_entry_x(coord3d(OX + 3, OY, 0), 0, 0)]));
depot.start_convoy(pl, cnv);
if (s != "") return s + "failed";
return "ok";
