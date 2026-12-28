"""#1471: クレーンの岸壁と、比べの上屋の岸壁の上に、高架の道路が架かるかを見る。worktree の直下で流す。"""
import importlib.util
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

spec = importlib.util.spec_from_file_location("survey", os.path.join("docs", "records", "2026-12-27_port-survey-screens", "scene.py"))
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)

env, port, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
os.makedirs(os.path.dirname(out), exist_ok=True)
with Game(env, "flat_1024_left_3", port, drive="right", screensize="2560x1440", lang="ja",
          simuconf_extra=["show_names = 0"]) as g:
    c = S.Ctx(g, 250, 130, 0, 30)
    S.terraform(c, -12, 30, 12, 30)
    for x, n in ((3, "pak256_quay_crane"), (12, "pak256_quay")):
        c.stop(x, -2, n)
    for x0, x1 in ((0, 6), (9, 15)):
        c.run(f"elev {x0}", f'command_x.build_way(player_x(0), {c.c(x0, -2)}, {c.c(x1, -2)}, way_desc_x("pak256_road_elev"), true)')
    g.settle(10)
    time.sleep(5)
    print("\n".join(c.log))
    for x in (3, 12):
        print(x, g.sq(f'local r = ""; for (local y = -3; y <= -1; y++) {{ for (local z = -1; z <= 8; z++) {{ local t = tile_x({c.ox + x}, {c.oy} + y, z); '
                      f'if (t.is_valid() && t.find_object(mo_way) != null) r += "y=" + y + " z=" + z + " " }} }} return r'))
    g.capture_at(out, c.ox + 7, c.oy - 2, 3)
