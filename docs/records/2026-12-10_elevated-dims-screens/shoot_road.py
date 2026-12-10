"""道路の高架の桁の半幅（#434）を、温暖と雪で撮る。MIT License。
橋脚 pak256_road_pier を先に敷いて、高架 pak256_road_elev を重ねる（東西・南北・斜め・坂）。#371 の shoot_rest.py（高架の柱の場面）と同じ形。
道路の高架は道具が回り道をするので、斜めと坂の撮影は橋脚だけの絵になる（記録の見本には使わない。高架が載る場面は組めていない）。

使い方（tools/build.py の後、リポジトリの直下で）。前の pak を撮るときは INFRA_DIR に前の build/pak_infra を渡す:
    python -X utf8 docs/records/2026-12-10_elevated-dims-screens/shoot_road.py <検証環境> <出力のフォルダ> <ポート>
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-10_rail-rest-screens")
import lib371  # noqa: E402
from lib371 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
extra = paks("road.pak256_road_elev", "road.pak256_road_pier", "road.pak256_road_bridge")
PIER, ELEV = "pak256_road_pier", "pak256_road_elev"

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)

    def both_ways(x1, y1, x2, y2, dx):
        s.way(PIER, x1 + dx, y1, x2 + dx, y2)
        s.way(ELEV, x1 + dx, y1, x2 + dx, y2)

    for dx in (0, SNOW):
        both_ways(40, 40, 58, 40, dx)          # 東西の直線
        both_ways(70, 32, 70, 50, dx)          # 南北の直線
        both_ways(46, 60, 52, 66, dx)          # 斜め（先に敷く）
        both_ways(40, 60, 46, 60, dx)
        s.grid(88 + dx, 90 + dx, 37, 44)       # 尾根をまたぐ坂
        both_ways(80, 40, 98, 40, dx)
        for x, y in ((49, 40), (70, 41), (49, 63), (89, 40)):
            print(dx, (x, y), "pier:", s.ways_at(x + dx, y, "wt_monorail"), "elev:", s.ways_at(x + dx, y, "wt_road"))
    time.sleep(2)
    for tag, x, y, two in (("ew", 49, 40, True), ("ns", 70, 41, True), ("diag", 49, 63, False), ("slope", 89, 40, True)):
        s.both(f"road_{tag}", x, y, zooms=((3, ""), (0, "_2x")) if two else ((3, ""),))
    print("done")
