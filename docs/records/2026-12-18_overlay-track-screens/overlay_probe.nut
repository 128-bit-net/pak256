// 重ねる道（pak256_rail_overlay。#364）の置き方の確かめ: 車庫・道路との交わり・普通の線路へのつなぎ方・普通の線路の上に敷いたとき。
// 先頭に足す変数: OX, OY（西端・北端）。下の軌間は狭軌（pak256_narrow_rail）。出力は 1 行ずつ「何を」＝結果。null は成功。
local pl = player_x(0);
local s = "";
local OV = "pak256_rail_overlay", NG = "pak256_narrow_rail", RL = "pak256_rail", RD = "pak256_road_city";
function gz(x, y) { return square_x(x, y).get_ground_tile().z; }
function p(x, y) { return coord3d(x, y, gz(x, y)); }
function rs(r) { return r == null ? "ok" : (r == "" ? "EMPTY" : "NG[" + r + "]"); }
function lay(w, x0, y0, x1, y1) {
  local dx = x1 > x0 ? 1 : (x1 < x0 ? -1 : 0), dy = y1 > y0 ? 1 : (y1 < y0 ? -1 : 0);
  local x = x0, y = y0, bad = "";
  while (x != x1 || y != y1) {
    local r = command_x(tool_build_way).work(pl, p(x, y), p(x + dx, y + dy), w);
    if (r != null) bad += "(" + x + "," + y + ")" + rs(r);
    x += dx; y += dy;
  }
  return bad == "" ? "ok" : "NG" + bad;
}
function desc(x, y) {
  local t = tile_x(x, y, gz(x, y)), o = "";
  foreach (wt, tag in { [wt_rail] = "rail", [wt_narrowgauge] = "narrow", [wt_road] = "road" }) {
    if (t.has_way(wt)) o += tag + ":" + t.get_way(wt).get_desc().get_name() + "/dirs" + t.get_way_dirs(wt) + " ";
  }
  if (t.find_object(mo_crossing)) o += "+crossing ";
  if (t.find_object(mo_depot_rail)) o += "+depot_rail ";
  return "(" + x + "," + y + ") " + o;
}
// A: 狭軌だけの行（対照）。端に車庫
local ya = OY;
s += "A 狭軌だけ " + lay(NG, OX, ya, OX + 8, ya) + "\n";
s += "A 狭軌の車庫（端 " + (OX + 8) + "）= " + rs(command_x(tool_build_depot).work(pl, p(OX + 8, ya), "pak256_narrow_rail_depot")) + "\n";
// B: 狭軌 + 重ねる道。端に狭軌の車庫・線路の車庫
local yb = OY + 4;
s += "B 狭軌 " + lay(NG, OX, yb, OX + 8, yb) + " 重ねる " + lay(OV, OX, yb, OX + 8, yb) + "\n";
s += "B 狭軌の車庫（端）= " + rs(command_x(tool_build_depot).work(pl, p(OX + 8, yb), "pak256_narrow_rail_depot")) + "\n";
s += "B 線路の車庫（端）= " + rs(command_x(tool_build_depot).work(pl, p(OX + 8, yb), "pak256_rail_depot")) + "\n";
s += "B 端 " + desc(OX + 8, yb) + "\n";
// C: 狭軌だけの行に道路（踏切になるはず）
local yc = OY + 10;
s += "C 狭軌 " + lay(NG, OX, yc, OX + 8, yc) + " 道路(NS x=" + (OX + 4) + ") " + lay(RD, OX + 4, yc - 3, OX + 4, yc + 3) + "\n";
s += "C 交点 " + desc(OX + 4, yc) + "\n";
// D: 狭軌 + 重ねる道の行に道路
local yd = OY + 18;
s += "D 狭軌 " + lay(NG, OX, yd, OX + 8, yd) + " 重ねる " + lay(OV, OX, yd, OX + 8, yd) + " 道路 " + lay(RD, OX + 4, yd - 3, OX + 4, yd + 3) + "\n";
s += "D 交点 " + desc(OX + 4, yd) + " / 北隣 " + desc(OX + 4, yd - 1) + " / 南隣 " + desc(OX + 4, yd + 1) + "\n";
// E: 重ねる道だけ（下の道なし）の行に道路
local ye = OY + 26;
s += "E 重ねる道だけ " + lay(OV, OX, ye, OX + 8, ye) + " 道路 " + lay(RD, OX + 4, ye - 3, OX + 4, ye + 3) + "\n";
s += "E 交点 " + desc(OX + 4, ye) + "\n";
// F: 重ねた所から普通の線路へ。重ねたタイルの端から直に延ばす（S26）→ 重ねる道を 1 タイル延ばしてからつなぐ（S27）
local yf = OY + 34;
s += "F 狭軌 " + lay(NG, OX, yf, OX + 8, yf) + " 重ねる " + lay(OV, OX, yf, OX + 8, yf) + "\n";
s += "F 重ねた端から線路を直に " + lay(RL, OX + 8, yf, OX + 12, yf) + "\n";
s += "F 端の先 " + desc(OX + 9, yf) + " " + desc(OX + 10, yf) + "\n";
local yg = OY + 40;
s += "G 狭軌 " + lay(NG, OX, yg, OX + 8, yg) + " 重ねる（1 タイル延長 " + (OX + 9) + "） " + lay(OV, OX, yg, OX + 9, yg) + " 線路 " + lay(RL, OX + 9, yg, OX + 14, yg) + "\n";
foreach (x in [OX + 7, OX + 8, OX + 9, OX + 10, OX + 14]) s += "G " + desc(x, yg) + "\n";
// H: 普通の線路の上に重ねる道を敷く（S28・S29: 普通の線路が残るか）
local yh = OY + 46;
s += "H 線路 " + lay(RL, OX, yh, OX + 8, yh) + " 重ねる " + lay(OV, OX + 3, yh, OX + 6, yh) + "\n";
foreach (x in [OX + 2, OX + 4, OX + 7]) s += "H " + desc(x, yh) + "\n";
// I: 重ねる道を先に、その上に普通の線路
local yi = OY + 50;
s += "I 重ねる " + lay(OV, OX, yi, OX + 8, yi) + " 線路 " + lay(RL, OX + 3, yi, OX + 6, yi) + "\n";
foreach (x in [OX + 2, OX + 4, OX + 7]) s += "I " + desc(x, yi) + "\n";
return s + "ok";
