"""#1291 駅前の 2 つの場面（小さな町の駅・大きな街の駅）を建てて撮る見本の台本。MIT License。

部品を足した後に、同じ構図で撮り直すのに使う。先に `python -X utf8 tools/build.py` で pak を組む。
リポジトリの直下で流す。

    python -X utf8 docs/records/2026-12-26_station-front-survey-screens/scene.py <検証環境> <ポート> --scene small|big \
        [--snow] [--night] [--paved] [--views all:3,near:3:4:3] [--out work/1291/shots]

座標は原点からの相対。x は画面の右下、y は画面の左下へ増える（y が大きいほど手前）。
"""
import argparse
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

PUB = 1
SNOW_X, SNOW_Z = 512, 8
STREET = "pak256_road_city"


class Ctx:
    def __init__(self, g, ox, oy, z):
        self.g, self.ox, self.oy, self.z, self.log = g, ox, oy, z, []

    def c(self, x, y):
        return f"coord3d({self.ox + x},{self.oy + y},{self.z})"

    def run(self, label, body, pl=0):
        out = self.g.sq(f"local e = {body}; return e == null ? \"ok\" : (\"ERR \" + e)", player_nr=pl, timeout=60)
        if out != "ok":
            self.log.append(f"{label}: {out}")

    def way(self, x1, y1, x2, y2, name):
        self.run(f"way {name} {x1},{y1}-{x2},{y2}",
                 f'command_x.build_way(player_x(0), {self.c(x1, y1)}, {self.c(x2, y2)}, way_desc_x("{name}"), true)')

    def street(self, x1, y1, x2, y2):
        self.run(f"street {x1},{y1}-{x2},{y2}",
                 f'command_x(tool_build_cityroad).work(player_x({PUB}), {self.c(x1, y1)}, {self.c(x2, y2)}, "{STREET}")', PUB)

    def stop(self, x, y, name):
        self.run(f"stop {name} {x},{y}", f'command_x(tool_build_station).work(player_x(0), {self.c(x, y)}, "{name}")')

    def house(self, x, y, name, rot="A"):
        body = (f'command_x(tool_build_house).work(player_x({PUB}), {self.c(x, y)}, "1{rot}{name}")')
        out = self.g.sq(f"local e = {body}; return e == null ? \"ok\" : (\"ERR \" + e)", player_nr=PUB)
        if out != "ok" and rot == "A":
            return self.house(x, y, name, "0")
        if out != "ok":
            self.log.append(f"house {name} {x},{y}: {out}")

    def tree(self, x, y, name="pak256_zelkova"):
        self.run(f"tree {x},{y}", f'command_x(tool_plant_tree).work(player_x({PUB}), {self.c(x, y)}, "11,{name}")', PUB)

    def catenary(self, x1, y1, x2, y2):
        self.run(f"catenary {y1}", f'command_x.build_wayobj(player_x(0), {self.c(x1, y1)}, {self.c(x2, y2)}, wayobj_desc_x("pak256_rail_catenary"))')

    def depot(self, x, y, name):
        self.run(f"depot {name} {x},{y}", f'command_x(tool_build_depot).work(player_x(0), {self.c(x, y)}, "{name}")')

    def convoy(self, label, depot_xy, wt, names, stops):
        x, y = depot_xy
        sched = ",".join(f"schedule_entry_x({self.c(sx, sy)}, 0, 0)" for sx, sy in stops)
        arr = ",".join(f'"{n}"' for n in names)
        code = (f'local pl = player_x(0); local dp = depot_x({self.ox + x}, {self.oy + y}, {self.z}); local cnv = null; '
                f'foreach (n in [{arr}]) foreach (v in vehicle_desc_x.get_available_vehicles({wt})) if (v.get_name() == n) '
                f'{{ dp.append_vehicle(pl, cnv == null ? convoy_x(0) : cnv, v); if (cnv == null) {{ local l = dp.get_convoy_list(); cnv = l[l.len()-1]; }} break; }} '
                f'if (cnv == null) return "ERR no convoy"; cnv.change_schedule(pl, schedule_x({wt}, [{sched}])); dp.start_convoy(pl, cnv); return "id=" + cnv.id')
        try:
            out = self.g.sq(code, timeout=60)
        except RuntimeError as e:
            out = f"ERR {e}"
        self.log.append(f"convoy {label}: {out}")


def small(c, paved):
    # 線路 2 本（手前を先に建てる = 向かい合わせのホーム）。東の端の先に折り返しの駅
    for y in (0, 1):
        c.way(-6, y, 24, y, "pak256_rail")
    for y in (1, 0):
        for x in range(2, 8):
            c.stop(x, y, "pak256_train_station_bridge" if x == 6 else "pak256_train_station")
        for x in (22, 23):
            c.stop(x, y, "pak256_train_station")
    c.stop(4, 2, "pak256_station_house_small")
    # 駅前の広場（今ある舗装は駐機場だけ）
    if paved:
        for y in (3, 4):
            c.way(2, y, 7, y, "pak256_apron")
    # 道: 駅前の通り、正面の通り、奥の通り
    c.street(-7, 5, 14, 5)
    c.street(4, 5, 4, 12)
    c.street(-4, 10, 12, 10)
    for x in (2, 7):
        c.stop(x, 5, "pak256_bus_stop")
    for x in (1, 8):
        for y in (2, 3, 4):
            c.tree(x, y)
    for x in (2, 7):
        c.tree(x, 2)
    # 線路の南（手前）の街: 低い建物だけ
    for i, x in enumerate((-3, -2, -1, 0, 1, 2, 3)):
        c.house(x, 6, ["pak256_shop", "pak256_store", "pak256_house_wide", "pak256_shop_convenience", "pak256_store_terrace", "pak256_shop", "pak256_store_round"][i])
    for i, x in enumerate((5, 6, 7, 8, 9, 10, 11)):
        c.house(x, 6, ["pak256_shop", "pak256_shop_roadside", "pak256_store", "pak256_house_garage", "pak256_house_small", "pak256_house_bungalow", "pak256_house_dormer"][i])
    homes = ["pak256_house_small", "pak256_house_bungalow", "pak256_house_dormer", "pak256_house_garage",
             "pak256_house_flat_roof", "pak256_house_split_roof", "pak256_house_solar", "pak256_house_wide"]
    k = 0
    for y in (9, 11):
        for x in list(range(-3, 4)) + list(range(5, 12)):
            c.house(x, y, homes[k % len(homes)])
            k += 3
    # 線路の北（奥）
    k = 1
    for x in range(-2, 12, 1):
        if x % 3 == 0:
            c.tree(x, -1)
        else:
            c.house(x, -2, homes[k % len(homes)], "2")
            k += 1
    c.depot(-6, 0, "pak256_rail_depot")
    c.depot(-7, 5, "pak256_road_depot")
    c.convoy("列車", (-6, 0), "wt_rail", ["pak256_railcar_2", "pak256_railcar_trailer_2"], [(5, 0), (23, 0)])
    c.convoy("バス", (-7, 5), "wt_road", ["pak256_bus"], [(2, 5), (7, 5)])


def big(c, paved):
    # 線路 4 本（島式 2 面）と架線
    for y in (0, 1, 2, 3):
        c.way(-10, y, 26, y, "pak256_rail")
        c.catenary(-10, y, 26, y)
    for y in (0, 1, 3, 2):
        for x in range(0, 10):
            c.stop(x, y, "pak256_train_station_bridge" if x == 4 else "pak256_train_station")
        for x in (24, 25):
            c.stop(x, y, "pak256_train_station")
    # 正面の駅舎（大 2 つと小 2 つ）と裏口の駅舎
    c.stop(4, 4, "pak256_station_house_large")
    c.stop(4, -1, "pak256_station_house_small")
    if paved:
        for y in (5, 6):
            c.way(0, y, 9, y, "pak256_apron")
    # ロータリー（道の輪）と大通り
    c.street(1, 7, 8, 7)
    c.street(8, 7, 8, 9)
    c.street(8, 9, 1, 9)
    c.street(1, 9, 1, 7)
    c.street(4, 9, 4, 18)
    c.street(-11, 11, 20, 11)
    c.street(-6, 15, 15, 15)
    c.street(-6, -3, 15, -3)
    for x in (3, 6):
        c.stop(x, 7, "pak256_bus_stop")
    c.stop(10, 11, "pak256_bus_stop")
    c.stop(4, -3, "pak256_bus_stop")
    for x in range(2, 8):
        c.tree(x, 8)
    for y in range(5, 11):
        c.tree(-1, y)
        c.tree(10, y)
    # 駅の左右の大きい建物
    c.house(-4, 5, "pak256_department_store_arcade", "0")
    c.house(-4, 8, "pak256_office_tower_white", "0")
    c.house(-7, 5, "pak256_office_tower_twin", "0")
    c.house(-7, 8, "pak256_row_shops", "0")
    c.house(13, 6, "pak256_office_tower_curved", "0")
    c.house(11, 9, "pak256_department_store_corner", "0")
    c.house(16, 5, "pak256_slab_flats", "0")
    c.house(16, 8, "pak256_department_store_rooftop", "0")
    # 大通りより手前: 低い店と住宅
    shops = ["pak256_shop", "pak256_store", "pak256_shop_convenience", "pak256_store_terrace", "pak256_shop_roadside", "pak256_store_round", "pak256_office", "pak256_office_brick"]
    k = 0
    for y in (10, 12, 14, 16):
        for x in list(range(-4, 4)) + list(range(5, 14)):
            if y == 10 and (0 <= x <= 9 or x in (11, 12)):
                continue
            c.house(x, y, shops[k % len(shops)] if y < 15 else ["pak256_apartment", "pak256_apartment_gable", "pak256_apartment_tile", "pak256_row_house"][k % 4])
            k += 3
    # 奥（線路の北）: 事務所と集合住宅
    tall = ["pak256_office", "pak256_office_stone", "pak256_apartment", "pak256_office_brick", "pak256_apartment_tile"]
    k = 0
    for y in (-4, -5):
        for x in range(-5, 15):
            c.house(x, y, tall[k % len(tall)], "2")
            k += 2
    for x in range(-3, 13):
        if x not in (4,):
            c.tree(x, -2)
    for y in range(4):
        c.depot(-10, y, "pak256_rail_depot")
    c.depot(-11, 11, "pak256_road_depot")
    for y in (0, 1, 2, 3):
        c.convoy(f"列車{y}", (-10, y), "wt_rail", ["pak256_emu", "pak256_emu_trailer", "pak256_emu"], [(5, y), (25, y)])
    c.convoy("バス", (-11, 11), "wt_road", ["pak256_city_bus"], [(3, 7), (10, 11)])
    c.convoy("バス2", (-11, 11), "wt_road", ["pak256_bus"], [(6, 7), (10, 11)])


SCENES = {"small": (small, 120, 100, (5, 3), (4, 3)), "big": (big, 240, 100, (5, 5), (5, 5))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("port", type=int)
    ap.add_argument("--scene", required=True, choices=SCENES)
    ap.add_argument("--snow", action="store_true")
    ap.add_argument("--night", action="store_true")
    ap.add_argument("--paved", action="store_true")
    ap.add_argument("--out", default="work/1291/shots")
    ap.add_argument("--views", default="all:3,near:3:4:5")
    a = ap.parse_args()
    build, ox, oy, whole, near = SCENES[a.scene]
    dx, z = (SNOW_X, SNOW_Z) if a.snow else (0, 0)
    tag = a.scene + ("-snow" if a.snow else "") + ("-night" if a.night else "-day") + ("-paved" if a.paved else "")
    os.makedirs(a.out, exist_ok=True)
    with Game(a.env, "flat_1024_left_3", a.port, night=a.night, drive="right", screensize="2560x1440",
              simuconf_extra=["show_names = 0"]) as g:
        c = Ctx(g, ox + dx, oy, z)
        g.sq('local e = command_x(tool_add_city).work(player_x(1), coord3d(' + f"{450 + dx},{300},{z}" + ')); return e == null ? "ok" : e', player_nr=PUB)
        build(c, a.paved)
        g.settle(30)
        moved = ('local r=""; foreach (c in world.get_convoy_list()) r+=c.id+":"+c.get_distance_traveled_total()+" "; return r')
        c.log.append("走った升(開始): " + g.sq(moved))
        g.settle(40)
        c.log.append("走った升(40秒後): " + g.sq(moved))
        if not a.snow:
            g.wait_month(6)
        else:
            g.wait_month(0)
        time.sleep(8)
        print("\n".join(c.log))
        if a.night:
            g.pause_at_night(c.ox + near[0], c.oy + near[1])
        for view in a.views.split(","):
            label, zoom = view.split(":")[:2]
            at = view.split(":")[2:]
            x, y = (int(at[0]), int(at[1])) if at else (whole if label == "all" else near)
            g.capture_at(os.path.join(a.out, f"{tag}-{label}.png"), c.ox + x, c.oy + y, int(zoom))


if __name__ == "__main__":
    main()
