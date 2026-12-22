"""#826: 8 方向の周回線と坂の線で、狭軌の石炭・木材の貨車を走らせて撮る。
    python -X utf8 docs/records/2026-12-22_narrow-wagons-screens/look_run.py --env <検証環境> --port 47821 --out <撮る場所> --kind coal
"""
import argparse
import os
import sys
import time

sys.path.insert(0, "tools")
sys.path.insert(0, "tools/vehicle_check")
import freight_run as fr  # noqa: E402
import launch  # noqa: E402

LOCO = "pak256_narrow_diesel_loco"
COAL = "pak256_narrow_coal_wagon"
LOG = "pak256_narrow_log_wagon"
MIX = "pak256_narrow_mixed_wagon"
WAY = "pak256_narrow_rail"
STOP = "pak256_narrow_freight_station"
DEPOT = "pak256_narrow_rail_depot"


def octagon(ox, oy):
    """8 方向が全部出る周回の升の並び（始点に戻る）。"""
    pts = [(ox + 6, oy)]

    def go(dx, dy, n):
        for _ in range(n):
            x, y = pts[-1]
            pts.append((x + dx, y + dy))

    def diag(dx, dy, n):  # 階段状に 1 升ずつ交互に
        for _ in range(n):
            go(dx, 0, 1)
            go(0, dy, 1)

    go(1, 0, 10)       # 東
    diag(1, 1, 5)      # 南東
    go(0, 1, 8)        # 南
    diag(-1, 1, 5)     # 南西
    go(-1, 0, 10)      # 西
    diag(-1, -1, 5)    # 北西
    go(0, -1, 8)       # 北
    diag(1, -1, 5)     # 北東
    return pts


def lay(g, pts, z=0):
    code = ['local pl = player_x(0); local s = "";']
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        code.append(f's += command_x(tool_build_way).work(pl, coord3d({ax},{ay},{z}), coord3d({bx},{by},{z}), "{WAY}");')
    print("lay:", g.sq(" ".join(code) + " return s", timeout=120), flush=True)


def station_depot(g, x0, y, dx, z=0):
    code = ['local pl = player_x(0); local s = "";']
    for i in range(3):
        code.append(f's += command_x(tool_build_station).work(pl, coord3d({x0 + i},{y},{z}), "{STOP}");')
    code.append(f's += command_x(tool_build_way).work(pl, coord3d({dx},{y + 1},0), coord3d({dx},{y},0), "{WAY}");')
    code.append(f'local d=null; foreach (b in building_desc_x.get_building_list(building_desc_x.depot)) if (b.get_name()=="{DEPOT}") d=b; '
                f's += command_x.build_depot(pl, coord3d({dx},{y + 1},0), d);')
    print("station/depot:", g.sq(" ".join(code) + " return s", timeout=60), flush=True)


def consist(g, dx, y, names, sched):
    print("consist:", g.sq(fr.build_consist(f"depot_x({dx}, {y + 1}, 0)", names, sched, "wt_narrowgauge"), timeout=60), flush=True)


def shot(g, out, name, x, y, zoom=3):
    g.sq(f"gui.close_all_windows(); gui.set_zoom({zoom}); gui.jump(coord3d({x},{y},0)); return 1")
    time.sleep(0.6)
    g.capture(os.path.join(out, name + ".png"))


def head(g):
    """編成 1 本目の先頭の升（x,y）と速さ。"""
    t = g.sq('foreach (c in world.get_convoy_list()) { local p = c.get_pos(); return p.x + "," + p.y + "," + c.get_speed(); } return "0,0,0"')
    return tuple(int(v) for v in t.split(","))


def heading(prev, cur):
    dx, dy = (cur[0] > prev[0]) - (cur[0] < prev[0]), (cur[1] > prev[1]) - (cur[1] < prev[1])
    return {(1, 0): "e", (-1, 0): "w", (0, 1): "s", (0, -1): "n"}.get((dx, dy))


def chase(g, out, prefix, segments, limit=240):
    """走っている編成を、区間（名前 -> 判定の関数）ごとに 1 枚、止めて撮る。"""
    todo = dict(segments)
    end = time.time() + limit
    g.sq("debug.set_game_speed(2); return 1")
    while todo and time.time() < end:
        x, y, v = head(g)
        for name, ok in list(todo.items()):
            if v > 0 and ok(x, y):
                g.sq("debug.pause(); return 1")
                x, y, v = head(g)
                shot(g, out, f"{prefix}_{name}", x, y, 3)
                shot(g, out, f"{prefix}_{name}_z0", x, y, 0)
                print("[shot]", prefix, name, x, y, flush=True)
                g.sq("debug.set_game_speed(2); return 1")
                del todo[name]
                break
        time.sleep(0.1)
    g.sq("debug.set_game_speed(1); return 1")
    if todo:
        print("未撮影:", prefix, list(todo), flush=True)


KINDS = []


def loop(g, out):
    for kind, ox, oy, cars in KINDS:
        pts = octagon(ox, oy)
        lay(g, pts)
        station_depot(g, ox + 8, oy, ox + 14)
        g.settle(25)
        consist(g, ox + 14, oy, [LOCO] + cars, [(ox + 9, oy, 0), (ox + 21, oy + 9, 0), (ox + 10, oy + 18, 0), (ox + 1, oy + 9, 0)])
        g.settle(8)
        chase(g, out, kind, {
            "e": lambda x, y, ox=ox, oy=oy: y == oy and ox + 12 <= x <= ox + 15,
            "se": lambda x, y, ox=ox, oy=oy: ox + 17 <= x <= ox + 20 and oy + 1 <= y <= oy + 4,
            "s": lambda x, y, ox=ox, oy=oy: x == ox + 21 and oy + 8 <= y <= oy + 11,
            "sw": lambda x, y, ox=ox, oy=oy: ox + 17 <= x <= ox + 20 and oy + 14 <= y <= oy + 17,
            "w": lambda x, y, ox=ox, oy=oy: y == oy + 18 and ox + 8 <= x <= ox + 14,
            "nw": lambda x, y, ox=ox, oy=oy: ox + 2 <= x <= ox + 5 and oy + 14 <= y <= oy + 17,
            "n": lambda x, y, ox=ox, oy=oy: x == ox + 1 and oy + 7 <= y <= oy + 11,
            "ne": lambda x, y, ox=ox, oy=oy: ox + 2 <= x <= ox + 5 and oy + 1 <= y <= oy + 4,
        })
        g.sq("debug.set_game_speed(1); return 1")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    launch.add_run_arguments(ap, save=fr.SAVE)
    ap.set_defaults(drive="right")
    ap.add_argument("--kind", choices=("coal", "log"), required=True)
    args = ap.parse_args()
    KINDS.append(("coal", 100, 100, [COAL] * 3) if args.kind == "coal" else ("log", 100, 100, [LOG] * 3))
    os.makedirs(args.out, exist_ok=True)
    with launch.open_game(args, simuconf_extra=["show_names = 0"]) as g:
        loop(g, args.out)
