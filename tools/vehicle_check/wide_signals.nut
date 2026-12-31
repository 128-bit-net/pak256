// 広軌の信号の確かめの場面（#658）。MIT License。wide_run.py の --signals が Game.sq_file(path, head=…) で流す。
// head に足す変数: OX, OY（西北の角）, Z（地面の高さ。温帯 0、雪の台地 8）。
// 線は 3 本（どれも 1 升ずつ敷く。docs/game-check.md）。車庫は線の端の外に 1 つずつ、列車は車庫から出る:
//   E1: 東西の線 y=OY。東の端（x=OX+31）に車庫、西の端（x=OX+4〜6）に駅。信号は x=OX+22 と OX+14（西向き）。空き線。
//   E2: 東西の線 y=OY+5。同じ並びだが駅は x=OX+16〜18（信号 2 つの間）。先に列車を駅に止めておいて、後の列車が手前の信号（x=OX+22）で赤で待つ場面に使う。
//   N1: 南北の線 x=OX+38。南の端（y=OY+29）に車庫、北の端（y=OY+1〜3）に駅。信号は y=OY+16 と OY+8（北向き。南向きの信号は、画面では背中が見えて灯りが見えない）。
local pl = player_x(0);
local s = "";
function r(name, v) { if (v != null && v != "") s += name + "=[" + v + "]\n"; }
local WAY = "pak256_wide_rail", STOP = "pak256_wide_train_station", SIG = "pak256_wide_signal";
function lay(x0, y0, x1, y1) {
  local dx = x1 > x0 ? 1 : (x1 < x0 ? -1 : 0), dy = y1 > y0 ? 1 : (y1 < y0 ? -1 : 0);
  local x = x0, y = y0;
  while (x != x1 || y != y1) {
    r("way " + x + "," + y, command_x(tool_build_way).work(pl, coord3d(x, y, Z), coord3d(x + dx, y + dy, Z), WAY));
    x += dx; y += dy;
  }
}
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "pak256_wide_rail_depot") depot_desc = d;
if (depot_desc == null) return s + "no wide depot";
local sig = null;
// 色灯式は 1950 年から。それより前の年の地図では腕木式を置く（#1674）
foreach (name in ["pak256_wide_semaphore", SIG])
  foreach (d in sign_desc_x.get_available_signs(wt_maglev)) if (d.get_name() == name) sig = d;
if (sig == null) return s + "no signal";
function stations(x, y, n, dx, dy) { for (local i = 0; i < n; i++) r("station " + (x + dx * i) + "," + (y + dy * i), command_x(tool_build_station).work(pl, coord3d(x + dx * i, y + dy * i, Z), STOP)); }
function twice(x, y) {
  r("signal " + x + "," + y, command_x.build_sign_at(pl, coord3d(x, y, Z), sig));
  r("signal " + x + "," + y + " (2)", command_x.build_sign_at(pl, coord3d(x, y, Z), sig));  // 2 回目で片方向（東西の線は西向き、南北の線は南向き）
}
foreach (y in [OY, OY + 5]) {
  lay(OX, y, OX + 32, y);
  stations(y == OY ? OX + 4 : OX + 16, y, 3, 1, 0);  // E2 の駅は 2 つの信号の間（先の列車が駅にいると、後の列車は手前の信号 x=OX+22 で赤で待つ）
  r("depot " + y, command_x.build_depot(pl, coord3d(OX + 32, y, Z), depot_desc));
  twice(OX + 22, y);
  twice(OX + 14, y);
}
lay(OX + 38, OY - 1, OX + 38, OY + 29);
stations(OX + 38, OY + 1, 3, 0, 1);
r("depot n1", command_x.build_depot(pl, coord3d(OX + 38, OY + 29, Z), depot_desc));
function thrice(x, y) {
  twice(x, y);
  r("signal " + x + "," + y + " (3)", command_x.build_sign_at(pl, coord3d(x, y, Z), sig));  // 3 回目は反対の片方向（南北の線は北向き）
}
thrice(OX + 38, OY + 8);
thrice(OX + 38, OY + 16);
return s + "ok";
