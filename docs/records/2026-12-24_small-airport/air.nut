// 撤去の要らない小さい空港（#1079）。先頭で SC を定義する: [id, L, i, side, axis, x]
// axis="h": 滑走路は (x,y)〜(x+L-1,y)。axis="v": (x,y)〜(x,y+L-1)。i は誘導路がつながる滑走路の升（西・北から 0）、side は出る向き。
// 出る升の 1 つ先が分かれ目で、その左右に乗り場と格納庫。A は y=100、B は y=190 に同じ形を作る。
local pl = player_x(0);
local out = "";
local function way(a, b, name) {
  local e = command_x(tool_build_way).work(player_x(0), a, b, name);
  return e == null ? "" : "[" + name + ": " + e + "]";
}
local function c(x, y) { return coord3d(x, y, 0); }
local hangar = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "pak256_hangar") hangar = d;
local plane = null;
foreach (v in vehicle_desc_x.get_available_vehicles(wt_air)) if (v.get_name() == "pak256_airliner") plane = v;
local DIR = { N = [0, -1], S = [0, 1], E = [1, 0], W = [-1, 0] };

local function airport(s, y) {
  local L = s[1], i = s[2], d = DIR[s[3]], h = s[4] == "h", x = s[5];
  local r = { msg = "" };
  local ex = h ? x + L - 1 : x, ey = h ? y : y + L - 1;
  local ax = h ? x + i : x, ay = h ? y : y + i;
  r.msg += way(c(x, y), c(ex, ey), "pak256_runway");
  local jx = ax + d[0], jy = ay + d[1];
  local px = -d[1], py = d[0];
  r.msg += way(c(ax, ay), c(jx, jy), "pak256_taxiway");
  r.msg += way(c(jx, jy), c(jx + px, jy + py), "pak256_taxiway");
  r.msg += way(c(jx, jy), c(jx - px, jy - py), "pak256_taxiway");
  r.stop <- [jx + px, jy + py];
  r.depot <- [jx - px, jy - py];
  local e = command_x(tool_build_station).work(player_x(0), c(r.stop[0], r.stop[1]), "pak256_airport");
  if (e != null) r.msg += "[stop: " + e + "]";
  e = command_x.build_depot(player_x(0), c(r.depot[0], r.depot[1]), hangar);
  if (e != null) r.msg += "[depot: " + e + "]";
  r.ribi <- "";
  for (local k = 0; k < L; k++) r.ribi += tile_x(h ? x + k : x, h ? y : y + k, 0).get_way_dirs(wt_air) + ".";
  return r;
}

foreach (s in SC) {
  local a = airport(s, 100), b = airport(s, 190);
  out += s[0] + " ribi=" + a.ribi + "/" + b.ribi + " " + a.msg + b.msg;
  local depot = depot_x(a.depot[0], a.depot[1], 0);
  depot.append_vehicle(pl, convoy_x(0), plane);
  local list = depot.get_convoy_list();
  local cnv = list[list.len() - 1];
  cnv.change_schedule(pl, schedule_x(wt_air, [schedule_entry_x(c(a.stop[0], a.stop[1]), 0, 0), schedule_entry_x(c(b.stop[0], b.stop[1]), 0, 0)]));
  depot.start_convoy(pl, cnv);
  out += " #" + cnv.id + "," + a.stop[0] + "," + a.stop[1] + "," + b.stop[0] + "," + b.stop[1] + "," + s[0] + "#; ";
}
return out;
