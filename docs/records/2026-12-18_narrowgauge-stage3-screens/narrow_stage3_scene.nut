// 狭軌 段 3（#635）の確かめの場面: 車庫・信号・駅を、標準軌と狭軌で同じ並びに置く。
// Game.sq_file(path, head=…) の head に足す変数: OX, OY（置く西北の角）, Z（地面の高さ。温帯 0、雪の台地 8）, WAY（道の name）, WT（wt_rail か wt_narrowgauge）,
//   DEPOT（車庫の name）, SIG（信号の name）, ST1・ST2（旅客・貨物の駅の name）
// 3 つの帯（y 方向に 14 ずつ）: 車庫の 4 向き、信号の 4 向き、駅の東西・南北（旅客と貨物）
local pl = player_x(0);
local s = "";
function r(name, v) { if (v != null && v != "") s += name + "=[" + v + "]\n"; }
function lay(x0, y0, x1, y1) {
  r("way " + x0 + "," + y0 + "-" + x1 + "," + y1, command_x(tool_build_way).work(pl, coord3d(x0, y0, Z), coord3d(x1, y1, Z), WAY));
}
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == DEPOT) depot_desc = d;
if (depot_desc == null) return s + "no depot " + DEPOT;
local sig = null;
foreach (d in sign_desc_x.get_available_signs(WT)) if (d.get_name() == SIG) sig = d;
if (sig == null) return s + "no signal " + SIG;

// 1. 車庫の 4 向き（道が車庫の東・西・南・北に続く）。3 升おき
local nb = [[1, 0], [-1, 0], [0, 1], [0, -1]];
for (local i = 0; i < 4; i++) {
  local px = OX + 3 + i * 4, py = OY + 3;
  lay(px, py, px + nb[i][0], py + nb[i][1]);
  r("depot " + i, command_x.build_depot(pl, coord3d(px, py, Z), depot_desc));
}
// 2. 信号: 東西の線路に西向き・東向き、南北の線路に南向き・北向き（1 回目は両方向、2 回目は西か南、3 回目は東か北。docs/game-check.md）
local sy = OY + 14;
lay(OX, sy, OX + 8, sy);
foreach (p in [[OX + 2, 2], [OX + 6, 3]]) for (local k = 0; k < p[1]; k++) r("signal " + p[0] + "," + sy, command_x.build_sign_at(pl, coord3d(p[0], sy, Z), sig));
local sx = OX + 12;
lay(sx, sy - 3, sx, sy + 5);
foreach (p in [[sy - 1, 2], [sy + 3, 3]]) for (local k = 0; k < p[1]; k++) r("signal " + sx + "," + p[0], command_x.build_sign_at(pl, coord3d(sx, p[0], Z), sig));
// 3. 駅: 東西 3 升（旅客・貨物）と南北 3 升（旅客・貨物）
local ty = OY + 28;
lay(OX, ty, OX + 6, ty);
for (local i = 0; i < 3; i++) r("st1 ew " + i, command_x(tool_build_station).work(pl, coord3d(OX + 2 + i, ty, Z), ST1));
lay(OX + 10, ty, OX + 16, ty);
for (local i = 0; i < 3; i++) r("st2 ew " + i, command_x(tool_build_station).work(pl, coord3d(OX + 12 + i, ty, Z), ST2));
lay(OX + 20, ty - 3, OX + 20, ty + 3);
for (local i = 0; i < 3; i++) r("st1 ns " + i, command_x(tool_build_station).work(pl, coord3d(OX + 20, ty - 1 + i, Z), ST1));
lay(OX + 24, ty - 3, OX + 24, ty + 3);
for (local i = 0; i < 3; i++) r("st2 ns " + i, command_x(tool_build_station).work(pl, coord3d(OX + 24, ty - 1 + i, Z), ST2));
return s + "ok";
