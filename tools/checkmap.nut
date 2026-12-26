// 検証マップ（tools/checkmap.py。#1167）の置き方。MIT License。
// AMI の addons/ami/ingame/beta_check.nut（128na/simutrans-addon-dev の c0529047。MIT）の置き方を、pak256 の物に合わせて写した。
// checkmap.py がこの定義の後に「r("鍵", 関数(…));」の呼び出しを足して流す。関数は、置けたら null、置けなければ理由の文字列を返す。
// 座標の x が 512 以上の所（降雪の台地）は、地面の高さを足す。
local pl = player_x(0), pub = player_x(1);
local out = "";
local flat = {};  // 鍵 → "形|理由"（坂・斜めに置けず形が欠けた物）
local mark = command_x(tool_set_marker);
local DEPOT_MO = {road = mo_depot_road, track = mo_depot_rail, tram_track = mo_depot_tram, monorail_track = mo_depot_monorail,
                  maglev_track = mo_depot_maglev, narrowgauge_track = mo_depot_narrowgauge, water = mo_depot_water, air = mo_depot_air};
// 路面軌道の way は、タイルの上では track の way として読む（本体の tram_track は track_wt の system_type 7）
local WT = {road = wt_road, track = wt_rail, tram_track = wt_rail, monorail_track = wt_monorail, maglev_track = wt_maglev,
            narrowgauge_track = wt_narrowgauge, water = wt_water, air = wt_air};
// 車両と予定表の waytype（路面軌道は wt_tram）
local VWT = {road = wt_road, track = wt_rail, tram_track = wt_tram, monorail_track = wt_monorail, maglev_track = wt_maglev,
             narrowgauge_track = wt_narrowgauge, water = wt_water, air = wt_air};

function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
function c(x, y, z = 0) { return coord3d(x, y, z + gz(x)); }
function g(x, y) { return coord3d(x, y, square_x(x, y).get_ground_tile().z); }
function err(v) { return v == null ? null : "" + v; }
const TREE_AGE = 240;  // 月。これより若いと苗の大きさで見分けにくい
const TREE_OLD = 600;  // 月。本体は 704 か月で枯らすので、開いて時間が経っても残る樹齢まで
function at(x, y) { return square_x(x, y).get_ground_tile(); }
function at_up(x, y, up) { return up == 0 ? at(x, y) : square_x(x, y).get_tile_at_height(at(x, y).z + up); }
function name_of(o) { return o == null ? "-" : o.get_desc().get_name(); }
function expect(o, n) { local got = name_of(o); return got == n ? null : "置いた升にあるのは " + got; }
function way_of(n) { local d = way_desc_x(n); return d.is_valid() ? d : null; }
function building_of(n) { local d = building_desc_x(n); return d.is_valid() ? d : null; }

function r(key, why) { if (why != null) out += "NG " + key + "|" + why + "\n"; }
function label(x, y, text) {
  local e = err(mark.work(pl, c(x, y), text));
  if (e != null) r("label " + x + "," + y, e);
}

// 道を (x1,y1) から (x2,y2) へ直線で敷く
function line(wd, x1, y1, x2, y2) { return err(command_x.build_way(pl, c(x1, y1), c(x2, y2), wd, true)); }

// ---- 道・高架・way-object: 直線 → 斜め → 直線 → 坂 1 段 → 端の 1 本
local PATH = [[0,0],[1,0],[2,0],[3,0],[3,1],[4,1],[4,2],[5,2],[5,3],[6,3],[7,3],[8,3],[9,3],[10,3]];
local RAMP_AT = 11, RAISED = [[9,3],[10,3]];

function way_at(x, y, wt, elev) {
  if (!elev) return at(x, y).get_way(wt);
  local z0 = at(x, y).z;
  for (local dz = 1; dz <= 3; dz++) {
    local t = square_x(x, y).get_tile_at_height(z0 + dz);
    if (t != null && t.get_way(wt) != null) return t.get_way(wt);
  }
  return null;
}

function lay_steps(d, x, y, i, j) {
  for (local k = i; k <= j; k++) {
    local a = PATH[k - 1], b = PATH[k];
    local e = err(command_x.build_way(pl, g(x + a[0], y + a[1]), g(x + b[0], y + b[1]), d, true));
    if (e != null) return "build_way " + k + ": " + e;
  }
  return null;
}

function laid(d, wt, elev, x, y, tiles) {
  foreach (p in tiles) {
    local w = way_at(x + p[0], y + p[1], wt, elev);
    if (w == null || w.get_desc().get_name() != d.get_name()) return "way が無い升 " + p[0] + "," + p[1];
  }
  return null;
}

// d を PATH の形に敷く。{why = 直線も敷けない理由か null, shape = 欠けた形（"形|理由"）か null, tiles = 敷いた升}
function lay_path(d, wt, elev, x, y) {
  local head = PATH.slice(0, 4), e = lay_steps(d, x, y, 1, 3);
  if (e == null) e = laid(d, wt, elev, x, y, head);
  if (e != null) return {why = e, shape = null, tiles = head};
  local flat_part = PATH.slice(0, RAMP_AT);
  e = lay_steps(d, x, y, 4, RAMP_AT - 1);
  if (e == null) e = laid(d, wt, elev, x, y, flat_part);
  if (e != null) {
    local tiles = [];
    for (local k = 0; k <= 10; k++) tiles.append([k, 0]);
    local se = err(command_x.build_way(pl, g(x + 3, y), g(x + 10, y), d, true));
    if (se == null) se = laid(d, wt, elev, x, y, tiles);
    return {why = se, shape = "直線だけ|" + e, tiles = tiles};
  }
  local rr = PATH[RAMP_AT];
  foreach (p in RAISED) if (e == null) e = err(command_x.set_slope(pl, c(x + p[0], y + p[1]), slope.all_up_slope));
  if (e == null) e = err(command_x.set_slope(pl, c(x + rr[0], y + rr[1]), 12));
  if (e == null) e = lay_steps(d, x, y, RAMP_AT, PATH.len() - 1);
  if (e == null) e = laid(d, wt, elev, x, y, PATH);
  if (e == null) return {why = null, shape = null, tiles = PATH};
  command_x.set_slope(pl, c(x + rr[0], y + rr[1]), slope.flat);
  foreach (p in RAISED) command_x.set_slope(pl, c(x + p[0], y + p[1], 1), slope.all_down_slope);
  return {why = null, shape = "直線と斜め|" + e, tiles = flat_part};
}

function check_way(key, n, wt, elev, under, x, y) {
  local d = way_of(n);
  if (d == null) return "desc が無い";
  if (wt == "power") {  // 送電線は way でなく、名前も script から読めない。敷いた升にあるかだけを見る
    local e = line(d, x, y, x + 10, y);
    if (e != null) return "build_way: " + e;
    return at(x + 4, y).find_object(mo_powerline) != null ? null : "送電線が無い";
  }
  if (under != null) {  // 上に重ねる併用軌道は、下の道の上に敷く
    local u = way_of(under);
    local e = line(u, x, y, x + 8, y);
    if (e != null) return "下の道: " + e;
    e = line(d, x, y, x + 8, y);
    if (e != null) return "build_way: " + e;
    return expect(at(x + 4, y).get_way(WT[wt]), n);
  }
  local p = lay_path(d, WT[wt], elev, x, y);
  if (p.why == null && p.shape != null) flat[key] <- p.shape;
  return p.why;
}

// 川は道具 tool_build_way で公共が敷く（直線だけ）
function check_river(n, x, y) {
  local e = err(command_x(tool_build_way).work(pub, c(x, y), c(x + 9, y), n));
  if (e != null) return "build_way: " + e;
  return expect(at(x + 4, y).get_way(wt_water), n);
}

function check_wayobj(key, n, wt, electric, carrier, x, y) {
  local d = wayobj_desc_x(n);
  if (!d.is_valid()) return "desc が無い";
  local cd = way_of(carrier);
  if (cd == null) return "載せる道 " + carrier + " が無い";
  local p = lay_path(cd, WT[wt], false, x, y);
  if (p.why != null) return "carrier: " + p.why;
  local a = p.tiles[0], b = p.tiles[p.tiles.len() - 1];
  local we = err(command_x.build_wayobj(pl, g(x + a[0], y + a[1]), g(x + b[0], y + b[1]), d));
  if (we != null) return "build_wayobj: " + we;
  foreach (q in p.tiles) {
    local got = name_of(at(x + q[0], y + q[1]).find_object(mo_wayobj));
    if (got != n) return "升 " + q[0] + "," + q[1] + " は " + got;
  }
  local el = at(x + 1, y).get_way(WT[wt]).is_electrified();
  if (el != electric) return electric ? "電化されていない" : "電化されている";
  if (p.shape != null) flat[key] <- p.shape;
  return null;
}

function check_bridge(n, x, y) {
  local d = bridge_desc_x(n);
  if (!d.is_valid()) return "desc が無い";
  local e = err(command_x.build_bridge(pl, c(x + 1, y), c(x + 7, y), d));
  if (e != null) return "build_bridge: " + e;
  return expect(at(x + 1, y).find_object(mo_bridge), n);
}

function check_tunnel(n, x, y) {
  if (!tunnel_desc_x(n).is_valid()) return "desc が無い";
  for (local k = 3; k <= 5; k++) for (local h = 0; h < 2; h++) {
    local e = err(command_x.set_slope(pl, c(x + k, y, h), slope.all_up_slope));
    if (e != null) return "raise: " + e;
  }
  local e = err(command_x.set_slope(pl, c(x + 2, y), 24));
  if (e == null) e = err(command_x.set_slope(pl, c(x + 6, y), 56));
  if (e != null) return "ramp: " + e;
  e = err(command_x(tool_build_tunnel).work(pl, c(x + 2, y), n));
  if (e != null) return "build_tunnel: " + e;
  return expect(at(x + 2, y).find_object(mo_tunnel), n);
}

function check_depot(n, wt, carrier, x, y) {
  local d = building_of(n);
  if (d == null) return "desc が無い";
  local e = line(way_of(carrier), x, y, x + 6, y);
  if (e != null) return "build_way: " + e;
  e = err(command_x.build_depot(pl, c(x, y), d));
  if (e != null) return "build_depot: " + e;
  return expect(at(x, y).find_object(DEPOT_MO[wt]), n);
}

// 停留所: ns なら南北の道に建てる。途中の升に建たなければ（空港の停留所など）道の端の升
function check_stop(n, carrier, x, y, ns) {
  local d = building_of(n);
  if (d == null) return "desc が無い";
  local len = 6;
  local e = line(way_of(carrier), x, y, ns ? x : x + len, ns ? y + len : y);
  if (e != null) return "build_way: " + e;
  local mid = ns ? c(x, y + 3) : c(x + 3, y);
  local end = ns ? c(x, y + len) : c(x + len, y);
  e = err(command_x.build_station(pl, mid, d));
  local p = mid;
  if (e != null) { e = err(command_x.build_station(pl, end, d)); p = end; }
  if (e != null) return "build_station: " + e;
  return expect(at(p.x, p.y).find_object(mo_building), n);
}

// 駅の付属の建物: 運び手の道の行き止まりに停留所を建て、その東隣に建てる
// ribi は向きの方角（南 4・東 2・北 1・西 8）。w, h はその向きで占める升の数。
// bay があれば、建物の空いた口の升へ外から道を引き、行き止まりに車庫 bay を置く（3×3 の格納庫）
function check_extension(n, carrier, stop, x, y, ribi, w, h, bay) {
  local d = building_of(n);
  if (d == null) return "desc が無い";
  local s = building_of(stop);
  if (s == null) return "付属先の停留所 " + stop + " が無い";
  local e = line(way_of(carrier), x, y, x, y + 2);
  if (e != null) return "build_way: " + e;
  e = err(command_x.build_station(pl, c(x, y + 2), s));
  if (e != null) return "build_station: " + e;
  e = err(command_x.build_station(pl, c(x + 1, y + 2), d, ribi));
  if (e != null) return "build_station(付属): " + e;
  local x1 = 9999, y1 = 9999, x2 = -1, y2 = -1;
  for (local j = y - 4; j <= y + 8; j++) for (local i = x + 1; i <= x + 7; i++) {
    if (name_of(at(i, j).find_object(mo_building)) != n) continue;
    if (i < x1) x1 = i;
    if (i > x2) x2 = i;
    if (j < y1) y1 = j;
    if (j > y2) y2 = j;
  }
  if (x2 < 0) return "置いた物が無い";
  if (x2 - x1 + 1 != w || y2 - y1 + 1 != h) return "占める升が " + (x2 - x1 + 1) + "x" + (y2 - y1 + 1) + "（要るのは " + w + "x" + h + "）";
  local open = [];
  for (local j = y1; j <= y2; j++) for (local i = x1; i <= x2; i++)
    if (name_of(at(i, j).find_object(mo_building)) != n) open.append([i, j]);
  // 車庫の名前の対応が切れたときに、穴が空いたまま写らないように、空いた升があるのに車庫が無ければ理由を返す
  if (bay == null) return open.len() == 0 ? null : "空いた升が " + open.len() + " つあるのに、置く車庫（" + n + "_bay）が無い";
  local b = building_of(bay);
  if (b == null) return "車庫 " + bay + " の desc が無い";
  if (open.len() != 1) return "空いた升が " + open.len() + " つ";
  local mx = open[0][0], my = open[0][1];
  e = line(way_of(carrier), mx + mx - (x1 + x2) / 2, my + my - (y1 + y2) / 2, mx, my);
  if (e != null) return "build_way(口の升): " + e;
  e = err(command_x.build_depot(pl, c(mx, my), b));
  if (e != null) return "build_depot: " + e;
  return expect(at(mx, my).find_object(mo_depot_air), bay);
}

// 街の建物・名所・役場・本社: 1 文字目は気候の制限を外す、2 文字目は向き
function check_house(n, x, y, rot) {
  local e = err(command_x(tool_build_house).work(pub, c(x, y), "1" + rot + n));
  if (e != null) return "build_house: " + e;
  return expect(at(x, y).find_object(mo_building), n);
}

function check_factory(n, x, y) {
  local e = err(command_x(tool_build_factory).work(pl, c(x, y), "1050," + n));
  if (e != null) return "build_factory: " + e;
  return expect(at(x, y).find_object(mo_building), n);
}

// 樹齢は乱数（"11,"）で、若い木は苗の大きさで見分けられないので、育った木になるまで植え直す
function check_tree(n, x, y) {
  for (local i = 0; i < 40; i++) {
    local e = err(command_x(tool_plant_tree).work(pub, c(x, y), "11," + n));
    if (e != null) return "plant_tree: " + e;
    local t = at(x, y).find_object(mo_tree);
    if (t == null || (t.get_age() >= TREE_AGE && t.get_age() <= TREE_OLD) || i == 39) break;
    command_x(tool_remover).work(pub, c(x, y));
  }
  return expect(at(x, y).find_object(mo_tree), n);
}

// 街の車は輪の道に 1 台ずつ出す（走り続けても同じ升の範囲にいる）。
// 出た車の種類は script から読めない（本体は無い名前だと別の車を無作為に出すので、名前は dat から拾った物を渡す）
function check_citycar(n, road, x, y) {
  local d = way_of(road);
  local e = line(d, x, y, x + 5, y);
  if (e == null) e = line(d, x + 5, y, x + 5, y + 3);
  if (e == null) e = line(d, x + 5, y + 3, x, y + 3);
  if (e == null) e = line(d, x, y + 3, x, y);
  if (e != null) return "build_way: " + e;
  e = command_x(tool_add_citycar).work(pub, c(x + 2, y), n);
  if (e != null) return "add_citycar: " + e;
  return at(x + 2, y).find_object(mo_city_car) != null ? null : "車が無い";
}

// 地面の見本: 1 段と 2 段の丘を作ってから気候を塗る（地形を変えると気候が高さで決まり直る）
function check_terrain(nr, x, y) {
  for (local yy = y + 1; yy <= y + 3; yy++) for (local xx = x + 1; xx <= x + 3; xx++) command_x.grid_raise(pub, coord3d(xx, yy, gz(x)));
  command_x.grid_raise(pub, coord3d(x + 2, y + 2, gz(x) + 1));
  local e = err(command_x(tool_set_climate).work(pub, coord3d(x, y, 0), coord3d(x + 7, y + 5, 0), "" + nr));
  if (e != null) return e;
  local got = square_x(x + 4, y + 4).get_climate();
  return got == nr ? null : "気候が " + got + "（要るのは " + nr + "）";
}

function check_sign(n, wt, carrier, x, y) {
  local sd = null;
  foreach (s in sign_desc_x.get_available_signs(WT[wt])) if (s.get_name() == n) sd = s;
  if (sd == null) return "desc が無い";
  local e = line(way_of(carrier), x, y, x + 5, y);
  if (e != null) return "build_way: " + e;
  e = err(command_x.build_sign_at(pl, c(x + 2, y), sd));
  if (e != null) return "build_sign_at: " + e;
  local t = at(x + 2, y);
  local o = t.find_object(mo_roadsign);
  if (o == null) o = t.find_object(mo_signal);
  return expect(o, n);
}

// 踏切: 1 本目の道を東西、2 本目の道を南北に横切らせて、交わる升の両方が踏切か
function check_crossing(a_way, a_wt, b_way, b_wt, x, y) {
  local a = way_of(a_way), b = way_of(b_way);
  if (a == null || b == null) return "道の desc が無い";
  local e = line(a, x, y + 1, x + 5, y + 1);
  if (e == null) e = line(b, x + 2, y, x + 2, y + 2);
  if (e != null) return "build_way: " + e;
  local t = at(x + 2, y + 1), p = t.get_way(WT[a_wt]), q = t.get_way(WT[b_wt]);
  if (p == null || q == null) return "道が無い";
  return p.is_crossing() && q.is_crossing() ? null : "踏切になっていない";
}

// ---- 港と岸壁: 升の南に海を掘る。北の岸（坂）に桟橋など、南の平らな岸に岸壁
function make_sea(x, y) {
  local sea_z = gz(x);
  for (local yy = y + 4; yy <= y + 10; yy++) for (local xx = x + 2; xx <= x + 13; xx++) command_x.grid_lower(pub, coord3d(xx, yy, sea_z));
  local e = err(command_x(tool_change_water_height).work(pub, coord3d(x + 7, y + 7, sea_z - 1), "1"));
  for (local yy = y + 11; yy <= y + 13; yy++) for (local xx = x + 2; xx <= x + 13; xx++) command_x.grid_lower(pub, coord3d(xx, yy, sea_z));
  return e;
}

function check_harbour(n, x, y, quay) {
  local e = make_sea(x, y);
  if (e != null) return "water: " + e;
  local tried = "";
  local ys = quay ? [y + 11, y + 12, y + 10] : [y + 3, y + 4, y + 2];
  foreach (yy in ys) {
    local p = coord3d(x + 7, yy, at(x + 7, yy).z);
    e = err(command_x(tool_build_station).work(pl, p, n));
    if (e == null) return expect(at(x + 7, yy).find_object(mo_building), n);
    tried += " y+" + (yy - y) + ":" + e;
  }
  return "build_station:" + tried;
}

// ---- 車両: 道の西の端の車庫から出し、停車場 2 つの予定で、最初の停車場で積載 100% を待たせる
// stops: [[x, y], [x, y]]。編成の番号を out に "ID 鍵 番号" で返す
function vehicle_desc(wt, n) { foreach (v in vehicle_desc_x.get_available_vehicles(wt)) if (v.get_name() == n) return v; return null; }

function start_convoy(key, dx, dy, wt, names, stops) {
  local wt_ = VWT[wt];
  local depot = depot_x(dx, dy, at(dx, dy).z);
  local cnv = null;
  foreach (i, n in names) {
    // 連結の条件で決まる相手は、本体が先に付ける（高速の電車・低床の路面電車）。もう並んでいる車両は足さない
    if (cnv != null) { local now = cnv.get_vehicles(); if (now.len() > i && now[i].get_name() == n) continue; }
    local v = vehicle_desc(wt_, n);
    if (v == null) return "車両 " + n + " が車庫で買えない";
    depot.append_vehicle(pl, cnv == null ? convoy_x(0) : cnv, v);
    if (cnv == null) { local list = depot.get_convoy_list(); cnv = list[list.len() - 1]; }
  }
  local got = [];
  foreach (v in cnv.get_vehicles()) got.append(v.get_name());
  local same = got.len() == names.len();
  if (same) foreach (i, n in names) if (got[i] != n) same = false;
  if (!same) return "編成が " + got.reduce(function(a, b) { return a + "," + b; }) + "（要るのは " + names.reduce(function(a, b) { return a + "," + b; }) + "）";
  local entries = [schedule_entry_x(c(stops[0][0], stops[0][1]), 100, 0), schedule_entry_x(c(stops[1][0], stops[1][1]), 0, 0)];
  cnv.change_schedule(pl, schedule_x(wt_, entries));
  depot.start_convoy(pl, cnv);
  out += "ID " + key + "|" + cnv.id + "\n";
  return null;
}

// 陸の道（道路・線路など）: (x, y) に車庫、x+6〜8 と x+11〜13 に停車場
function check_vehicle_land(key, n, wt, way, depot, stop, wire, names, x, y) {
  local e = line(way_of(way), x, y, x + 14, y);
  if (e != null) return "build_way: " + e;
  local dd = building_of(depot), sd = building_of(stop);
  if (dd == null || sd == null) return "車庫か停車場が無い";
  e = err(command_x.build_depot(pl, c(x, y), dd));
  if (e != null) return "build_depot: " + e;
  foreach (sx in [6, 7, 8, 11, 12, 13]) {
    e = err(command_x.build_station(pl, c(x + sx, y), sd));
    if (e != null) return "build_station: " + e;
  }
  if (wire != null) {
    e = err(command_x.build_wayobj(pl, c(x, y), c(x + 14, y), wayobj_desc_x(wire)));
    if (e != null) return "build_wayobj: " + e;
  }
  return start_convoy(key, x, y, wt, names, [[x + 8, y], [x + 13, y]]);
}

// 船: 運河に船着き場 2 つ、南の脇の行き止まりに車庫
function check_vehicle_water(key, n, way, depot, stop, names, x, y) {
  local wd = way_of(way);
  local e = line(wd, x, y, x + 14, y);
  if (e == null) e = line(wd, x + 2, y, x + 2, y + 1);
  if (e != null) return "build_way: " + e;
  local dd = building_of(depot), sd = building_of(stop);
  if (dd == null || sd == null) return "車庫か船着き場が無い";
  e = err(command_x.build_depot(pl, c(x + 2, y + 1), dd));
  if (e != null) return "build_depot: " + e;
  foreach (sx in [6, 7, 12, 13]) {
    e = err(command_x.build_station(pl, c(x + sx, y), sd));
    if (e != null) return "build_station: " + e;
  }
  return start_convoy(key, x + 2, y + 1, "water", names, [[x + 7, y], [x + 13, y]]);
}

// 飛行機: 誘導路から南へ出した行き止まりに停車場 2 つと格納庫
function check_vehicle_air(key, n, way, depot, stop, names, x, y) {
  local wd = way_of(way);
  local e = line(wd, x, y, x + 14, y);
  foreach (dx in [2, 6, 12]) if (e == null) e = line(wd, x + dx, y, x + dx, y + 2);
  if (e != null) return "build_way: " + e;
  local dd = building_of(depot), sd = building_of(stop);
  if (dd == null || sd == null) return "格納庫か停車場が無い";
  e = err(command_x.build_depot(pl, c(x + 2, y + 2), dd));
  if (e != null) return "build_depot: " + e;
  foreach (dx in [6, 12]) {
    e = err(command_x.build_station(pl, c(x + dx, y + 2), sd));
    if (e != null) return "build_station: " + e;
  }
  return start_convoy(key, x + 2, y + 2, "air", names, [[x + 6, y + 2], [x + 12, y + 2]]);
}
