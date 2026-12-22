"""#939: 差し替えた街の車と歩行者をゲームで撮る。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-22_street-redraw/shoot.py <検証環境> <ポート> <出力フォルダ>
MCP のクライアントは環境変数 MCP_CLIENT（docs/game-check.md）。保存データは flat_1024_left_3 の写し（温帯は x<508、雪の台地は x>=512・高さ 8）。
撮ったままの画面全体を出力フォルダに書く。
"""
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(out, exist_ok=True)
CARS = ("pak256_citycar_small", "pak256_citycar_sedan", "pak256_citycar_large")


def shot(g, name, x, y, zoom=3, z=0):
    g.sq(f"gui.close_all_windows(); gui.set_zoom({zoom}); gui.jump(coord3d({x},{y},{z})); return 1")
    time.sleep(1.0)
    g.capture(os.path.join(out, name + ".png"))


def add_cars(g, tiles, z=0, limit=99):
    n = 0
    for i, (x, y) in enumerate(tiles):
        e = g.sq(f'local e = command_x(tool_add_citycar).work(player_x(1), coord3d({x},{y},{z}), "{CARS[i % 3]}");'
                 ' return e == null ? "ok" : e')
        n += e.strip().endswith("ok")
        if n >= limit:
            break
    print("citycars", n, flush=True)


def road(g, a, b, za=0, zb=0):
    r = g.sq(f'local e = command_x(tool_build_way).work(player_x(1), coord3d({a[0]},{a[1]},{za}), coord3d({b[0]},{b[1]},{zb}),'
             ' "pak256_road_city"); return e == null ? "ok" : e', player_nr=1)
    print("road", a, b, za, zb, r.strip(), flush=True)


def loop(g, x0, y0, x1, y1, z=0):
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        road(g, a, b, z, z)


with Game(env, "flat_1024_left_3", port, work=os.path.join("work", "game", str(port))) as g:
    g.set_drive("right")
    g.wait_month(5, timeout=400)
    # 街（歩道の人が多い所・街の道路の車）
    with open("tools/vehicle_check/road_stop_bus.nut", encoding="utf-8") as f:
        print(g.sq(f.read(), timeout=200), flush=True)
    g.sq("foreach (c in city_list_x()) c.change_size(3000); return 1", timeout=200)
    # 草の中の道（曲がり。建物なし）と、雪の台地の同じ形、温帯から雪の台地へ上る坂
    loop(g, 140, 140, 152, 148)
    loop(g, 652, 140, 664, 148, 8)
    road(g, (500, 160), (520, 160), 0, 8)
    g.settle(30)
    g.wait_month(6, timeout=500)
    add_cars(g, [(x, 140) for x in range(140, 153, 2)] + [(x, 148) for x in range(141, 153, 3)])
    add_cars(g, [(x, 140) for x in range(652, 665, 2)] + [(x, 148) for x in range(653, 665, 3)], 8)
    add_cars(g, [(x, 160) for x in range(500, 508)], 0, limit=4)
    add_cars(g, [(x, 160) for x in range(513, 521)], 8, limit=4)
    add_cars(g, [(x, 60) for x in range(55, 100, 3)], 0, limit=14)
    for i in range(8):
        time.sleep(1.2)
        shot(g, f"turn_{i}", 146, 144)
        shot(g, f"snow_{i}", 658, 144, z=8)
        shot(g, f"slope_{i}", 510, 160, z=4)
        shot(g, f"town_{i}", 60 + i, 60)
    for z in (5, 6):
        shot(g, f"zoom{z}_grass", 146, 144, zoom=z)
        shot(g, f"zoom{z}_town", 60, 60, zoom=z)
    for i in range(3):
        shot(g, f"near_turn_{i}", 141, 141, zoom=1)
        shot(g, f"near_snow_{i}", 653, 141, zoom=1, z=8)
        time.sleep(1.5)
    scan = ('local s=""; for(local x=45;x<=115;x++) for(local y=45;y<=75;y++){ local t=square_x(x,y).get_ground_tile(); '
            'if (t.find_object(mo_pedestrian)) s+=x+","+y+" "; } return s')
    got = 0
    for i in range(120):
        tiles = [tuple(map(int, p.split(","))) for p in g.sq(scan).split()]
        if not tiles:
            time.sleep(1)
            continue
        # 人が固まっている升を優先する
        x, y = max(tiles, key=lambda t: sum(abs(t[0] - u[0]) + abs(t[1] - u[1]) <= 3 for u in tiles))
        shot(g, f"ped_{got}", x, y)
        shot(g, f"ped_near_{got}", x, y, zoom=1)
        got += 1
        time.sleep(1.5)
        if got >= 6:
            break
    print("peds", got, flush=True)
