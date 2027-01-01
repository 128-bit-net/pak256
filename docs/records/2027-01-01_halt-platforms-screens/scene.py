"""#1698 の done の場面（本番の絵）。worktree の直下で流す。
python -X utf8 docs/records/2027-01-01_halt-platforms-screens/scene.py <検証環境> <ポート> <出力> <day|snow|night>
"""
import os
import sys
import time

ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "docs", "records", "2026-12-27_port-survey-screens"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import scene as S  # noqa: E402
from game import Game  # noqa: E402

ENV, PORT, OUT, MODE = os.path.abspath(sys.argv[1]), int(sys.argv[2]), os.path.abspath(sys.argv[3]), sys.argv[4]
OX, OY = 250, 140
HOMES = ["pak256_house_small", "pak256_house_porch", "pak256_house_wide", "pak256_house_veranda"]
KINDS = (("", "pak256_rail", "pak256_rail_depot", "wt_rail", ["pak256_steam_loco_1900", "pak256_passenger_coach"]),
         ("narrow_", "pak256_narrow_rail", "pak256_narrow_rail_depot", "wt_narrowgauge", ["pak256_narrow_railcar"]))
PAIR = (("train_station_halt", 0), ("train_station_halt_plank", 12))


def build(c):
    """種類ごとに、東西の 2 本並んだ線路（奥 = y、手前 = y+1）。4 升の列（今のホーム 2 升と継ぎ目）、1 升だけ、待合つき 2 升。"""
    for gi, (p, way, depot, wt, cars) in enumerate(KINDS):
        for name, dy in PAIR:
            y = dy + gi * 24
            halt = f"pak256_{p}{name}"
            for yy in (y, y + 1):
                c.way(-14, yy, 10, yy, way)
            for yy in (y, y + 1):
                for x in (-9, -8, -7, -6, -3, 0, 1):
                    c.stop(x, yy, halt)
                for x in (-5, -4):
                    c.stop(x, yy, f"pak256_{p}train_station_open_wood")
                c.depot(-14, yy, depot)
            c.stop(1, y - 1, "pak256_station_shelter")
            c.stop(1, y + 2, "pak256_station_shelter")
            for x in (-8, -3, 4):
                c.house(x, y - 3, HOMES[x % len(HOMES)])
        # 南北の 2 本
        x = 16 + gi * 8
        for i, (name, dy) in enumerate(PAIR):
            halt = f"pak256_{p}{name}"
            y0 = i * 12
            for xx in (x, x + 1):
                c.way(xx, y0 - 2, xx, y0 + 10, way)
            for xx in (x, x + 1):
                for yy in (y0, y0 + 1, y0 + 2, y0 + 3, y0 + 7):
                    c.stop(xx, yy, halt)
            c.stop(x - 1, y0 + 2, "pak256_station_shelter")
            c.house(x - 3, y0 + 1, HOMES[i])


def trains(c):
    for gi, (p, way, depot, wt, cars) in enumerate(KINDS):
        for name, dy in PAIR:
            y = dy + gi * 24
            for yy in (y, y + 1):
                c.convoy(f"{p}{yy}", (-14, yy), wt, cars, [(0, yy, 100), (6, yy, 0)])


def views():
    out = []
    for gi, p in enumerate(("std", "nar")):
        for i, (name, dy) in enumerate(PAIR):
            k = "earth" if i == 0 else "plank"
            y = dy + gi * 24
            for z in (3, 0, 6):
                out.append((f"{p}-{k}-ew-z{z}", -3, y, z))
            out.append((f"{p}-{k}-ns-z3", 16 + gi * 8, i * 12 + 4, 3))
            out.append((f"{p}-{k}-ns-z0", 16 + gi * 8, i * 12 + 2, 0))
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    snow, night = MODE == "snow", MODE == "night"
    ox, z = (OX + S.SNOW_X, S.SNOW_Z) if snow else (OX, 0)
    with Game(ENV, "flat_1024_left_3", PORT, drive="right", screensize="2560x1440", lang="ja", night=night,
              start_year=1930, simuconf_extra=["show_names = 0"]) as g:
        c = S.Ctx(g, ox, OY, z, 99)
        c.zz = lambda x, y: z
        g.sq(f'return command_x(tool_add_city).work(player_x(1), coord3d({ox - 60},{OY - 60},{z}))', player_nr=S.PUB)
        build(c)
        g.wait_built()
        trains(c)
        g.wait_month(0 if snow else 6)
        g.settle(10)
        time.sleep(5)
        print("\n".join(c.log))
        if night:
            g.pause_at_night(ox - 3, OY)
        for label, x, y, zoom in views():
            g.capture_at(os.path.join(OUT, f"{MODE}-{label}.png"), ox + x, OY + y, zoom)


if __name__ == "__main__":
    main()
