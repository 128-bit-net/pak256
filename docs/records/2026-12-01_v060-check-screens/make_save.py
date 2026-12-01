"""配布の zip の中身だけで、右側通行にして場面を置き、走らせて保存する。MIT License。

使い方（リポジトリの直下から）:
  python -X utf8 docs/records/2026-12-01_v060-check-screens/make_save.py <検証環境> <ポート> <v050 か ci> <land か ship>
保存データは work/a06/saves/<side>_<land か ship>.sve。路面電車の架線は、v050 では張らない（物が無い）。ci では張る。
"""
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "tools/vehicle_check")
from common import *  # noqa: E402,F401,F403
import scenes  # noqa: E402

env, port, side, kind = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
name = f"{side}_{kind}"
work = f"{V}/mk_{name}"
with Game(env, "flat_512_left_v64", port, work=work, keep=True, sound="load", extra_args=DEBUG,
          simuconf_extra=["show_names = 0"], **pak(side)) as g:
    set_right_hand(g, name)
    if kind == "land":
        scenes.land(g, catenary=0 if side == "v050" else 1)
    else:
        scenes.ship(g)
    g.settle(30)
    poll(g, 12)
    print("[halts]", g.sq(HALTS), flush=True)
    print("[settings]", g.sq(SETTINGS), flush=True)
    window_shot(g, 15, f"{V}/{name}_convoys.png")
    window_shot(g, 5, f"{V}/{name}_finances.png")
    print("[save]", g.sq(f'world.save_game("{name}"); return 1', timeout=90), flush=True)
    time.sleep(8)
os.makedirs(f"{V}/saves", exist_ok=True)
os.makedirs(f"{V}/logs", exist_ok=True)
shutil.copyfile(f"{work}/save/{name}.sve", f"{V}/saves/{name}.sve")
shutil.copyfile(f"{work}/simu.log", f"{V}/logs/mk_{name}.log")
if g.left_over:
    sys.exit(1)
print("done", name, flush=True)
