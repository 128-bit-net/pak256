"""#887 家具工場・家具店のゲームでの確かめ（引数: 検証環境 ポート 出力先）。MIT License。4 方に道・線路・家・集合住宅を 4 通りの並びで置き、草と雪の冬・夏を撮る。"""
import os, sys, time
sys.path.insert(0, "tools")
from game import Game

env, port, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
os.makedirs(out, exist_ok=True)
SAVE, OY = "flat_1024_left_3", 100
ITEMS = (("factory", "pak256_furniture_factory", 0), ("store", "pak256_furniture_store", 48))
SIDES = ("road", "rail", "house", "flat")

def at(x, y, z=0): return f"coord3d({x},{y},{z})"

def side_tiles(ox, oy, side):  # N, E, S, W の順
    return [[(ox + i, oy - 1) for i in range(2)], [(ox + 2, oy + i) for i in range(2)],
            [(ox + i, oy + 2) for i in range(2)], [(ox - 1, oy + i) for i in range(2)]][side]

def place(g, base, z):
    g.sq(f'return command_x(tool_add_city).work(player_x(0), {at(base + 40, OY + 25, z)})', timeout=60)
    for _, name, dx in ITEMS:
        for k in range(4):
            ox = base + dx + k * 10
            code = ["local pl=player_x(0); local s=\"\";",
                    f's+=command_x(tool_build_factory).work(pl, {at(ox, OY, z)}, "0050,{name}")+"|";']
            for side in range(4):
                kind = SIDES[(side + k) % 4]
                tiles = side_tiles(ox, OY, side)
                if kind in ("road", "rail"):
                    way = "pak256_road_city" if kind == "road" else "pak256_rail"
                    a, b = tiles[0], tiles[-1]
                    code.append(f's+=command_x(tool_build_way).work(pl, {at(a[0], a[1], z)}, {at(b[0], b[1], z)}, "{way}")+"|";')
                else:
                    house = "pak256_house_small" if kind == "house" else "pak256_apartment"
                    for x, y in tiles:
                        code.append(f's+=command_x(tool_build_house).work(pl, {at(x, y, z)}, "00{house}")+"|";')
            print(name, k, z, g.sq(" ".join(code) + " return s", timeout=60))

def shoot(g, tag):
    print(tag, "month", g.month())
    for base, z, clim in ((60, 0, "grass"), (572, 8, "snow")):
        for short, _, dx in ITEMS:
            for k in range(4):
                x = base + dx + k * 10
                g.capture_at(os.path.join(out, f"{short}_{clim}_{tag}_n{k}_z3.png"), x, OY, 3)
            for qx, qy, q in ((0, 0, "nw"), (1, 0, "ne"), (0, 1, "sw"), (1, 1, "se")):
                g.capture_at(os.path.join(out, f"{short}_{clim}_{tag}_q{q}_z0.png"), base + dx + qx, OY + qy, 0)

with Game(env, SAVE, port, drive="right", simuconf_extra=["show_names = 0"]) as g:
    place(g, 60, 0)
    place(g, 572, 8)
    g.settle(12)
    shoot(g, "winter")
    g.wait_month(6)
    time.sleep(3)
    shoot(g, "summer")
