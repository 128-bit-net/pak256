"""#826: 石炭・木材・混載を混ぜた編成を車庫から出し、周回線を走ることを読む。周回線の作り方は同じフォルダの look_run.py。
    python -X utf8 docs/records/2026-12-22_narrow-wagons-screens/mixed_run.py --env <検証環境> --port 47829 --out <撮る場所>
"""
import argparse
import os
import sys
import time

sys.path.insert(0, "tools")
sys.path.insert(0, "tools/vehicle_check")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import freight_run as fr  # noqa: E402
import launch  # noqa: E402
import look_run as L  # noqa: E402

NAMES = [L.LOCO, L.COAL, L.LOG, L.MIX, L.COAL, L.LOG]
INFO = ('foreach (c in world.get_convoy_list()) { local p = c.get_pos(); local s = c.get_state() + "," + p.x + "," + p.y + "," + c.get_speed() + ":"; '
        'foreach (v in c.get_vehicles()) s += v.get_name() + " "; return s; } return "none"')
ap = argparse.ArgumentParser()
launch.add_run_arguments(ap, save=fr.SAVE)
ap.set_defaults(drive="right")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
with launch.open_game(args, simuconf_extra=["show_names = 0"]) as g:
    L.lay(g, L.octagon(100, 100))
    L.station_depot(g, 108, 100, 114)
    g.settle(25)
    L.consist(g, 114, 100, NAMES, [(109, 100, 0), (121, 109, 0), (110, 118, 0), (101, 109, 0)])
    g.sq("debug.set_game_speed(4); return 1")
    for i in range(6):
        time.sleep(5)
        print(i, g.sq(INFO), flush=True)
    g.sq("debug.pause(); return 1")
    x, y, v = L.head(g)
    L.shot(g, args.out, "mixed", x, y, 3)
