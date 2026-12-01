"""今の配布の zip の ship の場面で、貨物船（2 番の編成）が桟橋を出て発電所の側へ着くまでを読む。MIT License。

使い方（リポジトリの直下から）: python -X utf8 docs/records/2026-12-01_v060-check-screens/run_cargo.py <検証環境> <ポート>
速さ 16 で 3 秒おきに読み、位置の変わり目と、運んだ数を出す。画像は work/a06/ci_cargo.png（走っている所）。
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: E402,F401,F403
import scenes  # noqa: E402

with Game(sys.argv[1], "flat_512_left_v64", int(sys.argv[2]), work=f"{V}/cargo", sound="load",
          simuconf_extra=["show_names = 0"], **pak("ci")) as g:
    set_right_hand(g, "cargo")
    scenes.ship(g)
    g.settle(25)
    g.sq("debug.set_game_speed(16); return 1")
    seen, shot_done, last = [], False, None
    end = time.monotonic() + 420
    while time.monotonic() < end:
        name, pos, speed, depot, goods = convoys(g)["2"]
        if pos != last:
            print(f"[cargo] {name} pos={pos} speed={speed} goods={goods}", flush=True)
            seen.append(pos)
            last = pos
        if not shot_done and speed > 0 and pos.startswith("49,8") and not depot:
            x, y, z = (int(v) for v in pos.split(","))
            shot(g, x, y, f"{V}/ci_cargo.png", z, wait=0.2)
            shot_done = True
        if goods > 0 and shot_done:
            break
        time.sleep(3)
    print(f"[cargo] 位置の変わり目 {len(seen)}, 運んだ数 {convoys(g)['2'][4]}", flush=True)
if g.left_over:
    sys.exit(1)
