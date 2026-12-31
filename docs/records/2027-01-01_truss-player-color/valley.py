"""深い谷の鉄橋（脚が何段も積まれる形）。流し方（先に tools/build.py）: python -X utf8 docs/records/2027-01-01_truss-player-color/valley.py <検証環境> <撮影先> """
import os, sys, time
sys.path.insert(0, "tools")
from game import Game

env, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
with Game(env, "flat_1024_left_3", 47806, simuconf_extra=["show_names = 0"], drive="right") as g:
    x, y = 60, 100
    print(g.sq('local p = player_x(1); for (local x = 68; x <= 70; x++) for (local y = 95; y <= 106; y++) '
               'for (local i = 0; i < 3; i++) command_x.grid_lower(p, coord3d(x, y, -i)); return "" + square_x(69,100).get_ground_tile().z', player_nr=1))
    for a, b in (((x, y), (x + 4, y)), ((x + 16, y), (x + 20, y))):
        print(g.sq(f'return "" + command_x.build_way(player_x(0), coord3d({a[0]},{a[1]},0), coord3d({b[0]},{b[1]},0), way_desc_x("pak256_rail_elev"), true)'))
    print(g.sq(f'return "" + command_x.build_bridge(player_x(0), coord3d({x+4},{y},2), coord3d({x+16},{y},2), bridge_desc_x("pak256_rail_bridge_trestle"))'))
    g.wait_month(6)
    g.settle(20)
    for color, pos in (("blue", (19, 143)), ("red", (67, 167)), ("yellow", (91, 143))):
        g.sq("gui.close_all_windows(); return gui.open_dialog_tool(10)")
        time.sleep(1)
        g.sq("gui.click(200,100)")
        time.sleep(1)
        g.sq(f"gui.click({pos[0]},{pos[1]})")
        time.sleep(1)
        g.capture_at(f"{out}/{color}_valley.png", 70, 101, 3)
    g.check_fatal()
