"""#499: 2 段の坂を撮れるか確かめる（地面を 2 回上げる）。worktree の直下で流す。
使い方: python -X utf8 499_slope2.py <検証環境> <出力> <ポート> <pak のフォルダ>
"""
import os
import sys
import time

sys.path.insert(0, "tools")
import game  # noqa: E402

env, out, port, pak = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
os.makedirs(out, exist_ok=True)
KINDS = [("road", "pak256_road_elev", 60, "wt_road"), ("rail", "pak256_rail_elev", 130, "wt_rail"),
         ("mono", "pak256_monorail_track_elev", 200, "wt_monorail")]

with game.Game(env, "flat_512_left_v64", port, drive="right", simuconf_extra=["show_names = 0"], pak_dir=pak) as g:
    for tag, name, oy, wt in KINDS:
        for n in range(2):
            print(g.sq(f"for (local x = 108; x <= 110; x++) for (local y = {oy - 3}; y <= {oy + 4}; y++) "
                       "command_x.grid_raise(player_x(0), coord3d(x, y, " + str(n) + ")); return 1"))
        print(name, repr(g.road(100, oy, 118, oy, way=name, z=0)), flush=True)
        print(tag, g.sq(f'local r = ""; for (local x = 100; x <= 118; x++) for (local z = 0; z <= 6; z++) {{ '
                        f'local t = tile_x(x, {oy}, z); if (t.is_valid() && t.has_way({wt})) r += x + ":" + z + ":" + t.get_slope() + " " }} return r'))
    time.sleep(2)
    for tag, name, oy, wt in KINDS:
        g.jump(109, oy + 1, 0)
        time.sleep(1.0)
        g.capture(f"{out}/{tag}_slope2.png")
    print("done")
