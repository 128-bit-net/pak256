// 広軌 段 4（#657）の確かめの場面: 踏切 1 組を置く。
// Game.sq_file(path, head=…) の head に足す変数: CX, CY（置く升の中心）, Z（地面の高さ。温帯 0、雪の台地 8）,
//   WA（先に敷く道の name。道路か運河か標準軌）, WB（その上を横切る道の name。線路か広軌）,
//   AX（1 なら WA が x 方向に伸びて WB が y 方向、0 なら逆）
// 長さは中心から前後 5 升ずつ。1 升ずつ敷く（別の道と重なる升は、道の道具が回り道をすることがある。docs/game-check.md）
local pl = player_x(0);
local s = "";
function r(name, v) { if (v != null && v != "") s += name + "=[" + v + "]\n"; }
function lay(x0, y0, x1, y1, way) {
  local dx = x1 > x0 ? 1 : (x1 < x0 ? -1 : 0), dy = y1 > y0 ? 1 : (y1 < y0 ? -1 : 0);
  local x = x0, y = y0;
  while (x != x1 || y != y1) {
    r("way " + x + "," + y, command_x(tool_build_way).work(pl, coord3d(x, y, Z), coord3d(x + dx, y + dy, Z), way));
    x += dx; y += dy;
  }
}
if (AX == 1) {
  lay(CX - 5, CY, CX + 5, CY, WA);
  lay(CX, CY - 5, CX, CY + 5, WB);
} else {
  lay(CX, CY - 5, CX, CY + 5, WA);
  lay(CX - 5, CY, CX + 5, CY, WB);
}
return s + "ok";
