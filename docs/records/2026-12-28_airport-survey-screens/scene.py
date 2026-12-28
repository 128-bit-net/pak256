"""#1444 空港の洗い出しの場面を建てて撮る台本。MIT License。

先に `python -X utf8 tools/build.py` で pak を組み、リポジトリの直下で流す。

    python -X utf8 docs/records/2026-12-28_airport-survey-screens/scene.py <検証環境> <ポート> --scene small|big|pose|layout|pick|corner|gap [--night] [--views all:3]

座標は原点からの相対。x は画面の右下、y は画面の左下へ増える。
"""
import argparse
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

PUB = 1
STREET = "pak256_road_city"
AIR = "wt_air"
# 停留所から見て車庫の側（誘導路が来る側）。機首はその反対を向く。
SIDES = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
RING = [(1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1)]


class Ctx:
    def __init__(self, g, ox, oy):
        self.g, self.ox, self.oy, self.log = g, ox, oy, []

    def c(self, x, y, z=0):
        return f"coord3d({self.ox + x},{self.oy + y},{z})"

    def run(self, label, body, pl=0):
        out = self.g.sq(f'local e = {body}; return e == null ? "ok" : ("ERR " + e)', player_nr=pl, timeout=120)
        if out != "ok":
            self.log.append(f"{label}: {out}")
        return out

    def way(self, a, b, name):
        return self.run(f"way {name} {a}-{b}",
                        f'command_x.build_way(player_x(0), {self.c(*a)}, {self.c(*b)}, way_desc_x("{name}"), true)')

    def street(self, a, b):
        return self.run(f"street {a}-{b}",
                        f'command_x(tool_build_cityroad).work(player_x({PUB}), {self.c(*a)}, {self.c(*b)}, "{STREET}")', PUB)

    def stop(self, x, y, name):
        return self.run(f"stop {name} {x},{y}", f'command_x(tool_build_station).work(player_x(0), {self.c(x, y)}, "{name}")')

    def house(self, x, y, name):
        for rot in ("A", "0"):
            out = self.g.sq(f'local e = command_x(tool_build_house).work(player_x({PUB}), {self.c(x, y)}, "1{rot}{name}"); '
                            'return e == null ? "ok" : ("ERR " + e)', player_nr=PUB)
            if out == "ok":
                return
        self.log.append(f"house {name} {x},{y}: {out}")

    def tree(self, x, y):
        self.run(f"tree {x},{y}", f'command_x(tool_plant_tree).work(player_x({PUB}), {self.c(x, y)}, "11,pak256_zelkova")', PUB)

    def hangar(self, x, y, name="pak256_hangar"):
        body = ('local d = null; foreach (b in building_desc_x.get_building_list(building_desc_x.depot)) '
                f'if (b.get_name() == "{name}") d = b; '
                f'return command_x.build_depot(player_x(0), {self.c(x, y)}, d)')
        out = self.g.sq(body, timeout=60)
        if out != "None":
            self.log.append(f"hangar {x},{y}: {out}")

    def plane(self, depot, stop_a, stop_b, name, load=100):
        """depot の格納庫から name を出し、stop_a で load % まで待たせる。"""
        x, y = depot
        sched = f"schedule_entry_x({self.c(*stop_a)}, {load}, 0), schedule_entry_x({self.c(*stop_b)}, 0, 0)"
        code = (f'local pl = player_x(0); local dp = depot_x({self.ox + x}, {self.oy + y}, 0); local v = null; '
                f'foreach (d in vehicle_desc_x.get_available_vehicles({AIR})) if (d.get_name() == "{name}") v = d; '
                'if (v == null) return "ERR no vehicle"; dp.append_vehicle(pl, convoy_x(0), v); '
                'local l = dp.get_convoy_list(); local cnv = l[l.len()-1]; '
                f'local e = cnv.change_schedule(pl, schedule_x({AIR}, [{sched}])); '
                'dp.start_convoy(pl, cnv); return "id=" + cnv.id + " " + e')
        self.log.append(f"plane {name}: {self.g.sq(code, timeout=60)}")

    def halt_of(self, x, y):
        return self.g.sq(f'local t = square_x({self.ox + x},{self.oy + y}).get_ground_tile(); local h = t.get_halt(); '
                         'return h == null ? "-" : h.get_name()')

    def states(self):
        code = ('local r=""; foreach (cv in world.get_convoy_list()) { local p = cv.get_pos(); '
                'r+=cv.id+":"+cv.get_state()+"@"+p.x+","+p.y+" | "; } return r')
        return self.g.sq(code)

    # --- 空港の部品 ---

    def small_stand(self, x, y, side, length=4, hangar=True):
        """(x,y) に駐機場の停留所を置き、side の側へ誘導路を延ばして先に格納庫を置く。"""
        dx, dy = SIDES[side]
        end = (x + dx * length, y + dy * length)
        self.way((x, y), end, "pak256_taxiway")
        self.stop(x, y, "pak256_airport")
        if hangar:
            self.hangar(*end)
        return end

    def large_stand(self, x, y, side, length=4, skip=(), hangar=True):
        """(x,y) を真ん中にした 3x3 の大型の駐機場。side の辺の升から入る。skip は空ける周りの升（相対）。"""
        dx, dy = SIDES[side]
        i = RING.index((dx, dy))
        ring = RING[i + 1:] + RING[:i]  # 入口の次から一周
        for a, b in zip(ring, ring[1:]):
            if a not in skip and b not in skip:
                self.way((x + a[0], y + a[1]), (x + b[0], y + b[1]), "pak256_apron")
        end = (x + dx * length, y + dy * length)
        self.way((x + dx * 2, y + dy * 2), end, "pak256_taxiway_large")
        self.way((x + dx * 2, y + dy * 2), (x, y), "pak256_apron")
        self.stop(x, y, "pak256_airport_large")
        if hangar:
            self.hangar(*end)
        return end


def small(c):
    """1930〜50 年代の小さい空港: 滑走路 1 本、誘導路、駐機場 2 つ、格納庫、ターミナルの代わり（駅舎）。"""
    c.way((0, 8), (14, 8), "pak256_runway")
    c.way((2, 5), (12, 5), "pak256_taxiway")
    c.way((2, 5), (2, 8), "pak256_taxiway")
    c.way((12, 5), (12, 8), "pak256_taxiway")
    for x in (5, 8, 11):
        c.way((x, 3), (x, 5), "pak256_taxiway")
    c.stop(5, 3, "pak256_airport")
    c.stop(8, 3, "pak256_airport")
    c.hangar(11, 3)
    c.street((-2, 0), (16, 0))
    c.stop(7, 0, "pak256_bus_stop")
    for x, name in ((4, "pak256_station_house_small"), (5, "pak256_station_house_small"), (6, "pak256_station_house_large"),
                    (8, "pak256_station_house_small"), (9, "pak256_station_house_small")):
        c.stop(x, 2, name)
    for x in (4, 5, 6, 7, 8, 9):
        c.stop(x, 1, "pak256_station_plaza_lamp" if x % 2 else "pak256_station_plaza")
    for i, x in enumerate((-1, 0, 1, 2, 11, 12, 13, 14)):
        c.house(x, -1, ["pak256_house_small", "pak256_shop", "pak256_house_wide", "pak256_house_dormer"][i % 4])
    for x in (-1, 1, 3, 13, 15):
        c.tree(x, 2)
    c.plane((11, 3), (5, 3), (8, 3), "pak256_airliner")
    c.plane((11, 3), (8, 3), (5, 3), "pak256_airliner_dc3")


def big(c):
    """ジェットの時代の大きい空港: 3x3 の駐機場 3 つ、大型の滑走路と誘導路、3x3 の格納庫、ターミナルの代わり。"""
    c.way((-6, 8), (21, 8), "pak256_taxiway_large")
    c.way((-1, 8), (-1, 14), "pak256_taxiway_large")
    c.way((21, 8), (21, 14), "pak256_taxiway_large")
    c.way((-4, 14), (24, 14), "pak256_runway_large")
    c.way((-4, 13), (-3, 13), "pak256_runway_shoulder_ew_n")
    c.way((1, 13), (19, 13), "pak256_runway_shoulder_ew_n")
    c.way((23, 13), (24, 13), "pak256_runway_shoulder_ew_n")
    c.way((-4, 15), (24, 15), "pak256_runway_shoulder_ew_s")
    c.way((-6, 9), (-3, 9), "pak256_taxiway_shoulder_se")
    c.way((1, 9), (19, 9), "pak256_taxiway_shoulder_se")
    for x in (3, 8, 13):
        dx, dy = SIDES["S"]
        skip = ((-1, -1),) if x == 3 else ()
        i = RING.index((dx, dy))
        ring = RING[i + 1:] + RING[:i]
        for a, b in zip(ring, ring[1:]):
            if a not in skip and b not in skip:
                c.way((x + a[0], 4 + a[1]), (x + b[0], 4 + b[1]), "pak256_apron")
        c.way((x, 8), (x, 4), "pak256_apron_line")
        c.stop(x, 4, "pak256_airport_large")
    # ターミナル: 左の駐機場の北西の角の升を空けて、駅舎を続けて置く
    for x, y in ((2, 3), (2, 2), (2, 1)):
        c.stop(x, y, "pak256_station_house_small")
    for x in range(2, 14):
        c.stop(x, 0, "pak256_station_plaza_lamp" if x % 2 else "pak256_station_plaza")
    for x, name in ((3, "pak256_station_house_large"), (5, "pak256_station_house_small"), (6, "pak256_station_house_large"),
                    (8, "pak256_station_house_small"), (9, "pak256_station_house_small"), (10, "pak256_station_house_large"),
                    (12, "pak256_station_house_small")):
        c.stop(x, 1, name)
    c.street((-6, -1), (22, -1))
    c.stop(5, -1, "pak256_bus_stop")
    c.stop(10, -1, "pak256_bus_stop")
    for i, x in enumerate(range(-4, 18, 2)):
        c.house(x, -2, ["pak256_warehouse", "pak256_office", "pak256_shop", "pak256_workshop"][i % 4])
    # 右の端: 空港の駅 1 つと 3x3 の格納庫（口は南）
    c.way((18, 8), (18, 2), "pak256_taxiway")
    c.way((18, 2), (19, 2), "pak256_taxiway")
    c.stop(19, 2, "pak256_airport")
    c.run("hangar3x3", f'command_x(tool_build_station).work(player_x(0), {c.c(19, 3)}, "pak256_hangar_3x3,0")')
    c.way((20, 8), (20, 5), "pak256_taxiway")
    c.hangar(20, 5, "pak256_hangar_3x3_bay")
    c.hangar(-6, 8)
    c.plane((-6, 8), (3, 4), (8, 4), "pak256_airliner_md90")
    c.plane((-6, 8), (8, 4), (13, 4), "pak256_airliner_a300")
    c.plane((-6, 8), (13, 4), (3, 4), "pak256_airliner_large")


# 停まった機体の向きごとの場面。(名前, 機体, 大型の駐機場か, 原点の列)
POSES = [("ju52", "pak256_airliner", False), ("dc3", "pak256_airliner_dc3", False),
         ("md90", "pak256_airliner_md90", True), ("a300", "pak256_airliner_a300", True),
         ("777", "pak256_airliner_large", True)]
STEP_X, STEP_Y = 14, 12


def pose(c):
    """列 = 誘導路の来る側（N・E・S・W）、行 = 機体。格納庫から出して停留所で満載を待たせる。"""
    for row, (label, plane, large) in enumerate(POSES):
        for col, side in enumerate("NESW"):
            x, y = col * STEP_X, row * STEP_Y
            build = c.large_stand if large else c.small_stand
            end = build(x, y, side, length=4)
            other = (((col + 1) % 4) * STEP_X, row * STEP_Y)
            c.plane(end, (x, y), other, plane)

# 並べ方（相対の升）。停留所は (1,-1) の道路のバス停。各升は (x, y, 箱の種類)。
M, A, L, C, B = "zz_box_main", "zz_box_annex", "zz_box_low", "zz_box_corner", "zz_box_bridge"
LAYOUTS = {
    "一直線": [(1, 0, M), (0, 0, A), (2, 0, A), (3, 0, A), (4, 0, L)],
    "L字": [(1, 0, M), (0, 0, A), (2, 0, A), (3, 0, C), (3, 1, A), (3, 2, L)],
    "コの字": [(1, 0, M), (0, 0, C), (2, 0, A), (3, 0, A), (4, 0, C), (0, 1, A), (4, 1, A), (0, 2, L), (4, 2, L)],
    "渡り廊下": [(1, 0, M), (2, 0, B), (3, 0, B), (4, 0, A)],
    "本館だけ": [(1, 0, M)],
}


def layout(c):
    """5 つの並べ方を横に並べる。どれも道路のバス停 1 つに付ける。向きは本体に任せる。"""
    for i, (label, tiles) in enumerate(LAYOUTS.items()):
        ox = i * 9
        c.street((ox - 1, -1), (ox + 6, -1))
        c.stop(ox + 1, -1, "pak256_bus_stop")
        halt = c.halt_of(ox + 1, -1)
        for x, y, name in tiles:
            c.stop(ox + x, y, name)
        names = [c.halt_of(ox + x, y) for x, y, _ in tiles]
        c.log.append(f"{label}: バス停={halt} 升 {len(tiles)} のうち同じ停留所 {names.count(halt)}")


def pick(c):
    """向きを指定して置く（道具の引数の「名前,向き」。Ctrl の窓が渡す物と同じ）。"""
    c.street((-1, -1), (14, -1))
    for r in range(4):
        x = r * 3
        c.stop(x + 1, -1, "pak256_bus_stop")
        c.run(f"rot {r}", f'command_x(tool_build_station).work(player_x(0), {c.c(x + 1, 0)}, "zz_box_main,{r}")')


def corner(c):
    """大型の駐機場 → 空けた角の照明塔 → その横に本館と翼の列。置く順は、前の升の隣へ続ける順。"""
    c.large_stand(3, 4, "S", skip=((-1, -1),), hangar=False)
    c.street((-1, 1), (9, 1))
    tiles = [(2, 3, "zz_box_flood"), (2, 2, "zz_box_annex"), (3, 2, "zz_box_main"), (4, 2, "zz_box_main"),
             (5, 2, "zz_box_annex"), (6, 2, "zz_box_annex")]
    for x, y, name in tiles:
        c.stop(x, y, name)
    c.stop(3, 1, "pak256_bus_stop")
    halt = c.halt_of(3, 4)
    names = [c.halt_of(x, y) for x, y, _ in tiles] + [c.halt_of(3, 1)]
    c.log.append(f"駐機場={halt} 箱 {len(tiles)} とバス停のうち同じ停留所 {names.count(halt)}")


def gap(c):
    """駐機場と列の間に 1 升ある形。間をエプロンの道で埋め、列が停留所につながるかを見る。"""
    c.large_stand(3, 4, "S", skip=((-1, -1),), hangar=False)
    c.way((3, 2), (6, 2), "pak256_apron")
    for x in (3, 4):
        c.way((x, 2), (x, 3), "pak256_apron")
    c.street((-1, 0), (9, 0))
    c.stop(2, 3, "zz_box_flood")
    c.stop(3, 1, "zz_box_main")  # 舗装の道だけを挟むと建たないはず
    c.log.append(f"道だけを挟んだ本館: {c.halt_of(3, 1)}")
    c.stop(2, 2, "zz_box_pave")
    tiles = [(2, 1, "zz_box_annex"), (3, 1, "zz_box_main"), (4, 1, "zz_box_main"), (5, 1, "zz_box_annex"),
             (6, 1, "zz_box_annex")]
    for x, y, name in tiles:
        c.stop(x, y, name)
    c.stop(3, 0, "pak256_bus_stop")
    halt = c.halt_of(3, 4)
    names = [c.halt_of(x, y) for x, y, _ in tiles] + [c.halt_of(2, 2), c.halt_of(2, 3), c.halt_of(3, 0)]
    c.log.append(f"舗装だけの升を 1 つ足す: 駐機場={halt} 8 升のうち同じ停留所 {names.count(halt)}")


# (建てる関数, 原点, 全体のカメラ)
SCENES = {"small": (small, (100, 100), (7, 4)), "big": (big, (200, 200), (8, 6)), "pose": (pose, (100, 320), (20, 24)),
          "layout": (layout, (100, 420), (20, 1)), "pick": (pick, (100, 440), (5, 0)),
          "corner": (corner, (100, 460), (3, 3)),
          "gap": (gap, (100, 480), (3, 3))}

# 記録の画像を撮った見る位置（sheets.py が使う名前）
VIEWS = {
    "big": "all:4:8:5",
    "pose": ",".join(f"{label}-{side}:2:{col * STEP_X}:{row * STEP_Y}"
                     for row, (label, _, _) in enumerate(POSES) for col, side in enumerate("NESW")),
    "layout": "a:3:3:0,b:3:12:1,c:3:21:1,d:3:29:0,e:3:37:0",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("port", type=int)
    ap.add_argument("--scene", required=True, choices=SCENES)
    ap.add_argument("--night", action="store_true")
    ap.add_argument("--extra-pak", action="append", default=[], help="仮の箱の pak（layout・pick）")
    ap.add_argument("--out", default="work/airport-survey")
    ap.add_argument("--views", help="名前:拡大[:x:y] を , で並べる。省くと場面ごとの既定")
    a = ap.parse_args()
    build, (ox, oy), whole = SCENES[a.scene]
    tag = a.scene + ("-night" if a.night else "-day")
    os.makedirs(a.out, exist_ok=True)
    with Game(a.env, "flat_1024_left_3", a.port, night=a.night, drive="right", screensize="2560x1440",
              simuconf_extra=["show_names = 0"], extra_paks=a.extra_pak) as g:
        c = Ctx(g, ox, oy)
        g.sq(f'return command_x(tool_add_city).work(player_x(1), coord3d({ox + 150},{oy + 150},0))', player_nr=PUB)
        build(c)
        c.log.append("状態(開始): " + c.states())
        g.settle(60)
        c.log.append("状態(60秒後): " + c.states())
        g.wait_month(5)
        time.sleep(5)
        if a.scene == "small":
            c.log.append("停留所: " + " ".join(f"{p}={c.halt_of(*p)}" for p in ((5, 3), (8, 3), (4, 2), (6, 2), (9, 2), (7, 0))))
        if a.scene == "big":
            c.log.append("停留所: " + " ".join(f"{p}={c.halt_of(*p)}" for p in ((3, 4), (8, 4), (13, 4), (2, 3), (3, 1), (5, -1), (19, 2), (19, 3), (6, 1), (12, 1))))
        print("\n".join(c.log), flush=True)
        if a.night:
            g.pause_at_night(c.ox + whole[0], c.oy + whole[1])
        for view in (a.views or VIEWS.get(a.scene, "all:3")).split(","):
            label, zoom = view.split(":")[:2]
            at = view.split(":")[2:]
            x, y = (int(at[0]), int(at[1])) if at else whole
            path = os.path.join(a.out, f"{tag}-{label}.png")
            center = g.capture_at(path, c.ox + x, c.oy + y, int(zoom))
            print(path, center, flush=True)


if __name__ == "__main__":
    main()
