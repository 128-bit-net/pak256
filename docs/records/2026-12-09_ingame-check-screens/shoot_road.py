"""自前の道路一式（#329）を、温暖と雪の両方で、右側通行で撮る。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-09_ingame-check-screens/shoot_road.py <検証環境> <出力のフォルダ> <ポート>
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
import lib421  # noqa: E402
from lib421 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
C, I, E, B, T = "pak256_road_city", "pak256_road_inter", "pak256_road_elev", "pak256_road_bridge", "pak256_road_tunnel"
extra = paks("road.pak256_road_city", "road.pak256_road_inter", "road.pak256_road_elev", "road.pak256_road_bridge",
             "road.pak256_road_tunnel", "road.pak256_road_pier", "road.pak256_road_depot")

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    print("drive_left =", s.sq("return settings.get_drive_on_left()"))
    for dx in (0, SNOW):
        for way, y0 in ((C, 40), (I, 70)):
            # 直線・曲がり・T 字・十字
            s.way(way, 40 + dx, y0, 56 + dx, y0)
            s.way(way, 56 + dx, y0, 56 + dx, y0 + 8)
            s.way(way, 64 + dx, y0, 80 + dx, y0)
            s.way(way, 72 + dx, y0 - 4, 72 + dx, y0 + 4)
            s.way(way, 88 + dx, y0, 104 + dx, y0)
            s.way(way, 96 + dx, y0, 96 + dx, y0 + 6)
            # 斜め（行き止まり → 直線 → 斜め）
            s.way(way, 112 + dx, y0 + 4, 118 + dx, y0 + 10)
            s.way(way, 106 + dx, y0 + 4, 112 + dx, y0 + 4)
        # 向かい合う T 字・隣り合う十字（#536 の確かめ。片側 1 車線）
        s.way(C, 40 + dx, 100, 60 + dx, 100)
        s.way(C, 50 + dx, 94, 50 + dx, 100)
        s.way(C, 51 + dx, 100, 51 + dx, 106)
        s.way(C, 70 + dx, 100, 90 + dx, 100)
        s.way(C, 76 + dx, 94, 76 + dx, 106)
        s.way(C, 77 + dx, 94, 77 + dx, 106)
        # 坂（尾根をまたぐ）
        s.grid(112 + dx, 114 + dx, 212, 219)
        s.way(C, 104 + dx, 215, 122 + dx, 215)
        # 高架（直線・斜め・坂）。地上の道と端でつなぐ
        s.way(C, 40 + dx, 120, 44 + dx, 120)
        s.way(E, 44 + dx, 120, 60 + dx, 120)
        s.way(C, 60 + dx, 120, 64 + dx, 120)
        s.way(E, 46 + dx, 134, 52 + dx, 140)
        s.way(E, 40 + dx, 134, 46 + dx, 134)
        s.grid(88 + dx, 90 + dx, 117, 124)
        s.way(E, 80 + dx, 120, 98 + dx, 120)
        # 橋（6 升）
        s.way(C, 96 + dx, 150, 100 + dx, 150)
        s.way(C, 106 + dx, 150, 110 + dx, 150)
        s.sq(f'return command_x.build_bridge(player_x(0), coord3d({100 + dx},150,0), coord3d({106 + dx},150,0), bridge_desc_x("{B}"))')
        # トンネル（東西・南北）
        ox, oy = 100 + dx, 170
        s.grid(ox + 10, ox + 15, oy - 2, oy + 3, times=2)
        s.way(C, ox, oy, ox + 9, oy)
        s.sq(f'return command_x(tool_build_tunnel).work(player_x(0), coord3d({ox + 9},{oy},0), "{T}")')
        s.way(C, ox + 15, oy, ox + 26, oy)
        ox, oy = 100 + dx, 190
        s.grid(ox - 2, ox + 3, oy + 10, oy + 15, times=2)
        s.way(C, ox, oy, ox, oy + 9)
        s.sq(f'return command_x(tool_build_tunnel).work(player_x(0), coord3d({ox},{oy + 9},0), "{T}")')
        s.way(C, ox, oy + 15, ox, oy + 26)
    for x in range(84, 95):
        print(("elev", x, 120), s.ways_at(x, 120, "wt_road"))
    for x, y in ((48, 120), (89, 120), (52, 137), (103, 150), (109, 170), (115, 170), (100, 199), (100, 205)):
        print((x, y), s.ways_at(x, y, "wt_road"))
    time.sleep(2)
    for tag, x, y in (("city_straight", 48, 40), ("city_curve", 56, 40), ("city_tee", 96, 40), ("city_cross", 72, 40),
                      ("city_diag", 115, 47), ("inter_straight", 48, 70), ("inter_cross", 72, 70), ("inter_tee", 96, 70),
                      ("opp_tee", 50, 100), ("adj_cross", 76, 100), ("slope", 113, 215),
                      ("elev_straight", 52, 120), ("elev_end", 44, 120), ("elev_diag", 49, 137), ("elev_slope", 89, 120),
                      ("bridge", 103, 150),
                      ("portal_w", 109, 170), ("portal_e", 115, 170), ("portal_n", 100, 199), ("portal_s", 100, 205)):
        s.both(tag, x, y)
    print("done")
