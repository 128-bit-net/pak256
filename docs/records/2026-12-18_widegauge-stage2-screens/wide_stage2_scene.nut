// 広軌 段 2（#655）の確かめの場面。先頭に足す変数: OX, OY, Z（地面の高さ。雪の台地は 8。温帯は 100,100,0、雪は 612,100,8）
// 重ねる試しの道 pak256_rail_trial_std は、標準軌の寸法のレールだけの道（track・system_type=7。infra/rail/ に仮に置いて描き、コミットしない。docs/layout.md の rail_only）
// 橋は先に架けてから approach を敷く（始点の升に道があると tool_build_bridge は「First click has side effects」で断る）
// 3 列: A=標準軌（pak256_rail_*）、B=広軌（pak256_wide_rail_*）、C=広軌＋試しの標準軌のレールだけの道（pak256_rail_trial_std）を重ねる
local pl = player_x(0);
local s = "";
function r(name, v) { if (v != null && v != "") s += name + "=[" + v + "]\n"; }
function gz(x, y) { return square_x(x, y).get_ground_tile().z; }
function lay(w, x0, y0, x1, y1) {
  local dx = x1 > x0 ? 1 : (x1 < x0 ? -1 : 0), dy = y1 > y0 ? 1 : (y1 < y0 ? -1 : 0);
  local x = x0, y = y0;
  while (x != x1 || y != y1) {
    r("lay " + w + " " + x + "," + y, command_x(tool_build_way).work(pl, coord3d(x, y, gz(x, y)), coord3d(x + dx, y + dy, gz(x + dx, y + dy)), w));
    x += dx; y += dy;
  }
}
// 重ねる: 1 升ずつ、その升にある広軌の道（橋・高架の上も）の高さを探して敷く
function nz(x, y) {
  for (local z = 0; z <= 30; z++) {
    local t = tile_x(x, y, z);
    if (t.is_valid() && t.has_way(wt_maglev)) return z;
  }
  return -1;
}
function over(w, x0, y0, x1, y1) {
  local dx = x1 > x0 ? 1 : (x1 < x0 ? -1 : 0), dy = y1 > y0 ? 1 : (y1 < y0 ? -1 : 0);
  local x = x0, y = y0;
  while (x != x1 || y != y1) {
    local za = nz(x, y), zb = nz(x + dx, y + dy);
    local v = (za < 0 || zb < 0) ? "no-wide " + za + "/" + zb : command_x(tool_build_way).work(pl, coord3d(x, y, za), coord3d(x + dx, y + dy, zb), w);
    s += "over " + x + "," + y + " z" + za + "->" + zb + " [" + (v == null ? "ok" : v) + "]\n";
    x += dx; y += dy;
  }
}
function hill2(x0, y0, x1, y1) {
  for (local k = 0; k < 2; k++)
    for (local x = x0; x <= x1; x++) for (local y = y0; y <= y1; y++) r("raise " + x + "," + y, command_x.grid_raise(pl, coord3d(x, y, gz(x, y))));
}
function bridge(name, x0, y0, x1, y1) {
  try { r("bridge " + name + " " + x0 + "," + y0, command_x(tool_build_bridge).work(pl, coord3d(x0, y0, gz(x0, y0)), coord3d(x1, y1, gz(x1, y1)), name)); }
  catch (e) { s += "bridge EXC " + name + " " + x0 + "," + y0 + " " + e + "\n"; }
}
function elev(name, x0, y0, x1, y1) {
  lay(name, x0, y0, x1, y1);
}
function tunnel(name, x, y) {
  r("tunnel " + name + " " + x + "," + y, command_x(tool_build_tunnel).work(pl, coord3d(x, y, gz(x, y)), name));
}

// 1 列分: way=地上の道, br=橋, el=高架, tn=トンネル, ov=重ねるか。x は列の西端
function column(x, way, br, el, tn, ov) {
  // 橋（東西）: x+4→x+10、approach 3 升ずつ
  bridge(br, x + 4, OY, x + 10, OY);
  lay(way, x, OY, x + 4, OY);
  lay(way, x + 10, OY, x + 14, OY);
  // 橋（南北）
  local by = OY + 8;
  bridge(br, x + 7, by + 4, x + 7, by + 10);
  lay(way, x + 7, by, x + 7, by + 4);
  lay(way, x + 7, by + 10, x + 7, by + 14);
  // 高架（東西・南北）
  elev(el, x, OY + 26, x + 14, OY + 26);
  elev(el, x + 7, OY + 30, x + 7, OY + 44);
  // トンネル（東西、南北。丘を 2 段上げる）
  local ty = OY + 50;
  hill2(x + 4, ty, x + 8, ty + 1);
  tunnel(tn, x + 3, ty);
  lay(way, x, ty, x + 3, ty);
  lay(way, x + 9, ty, x + 13, ty);
  local ny = OY + 58;
  hill2(x + 7, ny + 4, x + 8, ny + 8);
  tunnel(tn, x + 7, ny + 3);
  lay(way, x + 7, ny, x + 7, ny + 3);
  lay(way, x + 7, ny + 9, x + 7, ny + 13);
  if (ov) {
    over("pak256_rail_trial_std", x, OY, x + 14, OY);
    over("pak256_rail_trial_std", x + 7, by, x + 7, by + 14);
    over("pak256_rail_trial_std", x, OY + 26, x + 14, OY + 26);
    over("pak256_rail_trial_std", x + 7, OY + 30, x + 7, OY + 44);
    over("pak256_rail_trial_std", x, ty, x + 13, ty);
    over("pak256_rail_trial_std", x + 7, ny, x + 7, ny + 13);
  }
}
column(OX, "pak256_rail", "pak256_rail_bridge", "pak256_rail_elev", "pak256_rail_tunnel", false);
column(OX + 20, "pak256_wide_rail", "pak256_wide_rail_bridge", "pak256_wide_rail_elev", "pak256_wide_rail_tunnel", false);
column(OX + 40, "pak256_wide_rail", "pak256_wide_rail_bridge", "pak256_wide_rail_elev", "pak256_wide_rail_tunnel", true);
return s + "ok";
