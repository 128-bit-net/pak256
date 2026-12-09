"""#424: 高架のモノレールの門の置き方の前後を撮る。使い方: shoot424_gate.py <環境> <出力> <ポート> <elev の pak>"""
import sys

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
import lib421  # noqa: E402
from lib421 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port, elev_pak = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
ME, RI = "pak256_monorail_track_elev", "pak256_road_inter"
extra = [elev_pak] + paks("road.pak256_road_inter", "road.pak256_road_city")

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    for dx in (0, SNOW):
        s.way(RI, 48 + dx, 94, 48 + dx, 106)
        s.way(ME, 40 + dx, 100, 56 + dx, 100)          # 道路をまたぐ直線
        s.way(ME, 86 + dx, 100, 92 + dx, 106)          # 斜め
        s.way(ME, 80 + dx, 100, 86 + dx, 100)
        s.grid(108 + dx, 110 + dx, 97, 104)
        s.way(ME, 100 + dx, 100, 118 + dx, 100)         # 坂
        s.way(ME, 40 + dx, 120, 52 + dx, 120)           # 行き止まり
        s.way(ME, 60 + dx, 120, 66 + dx, 126)           # 直線と斜めの境
        s.way(ME, 54 + dx, 120, 60 + dx, 120)
        s.grid(88 + dx, 96 + dx, 127, 134, times=2)     # 台地の際
        s.way(ME, 80 + dx, 130, 104 + dx, 130)
        s.way(ME, 40 + dx, 140, 56 + dx, 140)           # 曲がり・T 字・十字
        s.way(ME, 56 + dx, 140, 56 + dx, 148)
        s.way(ME, 64 + dx, 140, 80 + dx, 140)
        s.way(ME, 72 + dx, 140, 72 + dx, 148)
        s.way(ME, 88 + dx, 140, 104 + dx, 140)
        s.way(ME, 96 + dx, 134, 96 + dx, 140)
        s.way(ME, 96 + dx, 140, 96 + dx, 146)
    for tag, x, y in (("over_road", 48, 100), ("diag", 89, 103), ("slope", 109, 100), ("deadend", 42, 120),
                      ("diag_join", 60, 120), ("plateau", 92, 130), ("curve", 56, 141), ("tee", 72, 141), ("cross", 96, 141)):
        s.both(tag, x, y)
    print("done")
