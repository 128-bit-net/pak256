// 標準軌のレールだけの重ねる道（pak256_rail_overlay。#364）の地上の確かめの場面。
// 先頭に足す変数: OX, OY, WAY（下の軌間の道の name）, OVER（重ねる道の name。"" なら重ねない）
local pl = player_x(0);
local s = "";
function r(name, v) { if (v != null && v != "") s += name + "=[" + v + "]\n"; }
function gz(x, y) { return square_x(x, y).get_ground_tile().z; }
// 1 升ずつ敷く（長く敷くと、本体が坂をよけて回り道をする）
function lay(w, x0, y0, x1, y1) {
  local dx = x1 > x0 ? 1 : (x1 < x0 ? -1 : 0), dy = y1 > y0 ? 1 : (y1 < y0 ? -1 : 0);
  local x = x0, y = y0;
  while (x != x1 || y != y1) {
    r("lay " + w + " " + x + "," + y, command_x(tool_build_way).work(pl, coord3d(x, y, gz(x, y)), coord3d(x + dx, y + dy, gz(x + dx, y + dy)), w));
    x += dx; y += dy;
  }
}
// Ctrl を押した形で敷く（直線・斜めを 1 回で強制する）
function layc(w, x0, y0, x1, y1) {
  r("layc " + w + " " + x0 + "," + y0, command_x.build_way(pl, coord3d(x0, y0, gz(x0, y0)), coord3d(x1, y1, gz(x1, y1)), way_desc_x(w), true));
}
// 丘（先に上げる。n 回で n 段）
function hill(x0, y0, x1, y1, n) {
  for (local i = 0; i < n; i++)
    for (local x = x0; x <= x1; x++) for (local y = y0; y <= y1; y++) r("raise " + x + "," + y, command_x.grid_raise(pl, coord3d(x, y, gz(x, y))));
}
// 坂の台: 1 段の丘 (OX+3〜+6, OY+26〜27。線は OY+26)・2 段の丘 (OX+15〜+18, OY+26〜27)
hill(OX + 3, OY + 26, OX + 6, OY + 27, 1);
hill(OX + 15, OY + 26, OX + 18, OY + 27, 2);
local ways = [WAY];
if (OVER != "") ways.append(OVER);
foreach (w in ways) {
  lay(w, OX, OY, OX + 8, OY);                       // 東西の直線
  lay(w, OX + 12, OY, OX + 12, OY + 8);             // 南北の直線
  lay(w, OX + 16, OY, OX + 22, OY);                 // 曲がり（北から東へ）
  lay(w, OX + 22, OY, OX + 22, OY + 6);
  lay(w, OX, OY + 12, OX + 8, OY + 12);             // T 字
  lay(w, OX + 4, OY + 12, OX + 4, OY + 18);
  lay(w, OX + 12, OY + 14, OX + 20, OY + 14);       // 十字
  lay(w, OX + 16, OY + 12, OX + 16, OY + 20);
  layc(w, OX + 26, OY, OX + 32, OY + 6);            // 斜め（北西から南東）
  lay(w, OX + 26, OY + 12, OX + 32, OY + 12);       // 斜めの分岐
  layc(w, OX + 29, OY + 12, OX + 33, OY + 16);
  lay(w, OX, OY + 26, OX + 10, OY + 26);            // 1 段の坂（丘をまたぐ）
  lay(w, OX + 12, OY + 26, OX + 22, OY + 26);       // 2 段の坂
}
return s + "ok";
