// narrow_run.py が公共のプレーヤーで流す（会社のお金を街の設置に使わないため）。MIT License。
// 先頭に足す変数: OX, OY（周回の左上）。旅客の駅の近くに街を 2 つ置く。
local pl = player_x(1);
local s = "";
foreach (p in [[OX + 6, OY - 3], [OX + 16, OY + 11]]) {
  local e = command_x(tool_add_city).work(pl, coord3d(p[0], p[1], 0));
  if (e != null) s += "city" + p[0] + "=[" + e + "] ";
}
foreach (c in city_list_x()) c.change_size(600);
return s + "ok";
