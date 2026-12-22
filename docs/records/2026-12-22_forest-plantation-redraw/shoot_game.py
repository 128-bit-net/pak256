"""#883 植林地のゲームでの確かめ（引数: 検証環境 ポート 出力先 [--quad]）。MIT License。4 方に道・線路・家・集合住宅を 4 通りの並びで置き、草と雪の冬・夏を撮る。"""
import os, sys, time
sys.path.insert(0, "tools")
from game import Game

env, port, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
os.makedirs(out, exist_ok=True)
SAVE, OY, NAME = "flat_1024_left_3", 100, "pak256_forest_plantation"
SIDES = ("road", "rail", "house", "flat")

def at(x, y, z=0): return f"coord3d({x},{y},{z})"

def side_tiles(ox, oy, side):  # N, E, S, W の順
    return [[(ox + i, oy - 1) for i in range(3)], [(ox + 3, oy + i) for i in range(3)],
            [(ox + i, oy + 3) for i in range(3)], [(ox - 1, oy + i) for i in range(3)]][side]

def place(g, base, z):
    g.sq(f'return command_x(tool_add_city).work(player_x(0), {at(base + 20, OY + 25, z)})', timeout=60)
    for k in range(4 if "--quad" not in sys.argv else 1):
        ox = base + k * 12
        code = ["local pl=player_x(0); local s=\"\";",
                f's+=command_x(tool_build_factory).work(pl, {at(ox, OY, z)}, "0050,{NAME}")+"|";']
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
        print(k, z, "place:", g.sq(" ".join(code) + " return s", timeout=60))

def shoot(g, tag):
    print(tag, "month", g.month())
    for base, clim in ((60, "grass"), (572, "snow")):
        for dx, dy, n in ((0, 0, "nw"), (2, 0, "ne"), (0, 2, "sw"), (2, 2, "se")):
            g.capture_at(os.path.join(out, f"{clim}_{tag}_q{n}_z0.png"), base + dx, OY + dy, 0)
    if "--quad" in sys.argv:
        return
    for base, z, clim in ((60, 0, "grass"), (572, 8, "snow")):
        for k in range(4):
            x, y = base + k * 12 + 1, OY + 1
            for zoom in (3, 0):
                g.capture_at(os.path.join(out, f"{clim}_{tag}_n{k}_z{zoom}.png"), x, y, zoom)
        g.capture_at(os.path.join(out, f"{clim}_{tag}_overview.png"), base + 19, OY + 1, 5)

with Game(env, SAVE, port, drive="right", simuconf_extra=["show_names = 0"]) as g:
    place(g, 60, 0)
    place(g, 572, 8)
    g.settle(12)
    shoot(g, "winter")
    g.wait_month(6)
    time.sleep(3)
    shoot(g, "summer")
