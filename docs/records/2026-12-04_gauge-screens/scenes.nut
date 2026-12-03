// 軌間の割り当て（#360）の重ねの場面。MIT License。check.py が Game.sq_file で流す。
// 道の道具は、重ねたタイルを避けて回り道する（重ねは高くつく）。重ねたいときは 1 タイルずつ敷く（sw）。
// 結果は「場面: 敷いた結果 = タイルの道」の形で返す。R 線路（track。路面軌道の扱いを含む）、N 狭軌、M リニア、D 道路。
// 数字は道のつながる向き（1 北・2 東・4 南・8 西の和）、括弧は道の名前。
local pl = player_x(0);
local AT = "ami_tram";                     // AMI の路面軌道（線路・路面軌道の扱い・60km/h）
local TS = "trial_dual_std";               // 試し: 線路・路面軌道の扱い・40km/h（3 線軌条の標準軌の側）
local NT = "trial_narrow_tram";            // 試し: 狭軌・路面軌道の扱い
local NG = "ami_narrow_ballast";           // AMI の狭軌（普通の道）
local MG = "ami_maglev_guideway_single";   // AMI のリニア（普通の道）
local RL = "ami_rail_ballast";             // AMI の線路（普通の道）
local RD = "ami_road_local";
local out = "";
function g(x, y) { return square_x(x, y).get_ground_tile(); }
function p(x, y) { local t = g(x, y); return coord3d(x, y, t.z); }
function rs(r) { return r == null ? "ok" : "NG[" + r + "]"; }
// 1 タイルずつ敷く。z を渡すと、その高さの升を使う（高架・トンネルの中）
function sw(x0, y0, x1, y1, name, z = null) {
  local dx = x1 > x0 ? 1 : (x1 < x0 ? -1 : 0);
  local dy = y1 > y0 ? 1 : (y1 < y0 ? -1 : 0);
  local x = x0, y = y0, bad = "";
  while (x != x1 || y != y1) {
    local a = z == null ? p(x, y) : coord3d(x, y, z);
    local b = z == null ? p(x + dx, y + dy) : coord3d(x + dx, y + dy, z);
    local r = command_x(tool_build_way).work(player_x(0), a, b, name);
    if (r != null) bad += "(" + x + "," + y + ")";
    x += dx; y += dy;
  }
  return bad == "" ? "ok" : ("NG" + bad);
}
function wt(t) {
  if (t == null || !t.is_valid()) return "none";
  local s = "";
  if (t.has_way(wt_rail)) s += "R" + t.get_way_dirs(wt_rail) + "(" + t.get_way(wt_rail).get_desc().get_name() + ")";
  if (t.has_way(wt_narrowgauge)) s += "N" + t.get_way_dirs(wt_narrowgauge) + "(" + t.get_way(wt_narrowgauge).get_desc().get_name() + ")";
  if (t.has_way(wt_maglev)) s += "M" + t.get_way_dirs(wt_maglev);
  if (t.has_way(wt_road)) s += "D";
  if (t.find_object(mo_crossing)) s += "+踏切";
  if (t.find_object(mo_signal)) s += "+信号";
  if (t.get_halt() != null) s += "+駅";
  if (t.find_object(mo_wayobj)) s += "+架線";
  return s == "" ? "-" : s;
}
function ways(x, y) { return wt(g(x, y)); }
function plateau(x0, x1, y0, y1) { for (local x = x0; x <= x1; x++) for (local y = y0; y <= y1; y++) command_x.grid_raise(pl, coord3d(x, y, 0)); }
function hill(x0, y) {  // x0 に西の坑口、x0+4 に東の坑口。間の 3 升を 2 段の丘にする
  for (local x = x0 + 1; x <= x0 + 3; x++) for (local k = 0; k < 2; k++) command_x.set_slope(pl, coord3d(x, y, k), slope.all_up_slope);
  command_x.set_slope(pl, coord3d(x0, y, 0), 24);
  command_x.set_slope(pl, coord3d(x0 + 4, y, 0), 56);
}
function row(tag, y, first, second, x0 = 60, x1 = 72) {
  return tag + " " + sw(x0, y, x1, y, first) + "," + sw(x0, y, x1, y, second) + " =" + ways((x0 + x1) / 2, y) + "\n";
}

// ---- 1. 今の v0.8.0 の物（AMI の絵）で重ねる
out += row("S01 AMI路面軌道→AMI狭軌", 60, AT, NG);
out += row("S02 AMI狭軌→AMI路面軌道", 63, NG, AT);
out += row("S03 AMI路面軌道→AMIリニア", 66, AT, MG);
out += row("S04 AMIリニア→AMI路面軌道", 69, MG, AT);
out += row("S05 AMI線路→AMI狭軌（普通どうし）", 72, RL, NG);
out += row("S06 AMI狭軌→AMIリニア（普通どうし）", 75, NG, MG);
// 1 タイルずつでなく 1 回で敷く（回り道の確かめ）
out += "S07 1回で敷く " + rs(command_x(tool_build_way).work(pl, p(60, 78), p(72, 78), AT)) + "," + rs(command_x(tool_build_way).work(pl, p(60, 78), p(72, 78), NG));
local s07 = "";
for (local x = 60; x <= 72; x++) s07 += (g(x, 78).has_way(wt_narrowgauge) ? "N" : ".");
out += " 78の行の狭軌=" + s07 + "\n";

// ---- 2. 試しの路面軌道の扱いの標準軌（TS）に AMI の狭軌を重ねる
out += row("S10 直線 TS→狭軌", 84, TS, NG);
out += "S11 曲がり " + sw(60,90,65,90,TS) + sw(65,90,65,95,TS) + "," + sw(60,90,65,90,NG) + sw(65,90,65,95,NG) + " =" + ways(65,90) + "\n";
out += "S12 分岐 " + sw(70,90,80,90,TS) + sw(75,90,75,95,TS) + "," + sw(70,90,80,90,NG) + sw(75,90,75,95,NG) + " =" + ways(75,90) + "\n";
out += "S13 直角 " + sw(85,92,95,92,TS) + "," + sw(90,88,90,96,NG) + " =" + ways(90,92) + "\n";
// 坂（72..80 × 104..112 を 1 段上げた台）
plateau(72, 80, 104, 112);
out += "S14 坂 " + sw(64,108,78,108,TS) + "," + sw(64,108,78,108,NG) + " =" + ways(71,108) + " 坂=" + g(71,108).get_slope() + "\n";
// トンネル（狭軌のトンネル。TS は路面軌道の扱いのトンネルが無い）
hill(102, 120);
out += "S15 狭軌のトンネル " + rs(command_x(tool_build_tunnel).work(pl, coord3d(102,120,0), "ami_narrow_ballast_tunnel")) + " "
     + sw(96,120,102,120,NG) + " TS " + sw(96,120,102,120,TS) + sw(102,120,107,120,TS,0) + " =坑口" + wt(tile_x(102,120,0)) + " 中" + wt(tile_x(104,120,0)) + "\n";
// 線路の橋（路面軌道の扱いの橋は無い）に狭軌
out += "S16 線路の橋 " + rs(command_x.build_bridge(pl, p(100,130), p(106,130), bridge_desc_x("ami_rail_ballast_bridge"))) + " "
     + sw(96,130,100,130,TS) + sw(106,130,110,130,TS) + " 狭軌 " + sw(96,130,110,130,NG) + " =橋の端" + ways(100,130) + " 橋の上" + wt(tile_x(103,130,1)) + "\n";
// 信号・駅・停留所・車庫（S10 の行の重ねたタイル）
out += "S17 信号 " + rs(command_x(tool_build_roadsign).work(pl, p(63,84), "pak256_rail_signal")) + " =" + ways(63,84) + "\n";
out += "S18 駅 " + rs(command_x(tool_build_station).work(pl, p(65,84), "pak256_train_station")) + " =" + ways(65,84) + "\n";
out += "S19 路面電車の停留所 " + rs(command_x(tool_build_station).work(pl, p(68,84), "pak256_tram_stop")) + " =" + ways(68,84) + "\n";
out += "S20 線路の車庫（重ねた行の端）" + rs(command_x(tool_build_depot).work(pl, p(60,84), "ami_rail_depot")) + "\n";
out += "S21 狭軌の車庫（重ねた行の端）" + rs(command_x(tool_build_depot).work(pl, p(72,84), "ami_narrow_depot")) + "\n";
out += "S22 信号のあるタイルに後から狭軌 " + sw(60,100,70,100,TS) + " 信号" + rs(command_x(tool_build_roadsign).work(pl, p(65,100), "pak256_rail_signal")) + " 狭軌" + sw(60,100,70,100,NG) + " =" + ways(65,100) + "\n";
out += "S23 架線 " + rs(command_x(tool_build_wayobj).work(pl, p(60,84), p(72,84), "ami_tram_catenary")) + " =" + ways(66,84) + "\n";
out += "S24 重ねたタイルに直角の道路（3 本目）" + sw(70,82,70,86,RD) + " =" + ways(70,84) + "\n";
out += "S25 TS に直角の道路 " + sw(60,140,72,140,TS) + "," + sw(66,138,66,142,RD) + " =" + ways(66,140) + "\n";
// つなぎ目: 重ねたタイルから普通の線路を敷き出す（失敗する）と、TS を 1 タイル延ばしてからつなぐ
out += "S26 重ねたタイルから普通の線路 " + sw(72,84,76,84,RL) + " =" + ways(72,84) + "/" + ways(73,84) + "\n";
out += "S27 TS を延ばしてから普通の線路 " + sw(72,84,73,84,TS) + sw(73,84,76,84,RL) + " =" + ways(72,84) + "/" + ways(73,84) + "/" + ways(74,84) + "\n";
// 同じ種類の道を重ねる（置き換わるか）
out += row("S28 AMI線路→TS（同じ線路）", 146, RL, TS);
out += row("S29 TS→AMI線路（同じ線路）", 149, TS, RL);

// ---- 3. 試しの路面軌道の扱いの狭軌（NT）を、普通の道と構造物に重ねる
out += row("S30 NT→AMIリニア（4 線軌条）", 156, NT, MG);
out += row("S31 AMIリニア→NT", 159, MG, NT);
out += row("S32 NT→AMI線路", 162, NT, RL);
out += row("S33 AMI線路→NT", 165, RL, NT);
out += row("S34 AMI道路→NT", 168, RD, NT);
out += row("S35 AMI狭軌→NT（同じ狭軌）", 171, NG, NT);
out += "S36 AMI線路に直角の NT " + sw(60,176,72,176,RL) + "," + sw(66,174,66,178,NT) + " =" + ways(66,176) + "\n";
out += "S37 曲がり AMI線路→NT " + sw(80,156,85,156,RL) + sw(85,156,85,161,RL) + "," + sw(80,156,85,156,NT) + sw(85,156,85,161,NT) + " =" + ways(85,156) + "\n";
out += "S38 分岐 AMI線路→NT " + sw(90,156,100,156,RL) + sw(95,156,95,161,RL) + "," + sw(90,156,100,156,NT) + sw(95,156,95,161,NT) + " =" + ways(95,156) + "\n";
plateau(72, 80, 184, 192);
out += "S39 坂 AMI線路→NT " + sw(64,188,78,188,RL) + "," + sw(64,188,78,188,NT) + " =" + ways(71,188) + "\n";
out += "S40 線路の橋に NT " + rs(command_x.build_bridge(pl, p(100,196), p(106,196), bridge_desc_x("ami_rail_ballast_bridge"))) + " "
     + sw(96,196,100,196,RL) + sw(106,196,110,196,RL) + " NT " + sw(96,196,110,196,NT) + sw(100,196,106,196,NT,1)
     + " =橋の端" + ways(100,196) + " 橋の上" + wt(tile_x(103,196,1)) + "\n";
out += "S41 線路の高架に NT " + sw(60,204,72,204,"ami_rail_ballast_elev_single") + " NT " + sw(60,204,72,204,NT,1) + " =高架" + wt(tile_x(66,204,1)) + "\n";
hill(102, 212);
out += "S42 線路のトンネルに NT " + rs(command_x(tool_build_tunnel).work(pl, coord3d(102,212,0), "ami_rail_ballast_tunnel")) + " "
     + sw(96,212,102,212,RL) + " NT " + sw(96,212,102,212,NT) + sw(102,212,107,212,NT,0) + " =坑口" + wt(tile_x(102,212,0)) + " 中" + wt(tile_x(104,212,0)) + "\n";
return out;
