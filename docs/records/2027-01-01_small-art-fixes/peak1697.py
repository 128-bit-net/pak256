"""#1697 issue の撮り方: 2 段の 1 升の丘の四方に狭軌の口。python peak1697.py <検証環境> <pak> <出力先> <ポート>"""
import os
import sys

sys.path.insert(0, "tools")
from game import Game

env, pak, out, port = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
os.makedirs(out, exist_ok=True)
with Game(env, "flat_1024_left_3", port, simuconf_extra=["show_names = 0"], drive="right", pak_dir=pak) as g:
    x, y = 100, 120
    for z in (0, 1):
        for cx, cy in ((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)):
            g.sq(f'command_x.grid_raise(player_x(1), coord3d({cx},{cy},{z})); return ""', player_nr=1)
    for mx, my in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
        r = g.sq(f'local t = command_x(tool_build_tunnel); t.set_flags(2); return "" + t.work(player_x(0), square_x({mx},{my}).get_ground_tile(), "pak256_narrow_rail_tunnel")')
        print(mx, my, r)
    g.settle(3)
    for zoom, suf in ((0, "x2"), (3, "x1")):
        g.capture_at(f"{out}/peak_summer_{suf}.png", x + 2, y + 2, zoom)
    g.check_fatal()
