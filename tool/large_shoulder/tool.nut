// 大型の誘導路と大型の滑走路の両脇に、路肩をまとめて敷く道具（#1632。MIT）。
// クリックした升からつながる大型の誘導路・滑走路を集め、その形から路肩の升ごとの物と向きを決め、docs/airport.md の「組み方」と同じ順
// （滑走路の路肩 → 誘導路の路肩 → 曲がりの外側の端）で敷く。Ctrl を押しながらだと、同じ範囲の路肩を外す。
// 形だけから決めるので、何回・どこからクリックしても同じになる。斜め・坂・水・建物・ほかの道・ほかの会社の物の升は敷かずに残し、数を知らせる。
//
// 滑走路どうしの交差（#1691）は、四隅に交差の隅の路肩を敷き、中央とその四方の升に交差の中央の物を Ctrl 付きで重ねる
// （黄色の線が消える。Ctrl で外すと滑走路に戻す）。丁字の中央は、本体が滑走路を重ねられないので、そのまま残す。
//
// 向き（dirs）は 北 1・東 2・南 4・西 8。升の鍵は (x + 8192) * 16384 + (y + 8192)。
// 考え方と座標の回し方は AMI の script_tools/shoulder.nut（128na/simutrans-addon-dev、MIT）を参考にした。

TAXI <- "pak256_taxiway_large";
RUNWAY <- "pak256_runway_large";
CROSSING <- "pak256_runway_large_crossing";
DS <- [1, 2, 4, 8];
DK <- { [1] = -1, [2] = 16384, [4] = 1, [8] = -16384 };
N8 <- [-16385, -16384, -16383, -1, 0, 1, 16383, 16384, 16385];

// 路肩の物。pri は topspeed の順（大きい方が、遅い道を引いても残る）
NAMES <- {
  rn = { n = "pak256_runway_shoulder_ew_n", pri = 4 },
  rs = { n = "pak256_runway_shoulder_ew_s", pri = 4 },
  rw = { n = "pak256_runway_shoulder_ns_w", pri = 4 },
  re = { n = "pak256_runway_shoulder_ns_e", pri = 4 },
  cn = { n = "pak256_runway_shoulder_corner", pri = 3 },
  nw = { n = "pak256_taxiway_shoulder_nw", pri = 2 },
  se = { n = "pak256_taxiway_shoulder_se", pri = 2 },
  onw = { n = "pak256_taxiway_shoulder_outer_nw", pri = 1 },
  ose = { n = "pak256_taxiway_shoulder_outer_se", pri = 1 },
};
PRI <- {};
foreach (role, v in NAMES) PRI[v.n] <- v.pri;

cells <- {};
size <- null;
rot <- 0;

function key(x, y) { return (x + 8192) * 16384 + (y + 8192); }
function kx(k) { return k / 16384 - 8192; }
function ky(k) { return (k % 16384) - 8192; }
function opp(d) { return d == 1 ? 4 : (d == 4 ? 1 : (d == 2 ? 8 : 2)); }
function rot4(d) { return ((d << 1) & 15) | (d >> 3); }
function screen(d) { return ((d | (d << 4)) << rot >> 4) & 15; }
function is_bend(r) { return r == 3 || r == 6 || r == 12 || r == 9; }
function is_core(n) { return n == TAXI || n == RUNWAY; }
function is_shoulder(n) { return n != null && n in PRI; }

// 地図を回した数（0〜3）。coord_to_string は画面の側の座標を返すので、原点の行き先で分かる
function rotation() {
  local s = coord_to_string(coord(0, 0)), i = s.find(",");
  local x = s.slice(0, i).tointeger(), y = s.slice(i + 1).tointeger();
  if (x == 0) return y == 0 ? 0 : 3;
  return y == 0 ? 1 : 2;
}

// 升の控え。{t = 地面の升, n = 飛行機の道の名前（無ければ null。交差の中央の物は大型の滑走路として扱う）, x = 交差の中央の物か, r = 向き}。地図の外は null
function cell(k) {
  if (k in cells) return cells[k];
  local x = kx(k), y = ky(k), c = null;
  if (x >= 0 && y >= 0 && x < size.x && y < size.y) {
    local t = square_x(x, y).get_ground_tile(), w = t.get_way(wt_air);
    local n = w == null ? null : w.get_desc().get_name();
    c = { t = t, n = n == CROSSING ? RUNWAY : n, x = n == CROSSING, r = w == null ? 0 : w.get_dirs() };
  }
  cells[k] <- c;
  return c;
}
function core_at(k) { local c = cell(k); return c != null && is_core(c.n); }
function at_name(k) { return coord_to_string(coord(kx(k), ky(k))); }

// 自分（pl）の道か
function mine(pl, c) {
  local w = c.t.get_way(wt_air);
  if (w == null) return true;
  local o = w.get_owner();
  return o != null && o.nr == pl.nr;
}

// 斜めの升（本体が斜めの絵で描く曲がり。weg_t::check_diagonal と同じ決まり）
function is_diag(k) {
  local r = cell(k).r;
  if (!is_bend(r)) return false;
  local first = 0;
  foreach (d in DS) if (r == (d | rot4(d))) { first = d; break; }
  local other = rot4(first), back = rot4(rot4(r));
  local c1 = cell(k + DK[other]), c2 = cell(k + DK[first]);
  local r1 = c1 == null ? 0 : c1.r, r2 = c2 == null ? 0 : c2.r;
  return (r1 == back || r2 == back) && r1 != rot4(rot4(rot4(r))) && r2 != rot4(r);
}

// 停留所・建物・車庫のある升。道を撤去すると建物ごと消えるので、触らない
function occupied(t) { return t.find_object(mo_building) != null || t.find_object(mo_depot_air) != null; }

// start からつながる大型の誘導路と滑走路の升（鍵の順に並べる）
function collect(pl, start) {
  local seen = { [start] = true }, todo = [start], i = 0;
  while (i < todo.len()) {
    local p = todo[i++], r = cell(p).r;
    foreach (d in DS) {
      if ((r & d) == 0) continue;
      local q = p + DK[d];
      if (q in seen) continue;
      local c = cell(q);
      if (c == null || !is_core(c.n) || (c.r & opp(d)) == 0 || !mine(pl, c)) continue;
      seen[q] <- true;
      todo.append(q);
    }
  }
  todo.sort();
  return todo;
}

// 滑走路の升 p の、隣の滑走路の升へのつながり
function along_of(p) {
  local r = cell(p).r, along = 0;
  foreach (d in DS) { local c = cell(p + DK[d]); if ((r & d) != 0 && c != null && c.n == RUNWAY) along = along | d; }
  return along;
}
// 滑走路どうしの交差（十字と丁字）の中央か
function is_crossing(p) {
  if (cell(p).n != RUNWAY) return false;
  local a = along_of(p);
  return a == 7 || a == 11 || a == 13 || a == 14 || a == 15;
}

// 路肩の形を決める。返り値 {out = {升: {role, dirs}}, diag = 斜めの升の数, lone = つながる相手が無く敷けない升の数}
function plan(cores) {
  local out = {}, gen = {}, diag = {}, ndiag = 0, lone = 0;
  foreach (p in cores) if (cell(p).n == TAXI && is_diag(p)) { diag[p] <- true; ndiag++; }
  local role_of = function(p, d) {
    local s = screen(d);
    if (cell(p).n == RUNWAY) return s == 1 ? "rn" : (s == 4 ? "rs" : (s == 8 ? "rw" : "re"));
    return (s == 1 || s == 8) ? "nw" : "se";
  };
  local put = function(q, role) {
    if (!(q in out)) {
      out[q] <- { role = role, dirs = 0 };
    } else if (NAMES[role].pri > NAMES[out[q].role].pri) {
      out[q].role = role;
    }
  };
  // 通り抜ける向き（軸）のある升の脇
  foreach (p in cores) {
    if (p in diag) continue;
    local r = cell(p).r, along = r;
    // 滑走路の向きは、隣の滑走路の升へのつながりだけで決める（端の升から誘導路が直角に出ても、向きは変わらない）
    if (cell(p).n == RUNWAY) {
      along = along_of(p);
      if (along == 0) along = r;
    }
    local axis = (along & 5) == 5 ? 5 : ((along & 10) == 10 ? 10 : 0);
    if (axis == 0 && !is_bend(along) && along != 0) axis = (along == 1 || along == 4) ? 5 : 10;   // 行き止まり
    if (axis == 0) continue;
    foreach (d in DS) {
      if ((d & axis) != 0 || (r & d) != 0) continue;
      local q = p + DK[d];
      if (cell(q) == null || core_at(q)) continue;
      put(q, role_of(p, d));
      if (!(p in gen)) gen[p] <- {};
      gen[p][d] <- q;
    }
    // 滑走路の端の升を誘導路が直角に通り抜けるとき、滑走路の先の側は誘導路の路肩でつなぐ
    local d = opp(along), perp = 15 & ~axis;
    if (cell(p).n == RUNWAY && (along == 1 || along == 2 || along == 4 || along == 8) && (r & perp) == perp) {
      local q = p + DK[d];
      if (cell(q) != null && !core_at(q)) {
        put(q, (screen(d) == 1 || screen(d) == 8) ? "nw" : "se");
        if (!(p in gen)) gen[p] <- {};
        gen[p][d] <- q;
      }
    }
  }
  // 脇の列どうしをつなぐ
  local link = function(a, b, d) { out[a].dirs = out[a].dirs | d; out[b].dirs = out[b].dirs | opp(d); };
  foreach (p in cores) {
    if (!(p in gen)) continue;
    local r = cell(p).r;
    foreach (side, q in gen[p]) {
      foreach (e in [2, 4]) {
        if ((r & e) == 0 || e == side || e == opp(side)) continue;
        local p2 = p + DK[e];
        if (p2 in gen && side in gen[p2]) link(q, gen[p2][side], e);
      }
    }
  }
  // 曲がりの外側の端（内の隅は、上の列のつながりでできる）。斜めの升は脇の列を持たないので、付くのは斜めの区間の両端で
  // まっすぐの列から続く側だけ（端が丸く終わる）
  foreach (p in cores) {
    local r = cell(p).r;
    if (!is_bend(r) || cell(p).n != TAXI) continue;
    foreach (d in DS) {
      if ((r & d) != 0) continue;
      local q = p + DK[d], e = r & ~opp(d), p2 = p + DK[e];
      if (cell(q) == null || core_at(q)) continue;
      if (!(p2 in gen && d in gen[p2])) continue;
      local role = (screen(d) == 1 || screen(d) == 8) ? "onw" : "ose";
      put(q, role);
      link(gen[p2][d], q, opp(e));
    }
  }
  // 滑走路どうしの交差の隅（中央の斜め隣で、両側の腕が滑走路）
  foreach (p in cores) {
    if (!is_crossing(p)) continue;
    local a = along_of(p);
    foreach (d in DS) {
      local e = rot4(d), q = p + DK[d] + DK[e];
      if ((a & d) != 0 && (a & e) != 0 && q in out && is_bend(out[q].dirs)) { out[q].side <- out[q].role; out[q].role = "cn"; }
    }
  }
  local drop = [];
  foreach (q, v in out) if (v.dirs == 0) drop.append(q);
  foreach (q in drop) delete out[q];
  return { out = out, diag = ndiag, lone = drop.len() };
}

function remove_way(pl, c) {
  local pos = coord3d(c.t.x, c.t.y, c.t.z);
  return command_x(tool_remove_way).work(pl, pos, pos, "" + wt_air);
}

// cores の周りの 8 升と out の升のうち、自分の路肩がある升（ほかの大型の誘導路・滑走路にも接する升は残す）
function shoulders_around(pl, cores, out) {
  local mineset = {}, seen = {}, list = [];
  foreach (p in cores) mineset[p] <- true;
  foreach (p in cores) foreach (o in N8) seen[p + o] <- true;
  foreach (q, v in out) seen[q] <- true;
  local ks = [];
  foreach (k, v in seen) ks.append(k);
  ks.sort();
  foreach (q in ks) {
    local c = cell(q);
    if (c == null || !is_shoulder(c.n) || !mine(pl, c) || occupied(c.t)) continue;
    local other = false;
    if (!(q in out)) foreach (o in N8) if (core_at(q + o) && !((q + o) in mineset)) { other = true; break; }
    if (!other) list.append(q);
  }
  return list;
}

// 升 q の周りに、同じ高さの大型の誘導路・滑走路があるか
function level(q, c) {
  foreach (o in N8) if (core_at(q + o) && cell(q + o).t.z == c.t.z) return true;
  return false;
}

// 路肩を敷けない升の理由（敷けるなら null）
function blocked(pl, q) {
  local c = cell(q);
  if (c.n != null && !is_shoulder(c.n)) return "ほかの道 / other way";
  if (c.n == null && c.t.has_ways()) return "ほかの道 / other way";
  if (c.n != null && !mine(pl, c)) return "ほかの会社 / other company";
  if (c.t.is_water()) return "水 / water";
  if (c.t.get_slope() != 0 || !level(q, c)) return "坂・段差 / slope";
  if (occupied(c.t)) return "建物 / building";
  return null;
}

// 升 b に路肩を 1 升だけ置く。置けなかったときは、升 q から引いてから q を撤去する（撤去費が余分にかかる）
function lay_one(pl, q, b, name) {
  local tool = command_x(tool_build_way);
  tool.set_flags(2);
  local t = cell(b).t, pos = coord3d(t.x, t.y, t.z);
  // 名前の後は「追い越し,道の旗,高さ,車の位置,斜め,1 升の禁止,高さの固定」。本体は初期の設定で 1 升だけの道を引けないので、禁止を 0 にする
  tool.work(pl, pos, pos, name + ",0,0,0,0,0,0,0");
  delete cells[b];
  if (cell(b).n == name) return;
  local a = cell(q).t;
  command_x.build_way(pl, coord3d(a.x, a.y, a.z), pos, way_desc_x(name), false);
  delete cells[q];
  remove_way(pl, cell(q));
  delete cells[q];
  delete cells[b];
}

// 滑走路どうしの十字の中央に、交差の中央の物を重ねる（on = false なら滑走路に戻す）。返り値は替えた交差の数。
// 本体の道具は、Ctrl を押さないと速い道を残すので、中央の物（topspeed が 1 遅い）は Ctrl 付きで引く
function lay_crossings(pl, cores, on) {
  local n = 0;
  foreach (p in cores) {
    if (!is_crossing(p) || along_of(p) != 15 || cell(p).x == on) continue;
    // 公共事業の会社は路肩を敷く升を選べるが、ほかの会社の滑走路は替えない
    local theirs = false;
    foreach (d in DS) if (!mine(pl, cell(p + DK[d]))) theirs = true;
    if (theirs) continue;
    local ok = true;
    foreach (d in [1, 2]) {
      local tool = command_x(tool_build_way);
      if (on) tool.set_flags(2);
      local a = cell(p - DK[d]).t, b = cell(p + DK[d]).t;
      local err = tool.work(pl, coord3d(a.x, a.y, a.z), coord3d(b.x, b.y, b.z), on ? CROSSING : RUNWAY);
      if (err != null) { ok = false; print("lay_crossings " + d + ": " + err); }
    }
    foreach (d in DS) delete cells[p + DK[d]];
    delete cells[p];
    if (ok) n++;
  }
  return n;
}

function work(pl, pos, keys) {
  cells = {};
  size = world.get_size();
  rot = rotation();
  local p0 = key(pos.x, pos.y), c0 = cell(p0);
  if (c0 == null || !is_core(c0.n)) return "大型の誘導路か大型の滑走路をクリックする / Click a large taxiway or large runway";
  if (!mine(pl, c0)) return "ほかの会社の誘導路・滑走路には敷かない / Not your taxiway or runway";
  local cores = collect(pl, p0);
  // 誘導路・滑走路の升が、路肩へ向くつながりを持っていたら（路肩の上に引いたとき）、その路肩を外して切る
  local cut = 0;
  foreach (p in cores) {
    foreach (d in DS) {
      if ((cell(p).r & d) == 0) continue;
      local q = p + DK[d], c = cell(q);
      if (c != null && is_shoulder(c.n) && mine(pl, c) && !occupied(c.t)) { remove_way(pl, c); delete cells[q]; cut++; }
    }
  }
  if (cut > 0) { cells = {}; cores = collect(pl, p0); }
  local info = plan(cores), out = info.out;
  if (keys & 2) {
    local n = 0;
    foreach (q in shoulders_around(pl, cores, out)) { remove_way(pl, cell(q)); n++; }
    n += lay_crossings(pl, cores, false);
    return n == 0 ? "外す路肩が無い / No shoulders to remove" : null;
  }
  // 隅の隣のどちらかが敷けないときは、隅の物にせず、滑走路の路肩のままにする（隅の絵は 2 向きでないと滑走路の反対側に寄る）
  foreach (q, v in out) {
    if (v.role != "cn") continue;
    local shut = 0, open = null;
    foreach (d in DS) {
      if ((v.dirs & d) == 0) continue;
      if (blocked(pl, q + DK[d]) != null) shut++;
      else if ((q + DK[d]) in out) open = q + DK[d];
    }
    // 戻す物は、残った隣と同じ物（実際に敷かれる物と違うと、敷き直すたびに撤去して費用がかかる）
    if (shut > 0) v.role = open != null ? out[open].role : v.side;
  }
  // 1. 形に合わない自分の路肩を外す
  local stale = [];
  foreach (q in shoulders_around(pl, cores, out)) {
    local c = cell(q);
    if (!(q in out)) { stale.append(q); continue; }
    local v = out[q], want = NAMES[v.role];
    local straight = v.dirs != 0 && !is_bend(v.dirs) && (v.dirs & ~(5)) * (v.dirs & ~(10)) == 0;
    if (c.t.has_two_ways() || (c.r & ~v.dirs) != 0 || PRI[c.n] > want.pri || (c.n != want.n && (straight || want.pri >= 3))) stale.append(q);
  }
  foreach (q in stale) remove_way(pl, cell(q));
  cells = {};
  // 2. 敷けない升を外す
  local skip = {}, nskip = 0, why = "";
  local ks = [];
  foreach (q, v in out) ks.append(q);
  ks.sort();
  foreach (q in ks) {
    local bad = blocked(pl, q);
    if (bad == null) continue;
    skip[q] <- true;
    nskip++;
    if (nskip <= 3) why += "\n(" + at_name(q) + ") " + bad;
  }
  // 3. 隣どうしを、速い物の順に 1 組ずつ敷く。通る向きを先に、枝を後にする（曲がりへ後から向きを足すと道が 2 本になる）
  local fail = 0;
  foreach (pri in [4, 3, 2, 1]) {
  // 隅の物を引く前に、まだ道の無い隣の升（腕が中央から 2 升の所）には、滑走路の路肩を 1 升だけ置く
  if (pri == 3) foreach (q in ks) {
    if (q in skip || out[q].role != "cn") continue;
    foreach (d in DS) {
      local b = q + DK[d];
      if ((out[q].dirs & d) == 0 || b in skip || !(b in out) || NAMES[out[b].role].pri != 4 || is_shoulder(cell(b).n)) continue;
      lay_one(pl, q, b, NAMES[out[b].role].n);
    }
  }
  foreach (branch in [false, true]) foreach (q in ks) {
    if (q in skip) continue;
    foreach (e in [2, 4]) {
      if ((out[q].dirs & e) == 0) continue;
      local b = q + DK[e];
      if (b in skip || !(b in out)) continue;
      local ra = out[q].role, rb = out[b].role;
      // 組の物は、遅い方。同じ速さなら、まっすぐの側の物
      local role = NAMES[ra].pri < NAMES[rb].pri ? ra : rb;
      if (NAMES[ra].pri == NAMES[rb].pri && !is_bend(out[q].dirs)) role = ra;
      if (NAMES[role].pri != pri) continue;
      local through = function(r, d) { local x = (r & 5) == 5 ? 5 : ((r & 10) == 10 ? 10 : 0); return x != 0 && (x & d) == 0; };
      if ((through(out[q].dirs, e) || through(out[b].dirs, opp(e))) != branch) continue;
      local a = cell(q), c = cell(b);
      if ((a.r & e) != 0 && (c.r & opp(e)) != 0 && a.n != null && c.n != null && PRI[a.n] >= pri && PRI[c.n] >= pri) continue;
      local desc = way_desc_x(NAMES[role].n);
      if (!desc.is_valid()) return "pak に路肩がない / Missing: " + NAMES[role].n;
      local err = command_x.build_way(pl, coord3d(a.t.x, a.t.y, a.t.z), coord3d(c.t.x, c.t.y, c.t.z), desc, false);
      if (err != null) { fail++; if (fail <= 3) why += "\n(" + at_name(q) + ") " + err; }
      delete cells[q];
      delete cells[b];
    }
  }
  }
  lay_crossings(pl, cores, true);
  // 両隣が敷けず、1 升だけ残った所は道を引けない。敷けなかった升に数える
  local alone = 0;
  foreach (q in ks) {
    if (q in skip || is_shoulder(cell(q).n)) continue;
    local next = false;
    foreach (d in DS) if ((out[q].dirs & d) != 0 && (q + DK[d]) in out && !((q + DK[d]) in skip)) next = true;
    if (!next) alone++;
  }
  local msg = "";
  local tee = 0;
  foreach (p in cores) if (is_crossing(p) && along_of(p) != 15 && !cell(p).x) tee++;
  if (tee > 0) msg += "滑走路の丁字 " + tee + " 個は、中央の黄色の線が残る / " + tee + " runway T junctions keep the yellow lines";
  local plain = 0;
  foreach (p in cores) if (is_crossing(p) && along_of(p) == 15 && !cell(p).x) plain++;
  if (plain > 0) msg += (msg == "" ? "" : "\n") + "滑走路の十字 " + plain + " 個は、中央の物を重ねられなかった / " + plain + " runway crossings keep the yellow lines";
  if (info.diag > 0) msg += (msg == "" ? "" : "\n") + "斜めの升 " + info.diag + " 個は路肩を敷かない / " + info.diag + " diagonal tiles left without shoulders";
  local left = nskip + alone + info.lone;
  if (left > 0 || fail > 0) {
    msg += (msg == "" ? "" : "\n") + "路肩を敷けなかった升 " + left + " 個・失敗 " + fail + " 回 / Skipped " + left + ", failed " + fail + why;
    if (alone + info.lone > 0) msg += "\n路肩を敷ける升が 1 升だけ離れて残る所 " + (alone + info.lone) + " 個 / Isolated single tiles: " + (alone + info.lone);
  }
  return msg == "" ? null : msg;
}
