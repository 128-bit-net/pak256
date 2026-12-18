// 重ねる道（pak256_rail_overlay。#364）の橋・高架・トンネルの確かめの場面（広軌 段 2 の wide_stage2_scene.nut の 1 列分）。
// 先頭に足す変数: OX, OY（列の西端・北端）, WAY・BR・EL・TN（下の軌間の地上の道・橋・高架・トンネルの name）, WT（下の軌間の waytype の定数）, OVER（"" なら重ねない）
// 橋は先に架けてから approach を敷く（始点の升に道があると tool_build_bridge は「First click has side effects」で断る）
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
// 重ねる: 1 升ずつ、その升にある下の軌間の道（橋・高架の上も）の高さを探して敷く
function nz(x, y) {
  local g = gz(x, y);  // 地面の道は、地面の高さで引く（has_way は下の地面の道をどの z でも見つけるので、z=0 から探すと降雪の台地で地面の道の z が 0 になり、断られる）
  local t0 = tile_x(x, y, g);
  if (t0.is_valid() && t0.has_way(WT)) return g;
  for (local z = 0; z <= 30; z++) {
    local t = tile_x(x, y, z);
    if (t.is_valid() && t.has_way(WT)) return z;
  }
  return -1;
}
function over(w, x0, y0, x1, y1) {
  local dx = x1 > x0 ? 1 : (x1 < x0 ? -1 : 0), dy = y1 > y0 ? 1 : (y1 < y0 ? -1 : 0);
  local x = x0, y = y0;
  while (x != x1 || y != y1) {
    local za = nz(x, y), zb = nz(x + dx, y + dy);
    local v = (za < 0 || zb < 0) ? "no-base " + za + "/" + zb : command_x(tool_build_way).work(pl, coord3d(x, y, za), coord3d(x + dx, y + dy, zb), w);
    s += "over " + x + "," + y + " z" + za + "->" + zb + " [" + (v == null ? "ok" : v == "" ? "EMPTY" : v) + "]\n";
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
function tunnel(name, x, y) {
  r("tunnel " + name + " " + x + "," + y, command_x(tool_build_tunnel).work(pl, coord3d(x, y, gz(x, y)), name));
}
local x = OX;
// 橋（東西）: x+4→x+10、approach 4 升ずつ
bridge(BR, x + 4, OY, x + 10, OY);
lay(WAY, x, OY, x + 4, OY);
lay(WAY, x + 10, OY, x + 14, OY);
// 橋（南北）
local by = OY + 8;
bridge(BR, x + 7, by + 4, x + 7, by + 10);
lay(WAY, x + 7, by, x + 7, by + 4);
lay(WAY, x + 7, by + 10, x + 7, by + 14);
// 高架（東西・南北）
lay(EL, x, OY + 26, x + 14, OY + 26);
lay(EL, x + 7, OY + 30, x + 7, OY + 44);
// トンネル（東西、南北。丘を 2 段上げる）
local ty = OY + 50;
hill2(x + 4, ty, x + 8, ty + 1);
tunnel(TN, x + 3, ty);
lay(WAY, x, ty, x + 3, ty);
lay(WAY, x + 9, ty, x + 13, ty);
local ny = OY + 58;
hill2(x + 7, ny + 4, x + 8, ny + 8);
tunnel(TN, x + 7, ny + 3);
lay(WAY, x + 7, ny, x + 7, ny + 3);
lay(WAY, x + 7, ny + 9, x + 7, ny + 13);
// 確かめ: 行の升のどれかの高さに、重ねる道（線路の waytype の OVER）が付いている升を数える（戻りの文字列は雪の台地で空文字になることがあるので、置けたかはこちらで読む）
function chk(label, x0, y0, x1, y1) {
  local dx = x1 > x0 ? 1 : (x1 < x0 ? -1 : 0), dy = y1 > y0 ? 1 : (y1 < y0 ? -1 : 0);
  local n = 0, total = 0, nb = 0, x = x0, y = y0;
  while (true) {
    total++;
    local have = false, hb = false;
    for (local z = 0; z <= 30; z++) {
      local t = tile_x(x, y, z);
      if (t.is_valid() && t.has_way(wt_rail) && t.get_way(wt_rail).get_desc().get_name() == OVER) have = true;
      if (t.is_valid() && t.has_way(WT)) hb = true;
    }
    if (have) n++;
    if (hb) nb++;
    if (x == x1 && y == y1) break;
    x += dx; y += dy;
  }
  s += "verify " + label + " overlay " + n + "/" + total + " base " + nb + "/" + total + "\n";
}
if (OVER != "") {
  over(OVER, x, OY, x + 14, OY);
  over(OVER, x + 7, by, x + 7, by + 14);
  over(OVER, x, OY + 26, x + 14, OY + 26);
  over(OVER, x + 7, OY + 30, x + 7, OY + 44);
  over(OVER, x, ty, x + 13, ty);
  over(OVER, x + 7, ny, x + 7, ny + 13);
  chk("bridge-ew", x, OY, x + 14, OY);
  chk("bridge-ns", x + 7, by, x + 7, by + 14);
  chk("elev-ew", x, OY + 26, x + 14, OY + 26);
  chk("elev-ns", x + 7, OY + 30, x + 7, OY + 44);
  chk("tunnel-ew", x, ty, x + 13, ty);
  chk("tunnel-ns", x + 7, ny, x + 7, ny + 13);
}
return s + "ok";
