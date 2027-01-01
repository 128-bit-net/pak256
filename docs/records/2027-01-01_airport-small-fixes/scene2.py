"""#1692 車寄せの端（左・右）と 3×3 の格納庫の口の作業灯を撮る台本。MIT License。

    python -X utf8 docs/records/2027-01-01_airport-small-fixes/scene2.py <検証環境> <ポート> [--night] [--out work/1692]
"""
import argparse
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

O = (100, 100)
AIR_MENU = (548, 24)
END = {"L": "pak256_airport_terminal_end_left", "R": "pak256_airport_terminal_end_right"}
WING = "pak256_airport_terminal_wing"


class Site:
    def __init__(self, g, origin, z, log):
        self.g, (self.ox, self.oy), self.z, self.log = g, origin, z, log

    def c(self, x, y):
        return f"coord3d({self.ox + x},{self.oy + y},{self.z})"

    def run(self, label, body):
        out = self.g.sq(f'local e = {body}; return e == null ? "ok" : ("ERR " + e)', timeout=120)
        if out != "ok":
            self.log.append(f"失敗 {label}: {out}")

    def way(self, a, b, name="pak256_taxiway"):
        self.run(f"{name} {a}-{b}", f'command_x(tool_build_way).work(player_x(0), {self.c(*a)}, {self.c(*b)}, "{name}")')

    def stop(self, x, y, name):
        self.run(f"{name} {x},{y}", f'command_x(tool_build_station).work(player_x(0), {self.c(x, y)}, "{name}")')

    def road(self, a, b):
        self.run(f"road {a}-{b}", f'command_x(tool_build_way).work(player_x(1), {self.c(*a)}, {self.c(*b)}, "pak256_road_city")')


def rows(s):
    """表が南の並び（左 = 西）と、表が北の並び（左 = 東）。それぞれ駐機場・端・ウイング 3・端・道路。"""
    for y, layout, stop_y, road_y, left_x, right_x in ((2, 2, 1, 3, 0, 4), (8, 0, 9, 7, 4, 0)):
        gate = 0 if layout == 2 else 10                  # 誘導路の向き
        s.way((0, gate), (4, gate))
        for x in range(1, 4):
            s.way((x, gate), (x, stop_y))
            s.stop(x, stop_y, "pak256_airport")
        for x in range(1, 4):
            s.stop(x, y, f"{WING},{layout}")
        s.stop(left_x, y, f"{END['L']},{layout}")
        s.stop(right_x, y, f"{END['R']},{layout}")
        s.road((-2, road_y), (6, road_y))


def single(s):
    """向き 0〜3 の左と右を 1 升ずつ（下に駅の乗り場）。"""
    for i, side in enumerate("LR"):
        for d in range(4):
            x, y = 10 + 2 * d, 2 + 4 * i
            s.way((x, y - 2), (x, y - 1))
            s.stop(x, y - 1, "pak256_airport")
            s.stop(x, y, f"{END[side]},{d}")


def hangar(s, g, x, y, layout, log):
    """3×3 の格納庫（口が南 = 0・東 = 1）と、口の升の車庫・誘導路・駅。"""
    mouth = (x + 1, y + 2) if layout == 0 else (x + 2, y + 1)
    out = (mouth[0], mouth[1] + 2) if layout == 0 else (mouth[0] + 2, mouth[1])
    stop = (x - 1, y + 1) if layout == 0 else (x + 1, y - 1)
    s.way((stop[0], stop[1]), (stop[0], out[1]) if layout == 0 else (out[0], stop[1]))
    s.stop(*stop, "pak256_airport")
    s.stop(x, y, f"pak256_hangar_3x3,{layout}")
    s.way(mouth, out)
    s.way((stop[0], out[1]) if layout == 0 else (out[0], stop[1]), out)
    r = g.sq('local d = null; foreach (b in building_desc_x.get_building_list(building_desc_x.depot)) '
             'if (b.get_name() == "pak256_hangar_3x3_bay") d = b; '
             f'return command_x.build_depot(player_x(0), {s.c(*mouth)}, d)', timeout=60)
    if r != "None":
        log.append(f"失敗 車庫: {r}")
    return mouth, stop


def fly(s, g, mouth, stop, log):
    """口の升の車庫から 1 機を出す（撮る直前に呼ぶ。出た直後は口の升にいる）。"""
    sched = ",".join(f"schedule_entry_x({s.c(*stop)}, 100, 0)" for _ in range(2))
    log.append(g.sq(f'local pl = player_x(0); local dp = depot_x({s.ox + mouth[0]}, {s.oy + mouth[1]}, {s.z}); local v = null; '
                    'foreach (d in vehicle_desc_x.get_available_vehicles(wt_air)) if (d.get_name() == "pak256_airliner") v = d; '
                    'dp.append_vehicle(pl, convoy_x(0), v); local l = dp.get_convoy_list(); local cnv = l[l.len()-1]; '
                    f'local e = cnv.change_schedule(pl, schedule_x(wt_air, [{sched}])); dp.start_convoy(pl, cnv); return "plane " + e', timeout=60))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("port", type=int)
    ap.add_argument("--night", action="store_true")
    ap.add_argument("--out", default="work/1692")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    log = []
    tag = "night" if a.night else "day"
    with Game(a.env, "flat_1024_left_3", a.port, night=a.night) as g:
        s = Site(g, O, 0, log)
        rows(s)
        single(s)
        first = hangar(s, g, 2, 14, 0, log)
        hangar(s, g, 9, 14, 1, log)
        if not a.night:
            w = Site(g, (O[0] + 512, O[1]), 8, log)
            rows(w)
        g.wait_built()
        g.sq("debug.set_game_speed(0); return 1")
        for name, x, y, zoom in (("ends-s", 2, 2, 3), ("ends-s2x", 2, 2, 0), ("ends-n", 2, 8, 3), ("single", 13, 4, 3), ("single2x", 13, 4, 0),
                                 ("half", 6, 8, 6), ("h0", 3, 15, 3), ("h0x", 3, 16, 0), ("h1", 11, 15, 3), ("h1x", 11, 15, 0)):
            g.capture_at(os.path.join(a.out, f"e-{tag}-{name}.png"), O[0] + x, O[1] + y, zoom)
        fly(s, g, *first, log)
        for i in range(6):                  # 少しずつ進めては止めて撮る（口の升にいる間を捕まえる）
            g.sq("debug.set_game_speed(1); return 1")
            time.sleep(0.15)
            g.sq("debug.set_game_speed(0); return 1")
            g.capture_at(os.path.join(a.out, f"e-{tag}-h0-plane{i}.png"), O[0] + 3, O[1] + 16, 0)
        g.sq("debug.set_game_speed(0); return 1")
        if not a.night:
            for name, x, y, zoom in (("snow-s", 2, 2, 3), ("snow-n", 2, 8, 3)):
                g.capture_at(os.path.join(a.out, f"e-{name}.png"), O[0] + 512 + x, O[1] + y, zoom)
            g.sq(f"gui.click({AIR_MENU[0]}, {AIR_MENU[1]}); return 1")
            time.sleep(1)
            g.capture(os.path.join(a.out, "e-toolbar.png"))
    print("\n".join(log))


if __name__ == "__main__":
    main()
