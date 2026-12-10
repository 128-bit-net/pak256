"""#333 の斜めの門の直しの前後の撮影。使い方（worktree の直下で）: python -X utf8 shoot_gatefix.py <env> <out> <port> <elev の pak>"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
from lib421 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port, elev = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
ME = "pak256_monorail_track_elev"
extra = paks("road.pak256_road_inter") + [elev]
with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    for dx in (0, SNOW):
        s.way(ME, 40 + dx, 30, 54 + dx, 44)  # 長い斜め（画面で縦）
        s.way(ME, 60 + dx, 56, 74 + dx, 42)  # 長い斜め（画面で横）
        # 直線から斜め、斜めから直線
        s.way(ME, 84 + dx, 36, 92 + dx, 36)
        s.way(ME, 92 + dx, 36, 100 + dx, 44)
        s.way(ME, 100 + dx, 44, 100 + dx, 52)
        s.way(ME, 110 + dx, 36, 118 + dx, 36)  # 曲がり
        s.way(ME, 118 + dx, 36, 118 + dx, 44)
        s.way(ME, 126 + dx, 40, 138 + dx, 40)  # 丁字
        s.way(ME, 132 + dx, 40, 132 + dx, 46)
        s.way(ME, 40 + dx, 70, 52 + dx, 70)  # 十字
        s.way(ME, 46 + dx, 64, 46 + dx, 76)
        s.way(ME, 60 + dx, 70, 66 + dx, 70)  # 行き止まり
    time.sleep(1)
    for tag, x, y in (("diag_v", 47, 37), ("diag_h", 67, 49), ("join_in", 92, 36), ("join_out", 100, 44),
                      ("curve", 118, 36), ("tee", 132, 41), ("cross", 46, 70), ("deadend", 65, 70)):
        s.both(tag, x, y, zooms=((3, ""),))
    s.both("diag_v", 47, 37, zooms=((0, "_2x"),))
    s.both("join_in", 92, 36, zooms=((0, "_2x"),))
    print("done")
