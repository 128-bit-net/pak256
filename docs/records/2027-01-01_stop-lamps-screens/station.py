"""play-station.png の場面（site/play.md の「駅の前の景色」の手順）を、前の画像から読んだ升で組み直して撮る。python station.py <env> <port> <out>"""
import os, sys, time
sys.path.insert(0, "tools")
from game import Game
env, port, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(out, exist_ok=True)
X, Y = 100, 100   # 線路の左の端の升
def run(g, code, player=0):
    r = g.sq("return " + code, player_nr=player)
    if r not in ("None", "null", ""):
        print("NG", code, r, flush=True)
def build(g, x, y, name, player=0):
    run(g, f'command_x(tool_build_station).work(player_x({player}), coord3d({X+x},{Y+y},0), "{name}")', player)
with Game(env, "flat_1024_left_3", port, work=os.path.join(out, "_w"), drive="right", simuconf_extra=["show_names = 0"]) as g:
    run(g, f'command_x(tool_build_way).work(player_x(0), coord3d({X},{Y},0), coord3d({X+8},{Y},0), "pak256_rail")')
    for i in range(2, 7):
        build(g, i, 0, "pak256_train_station_wood")
    build(g, 3, 1, "pak256_station_house_small")
    run(g, f'command_x(tool_build_way).work(player_x(0), coord3d({X+2},{Y+2},0), coord3d({X+10},{Y+2},0), "pak256_road_city")')
    build(g, 4, 2, "pak256_bus_stop_wood")
    g.settle(25)
    g.wait_month(6, timeout=520)
    time.sleep(5)
    g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d({X+4},{Y},0)); return 1")
    time.sleep(2)
    TREES = ((1, 1, "pak256_zelkova"), (2, 1, "pak256_spruce"), (3, 3, "pak256_zelkova"), (6, 1, "pak256_birch"), (7, 1, "pak256_spruce"))
    for k in range(12):
        for x, y, n in TREES:
            g.sq(f"return command_x(tool_remover).work(player_x(1), coord3d({X+x},{Y+y},0))", player_nr=1)
            run(g, f'command_x(tool_plant_tree).work(player_x(1), coord3d({X+x},{Y+y},0), "11,{n}")', 1)
        time.sleep(1)
        g.capture(os.path.join(out, f"station_{k:02d}.png"))
