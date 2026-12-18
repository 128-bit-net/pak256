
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
function layc(w, x0, y0, x1, y1) {
  r("layc " + w + " " + x0 + "," + y0, command_x.build_way(pl, coord3d(x0, y0, gz(x0, y0)), coord3d(x1, y1, gz(x1, y1)), way_desc_x(w), true));
}
function scene(ways, OX, OY) {
  foreach (w in ways) {
    lay(w, OX, OY, OX + 8, OY);                       // 東西の直線
    lay(w, OX + 12, OY, OX + 12, OY + 8);             // 南北の直線
    lay(w, OX + 16, OY, OX + 22, OY);                 // 曲がり
    lay(w, OX + 22, OY, OX + 22, OY + 6);
    lay(w, OX, OY + 12, OX + 8, OY + 12);             // T 字
    lay(w, OX + 4, OY + 12, OX + 4, OY + 18);
    lay(w, OX + 12, OY + 14, OX + 20, OY + 14);       // 十字
    lay(w, OX + 16, OY + 12, OX + 16, OY + 20);
    layc(w, OX + 26, OY, OX + 32, OY + 6);            // 斜め（北西から南東）
    layc(w, OX + 36, OY + 6, OX + 42, OY);            // 斜め（南西から北東）
  }
}
scene(["pak256_rail"], 100, 100);
scene(["pak256_wide_rail"], 150, 100);
scene(["pak256_wide_rail", "pak256_rail_trial_std"], 200, 100);
scene(["pak256_rail"], 612, 100);
scene(["pak256_wide_rail"], 662, 100);
scene(["pak256_wide_rail", "pak256_rail_trial_std"], 712, 100);
return s + "ok";
