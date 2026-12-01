"""運河の旅客船（3 番の編成）の発車の煙を、今の配布の zip で撮る。MIT License。

使い方（リポジトリの直下から）: python -X utf8 docs/records/2026-12-01_v060-check-screens/run_shipsmoke.py <検証環境> <ポート>
画像は work/a06/ci_shipsmoke*.png。撮り方は #174 の記録の run.py（止まるのを待ち、発車したら続けて撮る）と同じ。
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: E402,F401,F403
import scenes  # noqa: E402

with Game(sys.argv[1], "flat_512_left_v64", int(sys.argv[2]), work=f"{V}/shipsmoke", sound="load",
          simuconf_extra=["show_names = 0"], **pak("ci")) as g:
    set_right_hand(g, "shipsmoke")
    scenes.ship(g)
    g.settle(25)
    g.sq("debug.set_game_speed(1); gui.set_zoom(3); gui.close_all_windows(); return 1")
    for want in (False, True):  # 停まるのを待ち、次に発車を待つ
        end = time.monotonic() + 300
        while time.monotonic() < end:
            name, pos, speed, depot, _g = convoys(g)["3"]
            if (speed > 0) == want:
                break
            time.sleep(0.2)
        x, y, z = (int(v) for v in pos.split(","))
        g.sq(f"gui.close_all_windows(); gui.jump(coord3d({x},{y},{z})); return 1")
    for i in range(14):
        g.capture(f"{V}/ci_shipsmoke{i:02d}.png")
        time.sleep(0.15)
if g.left_over:
    sys.exit(1)
