"""自前の線路一式（#371）を、温暖と雪の両方で撮る。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-09_ingame-check-screens/shoot_rail.py <検証環境> <出力のフォルダ> <ポート>
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
import lib421  # noqa: E402
from lib421 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
R, E, B, T = "pak256_rail", "pak256_rail_elev", "pak256_rail_bridge", "pak256_rail_tunnel"
extra = paks("rail.pak256_rail", "rail.pak256_rail_elev", "rail.pak256_rail_bridge", "rail.pak256_rail_tunnel",
             "rail.pak256_rail_pier", "rail.pak256_rail_depot", "rail.pak256_rail_catenary")

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    for dx in (0, SNOW):
        # 地上: 直線・曲がり・T 字
        s.way(R, 40 + dx, 100, 56 + dx, 100)
        s.way(R, 56 + dx, 100, 56 + dx, 108)
        s.way(R, 40 + dx, 112, 56 + dx, 112)
        s.way(R, 48 + dx, 112, 48 + dx, 120)
        # 高架: 直線
        s.way(E, 40 + dx, 40, 58 + dx, 40)
        # 高架: 斜め（行き止まり → 直線 → 斜め。斜めを先に敷くと階段になる）
        s.way(E, 46 + dx, 60, 52 + dx, 66)
        s.way(E, 40 + dx, 60, 46 + dx, 60)
        # 高架: 坂（尾根をまたぐ）と、坂の中の斜め
        s.grid(88 + dx, 90 + dx, 37, 44)
        s.way(E, 80 + dx, 40, 98 + dx, 40)
        s.grid(116 + dx, 123 + dx, 48, 50)
        s.way(E, 120 + dx, 40, 120 + dx, 58)
        # 橋（6 升）
        s.way(R, 96 + dx, 70, 100 + dx, 70)
        s.way(R, 106 + dx, 70, 110 + dx, 70)
        s.sq(f'return command_x.build_bridge(player_x(0), coord3d({100 + dx},70,0), coord3d({106 + dx},70,0), bridge_desc_x("{B}"))')
        # トンネル 東西（x=ox+9 の西の口、ox+15 の東の口）と南北（y=oy+9 の北の口、oy+15 の南の口）
        ox, oy = 100 + dx, 130
        s.grid(ox + 10, ox + 15, oy - 2, oy + 3, times=2)
        s.way(R, ox, oy, ox + 9, oy)
        s.sq(f'return command_x(tool_build_tunnel).work(player_x(0), coord3d({ox + 9},{oy},0), "{T}")')
        s.way(R, ox + 15, oy, ox + 26, oy)
        ox, oy = 100 + dx, 150
        s.grid(ox - 2, ox + 3, oy + 10, oy + 15, times=2)
        s.way(R, ox, oy, ox, oy + 9)
        s.sq(f'return command_x(tool_build_tunnel).work(player_x(0), coord3d({ox},{oy + 9},0), "{T}")')
        s.way(R, ox, oy + 15, ox, oy + 26)
    # 道の高さの確かめ
    for x, y in ((48, 40), (89, 40), (120, 49), (49, 63), (103, 70), (109, 130), (115, 130), (100, 159), (100, 165)):
        print((x, y), s.ways_at(x, y))
    time.sleep(2)
    for tag, x, y in (("ground_straight", 48, 100), ("ground_curve", 56, 101), ("ground_tee", 48, 113),
                      ("elev_straight", 49, 40), ("elev_diag", 49, 63), ("elev_slope_ew", 89, 40), ("elev_slope_ns", 120, 49),
                      ("bridge", 103, 70),
                      ("portal_w", 109, 130), ("portal_e", 115, 130), ("portal_n", 100, 159), ("portal_s", 100, 165)):
        s.both(tag, x, y)
    print("done")
