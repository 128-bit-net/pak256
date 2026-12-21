"""#832 製材所のゲームでの確かめ（作業用）。夏と雪に置き、煙・4 方向・隣の街の建物と道を撮る。"""
import os, sys, time
from PIL import Image
sys.path.insert(0, "tools")
from game import Game
env, port, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
os.makedirs(out, exist_ok=True)
SAVE = "flat_1024_left_3"
def p(n): return os.path.join(out, n + ".png")
def at(x, y, z=0): return f"coord3d({x},{y},{z})"
def place(g, ox, oy, z):
    code = ['local pl=player_x(0); local s="";',
            f's+=command_x(tool_build_way).work(pl, {at(ox-6,oy+3,z)}, {at(ox+14,oy+3,z)}, "pak256_road_city")+"|";',
            f's+=command_x(tool_build_factory).work(pl, {at(ox,oy,z)}, "0050,pak256_sawmill")+"|";',
            f's+=command_x(tool_add_city).work(pl, {at(ox+8,oy-8,z)})+"|";',
            ]
    for dx, dy, n in ((-2, 0, "pak256_house_small"), (-2, 1, "pak256_apartment"), (3, 0, "pak256_house_small"), (3, 1, "pak256_apartment"), (-2, 2, "pak256_house_small"), (3, 2, "pak256_house_small")):
        code.append(f's+=command_x(tool_build_house).work(pl, {at(ox+dx,oy+dy,z)}, "00{n}")+"|";')
    print("place:", g.sq(" ".join(code) + " return s", timeout=60))
with Game(env, SAVE, port, simuconf_extra=["show_names = 0"]) as g:
    for tag, ox, z in (("summer", 100, 0), ("snow", 612, 8)):
        place(g, ox, 100, z)
        g.settle(10)
        print(tag, "month", g.month())
        for r in range(4):
            g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump({at(ox, 100, z)}); return 1")
            time.sleep(1.5)
            g.capture(p(f"{tag}_rot{r}"))
            g.sq("gui.click(1507, 24); return 1"); time.sleep(1.5)
        g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump({at(ox, 100, z)}); return 1"); time.sleep(1.5)
    # 煙: 夏の製材所を早送りして撮る
    g.sq(f"gui.set_zoom(3); gui.jump({at(100,100)}); debug.set_game_speed(64); return 1")
    for i in range(10):
        time.sleep(2); g.capture(p(f"smoke{i}"))
    g.sq("debug.set_game_speed(1); return 1")
