// 止め合いの切り分け（#360）。gauge360.sve を開いたゲームに --send-file で流す。 MIT License。
// 駅を置く前の重ねた区間の道と、編成の状態を読む。
local s = "";
for (local x = 61; x <= 73; x++) {
  local t = square_x(x, 240).get_ground_tile();
  s += x + ":" + (t.has_way(wt_rail) ? "R" + t.get_way_dirs(wt_rail) : "") + (t.has_way(wt_narrowgauge) ? "N" + t.get_way_dirs(wt_narrowgauge) : "") + (t.get_halt() != null ? "駅" : "") + (t.find_object(mo_signal) ? "信" : "") + " ";
}
foreach (id in [1, 2]) { local c = convoy_x(id); local p = c.get_pos(); s += "| " + id + ":" + p.x + "," + p.y + " st=" + c.get_state() + " v=" + c.get_speed(); }
return s;
