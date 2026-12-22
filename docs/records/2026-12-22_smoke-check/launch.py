"""#922 の確かめ用: 煙の場面を置いて、開いたまま命令を待つ。

（作業フォルダの work/922/ に置いて、リポジトリの直下で流した。）検証環境は環境変数 SIM_ENV で渡す。"""
import os
import sys

sys.path.insert(0, os.path.abspath("tools"))
sys.path.insert(0, os.path.abspath("tools/vehicle_check"))
import game  # noqa: E402
import release_check as rc  # noqa: E402

port = int(sys.argv[1])
night = "--night" in sys.argv
with game.Game(os.environ["SIM_ENV"], "flat_1024_left_3", port, drive="right", night=night,
               simuconf_extra=["show_names = 0"] + (["daynight_level = 4"] if night else [])) as g:
    rc.nut(g, "ship.nut")
    rc.freight(g)
    with open("tools/vehicle_check/rail.nut", encoding="utf-8") as f:
        rail = f.read()
    print("steam:", g.sq('OX <- 40; OY <- 210; WAY <- "pak256_rail"; CITIES <- 0; CARS <- 1; TRAILER <- 1; '
                         'HEAD <- "pak256_steam_loco"; COACH <- "pak256_passenger_coach";\n' + rail, timeout=120))
    g.settle(30)
    print("ready", flush=True)
    game.serve_inbox(g, os.path.join(g.work, game.INBOX), 3600)
