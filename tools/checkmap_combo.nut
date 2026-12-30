// 検証マップの「組み合わせ」の区画（tools/checkmap.py。#1167）。MIT License。
// つなぎ目を目で見るための手書きの並び。checkmap.nut の後に足して流し、温暖と降雪の両方に置く。
// combo_N(x, y) は、置けたら null、置けなければ理由を返す。1 区画は 26×24 タイル（checkmap.py の COMBO_W・COMBO_H）。

function seq(list) { foreach (e in list) if (e != null) return e; return null; }
function way(n) { return way_of("pak256_" + n); }
function road_line(n, x1, y1, x2, y2) { return line(way(n), x1, y1, x2, y2); }
function dirs(x, y, wt) { local w = at(x, y).get_way(wt); return w == null ? 0 : w.get_dirs(); }
function ones(n) { local k = 0; while (n > 0) { k += n & 1; n = n >> 1; } return k; }
// 升の道の名前と、置いた物の名前を確かめる。道具の戻り値が空でも、別の物や何も無いことがある
function way_is(x, y, wt, n) { local w = at(x, y).get_way(wt); local got = name_of(w);
  return got == "pak256_" + n ? null : "升 " + x + "," + y + " の道が " + got + "（要るのは " + n + "）"; }
function obj_is(x, y, mo, n) { local got = name_of(at(x, y).find_object(mo));
  return got == "pak256_" + n ? null : "升 " + x + "," + y + " にあるのは " + got + "（要るのは " + n + "）"; }
function need_ways(x, y, wt, count) {
  local got = ones(dirs(x, y, wt));
  return got == count ? null : "升 " + x + "," + y + " の道の向きが " + got + "（要るのは " + count + "）";
}
function raise_hill(x1, y1, x2, y2, levels) {
  for (local h = 0; h < levels; h++)
    for (local y = y1; y <= y2; y++) for (local x = x1; x <= x2; x++) command_x.grid_raise(pub, coord3d(x, y, gz(x1) + h));
}
function station_at(n, x, y) {
  local e = err(command_x.build_station(pl, g(x, y), building_of("pak256_" + n)));
  if (e != null) return n + ": " + e;
  return expect(at(x, y).find_object(mo_building), "pak256_" + n);
}

// 1. 道路の T 字・十字・行き止まりと、街の道路・街どうしの道路のつなぎ目
function combo_1(x, y) {
  return seq([
    road_line("road_city", x + 1, y + 4, x + 21, y + 4),
    road_line("road_city", x + 5, y + 1, x + 5, y + 9),
    road_line("road_city", x + 11, y + 4, x + 11, y + 9),
    road_line("road_inter", x + 1, y + 14, x + 21, y + 14),
    road_line("road_inter", x + 16, y + 4, x + 16, y + 14),
    road_line("road_city", x + 16, y + 1, x + 16, y + 4),
    need_ways(x + 5, y + 4, wt_road, 4),
    need_ways(x + 11, y + 4, wt_road, 3),
    need_ways(x + 16, y + 4, wt_road, 4),
    need_ways(x + 16, y + 14, wt_road, 3)
  ]);
}

// 2. 道路と線路の橋の両端の坂と、地上の道・高架とのつなぎ目
// 上の行は平地から平地へ、下の行は高架の端 → 橋 → 丘の坂 → 丘の上の道。
// 坂の升の work() は、高架の端に届くと橋が取り付く（先に高架と丘を作る）
function bridge_row(n, way_name, elev_name, x, y) {
  local d = bridge_desc_x("pak256_" + n);
  if (!d.is_valid()) return "desc が無い";
  local e = err(command_x.build_bridge(pl, c(x + 3, y), c(x + 9, y), d));
  if (e != null) return "build_bridge: " + e;
  e = seq([road_line(way_name, x, y, x + 3, y), road_line(way_name, x + 9, y, x + 11, y)]);
  if (e != null) return e;
  raise_hill(x + 20, y + 3, x + 23, y + 5, 2);
  e = err(command_x.build_way(pl, g(x + 4, y + 4), g(x + 9, y + 4), way(elev_name), true));
  if (e != null) return "高架: " + e;
  e = err(command_x(tool_build_bridge).work(pl, g(x + 19, y + 4), "pak256_" + n));
  if (e != null) return "丘の build_bridge: " + e;
  // 台地の升は地面の高さで指す（c() の z = 0 では敷けない）
  e = err(command_x.build_way(pl, g(x + 20, y + 4), g(x + 22, y + 4), way(way_name), true));
  if (e != null) return "丘の上の道: " + e;
  local deck = square_x(x + 12, y + 4).get_tile_at_height(gz(x) + 2);
  if (deck == null || deck.find_object(mo_bridge) == null) return "橋が高架に取り付いていない";
  if (square_x(x + 10, y + 4).get_tile_at_height(gz(x) + 2) == null) return "高架の端と橋の間が空いている";
  local we = seq([obj_is(x + 19, y + 4, mo_bridge, n), way_is(x + 21, y + 4, way_name.find("rail") != null ? wt_rail : wt_road, way_name)]);
  if (we != null) return we;
  return expect(at(x + 3, y).find_object(mo_bridge), "pak256_" + n);
}
function combo_2(x, y) {
  return seq([bridge_row("road_bridge", "road_city", "road_elev", x, y + 2),
              bridge_row("rail_bridge", "rail", "rail_elev", x, y + 11)]);
}

// 3. 踏切を 2 つ並べた物（複線）。街の道路と街どうしの道路
function combo_3(x, y) {
  local e = seq([
    road_line("rail", x + 1, y + 5, x + 21, y + 5),
    road_line("rail", x + 1, y + 6, x + 21, y + 6),
    road_line("road_city", x + 6, y + 2, x + 6, y + 10),
    road_line("road_inter", x + 15, y + 2, x + 15, y + 10)
  ]);
  if (e != null) return e;
  foreach (p in [[6, 5], [6, 6], [15, 5], [15, 6]]) {
    local w = at(x + p[0], y + p[1]).get_way(wt_rail);
    if (w == null || !w.is_crossing()) return "踏切になっていない（" + p[0] + "," + p[1] + "）";
  }
  return null;
}

// 4. 駅の並び: 片側・両側・跨線橋（両側と片側ホーム）・行き止まり・貨物を、隣どうしの 2 線に。駅舎つき、架線あり。先頭の駅舎の脇に広場の舗装（#1302）
function station_pair(n, house, x, y, terminus) {
  foreach (yy in [y, y + 1]) {
    local e = road_line("rail", x, yy, x + 8, yy);
    if (e != null) return "build_way: " + e;
  }
  local xs = terminus ? [0, 8] : [3, 4, 5];  // 行き止まりの駅は線路の端にだけ建つ
  // 片側ホームは先に置いた方が奥のホームになる。手前の線路を先に建てて、島式の並びにする（#1550）
  foreach (yy in [y + 1, y]) foreach (dx in xs) {
    local e = station_at(n, x + dx, yy);
    if (e != null) return e;
  }
  if (house != null) {
    local e = err(command_x.build_station(pl, c(x + xs[terminus ? 0 : 1], y - 1), building_of("pak256_" + house), 4));
    if (e != null) return "駅舎: " + e;
    e = obj_is(x + xs[terminus ? 0 : 1], y - 1, mo_building, house);
    if (e != null) return "駅舎: " + e;
  }
  foreach (yy in [y, y + 1]) {
    local e = err(command_x.build_wayobj(pl, g(x, yy), g(x + 8, yy), wayobj_desc_x("pak256_rail_catenary")));
    if (e != null) return "架線: " + e;
    e = obj_is(x + 1, yy, mo_wayobj, "rail_catenary");
    if (e != null) return "架線: " + e;
  }
  return null;
}
// 舗装どうし・駅舎の敷地・ホームの縁との境。停留所か付属の建物の隣から順に置く
function plaza_tiles(x, y) {
  foreach (p in [[4,1,""], [3,1,""], [4,0,"_pattern"], [6,1,"_pattern"]]) {
    local i = x+p[0], j = y+p[1], n = "station_plaza"+p[2];
    local e = err(command_x.build_station(pl, c(i,j), building_of("pak256_"+n), 4)) || obj_is(i,j,mo_building,n);
    if (e) return e;
  }
}
function combo_4(x, y) {
  return seq([
    station_pair("train_station", "station_house_small", x + 1, y + 2, false),
    plaza_tiles(x, y),
    station_pair("train_station_both", "station_house_large", x + 13, y + 2, false),
    station_pair("train_station_bridge", null, x + 1, y + 8, false),
    station_pair("train_station_terminus", "station_house_small", x + 13, y + 8, true),
    station_pair("freight_station", null, x + 1, y + 14, false),
    station_pair("train_station_bridge_side", null, x + 13, y + 14, false)
  ]);
}

// 5. 大きい空港の一式: 滑走路の端・路肩・誘導路の十字と端・駐機場・ヘリの停車場 4 向き
function combo_5(x, y) {
  local e = seq([
    // 滑走路は後から敷く（逆だと、交わる升が誘導路に置き換わって滑走路が切れる）
    road_line("taxiway", x + 11, y + 3, x + 11, y + 18),
    road_line("taxiway_large", x + 16, y + 3, x + 16, y + 7),
    road_line("runway_large", x + 2, y + 3, x + 21, y + 3),
    road_line("taxiway", x + 3, y + 10, x + 19, y + 10),
    // 大型の誘導路の出口（x+16。docs/airport.md の組み方 1〜3）。line() は Ctrl 指定の build_way で後の道に置き換わるので、
    // 誘導路は滑走路より先、誘導路の路肩は滑走路の路肩より先に敷く
    road_line("taxiway_shoulder_nw", x + 15, y + 4, x + 15, y + 7),
    road_line("taxiway_shoulder_se", x + 17, y + 4, x + 17, y + 7),
    road_line("runway_shoulder_ew_n", x + 2, y + 2, x + 21, y + 2),
    road_line("runway_shoulder_ew_s", x + 2, y + 4, x + 10, y + 4),
    road_line("runway_shoulder_ew_s", x + 12, y + 4, x + 15, y + 4),
    road_line("runway_shoulder_ew_s", x + 17, y + 4, x + 21, y + 4),
    road_line("apron", x + 13, y + 13, x + 19, y + 13),
    road_line("apron", x + 13, y + 14, x + 19, y + 14),
    road_line("apron", x + 13, y + 15, x + 19, y + 15),
    road_line("taxiway", x + 11, y + 13, x + 13, y + 13),
    // 1 タイルのヘリポートの乗り場（誘導路の行き止まりに置く。向き 2 通り）
    road_line("taxiway", x + 5, y + 10, x + 5, y + 7),
    road_line("taxiway", x + 17, y + 10, x + 17, y + 13),
    need_ways(x + 11, y + 10, wt_air, 4)
  ]);
  if (e != null) return e;
  // 駐機場は縦にもつなぐ（横だけだと升の間に隙間が見える）
  for (local dx = 13; dx <= 19; dx++) {
    local ve = road_line("apron", x + dx, y + 13, x + dx, y + 15);
    if (ve != null) return "apron: " + ve;
  }
  // 誘導線つきは最後に敷く（先だと、縦の apron に置き換わる）
  e = road_line("apron_line", x + 13, y + 15, x + 19, y + 15);
  if (e != null) return "apron_line: " + e;
  foreach (p in [[3, 10], [19, 10], [5, 7], [11, 18]]) {
    e = station_at("heliport_single", x + p[0], y + p[1]);
    if (e != null) return e;
  }
  return seq([way_is(x + 4, y + 3, wt_air, "runway_large"), way_is(x + 11, y + 3, wt_air, "runway_large"),
              way_is(x + 4, y + 2, wt_air, "runway_shoulder_ew_n"), way_is(x + 4, y + 4, wt_air, "runway_shoulder_ew_s"),
              way_is(x + 16, y + 3, wt_air, "runway_large"), way_is(x + 16, y + 6, wt_air, "taxiway_large"),
              way_is(x + 15, y + 4, wt_air, "runway_shoulder_ew_s"), way_is(x + 17, y + 4, wt_air, "runway_shoulder_ew_s"),
              // 出口の切れ目と、路肩の内の隅のつながり
              way_is(x + 16, y + 4, wt_air, "taxiway_large"), need_ways(x + 16, y + 3, wt_air, 3),
              need_ways(x + 15, y + 4, wt_air, 2), need_ways(x + 17, y + 4, wt_air, 2),
              way_is(x + 15, y + 6, wt_air, "taxiway_shoulder_nw"), way_is(x + 17, y + 6, wt_air, "taxiway_shoulder_se"),
              way_is(x + 11, y + 8, wt_air, "taxiway"), way_is(x + 16, y + 14, wt_air, "apron"),
              way_is(x + 16, y + 15, wt_air, "apron_line")]);
}

// 6. 川と運河をまたぐ橋、岸壁と港の隣どうし
function combo_6(x, y) {
  local e = null;
  // 川（公共）と運河
  e = err(command_x(tool_build_way).work(pub, c(x + 6, y + 1), c(x + 6, y + 8), "pak256_river_30"));
  if (e != null) return "川: " + e;
  e = road_line("canal", x + 17, y + 1, x + 17, y + 8);
  if (e != null) return "運河: " + e;
  // 両岸を 2 段上げて、坂から橋を架ける
  foreach (b in [[2, 4, "road_bridge"], [13, 15, "rail_bridge"]]) {
    local x1 = x + b[0], x2 = x + b[1];
    raise_hill(x1, y + 4, x1 + 1, y + 5, 2);
    raise_hill(x2 + 3, y + 4, x2 + 4, y + 5, 2);
    local be = err(command_x(tool_build_bridge).work(pl, g(x1 + 1, y + 4), "pak256_" + b[2]));
    if (be != null) return b[2] + ": " + be;
    be = obj_is(x1 + 1, y + 4, mo_bridge, b[2]);
    if (be != null) return be;
  }
  e = seq([way_is(x + 6, y + 2, wt_water, "river_30"), way_is(x + 17, y + 2, wt_water, "canal")]);
  if (e != null) return e;
  // 港と岸壁を隣どうしに。北の岸（坂）に桟橋など、南の平らな岸に岸壁
  local ox = x + 4, oy = y + 8;
  e = make_sea(ox, oy);
  if (e != null) return "海: " + e;
  foreach (p in [["pier", 5, [3, 4, 2]], ["large_berth", 6, [3, 4, 2]], ["large_berth_busy", 7, [3, 4, 2]], ["large_jetty", 8, [3, 4, 2]],
                 ["quay", 7, [11, 12, 10]], ["quay", 8, [11, 12, 10]], ["quay_busy", 9, [11, 12, 10]],
                 ["quay_plain", 10, [11, 12, 10]], ["quay_moor", 11, [11, 12, 10]]]) {
    local done = false, tried = "";
    foreach (dy in p[2]) {
      local px = ox + p[1], py = oy + dy;
      local be = err(command_x(tool_build_station).work(pl, coord3d(px, py, at(px, py).z), "pak256_" + p[0]));
      if (be == null) be = obj_is(px, py, mo_building, p[0]);
      if (be == null) { done = true; break; }
      tried += " y+" + dy + ":" + be;
    }
    if (!done) return p[0] + ":" + tried;
  }
  return null;
}

// 7. 街の建物を道路沿いに並べた 1 角（交差点の角の歩道を含む）
function combo_7(x, y) {
  local e = err(command_x(tool_build_cityroad).work(pub, c(x + 1, y + 9), c(x + 19, y + 9), ""));
  if (e != null) return "街の道路: " + e;
  e = err(command_x(tool_build_cityroad).work(pub, c(x + 10, y + 1), c(x + 10, y + 18), ""));
  if (e != null) return "街の道路: " + e;
  local names = COMBO_HOUSES;
  local i = 0;
  // 道の北・南・西・東に向けて建てる（向き 0 南・1 東・2 北・3 西）
  local spots = [];
  for (local dx = 2; dx <= 18; dx++) if (dx != 10) { spots.append([dx, 8, 0]); spots.append([dx, 10, 2]); }
  for (local dy = 2; dy <= 17; dy++) if (dy < 8 || dy > 10) { spots.append([9, dy, 1]); spots.append([11, dy, 3]); }
  foreach (s in spots) {
    local n = names[i % names.len()];
    i++;
    local he = err(command_x(tool_build_house).work(pub, c(x + s[0], y + s[1]), "1" + s[2] + n));
    if (he == null) he = expect(at(x + s[0], y + s[1]).find_object(mo_building), n);
    if (he != null) return "升 " + s[0] + "," + s[1] + " の " + n + ": " + he;
  }
  // 歩道は公共のプレーヤー（checkmap.py が player_nr=1 で流す）で敷いたときだけ付く
  foreach (p in [[10, 9], [5, 9], [10, 4]]) {
    local w = at(x + p[0], y + p[1]).get_way(wt_road);
    if (w == null || !w.has_sidewalk()) return "街の道路に歩道が無い（" + p[0] + "," + p[1] + "）";
  }
  return null;
}

// 8. 高架の道路・線路の曲がりと坂、トンネルの口
function combo_8(x, y) {
  local a = lay_path(way("road_elev"), wt_road, true, x + 2, y + 2);
  if (a.why != null) return "高架の道路: " + a.why;
  if (a.shape != null) return "高架の道路の形が欠けた: " + a.shape;
  local b = lay_path(way("rail_elev"), wt_rail, true, x + 2, y + 8);
  if (b.why != null) return "高架の線路: " + b.why;
  if (b.shape != null) return "高架の線路の形が欠けた: " + b.shape;
  return seq([check_tunnel("pak256_road_tunnel", x + 2, y + 15), obj_is(x + 8, y + 15, mo_tunnel, "road_tunnel"),
              check_tunnel("pak256_rail_tunnel", x + 12, y + 15), obj_is(x + 18, y + 15, mo_tunnel, "rail_tunnel")]);
}

// 9. 運河の橋から高架の運河へ上り下りする一続き。下を道路がくぐり、高架と橋の上に船着き場を置く。下の段は曲がりと坂
function combo_9(x, y) {
  local up = function(px, py) { return coord3d(px, py, at(px, py).z + 2); };
  local b = bridge_desc_x("pak256_canal_bridge");
  if (!b.is_valid()) return "desc が無い";
  local d = way("canal_elev");
  if (d == null) return "desc が無い";
  local e = road_line("road_city", x + 12, y + 1, x + 12, y + 8);
  if (e != null) return "下の道路: " + e;
  e = err(command_x.build_way(pl, c(x + 9, y + 4), c(x + 16, y + 4), d, true));
  if (e != null) return "高架の運河: " + e;
  e = err(command_x.build_bridge(pl, c(x + 3, y + 4), up(x + 9, y + 4), b));
  if (e != null) return "上りの橋: " + e;
  e = err(command_x.build_bridge(pl, c(x + 22, y + 4), up(x + 16, y + 4), b));
  if (e != null) return "下りの橋: " + e;
  e = seq([road_line("canal", x + 1, y + 4, x + 3, y + 4), road_line("canal", x + 22, y + 4, x + 24, y + 4)]);
  if (e != null) return "地上の運河: " + e;
  e = err(command_x(tool_build_station).work(pl, up(x + 14, y + 4), "pak256_canal_wharf"));
  if (e != null) return "船着き場: " + e;
  e = err(command_x(tool_build_station).work(pl, up(x + 6, y + 4), "pak256_canal_wharf"));
  if (e != null) return "橋の上の船着き場: " + e;
  local deck = square_x(x + 12, y + 4).get_tile_at_height(at(x + 12, y + 4).z + 2);
  if (deck == null || deck.get_way(wt_water) == null) return "下の道路の上に水の道が無い";
  e = seq([obj_is(x + 3, y + 4, mo_bridge, "canal_bridge"), obj_is(x + 22, y + 4, mo_bridge, "canal_bridge")]);
  if (e != null) return e;
  local got = name_of(deck.get_way(wt_water));
  if (got != "pak256_canal_elev") return "下の道路の上の水の道が " + got;
  if (square_x(x + 14, y + 4).get_tile_at_height(at(x + 14, y + 4).z + 2).find_object(mo_building) == null) return "高架の上に船着き場が無い";
  if (square_x(x + 6, y + 4).get_tile_at_height(at(x + 6, y + 4).z + 2).find_object(mo_building) == null) return "橋の上に船着き場が無い";
  local a = lay_path(d, wt_water, true, x + 2, y + 10);
  if (a.why != null) return "高架の運河の曲がり: " + a.why;
  if (a.shape != null) return "高架の運河の形が欠けた: " + a.shape;
  return null;
}

// 10. 送電線: 変電所（発電側と受電側）・丁字・十字・曲がり・道と線路の交差・橋・トンネル
// 交差の升は、道の上に送電線を重ねる。橋は道をまたぎ、トンネルは 2 段の丘を抜ける
function power_line(x1, y1, x2, y2) { return line(way("powerline"), x1, y1, x2, y2); }
function trafo(x, y) { local e = err(command_x(tool_build_transformer).work(pl, g(x, y))); return e == null ? null : "変電所 " + x + "," + y + ": " + e; }
function power_at(x, y) { return at(x, y).find_object(mo_powerline) != null ? null : "升 " + x + "," + y + " に送電線が無い"; }
function combo_10(x, y) {
  local e = seq([
    check_factory("pak256_coal_kraftwerk", x + 2, y + 2),
    check_factory("pak256_coal_mine", x + 20, y + 10),
    road_line("road_city", x + 9, y + 1, x + 9, y + 6),
    road_line("rail", x + 15, y + 1, x + 15, y + 6),
    trafo(x + 5, y + 3),
    trafo(x + 20, y + 9),
    power_line(x + 5, y + 3, x + 20, y + 3),
    power_line(x + 20, y + 3, x + 20, y + 9),
    power_line(x + 12, y + 3, x + 12, y + 9),
    power_line(x + 10, y + 7, x + 14, y + 7),
    road_line("road_city", x + 7, y + 12, x + 7, y + 16)
  ]);
  if (e != null) return e;
  local d = bridge_desc_x("pak256_power_bridge");
  if (!d.is_valid()) return "desc が無い";
  local b = err(command_x.build_bridge(pl, c(x + 5, y + 14), c(x + 9, y + 14), d));
  if (b != null) return "build_bridge: " + b;
  return seq([
    power_line(x + 2, y + 14, x + 5, y + 14),
    power_line(x + 9, y + 14, x + 12, y + 14),
    check_tunnel("pak256_power_tunnel", x + 2, y + 20),
    power_line(x, y + 20, x + 4, y + 20),  // 口は check_tunnel の x の 2 升先と 6 升先
    power_line(x + 8, y + 20, x + 10, y + 20),
    // 道と線路と交わる升、丁字・十字・曲がりの升
    power_at(x + 9, y + 3),
    power_at(x + 15, y + 3),
    power_at(x + 12, y + 3),
    power_at(x + 12, y + 7),
    power_at(x + 20, y + 3),
    obj_is(x + 5, y + 14, mo_bridge, "power_bridge"),
    obj_is(x + 4, y + 20, mo_tunnel, "power_tunnel")
  ]);
}
