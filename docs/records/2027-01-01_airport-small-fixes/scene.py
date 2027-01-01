"""#1692 塔の無い小型の駐機場を、管制塔・今の駐機場・ターミナルと並べて撮る台本。MIT License。

    python -X utf8 docs/records/2027-01-01_airport-small-fixes/scene.py <検証環境> <ポート> [--night] [--out work/1692]
"""
import argparse
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

NT = "pak256_airport_no_tower"
O = (100, 100)
AIR_MENU = (548, 24)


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

    def depot(self, x, y):
        out = self.g.sq('local d = null; foreach (b in building_desc_x.get_building_list(building_desc_x.depot)) '
                        'if (b.get_name() == "pak256_hangar") d = b; '
                        f'return command_x.build_depot(player_x(0), {self.c(x, y)}, d)', timeout=60)
        if out != "None":
            self.log.append(f"失敗 格納庫: {out}")


def row(s):
    """塔の無い駐機場 3 升 + 今の駐機場 + 管制塔 + 北にウイングの T 字。"""
    s.way((0, 4), (14, 4))
    for x in (1, 2, 3, 4):
        s.way((x, 3), (x, 4))
    for x in (1, 2, 3):
        s.stop(x, 3, NT)
    s.stop(4, 3, "pak256_airport")
    for x in (1, 2, 3):
        s.stop(x, 2, "pak256_airport_terminal_wing,0")
    s.stop(2, 1, "pak256_airport_terminal_wing,1")
    s.stop(5, 3, "pak256_airport_tower,0")


def directions(s):
    """向き 0〜3（南・東・北・西につながる）を 1 升ずつ。"""
    for x, (dx, dy) in zip((8, 10, 12, 14), ((0, 1), (1, 0), (0, -1), (-1, 0))):
        s.way((x, 1), (x + dx, 1 + dy))
        s.stop(x, 1, NT)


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
        row(s)
        directions(s)
        # 飛行機の格納庫と、駐機場に停まる 1 機
        s.way((6, 4), (6, 6))
        s.depot(6, 6)
        sched = ",".join(f"schedule_entry_x({s.c(x, 3)}, 100, 0)" for x in (2, 4))
        log.append(g.sq(f'local pl = player_x(0); local dp = depot_x({O[0] + 6}, {O[1] + 6}, 0); local v = null; '
                        'foreach (d in vehicle_desc_x.get_available_vehicles(wt_air)) if (d.get_name() == "pak256_airliner") v = d; '
                        'if (v == null) return "ERR no vehicle"; dp.append_vehicle(pl, convoy_x(0), v); '
                        'local l = dp.get_convoy_list(); local cnv = l[l.len()-1]; '
                        f'local e = cnv.change_schedule(pl, schedule_x(wt_air, [{sched}])); dp.start_convoy(pl, cnv); return "plane " + e', timeout=60))
        if not a.night:
            w = Site(g, (O[0] + 512, O[1]), 8, log)
            row(w)
            directions(w)
        g.sq("debug.set_game_speed(1); return 1")
        time.sleep(25)
        g.sq("debug.set_game_speed(0); return 1")
        for name, x, y, zoom in (("row", 3, 2, 3), ("row2x", 3, 2, 0), ("dir", 11, 1, 3), ("dir2x", 11, 1, 0), ("half", 7, 3, 6)):
            g.capture_at(os.path.join(a.out, f"{tag}-{name}.png"), O[0] + x, O[1] + y, zoom)
        if not a.night:
            for name, x, y, zoom in (("snow-row", 3, 2, 3), ("snow-dir", 11, 1, 3)):
                g.capture_at(os.path.join(a.out, f"{name}.png"), O[0] + 512 + x, O[1] + y, zoom)
            g.sq(f"gui.click({AIR_MENU[0]}, {AIR_MENU[1]}); return 1")
            time.sleep(1)
            g.capture(os.path.join(a.out, "toolbar.png"))
    print("\n".join(log))


if __name__ == "__main__":
    main()
