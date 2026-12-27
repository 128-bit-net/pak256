"""#1390 港の場面（町の渡し場・貨物と旅客の港・岸への部品置き）を建てて撮る見本の台本。MIT License。

部品を足した後に、同じ構図で撮り直すのに使う。先に `python -X utf8 tools/build.py` で pak を組む。
リポジトリの直下で流す。

    python -X utf8 docs/records/2026-12-27_port-survey-screens/scene.py <検証環境> <ポート> --scene small|big|shore [--snow] [--night] [--views all:3]

座標は原点からの相対。x は画面の右下、y は画面の左下へ増える（y が大きいほど手前）。海は y>=0（手前）、陸は y<0（奥）。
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
    def __init__(self, g, ox, oy, z, flat_until):
        self.g, self.ox, self.oy, self.z, self.log = g, ox, oy, z, []
        self.flat_until = flat_until  # この x 以下の陸は海と同じ高さ（z-1）の平らな岸

    def zz(self, x, y):
        return self.z - 1 if (y >= -1 or x <= self.flat_until) else self.z

    def c(self, x, y, z=None):
        return f"coord3d({self.ox + x},{self.oy + y},{self.zz(x, y) if z is None else z})"

    def run(self, label, body, pl=0):
        out = self.g.sq(f"local e = {body}; return e == null ? \"ok\" : (\"ERR \" + e)", player_nr=pl, timeout=120)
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
        out = self.g.sq(f'local e = command_x(tool_build_house).work(player_x({PUB}), {self.c(x, y)}, "1{rot}{name}"); '
                        'return e == null ? "ok" : ("ERR " + e)', player_nr=PUB)
        if out != "ok" and rot == "A":
            return self.house(x, y, name, "0")
        if out != "ok":
            self.log.append(f"house {name} {x},{y}: {out}")

    def tree(self, x, y, name="pak256_zelkova"):
        self.run(f"tree {x},{y}", f'command_x(tool_plant_tree).work(player_x({PUB}), {self.c(x, y)}, "11,{name}")', PUB)

    def depot(self, x, y, name):
        self.run(f"depot {name} {x},{y}", f'command_x(tool_build_depot).work(player_x(0), {self.c(x, y)}, "{name}")')

    def water_depot(self, x, y):
        body = ('local d = null; foreach (b in building_desc_x.get_building_list(building_desc_x.depot)) '
                'if (b.get_name() == "pak256_canal_depot") d = b; '
                f'return command_x.build_depot(player_x(0), {self.c(x, y)}, d)')
        out = self.g.sq(body, timeout=60)
        self.log.append(f"water depot {x},{y}: {out}")

    def convoy(self, label, depot_xy, wt, names, stops):
        """stops は (x, y, 積む割合)。"""
        x, y = depot_xy
        sched = ",".join(f"schedule_entry_x({self.c(sx, sy)}, {load}, 0)" for sx, sy, load in stops)
        arr = ",".join(f'"{n}"' for n in names)
        code = (f'local pl = player_x(0); local dp = depot_x({self.ox + x}, {self.oy + y}, {self.zz(x, y)}); local cnv = null; '
                f'foreach (n in [{arr}]) foreach (v in vehicle_desc_x.get_available_vehicles({wt})) if (v.get_name() == n) '
                f'{{ dp.append_vehicle(pl, cnv == null ? convoy_x(0) : cnv, v); if (cnv == null) {{ local l = dp.get_convoy_list(); cnv = l[l.len()-1]; }} break; }} '
                f'if (cnv == null) return "ERR no convoy"; local e = cnv.change_schedule(pl, schedule_x({wt}, [{sched}])); '
                f'dp.start_convoy(pl, cnv); return "id=" + cnv.id + " " + e + " indepot=" + cnv.is_in_depot()')
        try:
            out = self.g.sq(code, timeout=60)
        except RuntimeError as e:
            out = f"ERR {e}"
        self.log.append(f"convoy {label}: {out}")

    def factory(self, x, y, name):
        self.run(f"factory {name}", f'command_x(tool_build_factory).work(player_x({PUB}), {self.c(x, y)}, "0050,{name}")', PUB)


def terraform(c, x0, x1, land_rows, flat_until):
    """海（y=0..16）を 1 段掘って水を入れ、flat_until までの陸を同じ高さに掘る。"""
    z = c.z
    ox, oy = c.ox, c.oy
    sea = (f'local pl = player_x({PUB}); for (local y = 0; y <= 16; y++) for (local x = {x0}; x <= {x1}; x++) '
           f'command_x.grid_lower(pl, coord3d({ox} + x, {oy} + y, {z})); '
           f'local e = command_x(tool_change_water_height).work(pl, coord3d({ox} + 8, {oy} + 8, {z - 1}), "1"); '
           'return "" + e')
    c.log.append("water: " + c.g.sq(sea, player_nr=PUB, timeout=300))
    if flat_until is not None:
        land = (f'local pl = player_x({PUB}); for (local y = -{land_rows}; y <= -1; y++) for (local x = {x0}; x <= {flat_until}; x++) '
                f'command_x.grid_lower(pl, coord3d({ox} + x, {oy} + y, {z})); return "ok"')
        c.log.append("land: " + c.g.sq(land, player_nr=PUB, timeout=300))


def small(c):
    """町の渡し場: 坂の岸に桟橋、突堤。奥に駅舎・バス停・店と住宅。"""
    for x in (4, 5, 6):
        c.stop(x, -1, "pak256_pier")
    c.stop(10, -1, "pak256_large_jetty")
    c.stop(20, -1, "pak256_pier")
    c.street(-10, -3, 16, -3)
    c.street(5, -3, 5, -12)
    c.street(-6, -7, 14, -7)
    c.stop(3, -3, "pak256_bus_stop")
    c.stop(8, -3, "pak256_bus_stop")
    c.stop(5, -2, "pak256_station_house_small")
    for x in (2, 7, 8, 9, 12, 13):
        c.tree(x, -2)
    for i, x in enumerate((-4, -3, -2, -1, 0, 1, 2, 3, 4)):
        c.house(x, -4, ["pak256_shop", "pak256_store", "pak256_house_wide", "pak256_shop_convenience", "pak256_store_terrace"][i % 5], "A")
    for i, x in enumerate((6, 7, 8, 9, 10, 11, 12, 13)):
        c.house(x, -4, ["pak256_shop", "pak256_shop_roadside", "pak256_store", "pak256_house_garage", "pak256_house_small"][i % 5])
    homes = ["pak256_house_small", "pak256_house_bungalow", "pak256_house_dormer", "pak256_house_garage",
             "pak256_house_flat_roof", "pak256_house_split_roof", "pak256_house_solar", "pak256_house_wide"]
    k = 0
    for y in (-5, -6, -8, -9):
        for x in list(range(-5, 5)) + list(range(6, 14)):
            c.house(x, y, homes[k % len(homes)])
            k += 3
    for x in range(-8, 16, 2):
        c.tree(x, -11)
    c.depot(-10, -3, "pak256_road_depot")
    c.water_depot(24, 0)
    c.convoy("バス", (-10, -3), "wt_road", ["pak256_bus"], [(3, -3, 0), (8, -3, 0)])
    c.convoy("渡船（桟橋に停泊）", (24, 0), "wt_water", ["pak256_ferry"], [(5, 0, 100), (20, 0, 0)])
    c.convoy("郵便船（突堤に停泊）", (24, 0), "wt_water", ["pak256_mail_ship"], [(11, 1, 100), (20, 0, 0)])
    c.convoy("渡船（走る）", (24, 0), "wt_water", ["pak256_ferry"], [(4, 0, 0), (20, 0, 0)])


def big(c):
    """貨物と旅客の港: 左は平らな岸の岸壁、右は坂の岸の船着き場と突堤。奥に貨物駅・トラック・倉庫・発電所。"""
    for i, x in enumerate(range(0, 8)):
        c.stop(x, -2, ["pak256_quay", "pak256_quay", "pak256_quay_plain", "pak256_quay_busy", "pak256_quay_busy",
                       "pak256_quay_moor", "pak256_quay_moor", "pak256_quay_plain"][i])
    for x in (11, 12, 13):
        c.stop(x, -1, "pak256_large_berth_busy")
    c.stop(14, -1, "pak256_large_jetty")
    for x in (16, 17):
        c.stop(x, -1, "pak256_large_berth")
    # 貨物の線路と貨物駅（岸壁の後ろ）
    c.way(-10, -5, 9, -5, "pak256_rail")
    for x in range(2, 7):
        c.stop(x, -5, "pak256_freight_station")
    c.depot(-10, -5, "pak256_rail_depot")
    # 道とトラック
    c.street(-10, -3, 9, -3)
    c.street(-10, -8, 9, -8)
    c.street(2, -3, 2, -12)
    for x in (4, 5):
        c.stop(x, -3, "pak256_truck_stop")
    c.depot(-10, -3, "pak256_road_depot")
    # 倉庫と工場（線路の後ろ）
    for i, x in enumerate((-7, -6, -5, -4, -3, -2, -1, 1)):
        c.house(x, -7, ["pak256_warehouse", "pak256_workshop", "pak256_warehouse", "pak256_factory", "pak256_workshop_vault"][i % 5])
    for i, x in enumerate((3, 4, 5, 6, 7, 8, 9)):
        c.house(x, -7, ["pak256_warehouse", "pak256_factory", "pak256_warehouse", "pak256_workshop"][i % 4])
    for i, x in enumerate((-6, -5, -4, -3, -2, -1, 0, 1, 3, 4, 5, 6, 7, 8)):
        c.house(x, -9, ["pak256_office_brick", "pak256_office", "pak256_warehouse", "pak256_workshop"][i % 4], "A")
    c.factory(10, -8, "pak256_coal_kraftwerk")
    # 右（坂の上）の旅客側: 駅舎と店
    c.street(9, -3, 20, -3)
    c.stop(13, -3, "pak256_bus_stop")
    c.stop(12, -2, "pak256_station_house_large")
    for i, x in enumerate((11, 13, 14, 15, 16, 17, 18)):
        c.house(x, -4, ["pak256_shop", "pak256_store", "pak256_office", "pak256_store_terrace"][i % 4])
    c.water_depot(24, 0)
    c.water_depot(-14, -1)
    c.convoy("貨物列車", (-10, -5), "wt_rail", ["pak256_diesel_loco", "pak256_coal_wagon", "pak256_coal_wagon", "pak256_coal_wagon"], [(4, -5, 100), (-10, -5, 0)])
    c.convoy("トラック", (-10, -3), "wt_road", ["pak256_coal_truck"], [(4, -3, 100), (-10, -3, 0)])
    c.convoy("貨物船（岸壁）", (-14, -1), "wt_water", ["pak256_cargo_ship"], [(1, -1, 100), (-12, -1, 0)])
    c.convoy("タンカー（岸壁）", (-14, -1), "wt_water", ["pak256_tanker"], [(5, -1, 100), (-12, -1, 0)])
    c.convoy("大型フェリー（船着き場）", (24, 0), "wt_water", ["pak256_large_ferry"], [(12, 0, 100), (22, 0, 0)])
    c.convoy("客船（船着き場）", (24, 0), "wt_water", ["pak256_liner"], [(17, 0, 100), (22, 0, 0)])


def shore(c):
    """部品を置けるかと前後の確かめ: 左は平らな岸（y=-2）、右は坂の岸（y=-1）。部品は今ある駅前広場と駅舎を代わりに使う。"""
    for x, name in enumerate(("pak256_quay_busy", "pak256_quay_busy", "pak256_quay_plain", "pak256_quay_moor")):
        c.stop(x, -2, name)
    # 岸壁のすぐ後ろの升（クレーンを置く所の代わり）
    for x, name in ((0, "pak256_station_house_small"), (1, "pak256_station_plaza_lamp"),
                    (2, "pak256_station_house_large"), (4, "pak256_station_plaza_benches")):  # 大きい駅舎は 2 升の幅
        c.stop(x, -3, name)
    # 岸壁の続きの、水に接する平らな升
    for x, name in enumerate(("pak256_station_plaza", "pak256_station_plaza", "pak256_station_plaza_lamp",
                              "pak256_station_plaza_planter", "pak256_station_house_small"), 4):
        c.stop(x, -2, name)
    # 坂の岸の升: 桟橋の隣から続けて置く
    c.stop(13, -1, "pak256_pier")
    for x, name in enumerate(("pak256_station_plaza", "pak256_station_plaza", "pak256_station_plaza_lamp",
                              "pak256_station_plaza_planter", "pak256_station_house_small"), 14):
        c.stop(x, -1, name)
    c.street(-10, -5, 24, -5)
    c.water_depot(-12, -1)
    c.water_depot(24, 0)
    c.convoy("貨物船（岸壁）", (-12, -1), "wt_water", ["pak256_cargo_ship"], [(1, -1, 100), (-10, -1, 0)])
    c.convoy("渡船（桟橋）", (24, 0), "wt_water", ["pak256_ferry"], [(13, 0, 100), (22, 0, 0)])


# (建てる関数, 原点 x, 原点 y, 平らな陸の右の端, 掘る x の範囲, 全体のカメラ)
SCENES = {"small": (small, 130, 130, None, (-14, 30), (8, 0)), "big": (big, 250, 130, 9, (-18, 30), (7, -2)),
          "shore": (shore, 130, 250, 9, (-18, 30), (8, -2))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("port", type=int)
    ap.add_argument("--scene", required=True, choices=SCENES)
    ap.add_argument("--snow", action="store_true")
    ap.add_argument("--night", action="store_true")
    ap.add_argument("--out", default="work/port-survey")
    ap.add_argument("--views", default="all:3")
    a = ap.parse_args()
    build, ox, oy, flat_until, (x0, x1), whole = SCENES[a.scene]
    dx, z = (SNOW_X, SNOW_Z) if a.snow else (0, 0)
    tag = a.scene + ("-snow" if a.snow else "") + ("-night" if a.night else "-day")
    os.makedirs(a.out, exist_ok=True)
    with Game(a.env, "flat_1024_left_3", a.port, night=a.night, drive="right", screensize="2560x1440",
              simuconf_extra=["show_names = 0"]) as g:
        c = Ctx(g, ox + dx, oy, z, -999 if flat_until is None else flat_until)
        terraform(c, x0, x1, 18, flat_until)
        if a.snow:
            # 水面と同じ高さの水の升に気候を塗ると水が消えるので、陸と坂の岸だけを塗る
            g.climate(c.ox + x0, c.oy - 20, c.ox + x1, c.oy - 2, "arctic", z=z)
            g.climate(c.ox + (x0 if flat_until is None else flat_until), c.oy - 1, c.ox + x1, c.oy - 1, "arctic", z=z)
        g.sq(f'return command_x(tool_add_city).work(player_x(1), coord3d({ox + dx + 150},{oy + 150},{z}))', player_nr=PUB)
        build(c)
        g.settle(30)
        state = ('local r=""; foreach (cv in world.get_convoy_list()) { local p = cv.get_pos(); '
                 'r+=cv.id+":"+cv.get_state()+"@"+p.x+","+p.y+" d="+cv.get_distance_traveled_total()+" | "; } return r')
        c.log.append("状態(開始): " + g.sq(state))
        g.settle(40)
        c.log.append("状態(40秒後): " + g.sq(state))
        g.wait_month(0 if a.snow else 6)
        time.sleep(8)
        print("\n".join(c.log))
        if a.night:
            g.pause_at_night(c.ox + whole[0], c.oy + whole[1])
        for view in a.views.split(","):
            label, zoom = view.split(":")[:2]
            at = view.split(":")[2:]
            x, y = (int(at[0]), int(at[1])) if at else whole
            g.capture_at(os.path.join(a.out, f"{tag}-{label}.png"), c.ox + x, c.oy + y, int(zoom))


if __name__ == "__main__":
    main()
