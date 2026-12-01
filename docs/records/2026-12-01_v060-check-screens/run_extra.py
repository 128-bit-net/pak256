"""発電所の煙（石炭を受け取った後）と、街の車 3 種を、今の配布の zip で右側通行にして撮る。MIT License。

使い方（リポジトリの直下から）: python -X utf8 docs/records/2026-12-01_v060-check-screens/run_extra.py <検証環境> <ポート>
画像は work/a06/ci_plant*.png（30 枚）と ci_citycars*.png。
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: E402,F401,F403

env, port = sys.argv[1], int(sys.argv[2])
NAMES = ["pak256_citycar_sedan", "pak256_citycar_small", "pak256_citycar_large"]

with Game(env, "flat_512_left_v64", port, work=f"{V}/extra", sound="load", extra_args=DEBUG,
          simuconf_extra=["show_names = 0"], **pak("ci")) as g:
    set_right_hand(g, "extra")
    nut(g, f"{VC}/road_stop_coal.nut")  # 炭鉱 (62,60) 側と発電所 (82,60) 側
    # 街の車を置く長い直線（周りに街が無い所）
    print("[road]", g.road(50, 130, 80, 130), flush=True)
    g.settle(25)
    g.sq("debug.set_game_speed(64); return 1")
    for _ in range(60):
        time.sleep(5)
        got = g.sq("local f=factory_x(82,60); return f.input.Kohle.get_received()[0] + f.input.Kohle.get_received()[1]")
        if got.strip() != "0":
            break
    print("[plant received]", got, flush=True)
    g.sq("debug.set_game_speed(1); gui.set_zoom(3); gui.close_all_windows(); gui.jump(coord3d(83,61,0)); return 1")
    time.sleep(1)
    for i in range(30):
        g.capture(f"{V}/ci_plant{i:02d}.png")
        time.sleep(0.5)
    for i, name in enumerate(NAMES):
        code = f'local e=command_x(tool_add_citycar).work(player_x(1), tile_x({62 + 2 * i},130,0), "{name}"); return e==null ? "ok" : "["+e+"]"'
        print("[citycar]", name, g.sq(code, player_nr=1), flush=True)
    g.sq("gui.jump(coord3d(64,130,0)); return 1")
    for i in range(6):
        time.sleep(0.3 if i == 0 else 1.0)
        g.capture(f"{V}/ci_citycars{i}.png")
    print("[settings]", g.sq(SETTINGS), flush=True)
if g.left_over:
    sys.exit(1)
