"""#1520 の場面（1930 年の街。駅と車庫、列車、車庫の出入り、1950 年の替わり目、道具の並び、前の版との互換）。

リポジトリの直下から流す。先に `python -X utf8 tools/build.py`。
python -X utf8 docs/records/2026-12-29_old-depots-platforms-screens/scene.py <検証環境> <ポート> <出力フォルダ> \
    <day|night|snow|depot|year1950|toolbar|toolbaroff|overlap|mouthcmp|compat-save|compat-load> [前の版の pak]
"""
import glob
import os
import shutil
import sys
import time

ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "docs", "records", "2026-12-27_port-survey-screens"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import scene as S  # noqa: E402
from game import Game  # noqa: E402

ENV, PORT, OUT, MODE = os.path.abspath(sys.argv[1]), int(sys.argv[2]), os.path.abspath(sys.argv[3]), sys.argv[4]
OX, OY = 250, 140
HOMES = ["pak256_house_small", "pak256_house_porch", "pak256_house_wide", "pak256_house_veranda",
         "pak256_shop", "pak256_house_hip", "pak256_row_house", "pak256_house_annex"]
OLD = {"pass": "train_station_wood", "freight": "freight_station_brick", "both": "train_station_both_wood",
       "term": "train_station_terminus_wood", "road": "pak256_road_depot_brick"}
NEW = {"pass": "train_station", "freight": "freight_station", "both": "train_station_both",
       "term": "train_station_terminus", "road": "pak256_road_depot"}
# 軌間ごとの行: (名前の頭, 線路, 車庫, waytype, 機関車の並び, 先頭の行 y)
GAUGES = (("", "pak256_rail", "pak256_rail_depot", "wt_rail",
           ["pak256_steam_loco_1900", "pak256_passenger_coach", "pak256_passenger_coach"],
           ["pak256_steam_loco_1900", "pak256_mixed_wagon", "pak256_coal_wagon"], 3),
          ("narrow_", "pak256_narrow_rail", "pak256_narrow_rail_depot", "wt_narrowgauge",
           ["pak256_narrow_railcar", "pak256_narrow_railcar"],
           ["pak256_narrow_diesel_loco", "pak256_narrow_mixed_wagon", "pak256_narrow_coal_wagon"], 10),
          ("wide_", "pak256_wide_rail", "pak256_wide_rail_depot", "wt_maglev",
           ["pak256_wide_railcar", "pak256_wide_railcar"],
           ["pak256_wide_diesel_loco", "pak256_wide_mixed_wagon", "pak256_wide_mixed_wagon"], 17))


def stop_name(p, kind):
    return f"pak256_{p}{kind}"


def houses(c, y, xs, step=0):
    for i, x in enumerate(xs):
        c.house(x, y, HOMES[(i * 3 + step) % len(HOMES)])


def rails(c, names):
    """軌間ごとに、島のホーム（奥の線・手前の線）と貨物の線。y はその軌間の奥の線。"""
    for p, way, depot, wt, pax, freight, y in GAUGES:
        for row in (y, y + 1, y + 3):
            c.way(-11, row, 6, row, way)
            c.depot(-11, row, depot)
        for x in range(-4, 3):
            c.stop(x, y, stop_name(p, names["pass"]))
        for x in range(-4, 3):
            c.stop(x, y + 1, stop_name(p, names["pass"]))
        for x in range(-4, 2):
            c.stop(x, y + 3, stop_name(p, names["freight"]))


def variants(c, names):
    """両側のホーム（東西・南北）と行き止まり 4 向き。"""
    for k, (p, way, depot, wt, *_) in enumerate(GAUGES):
        y = 3 + k * 7
        c.way(10, y, 16, y, way)                  # 東西の行き止まり 2 つ（西と東の端）
        c.stop(10, y, stop_name(p, names["term"]))
        c.stop(16, y, stop_name(p, names["term"]))
        for x in (12, 13, 14):
            c.stop(x, y, stop_name(p, names["both"]))
        x = 19 + k * 3
        c.way(x, 3, x, 9, way)                    # 南北（北と南の端）
        c.stop(x, 3, stop_name(p, names["term"]))
        c.stop(x, 9, stop_name(p, names["term"]))
        for yy in (5, 6, 7):
            c.stop(x, yy, stop_name(p, names["both"]))


def roads(c, depot):
    """通りと、車庫を 4 方向。"""
    c.street(-10, -3, 10, -3)
    c.depot(-10, -3, depot)          # 口が東
    c.depot(10, -3, depot)           # 口が西
    c.street(-6, -7, -6, -3)
    c.depot(-6, -7, depot)           # 口が南
    c.street(4, -9, 9, -9)
    c.street(4, -9, 4, -6)
    c.depot(4, -6, depot)            # 口が北
    for x in (-2, -1):
        c.stop(x, -3, "pak256_bus_stop_wood")
    for x in (2, 3):
        c.stop(x, -3, "pak256_truck_stop_brick")


def town(c):
    houses(c, -2, range(-9, -6))
    houses(c, -2, range(-4, 4), 3)
    houses(c, -2, range(5, 10), 1)
    houses(c, -4, range(-5, 4), 5)
    houses(c, -5, range(-5, 4), 2)
    houses(c, -4, range(-9, -6), 6)
    houses(c, 0, range(-8, 9), 4)
    houses(c, 8, range(-5, 5), 1)
    houses(c, 15, range(-5, 5), 2)
    houses(c, 22, range(-5, 5), 3)


def build(c, names, with_town=True):
    roads(c, names["road"])
    rails(c, names)
    variants(c, names)
    c.stop(-1, 2, "pak256_station_house_small")   # 駅舎が標準軌のホームの奥に隣り合う
    if with_town:
        town(c)


def trains(c, names):
    for p, way, depot, wt, pax, freight, y in GAUGES:
        c.convoy(p + "奥", (-11, y), wt, pax, [(1, y, 100), (-4, y, 100)])
        c.convoy(p + "手前", (-11, y + 1), wt, pax, [(2, y + 1, 100), (-4, y + 1, 100)])
        c.convoy(p + "貨物", (-11, y + 3), wt, freight, [(1, y + 3, 100), (-4, y + 3, 100)])


VIEWS = (("roads", -1, -4, 3), ("depot-e", -9, -3, 3), ("depot-w", 9, -3, 3), ("depot-s", -6, -6, 3), ("depot-n", 4, -7, 3),
         ("std", -1, 4, 3), ("std-end", 3, 5, 3), ("narrow", -1, 11, 3), ("wide", -1, 18, 3),
         ("both-ew", 13, 3, 3), ("term-ew", 11, 10, 3), ("both-ns", 19, 6, 3), ("term-ns", 22, 4, 3), ("all", 2, 8, 2))


def game(**kw):
    kw.setdefault("start_year", 1930)
    return Game(ENV, "flat_1024_left_3", PORT, drive="right", screensize="2560x1440", lang="ja",
                simuconf_extra=["show_names = 0"], **kw)


def shoot(g, ox, prefix):
    for label, x, y, zoom in VIEWS:
        g.capture_at(os.path.join(OUT, f"{prefix}-{label}.png"), ox + x, OY + y, zoom)


def toolbars(g, tag):
    for x in (216, 264, 312, 360, 408, 456, 504):
        g.sq(f"gui.click({x}, 24); return 1")
        time.sleep(3)
        g.capture(os.path.join(OUT, f"toolbar-{x}-{tag}.png"))
        g.sq(f"gui.click({x}, 24); return 1")
        time.sleep(2)


def main():
    os.makedirs(OUT, exist_ok=True)
    if MODE == "toolbaroff":
        with game(start_year=None) as g:
            toolbars(g, "off")
        return
    if MODE == "toolbar":
        with game(start_year=1949, step_year=True) as g:
            toolbars(g, "1949")
            g.step_years(1)
            toolbars(g, "1950")
        return
    if MODE == "compat-save":
        work = os.path.join(OUT, "_compat")
        with game(pak_dir=sys.argv[5], start_year=1900, work=work, keep=True) as g:
            c = S.Ctx(g, OX, OY, 0, 99)
            c.zz = lambda x, y: 0
            real = c.run
            def safe(label, body, pl=0):
                try:
                    real(label, body, pl)
                except RuntimeError as e:
                    c.log.append(f"skip {label}: {e}")
            c.run = safe
            build(c, NEW, with_town=False)
            g.settle(60)
            print("\n".join(c.log))
            shoot(g, OX, "compat-before")
            print(g.sq('world.save_game("c1520"); return 1', timeout=120))
        return
    if MODE == "compat-load":
        work = os.path.join(OUT, "_compat")
        env2 = os.path.join(OUT, "_env2")
        shutil.rmtree(env2, ignore_errors=True)
        os.makedirs(os.path.join(env2, "save"))
        for n in os.listdir(ENV):
            src = os.path.join(ENV, n)
            if n == "addons" or n.startswith(("pak", "save")):
                continue
            if os.path.isdir(src):
                shutil.copytree(src, os.path.join(env2, n))
            elif not n.endswith(".xml"):
                shutil.copy(src, env2)
        shutil.copy(glob.glob(os.path.join(work, "save", "c1520*"))[0], os.path.join(env2, "save", "c1520.sve"))
        with Game(env2, "c1520", PORT, screensize="2560x1440", lang="ja", rewrite_roads=False,
                  simuconf_extra=["show_names = 0"]) as g:
            time.sleep(5)
            shoot(g, OX, "compat-after")
        return

    if MODE == "overlap":
        with game() as g:
            c = S.Ctx(g, OX, OY, 0, 99)
            c.zz = lambda x, y: 0
            # 車庫の出入り: 4 方向を 1 つずつ。車庫の升を見たまま続けて撮る
            for tag, (dx, dy), far in (("e", (-10, -3), (-4, -3)), ("w", (10, -3), (4, -3)), ("s", (-6, -12), (-6, -6)), ("n", (4, 8), (4, 2))):
                if tag in "ew":
                    c.street(min(dx, far[0]), dy, max(dx, far[0]), dy)
                else:
                    c.street(dx, min(dy, far[1]), dx, max(dy, far[1]))
                c.depot(dx, dy, OLD["road"])
                c.stop(far[0], far[1], "pak256_bus_stop_wood")
            g.settle(60)
            for tag, (dx, dy), far in (("e", (-10, -3), (-4, -3)), ("w", (10, -3), (4, -3)), ("s", (-6, -12), (-6, -6)), ("n", (4, 8), (4, 2))):
                g.jump(OX + dx, OY + dy, 3)
                c.convoy("バス" + tag, (dx, dy), "wt_road", ["pak256_bus_1930"], [(far[0], far[1], 0), (dx, dy, 0)])
                for i in range(14):
                    g.capture(os.path.join(OUT, f"mouth-{tag}-{i:02d}.png"))
                    time.sleep(0.3)
            # 両側のホームと行き止まりに列車
            for k, (p, way, depot, wt, pax, *_) in enumerate(GAUGES):
                y = 16 + k * 4
                for row, stop_x, kind in ((y, -2, "both"), (y + 2, 3, "term")):
                    c.way(-11, row, 3, row, way)
                    c.depot(-11, row, depot)
                    for x in ((-2, -1, 0) if kind == "both" else (3,)):
                        c.stop(x, row, stop_name(p, OLD[kind]))
                    c.convoy(p + kind, (-11, row), wt, pax, [(0 if kind == "both" else 3, row, 100), (-7, row, 100)])
            g.settle(45)
            time.sleep(5)
            print("\n".join(c.log))
            for k, (p, *_) in enumerate(GAUGES):
                g.capture_at(os.path.join(OUT, f"overlap-{p or 'std_'}both.png"), OX - 1, OY + 16 + k * 4, 3)
                g.capture_at(os.path.join(OUT, f"overlap-{p or 'std_'}term.png"), OX + 2, OY + 18 + k * 4, 3)
        return

    if MODE == "mouthcmp":
        with game() as g:
            c = S.Ctx(g, OX, OY, 0, 99)
            c.zz = lambda x, y: 0
            spots = []
            for i, (kind, road) in enumerate((("old", OLD["road"]), ("new", NEW["road"]))):
                c.street(4, -3 - 8 * i, 10, -3 - 8 * i)
                c.depot(10, -3 - 8 * i, road)
                c.stop(4, -3 - 8 * i, "pak256_bus_stop_wood")
                spots.append((f"{kind}-w", (10, -3 - 8 * i), (4, -3 - 8 * i)))
                x = 4 + 8 * i
                c.street(x, 2, x, 8)
                c.depot(x, 8, road)
                c.stop(x, 2, "pak256_bus_stop_wood")
                spots.append((f"{kind}-n", (x, 8), (x, 2)))
            g.settle(60)
            for tag, (dx, dy), far in spots:
                g.jump(OX + dx, OY + dy, 3)
                c.convoy(tag, (dx, dy), "wt_road", ["pak256_bus_1930"], [(far[0], far[1], 0), (dx, dy, 0)])
                for i in range(40 if tag == "old-w" else 2):
                    g.capture(os.path.join(OUT, f"cmp-{tag}-{i:02d}.png"))
                    time.sleep(0.6)
            print("\n".join(c.log))
        return

    snow, night = MODE == "snow", MODE == "night"
    ox, z = (OX + S.SNOW_X, S.SNOW_Z) if snow else (OX, 0)
    kw = {"night": night}
    if MODE == "year1950":
        kw.update(start_year=1949, step_year=True)
    with game(**kw) as g:
        c = S.Ctx(g, ox, OY, z, 99)
        c.zz = lambda x, y: z
        g.sq(f'return command_x(tool_add_city).work(player_x(1), coord3d({ox - 60},{OY - 60},{z}))', player_nr=S.PUB)
        build(c, OLD)
        if MODE == "year1950":
            g.step_years(1)
            c.way(-4, 25, 6, 25, "pak256_rail")
            for x in (-2, -1, 0):
                c.stop(x, 25, "pak256_train_station")
            for x in (2, 3, 4):
                c.stop(x, 25, "pak256_freight_station")
            c.street(-6, -12, 2, -12)
            c.depot(-6, -12, "pak256_road_depot")
            g.settle(60)
            print("\n".join(c.log))
            for label, x, y in (("new-rail", 0, 24), ("new-road", -4, -11), ("kept", -1, 4), ("kept-road", -8, -4)):
                g.capture_at(os.path.join(OUT, f"year1950-{label}.png"), ox + x, OY + y, 3)
            return
        g.settle(90)
        if MODE == "depot":
            c.convoy("バス東", (-10, -3), "wt_road", ["pak256_bus_1930"], [(2, -3, 0), (-6, -7, 0)])
            c.convoy("バス西", (10, -3), "wt_road", ["pak256_bus_1930"], [(-2, -3, 0), (10, -3, 0)])
            c.convoy("バス南", (-6, -7), "wt_road", ["pak256_bus_1930"], [(2, -3, 0), (-6, -7, 0)])
            c.convoy("バス北", (4, -6), "wt_road", ["pak256_bus_1930"], [(-2, -3, 0), (4, -6, 0)])
            print("\n".join(c.log))
            for i in range(10):
                g.sq("debug.set_game_speed(1); return 1")
                for label, x, y in (("depot-e", -9, -3), ("depot-w", 9, -3), ("depot-s", -6, -6), ("depot-n", 4, -7)):
                    g.capture_at(os.path.join(OUT, f"move{i}-{label}.png"), ox + x, OY + y, 3)
            return
        trains(c, OLD)
        g.wait_month(0 if snow else 6)
        g.settle(45)
        time.sleep(5)
        print("\n".join(c.log))
        if night:
            g.pause_at_night(ox, OY + 4)
        shoot(g, ox, MODE)


if __name__ == "__main__":
    main()
