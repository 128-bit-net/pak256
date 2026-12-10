"""左側通行で、自前の道路と高架の端のつながりを、温暖と雪で撮る（#426 の ⑤）。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-10_ingame-shots-screens/shoot_left.py <検証環境> <出力のフォルダ> <ポート>
場面は #421 の shoot_road.py と同じ形（右側通行を左側通行にした）。通行の向きを見るために、街の車を何台か足して少し走らせる。
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-10_ingame-shots-screens")
from lib426 import SNOW, Shoot, dirs, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
C, I, E = "pak256_road_city", "pak256_road_inter", "pak256_road_elev"
extra = paks("road.pak256_road_city", "road.pak256_road_inter", "road.pak256_road_elev", "road.pak256_road_pier",
             "rail.pak256_rail")

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="left", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    print("drive_left =", s.sq("return settings.get_drive_on_left()"))
    for dx in (0, SNOW):
        for way, y0 in ((C, 40), (I, 70)):
            s.way(way, 40 + dx, y0, 56 + dx, y0)
            s.way(way, 56 + dx, y0, 56 + dx, y0 + 8)       # 曲がり
            s.way(way, 88 + dx, y0, 104 + dx, y0)
            s.way(way, 96 + dx, y0, 96 + dx, y0 + 6)       # T 字
            s.way(way, 72 + dx, y0 - 4, 72 + dx, y0 + 4)   # 十字
            s.way(way, 64 + dx, y0, 80 + dx, y0)
        # 高架の端: 西と東の地上の街の道路につなぐ（東西）。南北の高架も同じ形で
        s.way(C, 40 + dx, 120, 44 + dx, 120)
        s.way(E, 44 + dx, 120, 60 + dx, 120)
        s.way(C, 60 + dx, 120, 64 + dx, 120)
        s.way(C, 80 + dx, 112, 80 + dx, 116)
        s.way(E, 80 + dx, 116, 80 + dx, 130)
        s.way(C, 80 + dx, 130, 80 + dx, 134)
    for x in (44, 45, 59, 60):
        print("ew", x, dirs(s, x, 120, "wt_road"))
    for y in (116, 117, 129, 130):
        print("ns", y, dirs(s, 80, y, "wt_road"))
    # 街の車を足して少し走らせる（通行の向きを見る）
    for dx in (0, SNOW):
        for x, y in ((46, 40), (50, 40), (48, 70), (92, 40), (42, 120), (62, 120), (50, 120), (56, 120), (80, 113), (80, 123)):
            z = 2 if (x, y) in ((50, 120), (56, 120), (80, 123)) else 0
            r = g.sq(f"return command_x(tool_add_citycar).work(player_x(1), coord3d({x + dx},{y},{z}))", player_nr=1)
            if r != "None":
                print("citycar", x + dx, y, z, repr(r))
    time.sleep(3)
    for tag, x, y, two in (("city_curve", 56, 40, False), ("city_tee", 96, 40, False), ("city_cross", 72, 40, False),
                           ("inter_curve", 56, 70, False), ("inter_cross", 72, 70, False), ("inter_tee", 96, 70, False),
                           ("elev_end_w", 44, 120, True), ("elev_end_e", 60, 120, True),
                           ("elev_end_n", 80, 116, True), ("elev_end_s", 80, 130, True)):
        s.both(tag, x, y, zooms=((3, ""), (0, "_2x")) if two else ((3, ""),))
    print("done")
