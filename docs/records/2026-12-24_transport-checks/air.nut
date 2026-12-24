// 1 升の滑走路の確かめ（#1076）。先頭で SC を定義する: [id, A, B]、A/B = [kind, x, y, dx, dy]。
// kind: "long"（長い滑走路。今の空港と同じ並び）、"one"（滑走路 1 升。(dx,dy) は滑走路から誘導路の向き）、"two"（1 升の滑走路 2 本を誘導路でつなぐ）。
local pl = player_x(0);
local out = "";
local function way(a, b, name) {
  local e = command_x(tool_build_way).work(player_x(0), a, b, name);
  return e == null ? "" : "[" + name + ": " + e + "]";
}
local function c(x, y) { return coord3d(x, y, 0); }
// 1 升の道は、始点と終点が同じ指定では敷けない。2 升敷いて 1 升を撤去する
local function one(x, y, ex, ey) {
  local m = way(c(x, y), c(x + ex, y + ey), "pak256_runway");
  local e = command_x(tool_remove_way).work(player_x(0), c(x + ex, y + ey), c(x + ex, y + ey), "" + wt_air);
  return m + (e == null ? "" : "[remove: " + e + "]");
}
local hangar = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "pak256_hangar") hangar = d;
local plane = null;
foreach (v in vehicle_desc_x.get_available_vehicles(wt_air)) if (v.get_name() == "pak256_airliner") plane = v;

// 返り値 {stop=[x,y], depot=[x,y], msg, rw=[[x,y],...]}
local function airport(a) {
  local k = a[0], x = a[1], y = a[2], dx = a[3], dy = a[4];
  local r = { msg = "", rw = [] };
  if (k == "one") {
    local px = -dy, py = dx;  // 誘導路に直角の向き
    r.msg += one(x, y, -dx, -dy);
    r.msg += way(c(x + 4 * dx, y + 4 * dy), c(x, y), "pak256_taxiway");
    r.msg += way(c(x + 2 * dx, y + 2 * dy), c(x + 2 * dx + 2 * px, y + 2 * dy + 2 * py), "pak256_taxiway");
    r.stop <- [x + 4 * dx, y + 4 * dy];
    r.depot <- [x + 2 * dx + 2 * px, y + 2 * dy + 2 * py];
    r.rw.append([x, y]);
  }
  else if (k == "two") {
    r.msg += one(x, y, -1, 0);
    r.msg += one(x + 6, y, 1, 0);
    r.msg += way(c(x + 6, y), c(x, y), "pak256_taxiway");
    r.msg += way(c(x + 2, y), c(x + 2, y + 2), "pak256_taxiway");
    r.msg += way(c(x + 4, y), c(x + 4, y + 2), "pak256_taxiway");
    r.stop <- [x + 2, y + 2];
    r.depot <- [x + 4, y + 2];
    r.rw.append([x, y]);
    r.rw.append([x + 6, y]);
  }
  else if (k == "cross") {  // (x,y) が分かれ目。西に着陸用、東に離陸用の 1 升、南に乗り場、北に格納庫
    r.msg += one(x - 1, y, -1, 0);
    r.msg += one(x + 1, y, 1, 0);
    r.msg += way(c(x + 1, y), c(x - 1, y), "pak256_taxiway");
    r.msg += way(c(x, y), c(x, y + 1), "pak256_taxiway");
    r.msg += way(c(x, y), c(x, y - 1), "pak256_taxiway");
    r.stop <- [x, y + 1];
    r.depot <- [x, y - 1];
    r.rw.append([x - 1, y]);
    r.rw.append([x + 1, y]);
  }
  else if (k == "crossv") {  // 北に着陸用、南に離陸用。西に乗り場、東に格納庫
    local m1 = way(c(x, y - 1), c(x, y - 2), "pak256_runway");
    local m2 = way(c(x, y + 1), c(x, y + 2), "pak256_runway");
    local r1 = command_x(tool_remove_way).work(player_x(0), c(x, y - 2), c(x, y - 2), "" + wt_air);
    local r2 = command_x(tool_remove_way).work(player_x(0), c(x, y + 2), c(x, y + 2), "" + wt_air);
    r.msg += m1 + m2;
    r.msg += way(c(x, y + 1), c(x, y - 1), "pak256_taxiway");
    r.msg += way(c(x, y), c(x - 1, y), "pak256_taxiway");
    r.msg += way(c(x, y), c(x + 1, y), "pak256_taxiway");
    r.stop <- [x - 1, y];
    r.depot <- [x + 1, y];
    r.rw.append([x, y - 1]);
    r.rw.append([x, y + 1]);
  }
  else {  // long
    local n = 14;
    r.msg += way(c(x, y), c(x + n, y), "pak256_runway");
    r.msg += way(c(x + 2, y + 3), c(x + n - 2, y + 3), "pak256_taxiway");
    r.msg += way(c(x + 2, y + 3), c(x + 2, y), "pak256_taxiway");
    r.msg += way(c(x + n - 2, y + 3), c(x + n - 2, y), "pak256_taxiway");
    r.msg += way(c(x + 5, y + 3), c(x + 5, y + 5), "pak256_taxiway");
    r.msg += way(c(x + 9, y + 3), c(x + 9, y + 5), "pak256_taxiway");
    r.stop <- [x + 5, y + 5];
    r.depot <- [x + 9, y + 5];
    r.rw.append([x, y]);
    r.rw.append([x + n, y]);
  }
  local e = command_x(tool_build_station).work(pl, c(r.stop[0], r.stop[1]), "pak256_airport");
  if (e != null) r.msg += "[stop: " + e + "]";
  e = command_x.build_depot(pl, c(r.depot[0], r.depot[1]), hangar);
  if (e != null) r.msg += "[depot: " + e + "]";
  return r;
}

foreach (s in SC) {
  local a = airport(s[1]), b = airport(s[2]);
  out += s[0] + " way=";
  foreach (p in a.rw) { local w = tile_x(p[0], p[1], 0).get_way(wt_air); out += " " + (w ? w.get_desc().get_name() : "none"); }
  out += " ribi";
  foreach (p in a.rw) out += " A" + tile_x(p[0], p[1], 0).get_way_dirs(wt_air);
  foreach (p in b.rw) out += " B" + tile_x(p[0], p[1], 0).get_way_dirs(wt_air);
  out += " " + a.msg + b.msg;
  local depot = depot_x(a.depot[0], a.depot[1], 0);
  local n = s.len() > 3 ? s[3] : 1;
  for (local i = 0; i < n; i++) {
    depot.append_vehicle(pl, convoy_x(0), plane);
    local list = depot.get_convoy_list();
    local cnv = list[list.len() - 1];
    cnv.change_schedule(pl, schedule_x(wt_air, [schedule_entry_x(c(a.stop[0], a.stop[1]), 0, 0), schedule_entry_x(c(b.stop[0], b.stop[1]), 0, 0)]));
    depot.start_convoy(pl, cnv);
    out += " #" + cnv.id + "," + a.stop[0] + "," + a.stop[1] + "," + b.stop[0] + "," + b.stop[1] + "," + s[0] + "_" + i + "#";
  }
  out += "; ";
}
return out;
