"""前の版の地図で置いた坑口と跳ね橋が残るか。python oldmap2_1697.py <env> <v026 の pak> <今の pak>"""
import os
import shutil
import sys
import time

sys.path.insert(0, "tools")
from game import Game

env, old, new = sys.argv[1:4]
Y = 340
count = ('local s = []; for (local x = 55; x <= 130; x++) for (local y = %d; y <= %d; y++) { local t = square_x(x, y).get_ground_tile(); '
         'foreach (o in t.get_objects()) { local d = null; try { d = o.get_desc(); } catch (e) {} if (d) s.append(x + ":" + y + ":" + d.get_name()); } } '
         'return s.len() + "|" + s.reduce(@(a, b) a + "," + b)') % (Y - 8, Y + 20)

with Game(env, "flat_1024_left_3", 47807, drive="right", pak_dir=old, simuconf_extra=["show_names = 0"]) as g:
    def way(a, b, c, d, name):
        g.sq(f'return command_x(tool_build_way).work(player_x(0), coord3d({a},{b},0), coord3d({c},{d},0), "{name}")')
    for i, name in enumerate(("pak256_narrow_rail", "pak256_canal")):
        x = 60 + i * 12
        for z in (0, 1):
            g.sq(f'for (local cx = {x + 5}; cx <= {x + 7}; cx++) for (local cy = {Y - 1}; cy <= {Y + 2}; cy++) command_x.grid_raise(player_x(1), coord3d(cx, cy, {z})); return ""', player_nr=1)
        way(x, Y, x + 4, Y, name)
        print(g.sq(f'return "" + command_x(tool_build_tunnel).work(player_x(0), coord3d({x + 4},{Y},0), "{name}_tunnel")'))
    for i, road in enumerate(("pak256_road_inter", "pak256_road_cobble")):
        x = 90 + i * 14
        way(x + 4, Y, x + 4, Y + 8, "pak256_canal")
        way(x, Y + 4, x + 8, Y + 4, road)
    g.settle(3)
    before = g.sq(count)
    print("保存:", g.sq('return world.save_game("t1697_old2")', timeout=600))
    time.sleep(5)
    src = None
    for root, _, files in os.walk(g.work):
        for f in files:
            if f.startswith("t1697_old2"):
                src = os.path.join(root, f)
    dst = os.path.join(env, "save", "t1697_old2.sve")
    shutil.copy(src, dst)
try:
    with Game(env, "t1697_old2", 47807, drive="right", pak_dir=new, simuconf_extra=["show_names = 0"]) as g:
        after = g.sq(count)
        g.check_fatal()
finally:
    os.remove(dst)
print("古い pak:", before)
print("今の pak:", after)
print("同じ:", before == after)
