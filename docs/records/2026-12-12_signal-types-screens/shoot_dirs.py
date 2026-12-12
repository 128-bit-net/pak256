"""#500 4 向き（背中の面を含む）と斜めの線路の信号を撮る。MIT License。

使い方（リポジトリの直下から）:
    python -X utf8 docs/records/2026-12-12_signal-types-screens/shoot_dirs.py <検証環境> <ポート> <出力先>

信号は 1 回だけ置く（両側を向いた 2 本になる）。東西の線、南北の線、斜めの線 2 本（南東向きと北東向き）に、
色灯式の閉塞と腕木式の優先を置く。
"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO, "tools"))
import game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
os.makedirs(out, exist_ok=True)

NUT = r"""
local pl = player_x(0);
local s = "";
function chk(n, v) { if (v != null) s += n + "=[" + v + "] "; }
function seg(a, b) { chk("way" + a[0] + "_" + a[1], command_x(tool_build_way).work(player_x(0), coord3d(a[0], a[1], 0), coord3d(b[0], b[1], 0), "pak256_rail")); }
local light = null, arm = null;
foreach (d in sign_desc_x.get_available_signs(wt_rail)) {
  if (d.get_name() == "pak256_rail_signal") light = d;
  if (d.get_name() == "pak256_rail_semaphore_prioritysignal") arm = d;
}
for (local x = 40; x < 60; x++) seg([x, 300], [x + 1, 300]);
for (local y = 320; y < 340; y++) seg([50, y], [50, y + 1]);
local p = [60, 360];
for (local i = 0; i < 24; i++) { local q = (i % 2 == 0) ? [p[0] + 1, p[1]] : [p[0], p[1] + 1]; seg(p, q); p = q; }
p = [60, 420];
for (local i = 0; i < 24; i++) { local q = (i % 2 == 0) ? [p[0] + 1, p[1]] : [p[0], p[1] - 1]; seg(p, q); p = q; }
foreach (t in [[47, 300, light], [52, 300, arm], [50, 327, light], [50, 332, arm], [64, 364, light], [68, 367, arm], [64, 416, light], [68, 413, arm]]) {
  try { chk("sign" + t[0] + "_" + t[1], command_x.build_sign_at(pl, coord3d(t[0], t[1], 0), t[2])); }
  catch (e) { s += "sign" + t[0] + "_" + t[1] + " catch: " + e + " (light=" + (light != null) + " arm=" + (arm != null) + ") "; }
}
return s + "ok";
"""

with game.Game(env, "flat_512_left_v64", port, drive="right", simuconf_extra=["show_names = 0"]) as g:
    print("drive_left=" + g.sq("return settings.get_drive_on_left()"))
    path = os.path.join(out, "scene_dirs.nut")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(NUT)
    print("scene: " + g.sq_file(path))
    g.sq("debug.set_game_speed(8); return 1")
    g.settle(5)
    for name, x, y in (("ew", 49, 300), ("ns", 50, 329), ("diag_se", 66, 366), ("diag_ne", 66, 414)):
        g.capture_at(os.path.join(out, name + ".png"), x, y, 3)
