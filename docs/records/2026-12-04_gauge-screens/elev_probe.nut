// S41 の高架の高さを探し、その高さに試しの狭軌（路面軌道の扱い）を重ねる（#360） MIT License。
local s = "";
local ez = -1;
for (local z = 0; z <= 3; z++) {
  local t = tile_x(66, 204, z);
  if (!t.is_valid()) { s += z + ":x "; continue; }
  s += z + ":" + (t.has_way(wt_rail) ? "R(" + t.get_way(wt_rail).get_desc().get_name() + ")" : "-") + " ";
  if (z > 0 && t.has_way(wt_rail)) ez = z;
}
if (ez > 0) {
  local bad = "";
  for (local x = 60; x < 72; x++) {
    local r = command_x(tool_build_way).work(player_x(0), coord3d(x, 204, ez), coord3d(x + 1, 204, ez), "trial_narrow_tram");
    if (r != null) bad += "(" + x + ")" + r;
  }
  local t = tile_x(66, 204, ez);
  s += "| z=" + ez + " NT " + (bad == "" ? "ok" : bad) + " =" + (t.has_way(wt_narrowgauge) ? "N" : "") + (t.has_way(wt_rail) ? "R" : "");
}
return s;
