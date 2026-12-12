"""#518: 幅を直した長物用・混載用のトラックの曲がりとすれ違いを右側通行で撮る。MIT License。

リポジトリの直下で、組んだ pak のフォルダを --pak に渡して流す（直す前と後で 1 回ずつ）:
    python -X utf8 docs/records/2026-12-13_truck-width-screens/shoot.py <検証環境> <ポート> <出力フォルダ（git 管理外）> --pak <pak のフォルダ>

- loop: 道路の輪（tools/vehicle_check/course.nut）を 2 種に 1 つずつ置き、向き（角と斜めを含む）ごとに 1 枚撮る。
- pass: 南北と東西の直線の道路で、長物用と混載用が向かい合ってすれ違う所を撮る。
荷台は空（幅を決める車体と荷台は、積んだ絵も同じ）。
"""
import argparse
import os
import sys
import time

sys.path.insert(0, "tools")
sys.path.insert(0, os.path.join("tools", "vehicle_check"))
from game import Game  # noqa: E402
import run as vc  # noqa: E402

LOG, FURN = "pak256_log_truck", "pak256_furniture_truck"
ROAD, DEPOT = "pak256_road_city", "pak256_road_depot"
ZF = "local c = function(x, y) { return coord3d(x, y, 0); }; "

ap = argparse.ArgumentParser()
ap.add_argument("env")
ap.add_argument("port", type=int)
ap.add_argument("out")
ap.add_argument("--pak", required=True)
ap.add_argument("--seconds", type=float, default=300.0)
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)


def ids(g):
    s = g.sq('local s=""; foreach (v in world.get_convoy_list()) s += v.id + " "; return s')
    return [int(v) for v in s.split()]


def positions(g):
    s = g.sq('local s=""; foreach (v in world.get_convoy_list()) { local p=v.get_pos();'
             ' s += v.id + " " + p.x + " " + p.y + " " + v.get_speed() + ";"; } return s')
    out = {}
    for row in filter(None, s.split(";")):
        cid, x, y, speed = (int(v) for v in row.split())
        out[cid] = (x, y, speed)
    return out


def paused(g):
    """一時停止して（撮る間に動かないように）、編成の場所を読む。resume で戻す。"""
    g.sq("debug.pause(); return 1")
    return positions(g)


def resume(g):
    g.sq("debug.set_game_speed(1); return 1")


def road(g, x0, y0, x1, y1):
    r = g.sq(ZF + f'local e = command_x(tool_build_way).work(player_x(0), c({x0},{y0}), c({x1},{y1}), "{ROAD}"); '
             'return e == null ? "ok" : e')
    if r != "ok":
        sys.exit(f"road {x0},{y0}-{x1},{y1}: {r}")


def depot(g, x, y, sx, sy):
    road(g, x, y, sx, sy)
    r = g.sq(ZF + "local dd = null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) "
             f'if (d.get_name() == "{DEPOT}") dd = d; local e = command_x.build_depot(player_x(0), c({sx},{sy}), dd); '
             'return e == null ? "ok" : e')
    if r != "ok":
        sys.exit(f"depot {sx},{sy}: {r}")


def convoy(g, dx, dy, veh, points):
    entries = ",".join(f"schedule_entry_x(c({x},{y}), 0, 0)" for x, y in points)
    before = set(ids(g))
    g.sq(ZF + f"local pl = player_x(0); local depot = depot_x({dx}, {dy}, 0); local veh = null; "
         f'foreach (v in vehicle_desc_x.get_available_vehicles(wt_road)) if (v.get_name() == "{veh}") veh = v; '
         "depot.append_vehicle(pl, convoy_x(0), veh); local l = depot.get_convoy_list(); local cnv = l[l.len()-1]; "
         f"cnv.change_schedule(pl, schedule_x(wt_road, [{entries}])); depot.start_convoy(pl, cnv); "
         "gui.close_all_windows(); return 1", timeout=60)
    return (set(ids(g)) - before).pop()


with Game(a.env, "flat_512_left_v64", a.port, pak_dir=a.pak, drive="right", simuconf_extra=["show_names = 0"]) as g:
    print("[drive_on_left]", g.sq("return settings.get_drive_on_left()"), flush=True)
    courses = []
    with open(os.path.join("tools", "vehicle_check", "course.nut"), encoding="utf-8") as f:
        nut = f.read()
    for veh, ox, oy in ((LOG, 40, 40), (FURN, 40, 100)):
        before = set(ids(g))
        head = f'OX <- {ox}; OY <- {oy}; VEH <- "{veh}"; DEPOT <- ""; WAY <- "{ROAD}";\n'
        print("[course]", veh, g.sq(head + nut, timeout=60), flush=True)
        courses.append((veh.split("_")[1], ox, oy, sorted(set(ids(g)) - before)))
    # 南北 x=130、東西 y=170 の直線
    road(g, 130, 90, 130, 120)
    depot(g, 130, 92, 129, 92)
    depot(g, 130, 118, 129, 118)
    road(g, 70, 170, 100, 170)
    depot(g, 72, 170, 72, 169)
    depot(g, 98, 170, 98, 169)
    g.settle(30)
    passes = {
        "pass_ns": [convoy(g, 129, 92, LOG, [(130, 120), (130, 90)]), convoy(g, 129, 118, FURN, [(130, 90), (130, 120)])],
        "pass_ew": [convoy(g, 72, 169, LOG, [(100, 170), (70, 170)]), convoy(g, 98, 169, FURN, [(70, 170), (100, 170)])],
    }
    g.sq("debug.set_game_speed(1); gui.set_zoom(3); gui.close_all_windows(); return 1")

    def shoot(name, x, y):
        path = os.path.join(a.out, name + ".png")
        g.sq(ZF + f"gui.close_all_windows(); gui.jump(c({x},{y})); return 1")
        time.sleep(0.2)
        g.capture(path)
        return path

    seen, npass, done = set(), {"pass_ns": 0, "pass_ew": 0}, set()
    end = time.time() + a.seconds
    while time.time() < end:
        pos = positions(g)
        for tag, ox, oy, cids in courses:
            for k, cid in enumerate(cids):
                if cid not in pos:
                    continue
                x, y, speed = pos[cid]
                cw = k < 2
                d = "stop" if speed == 0 else vc.where(x - ox, y - oy, cw)
                if d in ("depot", "stop") or (tag, d) in seen:
                    continue
                x, y, speed = paused(g)[cid]  # 止めてから場所と向きを読み直す
                d = "stop" if speed == 0 else vc.where(x - ox, y - oy, cw)
                if d in ("depot", "stop") or (tag, d) in seen:
                    resume(g)
                    continue
                path = shoot(f"loop_{tag}_{d}", x, y)
                resume(g)
                if vc.keep_shot(path):
                    seen.add((tag, d))
                    print("[shot]", tag, d, x, y, flush=True)
                else:
                    os.remove(path)
        for name, (i, j) in passes.items():
            if i not in pos or j not in pos or npass[name] >= 6:
                continue
            p, q = pos[i], pos[j]
            axis = 1 if name == "pass_ns" else 0
            gap = abs(p[axis] - q[axis])
            key = (name, p[:2], q[:2])
            if gap <= 1 and p[2] > 0 and q[2] > 0 and key not in done:
                now = paused(g)
                p, q = now[i], now[j]
                gap = abs(p[axis] - q[axis])
                if gap > 1:
                    resume(g)
                    continue
                done.add(key)
                mx, my = (p[0] + q[0]) // 2, (p[1] + q[1]) // 2
                path = shoot(f"{name}_{npass[name]}_gap{gap}", mx, my)
                resume(g)
                vc.keep_shot(path)
                npass[name] += 1
                print("[pass]", name, p[:2], q[:2], flush=True)
        dirs = {tag: sum(1 for t, _ in seen if t == tag) for tag in ("log", "furniture")}
        if min(dirs.values()) >= 10 and min(npass.values()) >= 4:
            break
        time.sleep(0.3)
    print("[done]", sorted(seen), npass, flush=True)
if g.left_over:
    sys.exit(1)
