"""線路の物の残り（#371）を、温暖と雪で撮る。MIT License。
(1) 高架の柱の頭の梁: 橋脚 pak256_rail_pier を先に敷いて、高架 pak256_rail_elev を重ねる（東西・南北・斜め・坂）
(2) 橋の手前の欄干: 谷越しの橋（両端の台の高さ 2）に、付随車 4 両の列車をかけて止める（東西・南北）
(3) 2 段以上の橋の途中の絵: (2) の谷の上の橋で、途中の絵が途切れず描かれること

使い方（tools/build.py の後、リポジトリの直下で）。前の pak を撮るときは INFRA_DIR に前の build/pak_infra を渡す:
    python -X utf8 docs/records/2026-12-10_rail-rest-screens/shoot_rest.py <検証環境> <出力のフォルダ> <ポート>
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-10_rail-rest-screens")
import lib371  # noqa: E402
from lib371 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
NUT = "docs/records/2026-12-10_rail-rest-screens/bridge_train.nut"
extra = paks("rail.pak256_rail", "rail.pak256_rail_elev", "rail.pak256_rail_pier", "rail.pak256_rail_bridge",
             "rail.pak256_rail_depot")
PIER, ELEV = "pak256_rail_pier", "pak256_rail_elev"
BRIDGES = (("ew", 60, 200, 1), ("ns", 140, 200, 0))  # (tag, OX, OY, AX)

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
            print(dx, (x, y), "pier:", s.ways_at(x + dx, y, "wt_monorail"), "elev:", s.ways_at(x + dx, y, "wt_rail"))
        for tag, ox, oy, ax in BRIDGES:
            r = g.sq_file(NUT, head=f"OX <- {ox + dx}; OY <- {oy}; AX <- {ax}; H <- 2;\n", timeout=90)
            print("bridge", tag, dx, "->", r, flush=True)
    s.sq("debug.set_game_speed(8); return 1")
    for _ in range(40):
        states = s.sq('local r = ""; foreach (c in world.get_convoy_list()) r += c.get_state() + ","; return r', quiet=True)
        print("states", states, flush=True)
        if states.count(",") == 4 and states.replace("7,", "") == "":
            break
        time.sleep(3)
    else:
        raise SystemExit("列車が駅で止まらなかった（state 7 にならない）")
    s.sq("debug.set_game_speed(1); return 1")
    time.sleep(2)
    for tag, x, y, two in (("ew", 49, 40, True), ("ns", 70, 41, False), ("diag", 49, 63, False), ("slope", 89, 40, True)):
        s.both(f"pier_{tag}", x, y, zooms=((3, ""), (0, "_2x")) if two else ((3, ""),))
    for tag, ox, oy, ax in BRIDGES:
        for name, a, two in (("head", 19, True), ("mid", 15, False)):
            x, y = (ox + a, oy) if ax else (ox, oy + a)
            s.both(f"bridge_{tag}_{name}", x, y, zooms=((3, ""), (0, "_2x")) if two else ((3, ""),))
    print("done")
