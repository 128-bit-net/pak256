"""#500 信号の登場年・引退年を、ゲームが読んだ値で書き出す。MIT License。

使い方（リポジトリの直下から）: python -X utf8 docs/records/2026-12-12_signal-types-screens/era.py <検証環境> <ポート>
"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))
import game  # noqa: E402

# is_available には {raw = 年 * 12 + 月 - 1} を渡す
NUT = r"""
local s = "";
foreach (wt in [wt_rail, wt_monorail]) {
  foreach (d in sign_desc_x.get_available_signs(wt)) {
    local i = d.get_intro_date(), r = d.get_retire_date();
    s += d.get_name() + " " + (i.raw / 12) + "-" + (r.raw / 12);
    foreach (y in [1949, 1950, 1959, 1960]) s += " " + y + (d.is_available({ raw = y * 12 }) ? "o" : "x");
    s += " | ";
  }
}
return s;
"""

with game.Game(sys.argv[1], "flat_512_left_v64", int(sys.argv[2]), drive="right") as g:
    print(g.sq(NUT).replace(" | ", "\n"))
