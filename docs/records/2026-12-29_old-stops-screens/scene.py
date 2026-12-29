"""#1476 の場面（1900 年の街。昼・夜・雪、1950 年に新旧が並ぶ画面、道具の並び）。
python -X utf8 docs/records/2026-12-29_old-stops-screens/scene.py . <検証環境> <ポート> <出力> <day|night|snow|year1950|toolbar|toolbaroff>
"""
import os
import sys
import time

ROOT = os.path.abspath(sys.argv[1])
ENV, PORT, OUT = os.path.abspath(sys.argv[2]), int(sys.argv[3]), os.path.abspath(sys.argv[4])
MODE = sys.argv[5]
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "docs", "records", "2026-12-27_port-survey-screens"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import scene as S  # noqa: E402
from game import Game  # noqa: E402

HOMES = ["pak256_house_small", "pak256_house_porch", "pak256_house_wide", "pak256_house_veranda",
         "pak256_shop", "pak256_house_hip", "pak256_row_house", "pak256_house_annex"]
OX, OY = 250, 140
OLD = {"quay": "pak256_quay_brick", "bus": "pak256_bus_stop_wood", "both": "pak256_bus_stop_both_wood",
       "truck": "pak256_truck_stop_brick", "tram": "pak256_tram_stop_wood", "tramboth": "pak256_tram_stop_both_wood"}
NEW = {"quay": "pak256_quay", "bus": "pak256_bus_stop", "both": "pak256_bus_stop_both",
       "truck": "pak256_truck_stop", "tram": "pak256_tram_stop", "tramboth": "pak256_tram_stop_both"}


def houses(c, y, xs, step=0):
    for i, x in enumerate(xs):
        c.house(x, y, HOMES[(i * 3 + step) % len(HOMES)])


def terraform(c, x0, x1):
    """海（y=0..16）から、岬（x 6..9・y 0..5 の升）を残して水にし、陸（y<0 と岬）を水面の高さにする。"""
    z, ox, oy = c.z, c.ox, c.oy
    g = c.g
    sea = (f'local pl = player_x({S.PUB}); for (local y = 0; y <= 16; y++) for (local x = {x0}; x <= {x1}; x++) '
           f'if (!(x > 6 && x < 10 && y <= 5) && !(x >= 1 && x <= 4 && y >= 7 && y <= 9)) command_x.grid_lower(pl, coord3d({ox} + x, {oy} + y, {z})); '
           f'return "" + command_x(tool_change_water_height).work(pl, coord3d({ox} + -3, {oy} + 4, {z - 1}), "1")')
    c.log.append("water: " + g.sq(sea, player_nr=S.PUB, timeout=300))
    land = (f'local pl = player_x({S.PUB}); for (local y = -20; y <= -1; y++) for (local x = {x0}; x <= 20; x++) '
            f'command_x.grid_lower(pl, coord3d({ox} + x, {oy} + y, {z})); '
            f'for (local y = 7; y <= 9; y++) for (local x = 1; x <= 4; x++) command_x.grid_lower(pl, coord3d({ox} + x, {oy} + y, {z})); '
            f'for (local y = 0; y <= 5; y++) for (local x = 7; x <= 9; x++) command_x.grid_lower(pl, coord3d({ox} + x, {oy} + y, {z})); return "ok"')
    c.log.append("land: " + g.sq(land, player_nr=S.PUB, timeout=300))


def build(c, n):
    # 港: 岸壁の並び（今ある舗装・係船具・クレーンの岸壁と混ぜる）と、岬の 4 方向
    for x, name in zip(range(-6, 3), [n["quay"], n["quay"], "pak256_quay_plain", n["quay"], n["quay"], "pak256_quay_moor",
                                      "pak256_quay_crane", n["quay"], n["quay"]]):
        c.stop(x, -2, name)
        c.stop(x, -3, "pak256_cargo_yard_goods" if x % 4 == 0 else "pak256_cargo_yard")
    for x, y in ((7, 1), (7, 3), (8, 1), (8, 3), (2, 7)):
        c.stop(x, y, n["quay"])
    # 通り（東西）: 1 本の道に 2 つ続き、両側の待合室、荷役所
    c.street(-12, -4, 18, -4)
    for x in (-8, -7):
        c.stop(x, -4, n["bus"])
    c.stop(-4, -4, n["both"])
    for x in (-1, 0):
        c.stop(x, -4, n["truck"])
    # 2 本並べた道（奥を先に建てて、外側どうし）
    c.street(-12, -7, 18, -7)
    c.street(-12, -8, 18, -8)
    for y in (-8, -7):
        for x in (-7, -6):
            c.stop(x, y, n["bus"])
    # 路面電車
    c.street(-12, -11, 18, -11)
    c.way(-14, -11, 18, -11, "pak256_tram_track")
    c.run("catenary", f'command_x.build_wayobj(player_x(0), {c.c(-14, -11)}, {c.c(18, -11)}, wayobj_desc_x("pak256_tram_catenary"))')
    for x in (-6, -5):
        c.stop(x, -11, n["tram"])
    c.stop(-1, -11, n["tramboth"])
    c.depot(-14, -11, "pak256_tram_depot")
    # 南北の通り（もう一方の向き）
    c.street(14, -4, 14, -20)
    c.street(16, -4, 16, -20)
    for y in (-14, -15):
        c.stop(14, y, n["bus"])
        c.stop(16, y, n["truck"])
    c.stop(14, -18, n["both"])
    for y, step, xs in ((-3, 1, range(-12, -9)), (-5, 2, range(-12, 13)), (-6, 4, range(-12, 13)), (-9, 5, range(-12, 13)),
                        (-10, 3, range(-12, 13)), (-12, 6, range(-12, 13)), (-13, 2, range(-10, 13))):
        houses(c, y, xs, step)
    houses(c, -3, range(3, 13), 5)
    for x in (13, 15, 17):
        for y in (-13, -16, -17):
            c.house(x, y, HOMES[(x + y) % len(HOMES)])
    c.depot(-12, -4, "pak256_road_depot")
    c.run("canal", f'command_x(tool_build_way).work(player_x(0), {c.c(19, -1)}, {c.c(19, -3)}, "pak256_canal")')
    c.water_depot(19, -3)


def vehicles(c):
    c.convoy("乗合馬車", (-12, -4), "wt_road", ["pak256_horse_omnibus"], [(-8, -4, 100), (-4, -4, 0)])
    c.convoy("荷馬車", (-12, -4), "wt_road", ["pak256_horse_wagon"], [(0, -4, 100), (-4, -4, 0)])
    c.convoy("路面電車", (-14, -11), "wt_tram", ["pak256_tram_1900"], [(-5, -11, 100), (-1, -11, 0)])
    c.convoy("貨物船", (19, -3), "wt_water", ["pak256_cargo_ship"], [(-3, -1, 100), (20, 1, 0)])
    c.convoy("渡船", (19, -3), "wt_water", ["pak256_ferry"], [(6, 3, 100), (20, 1, 0)])


VIEWS = (("town", -1, -8, 3), ("street", -5, -4, 1), ("double", -6, -8, 1), ("tram", -3, -11, 1), ("ns", 15, -16, 1),
         ("port", -2, -2, 1), ("cape", 7, 3, 1), ("islet", 2, 7, 1))


def main():
    os.makedirs(OUT, exist_ok=True)
    snow, night = MODE == "snow", MODE == "night"
    ox, z = (OX + S.SNOW_X, S.SNOW_Z) if snow else (OX, 0)
    year = 1949 if MODE == "year1950" else None if MODE == "toolbaroff" else 1900
    with Game(ENV, "flat_1024_left_3", PORT, drive="right", screensize="2560x1440", start_year=year,
              step_year=MODE in ("year1950", "toolbar"), night=night, lang="ja", simuconf_extra=["show_names = 0"]) as g:
        if MODE == "toolbaroff":
            for label, x in (("road", 216), ("tram", 312), ("ship", 504)):
                g.sq(f"gui.click({x}, 24); return 1")
                time.sleep(3)
                g.capture(os.path.join(OUT, f"toolbar-{label}-off.png"))
                g.sq(f"gui.click({x}, 24); return 1")
                time.sleep(2)
            return
        if MODE == "toolbar":
            for y in (1949, 1950):
                g.step_years(y - int(g.sq("return world.get_time().year")))
                for label, x in (("road", 216), ("tram", 312), ("ship", 504)):
                    g.sq(f"gui.click({x}, 24); return 1")
                    time.sleep(3)
                    g.capture(os.path.join(OUT, f"toolbar-{label}-{y}.png"))
                    g.sq(f"gui.click({x}, 24); return 1")
                    time.sleep(2)
            return
        c = S.Ctx(g, ox, OY, z, 99)
        if snow:
            c.zz = lambda x, y: z - 1 if y >= -20 else z
        else:
            c.zz = lambda x, y: -1
        terraform(c, -16, 28)
        if snow:
            # 水面の高さの水の升に塗ると水が消えるので、陸だけを塗る
            for x1, y1, x2, y2 in ((-16, -22, 28, -2), (7, -1, 8, 4), (1, 7, 3, 8), (15, -1, 16, -1)):
                g.climate(ox + x1, OY + y1, ox + x2, OY + y2, "arctic", z=z)
        g.sq(f'return command_x(tool_add_city).work(player_x(1), coord3d({ox - 40},{OY - 40},{z}))', player_nr=S.PUB)
        build(c, OLD)
        if MODE == "year1950":
            g.step_years(1)
            # 1950 年: 古い停留所の隣の通りに、今の物を並べて建てる
            c.street(-12, -15, 12, -15)
            for x, kind in ((-9, "bus"), (-8, "bus"), (-5, "both"), (-2, "truck"), (-1, "truck")):
                c.stop(x, -15, NEW[kind])
            for x in (3, 4, 5):
                c.stop(x, -2, "pak256_quay_busy" if x == 3 else NEW["quay"])
        vehicles(c)
        g.settle(90)
        g.wait_month(0 if snow else 6)
        time.sleep(6)
        print("\n".join(c.log))
        if night:
            g.pause_at_night(ox + 0, OY - 6)
        for label, x, y, zoom in VIEWS:
            g.capture_at(os.path.join(OUT, f"{MODE}-{label}.png"), ox + x, OY + y, 3 if zoom == 3 else 3)
        if MODE == "year1950":
            g.capture_at(os.path.join(OUT, "year1950-new.png"), ox - 2, OY - 12, 3)
            g.capture_at(os.path.join(OUT, "year1950-quay.png"), ox + 2, OY, 3)


if __name__ == "__main__":
    main()
