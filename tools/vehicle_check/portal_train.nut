// 線路のトンネルの東の口に列車がかかったまま止まる場面（#412）。MIT License。
// 使い方は docs/game-check.md の「車両を決まった位置に置いて撮る」。
// 変数 OX, OY（線路の西の端）は、呼ぶ側が先頭に足してもよい（Game.sq_file の head=）。無ければ 100, 100。
// 東西の線路に、高さ 2 の丘（OX+10〜OX+15）を貫く AMI のトンネル（西の口 OX+9、東の口 OX+15）を掘り、東の口の外（OX+16）に
// 駅を 1 タイル置く。気動車 + 付随車を車庫（OX）から出し、駅で「満載まで待つ」（積む物が無いので、ずっと止まる）。
// 駅の東の端に先頭が止まり、後ろの車体が東の口にかかる。西にも駅（OX+3）を置くのは、時刻表が 2 つ以上の項目を要るため。
local pl = player_x(0);
local ox = ("OX" in getroottable()) ? OX : 100;
local oy = ("OY" in getroottable()) ? OY : 100;
local WAY = "ami_rail_ballast";
local TUN = "ami_rail_ballast_tunnel";
local STOP = "pak256_train_station";
local s = "";
function chk(n, v) { if (v != null) s += n + "=[" + v + "] "; return v != null; }
// 丘は 2 回（口の坂が 2 段になる）
for (local k = 0; k < 2; k++) {
  for (local x = ox + 10; x <= ox + 15; x++) for (local yy = oy - 2; yy <= oy + 3; yy++) command_x.grid_raise(pl, coord3d(x, yy, 0));
}
chk("west", command_x(tool_build_way).work(pl, coord3d(ox, oy, 0), coord3d(ox + 9, oy, 0), WAY));
chk("tunnel", command_x(tool_build_tunnel).work(pl, coord3d(ox + 9, oy, 0), TUN));
chk("east", command_x(tool_build_way).work(pl, coord3d(ox + 15, oy, 0), coord3d(ox + 26, oy, 0), WAY));
chk("stopE", command_x(tool_build_station).work(pl, coord3d(ox + 16, oy, 0), STOP));
chk("stopW", command_x(tool_build_station).work(pl, coord3d(ox + 3, oy, 0), STOP));
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) {
  if (d.get_waytype() == wt_rail && d.get_name() == "ami_rail_depot") { depot_desc = d; break; }
}
if (depot_desc == null) return s + "no rail depot";
if (chk("depot", command_x.build_depot(pl, coord3d(ox, oy, 0), depot_desc))) return s + "failed";
local depot = depot_x(ox, oy, 0);
local pick = function(name) { foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) if (v.get_name() == name) return v; return null; };
local car = pick("pak256_railcar"), tr = pick("pak256_railcar_trailer");
if (car == null || tr == null) return s + "no vehicles";
depot.append_vehicle(pl, convoy_x(0), car);
local list = depot.get_convoy_list();
local cnv = list[list.len() - 1];
depot.append_vehicle(pl, cnv, tr);
// 東の駅は満載まで待つ（load=100）。時刻表は 2 項目以上でないと変えられない（1 項目は Call function failed）
cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(coord3d(ox + 16, oy, 0), 100, 0), schedule_entry_x(coord3d(ox + 3, oy, 0), 0, 0)]));
depot.start_convoy(pl, cnv);
// 失敗した段があれば s に "<名前>=[理由]" が入る（成功した段は何も足されない）。出力が "ok" だけなら全部通った
if (s != "") return s + "failed";
return "ok";
