"""#940: 公開サイトの飛行機・空港の画面 5 枚の撮り直し。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-22_airport-pavement-redraw/site_shoot.py <検証環境> <ポート> <出力フォルダ> <組>
組は small（air-airport・air-plane の素材）・apron（air-apron）・mixed（air-large-airliner）。組ごとに起動し直す。
air-large は docs/records/2026-12-22_spec-screens/shoot.py の airlarge。切り出しは同じフォルダの site_crop.py。
保存データは flat_1024_left_3 の写しで、右側通行に切り替えて夏（7 月）に撮る。
"""
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, out, group = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]), sys.argv[4]
os.makedirs(out, exist_ok=True)

# 駐機場 4 つ: (真ん中の升, 入口の向き)。入口は、止まった機体の向きが 4 通りになるように選ぶ
STANDS = (((106, 106), (1, 0)), ((114, 106), (0, 1)), ((106, 114), (0, -1)), ((114, 114), (-1, 0)))


def say(g, label, code):
    r = g.sq(code, timeout=280)
    if r not in ("None", "null", "", "1"):
        print(label, "->", " ".join(r.split()), flush=True)
    return r


def way(g, a, b, name):
    say(g, f"{name} {a}", f'return command_x(tool_build_way).work(player_x(0), coord3d({a[0]},{a[1]},0), coord3d({b[0]},{b[1]},0), "pak256_{name}")')


def station(g, name, x, y):
    say(g, name, f'return command_x(tool_build_station).work(player_x(0), coord3d({x},{y},0), "pak256_{name}")')


def depot(g, name, x, y):
    say(g, name, f'return command_x(tool_build_depot).work(player_x(0), coord3d({x},{y},0), "pak256_{name}")')


def start(g, at, vehicle, stops):
    """車庫 at から 1 機出し、stops（(x, y, 積み込みの割合)）を回らせる。戻りは編成の id。"""
    entries = ", ".join(f"schedule_entry_x(coord3d({x},{y},0), {load}, 0)" for x, y, load in stops)
    return say(g, vehicle, (
        f"local pl = player_x(0); local d = depot_x({at[0]},{at[1]},0); "
        "foreach (v in vehicle_desc_x.get_available_vehicles(wt_air)) if (v.get_name() == "
        f'"{vehicle}") {{ d.append_vehicle(pl, convoy_x(0), v); local l = d.get_convoy_list(); local c = l[l.len() - 1]; '
        f"c.change_schedule(pl, schedule_x(wt_air, [{entries}])); d.start_convoy(pl, c); return c.id; }} return \"no vehicle\""))


def shot(g, name, x, y, zoom=3):
    g.sq(f"gui.close_all_windows(); gui.set_zoom({zoom}); gui.jump(coord3d({x},{y},0)); return 1")
    time.sleep(1.5)
    g.capture(os.path.join(out, name + ".png"))


def run(g, seconds, speed=4):
    g.sq(f"debug.set_game_speed({speed}); return 1")
    time.sleep(seconds)
    g.sq("debug.set_game_speed(1); return 1")


def summer(g):
    g.wait_month(6, timeout=520)
    time.sleep(4)


def small(g):
    # tools/vehicle_check/air.nut の空港 2 つ。機は B の駅で満載待ちにして、戻って来ないようにする
    head = 'AX <- 100; AY <- 100; BX <- 140; BY <- 100; LEN <- 18; PLANE <- "pak256_airliner"; WAIT_A <- 100;\n'
    with open(os.path.join("tools", "vehicle_check", "air.nut"), encoding="utf-8") as f:
        say(g, "air.nut", head + f.read())
    g.settle(25)
    run(g, 20)
    summer(g)
    shot(g, "airport", 109, 103, zoom=5)
    shot(g, "parked", 106, 104)
    # 離陸: 2 機目を B の駅へ向けて飛ばし、滑走路の上にいる間を何枚か撮る
    cid = start(g, (111, 105), "pak256_airliner", ((146, 105, 100), (111, 105, 0)))
    n, end = 0, time.monotonic() + 200
    g.sq("debug.set_game_speed(2); return 1")
    while time.monotonic() < end and n < 8:
        x, y = [int(v) for v in g.sq(f'local p = convoy_x({cid}).get_pos(); return p.x + "," + p.y').strip().strip('"').split(",")]
        if y <= 101 and (x < 101 or x > 117) and x < 132:
            g.sq("debug.pause(); return 1")
            shot(g, f"fly_{n}", x, y)
            print("fly", n, x, y, flush=True)
            n += 1
            g.sq("debug.set_game_speed(2); return 1")
            time.sleep(0.5)
        time.sleep(0.2)


def apron(g, planes):
    # 誘導路の格子と、滑走路・格納庫
    for x in (102, 110, 118):
        way(g, (x, 96), (x, 118), "taxiway_large")
    for y in (102, 110, 118):
        way(g, (102, y), (118, y), "taxiway_large")
    way(g, (98, 96), (122, 96), "runway_large")
    for (cx, cy), (dx, dy) in STANDS:
        px, py = -dy, dx                       # 入口の辺に沿う向き
        mid = (cx, cy)
        side = lambda i, j: (cx + i * dx + j * px, cy + i * dy + j * py)
        for a, b in ((side(1, 1), side(-1, 1)), (side(-1, 1), side(-1, -1)), (side(-1, -1), side(1, -1)),
                     (side(4, 0), mid)):
            way(g, a, b, "apron")
        station(g, "airport_large", cx, cy)
    # 左の 3×3 の格納庫: 建物は停留所の隣にしか建たないので先に駅、次に建物、空いた口の升まで誘導路、そこへ車庫（docs/airport.md）
    way(g, (97, 108), (97, 110), "taxiway_large")
    station(g, "airport", 97, 110)
    station(g, "hangar_3x3", 98, 109)
    way(g, (102, 110), (100, 110), "taxiway_large")
    depot(g, "hangar_3x3_bay", 100, 110)
    for (at, _), vehicle in zip(STANDS, planes):
        start(g, (100, 110), vehicle, ((at[0], at[1], 100), (at[0], at[1], 100)))
        run(g, 8, speed=8)
    run(g, 25, speed=8)
    summer(g)


with Game(env, "flat_1024_left_3", port, drive="right", simuconf_extra=["show_names = 0"]) as g:
    time.sleep(3)
    if group == "small":
        small(g)
    else:
        large, small_ = "pak256_airliner_large", ("pak256_airliner", "pak256_airliner_dc3")
        planes = (large,) * 4 if group == "apron" else (large, small_[0], small_[1], large)     # apron は大型 4 機、mixed は大型 2 機と小型 2 機
        apron(g, planes)
        shot(g, group, 110, 110, zoom=6)
    print("done", flush=True)
