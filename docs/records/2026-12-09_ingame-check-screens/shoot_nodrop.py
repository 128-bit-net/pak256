"""道路の分岐の追加画像を外す回避（ami_way.drop_forced_switches）が要るかを、外す場合と外さない場合で撮り比べる（#421。AMI #536 の確かめ）。MIT License。

使い方（nodrop_pak.py で外さない pak を作った後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-09_ingame-check-screens/shoot_nodrop.py <検証環境> <出力のフォルダ> <ポート> drop|keep <外さない pak の場所>
drop = 今の main の pak（build/pak_infra）、keep = 外さない pak（<場所>/pak）。右側通行・片側 1 車線・温暖。
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
import lib421  # noqa: E402
from lib421 import Shoot, game, paks  # noqa: E402

env, out, port, mode, nodrop = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5]
C, E = "pak256_road_city", "pak256_road_elev"
rest = paks("road.pak256_road_bridge", "road.pak256_road_tunnel", "road.pak256_road_pier", "road.pak256_road_inter")
if mode == "keep":
    extra = [f"{nodrop}/pak/road.{n}.pak" for n in (C, E)] + rest
else:
    extra = paks(f"road.{C}", f"road.{E}") + rest

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    way = s.way
    # 向かい合う T 字（1 升ずれた腕）・隣り合う十字
    way(C, 40, 100, 60, 100)
    way(C, 50, 94, 50, 100)
    way(C, 51, 100, 51, 106)
    way(C, 70, 100, 90, 100)
    way(C, 76, 94, 76, 106)
    way(C, 77, 94, 77, 106)
    # T 字 4 向き（北・南・東・西の腕）
    way(C, 100, 100, 116, 100)
    way(C, 108, 94, 108, 100)
    way(C, 120, 100, 136, 100)
    way(C, 128, 100, 128, 106)
    way(C, 140, 94, 140, 110)
    way(C, 140, 102, 148, 102)
    way(C, 160, 94, 160, 110)
    way(C, 152, 102, 160, 102)
    # 十字
    way(C, 100, 120, 116, 120)
    way(C, 108, 114, 108, 126)
    # 高架の十字・T 字・隣り合う十字
    way(E, 60, 160, 80, 160)
    way(E, 70, 154, 70, 166)
    way(E, 100, 160, 120, 160)
    way(E, 110, 160, 110, 168)
    way(E, 140, 160, 160, 160)
    way(E, 148, 154, 148, 166)
    way(E, 149, 154, 149, 166)
    time.sleep(2)
    for tag, x, y, two in (("opp_tee", 50, 100, True), ("adj_cross", 76, 100, True), ("tee_n", 108, 100, False),
                           ("tee_s", 128, 100, False), ("tee_e", 140, 102, False), ("tee_w", 160, 102, False),
                           ("cross", 108, 120, False), ("elev_cross", 70, 160, False), ("elev_tee", 110, 160, False),
                           ("elev_adj_cross", 148, 160, False)):
        s.shoot(f"{tag}_{mode}", x, y, 3)
        if two:
            s.shoot(f"{tag}_{mode}_2x", x, y, 0)
    print("done")
