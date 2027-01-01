"""#1697 どこにもつながらない 1 マスの道が、奥の升の建物の下端にかぶるか。python lone1697.py <検証環境> <pak> <出力先> <ポート>"""
import os
import sys

sys.path.insert(0, "tools")
from game import Game

env, pak, out, port = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
os.makedirs(out, exist_ok=True)
ROADS = ("pak256_road_cobble", "pak256_road_dirt", "pak256_road_inter")
Y = 120

with Game(env, "flat_1024_left_3", port, simuconf_extra=["show_names = 0"], drive="right", pak_dir=pak) as g:
    g.sq("return command_x(tool_add_city).work(player_x(1), coord3d(200,200,0))", player_nr=1)
    for i, road in enumerate(ROADS):
        x = 60 + i * 6
        # 奥の升（北 = (x, y-1)、西 = (x-1, y)）に建物
        for bx, by in ((x, Y - 1), (x - 1, Y)):
            print(road, g.sq(f'return "" + command_x(tool_build_house).work(player_x(1), coord3d({bx},{by},square_x({bx},{by}).get_ground_tile().z), "00pak256_house_small")', player_nr=1))
        g.settle(3)
        g.capture_at(f"{out}/{road}_a.png", x, Y, 0)
        g.capture_at(f"{out}/{road}_a1.png", x, Y, 3)
        print(g.sq(f'return "" + command_x(tool_build_way).work(player_x(0), coord3d({x},{Y},0), coord3d({x+1},{Y},0), "{road}")'))
        print(g.sq(f'return "" + command_x(tool_remover).work(player_x(0), coord3d({x+1},{Y},0))'))
        print("way", g.sq(f'local w = tile_x({x},{Y},0).find_object(mo_way); return w ? w.get_desc().get_name() : "none"'))
        g.settle(3)
        g.capture_at(f"{out}/{road}_b.png", x, Y, 0)
        g.capture_at(f"{out}/{road}_b1.png", x, Y, 3)
    g.check_fatal()
