"""#1422 空港の物を全部組んだ大きい空港と小さい空港を建てて、1 回の起動でまとめて撮る台本。MIT License。

後の版の確かめでも使う。先に `python -X utf8 tools/build.py` で pak を組み、リポジトリの直下で流す。

    python -X utf8 docs/records/2026-12-28_airport-full-screens/scene.py <検証環境> <ポート> [--night] [--motion] [--out work/airport-full]

--motion の起動は、走る飛行機の追い撮りと、地図を回した後に着いたヘリを撮る。
昼の起動は、道具の並び・走る機体の連続・地図の 4 向き・雪（気候を寒帯に塗り替える）まで撮る。
--night の起動は、夜の 2 向き（回転なしと 180 度）を撮る。置く順はサイトの「飛行機・空港」の文のとおり。
置けなかった物と、停留所がそろったかは、画面に出して <out>/log-*.txt に残す。
"""
import argparse
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

PUB = 1
STREET = "pak256_road_city"
RING = [(1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1)]
BIG = (100, 100)
SMALL = (100, 140)
ROTATE = (1511, 24)   # 地図を回すボタン（1600×900 の画面）
AIR_MENU = (408, 24)  # 航空の道具の並び（1600×900 の画面）

# 撮る場所: 名前 → (原点, x, y, 拡大)。拡大 3 が等倍、6 が 1/2
VIEWS = {
    "wide": (BIG, 8, 8, 6),
    "site": (BIG, 7, 7, 6),
    "west": (BIG, -1, 4, 3),
    "terminal": (BIG, 5, 3, 3),
    "east": (BIG, 10, 3, 3),
    "hangar": (BIG, 15, 4, 3),
    "heliport": (BIG, 18, 5, 3),
    "curve": (BIG, 21, 11, 3),
    "junction": (BIG, 10, 10, 3),
    "runway": (BIG, -2, 14, 3),
    "small": (SMALL, 7, 3, 3),
    "small_wide": (SMALL, 7, 4, 6),
}


class Site:
    def __init__(self, g, origin, log):
        self.g, (self.ox, self.oy), self.log = g, origin, log

    def c(self, x, y):
        return f"coord3d({self.ox + x},{self.oy + y},0)"

    def run(self, label, body, pl=0):
        out = self.g.sq(f'local e = {body}; return e == null ? "ok" : ("ERR " + e)', player_nr=pl, timeout=120)
        if out != "ok":
            self.log.append(f"失敗 {label}: {out}")
        return out

    def way(self, a, b, name):
        return self.run(f"{name} {a}-{b}",
                        f'command_x(tool_build_way).work(player_x(0), {self.c(*a)}, {self.c(*b)}, "{name}")')

    def remove(self, x, y):
        return self.run(f"撤去 {x},{y}", f"command_x(tool_remover).work(player_x(0), {self.c(x, y)})")

    def street(self, a, b):
        return self.run(f"道路 {a}-{b}",
                        f'command_x(tool_build_cityroad).work(player_x({PUB}), {self.c(*a)}, {self.c(*b)}, "{STREET}")', PUB)

    def stop(self, x, y, name):
        return self.run(f"{name} {x},{y}", f'command_x(tool_build_station).work(player_x(0), {self.c(x, y)}, "{name}")')

    def house(self, x, y, name):
        return self.run(f"{name} {x},{y}",
                        f'command_x(tool_build_house).work(player_x({PUB}), {self.c(x, y)}, "1A{name}")', PUB)

    def depot(self, x, y, name="pak256_hangar"):
        out = self.g.sq('local d = null; foreach (b in building_desc_x.get_building_list(building_desc_x.depot)) '
                        f'if (b.get_name() == "{name}") d = b; '
                        f'return command_x.build_depot(player_x(0), {self.c(x, y)}, d)', timeout=60)
        if out != "None":
            self.log.append(f"失敗 {name} {x},{y}: {out}")

    def halt(self, x, y):
        return self.g.sq(f'local h = square_x({self.ox + x},{self.oy + y}).get_ground_tile().get_halt(); '
                         'return h == null ? "-" : h.get_name()')

    def check_halt(self, label, base, tiles):
        halt = self.halt(*base)
        other = [f"{p}={self.halt(*p)}" for p in tiles if self.halt(*p) != halt]
        self.log.append(f"{label}: 停留所 {halt}、{len(tiles)} 升のうち同じ {len(tiles) - len(other)} " + " ".join(other))

    def large_stand(self, x, taxi_y=8):
        """(x,4) を真ん中にした大型の駐機場。南の辺の升から入り、北西の角の升は空ける（サイトの置く順）。"""
        ring = RING[RING.index((0, 1)) + 1:] + RING[:RING.index((0, 1))]
        for a, b in zip(ring, ring[1:]):
            if (-1, -1) not in (a, b):
                self.way((x + a[0], 4 + a[1]), (x + b[0], 4 + b[1]), "pak256_apron")
        self.way((x, taxi_y), (x, 4), "pak256_apron_line")
        self.stop(x, 4, "pak256_airport_large")


def plane(g, site, depot, stops, name, log):
    """depot の格納庫から name を出し、stops = [(site, x, y, 満載の割合), …] を回らせる。"""
    x, y = depot
    sched = ",".join(f"schedule_entry_x({s.c(px, py)}, {load}, 0)" for s, px, py, load in stops)
    code = (f'local pl = player_x(0); local dp = depot_x({site.ox + x}, {site.oy + y}, 0); local v = null; '
            f'foreach (d in vehicle_desc_x.get_available_vehicles(wt_air)) if (d.get_name() == "{name}") v = d; '
            'if (v == null) return "ERR no vehicle"; dp.append_vehicle(pl, convoy_x(0), v); '
            'local l = dp.get_convoy_list(); local cnv = l[l.len()-1]; '
            f'local e = cnv.change_schedule(pl, schedule_x(wt_air, [{sched}])); '
            'dp.start_convoy(pl, cnv); return "id=" + cnv.id + " " + e')
    log.append(f"機体 {name}: {g.sq(code, timeout=60)}")


def build_big(c):
    """大きい空港。x は画面の右下、y は画面の左下へ増える。滑走路は y=15、大型の誘導路は y=8。"""
    # 大型の滑走路と路肩。誘導路が出る列（x=-3, 11, 22）の北の路肩は空ける
    c.way((-9, 15), (30, 15), "pak256_runway_large")
    for a, b in ((-9, -4), (-2, 10), (12, 21), (23, 30)):
        c.way((a, 14), (b, 14), "pak256_runway_shoulder_ew_n")
    c.way((-9, 16), (30, 16), "pak256_runway_shoulder_ew_s")
    # 大型の誘導路: 滑走路から外へ、次に平行の 1 本
    for x in (-3, 11, 22):
        c.way((x, 15), (x, 8), "pak256_taxiway_large")
    c.way((-7, 8), (22, 8), "pak256_taxiway_large")
    # 誘導路の路肩（南北の脚の西 nw・東 se、滑走路の路肩の区切りの端から）
    for x, top_w, top_e in ((-3, 9, 9), (11, 9, 9), (22, 9, 9)):
        c.way((x - 1, 14), (x - 1, top_w), "pak256_taxiway_shoulder_nw")
        c.way((x + 1, 14), (x + 1, top_e), "pak256_taxiway_shoulder_se")
    # 平行の誘導路の路肩（北 nw・南 se）
    # 北の路肩は、北へ枝が出る列（格納庫・駐機場）を空ける。通すと枝の升が十字になる
    for a, b in ((-6, -3), (-1, 0), (2, 4), (6, 8), (10, 11), (15, 21)):
        c.way((a, 7), (b, 7), "pak256_taxiway_shoulder_nw")
    for a, b in ((-7, -4), (-2, 10), (12, 21)):
        c.way((a, 9), (b, 9), "pak256_taxiway_shoulder_se")
    # 東の端の曲がりの外側（北東）の路肩の端
    c.way((23, 9), (23, 8), "pak256_taxiway_shoulder_outer_se")
    c.way((21, 7), (22, 7), "pak256_taxiway_shoulder_outer_nw")
    # 西の端の小型の格納庫（大型の誘導路の先）
    c.way((-7, 8), (-7, 4), "pak256_taxiway")
    c.depot(-7, 4)
    # ① 大型の駐機場 1 つ（北西の角は空ける）
    c.large_stand(1)
    # ② 角の升に照明塔。舗装の列は、接する順に西から東へ
    c.stop(0, 3, "pak256_airport_floodlight")
    for x in range(0, 12):
        c.stop(x, 2, "pak256_airport_paving")
    # ③ 本館とウイング（表は北 = 向き 0）
    c.stop(4, 1, "pak256_airport_terminal,0")
    for x in (3, 2, 1, 6, 7, 8, 9, 10):
        c.stop(x, 1, "pak256_airport_terminal_wing,0")
    c.stop(11, 1, "pak256_airport_tower,0")
    c.stop(0, 1, "pak256_airport_floodlight")
    # ④ ほかの駐機場（角の升に付属の建物）
    for x in (5, 9):
        c.stop(x - 1, 3, "pak256_airport_floodlight")  # 駐機場より先に置く（後に置くと別の停留所になった）
        c.large_stand(x)
    # 両側の搭乗棟（駐機場の間へ南に突き出す）
    for x in (3, 7):
        c.run(f"搭乗棟の列の舗装を撤去 {x},2", f"command_x(tool_remover).work(player_x(0), {c.c(x, 2)})")
        for y in (2, 3, 4):
            c.stop(x, y, "pak256_airport_terminal_pier,0")
    # 小型の駐機場（西と東）。停留所より先に舗装の升を置く
    for x, y in ((-1, 3), (-2, 3), (12, 3)):
        c.stop(x, y, "pak256_airport_paving")
    for x in (-2, 12):
        c.way((x, 8), (x, 4), "pak256_taxiway")
        c.stop(x, 4, "pak256_airport")
    # 駐機場の間と手前をエプロンで埋める（y=5 の隙間と y=6 の列）
    for a, b in ((-1, 0), (2, 4), (6, 8), (10, 11)):  # 線の入った引き込みの列には、つながない
        c.way((a, 6), (b, 6), "pak256_apron")
    for x in (-1, 3, 7, 11):
        c.way((x, 6), (x, 5), "pak256_apron")
    # 3×3 の格納庫（東の小型の駐機場の隣）と車庫
    c.stop(13, 3, "pak256_hangar_3x3,0")
    c.way((14, 8), (14, 5), "pak256_taxiway")
    c.depot(14, 5, "pak256_hangar_3x3_bay")
    # ヘリポート（格納庫なしの形）: 両端で外へ 2 升引いて外側を撤去し、誘導路でつなぐ
    c.way((17, 4), (16, 4), "pak256_heliport")
    c.remove(16, 4)
    c.way((19, 4), (20, 4), "pak256_heliport")
    c.remove(20, 4)
    c.way((17, 4), (19, 4), "pak256_taxiway")
    c.stop(18, 4, "pak256_heliport_through")
    # 表の側の道路と街。バス停は最後
    c.street((-5, 0), (17, 0))
    c.stop(4, 0, "pak256_bus_stop")
    c.stop(5, 0, "pak256_bus_stop")
    houses = ["pak256_warehouse", "pak256_office", "pak256_shop", "pak256_workshop", "pak256_house_small"]
    for i, x in enumerate(range(-4, 17, 2)):
        c.house(x, -1, houses[i % len(houses)])


def build_small(c):
    """小さい空港: 小型の滑走路 1 本、駐機場 2 つ、格納庫、管制塔、バス停。"""
    c.way((0, 8), (14, 8), "pak256_runway")
    c.way((2, 5), (12, 5), "pak256_taxiway")
    for x in (2, 12):
        c.way((x, 5), (x, 8), "pak256_taxiway")
    for x in (6, 9, 11):
        c.way((x, 5), (x, 3), "pak256_taxiway")
    c.depot(11, 3)
    c.stop(6, 3, "pak256_airport")
    c.stop(9, 3, "pak256_airport")
    c.stop(5, 3, "pak256_airport_tower,0")
    for x in (5, 6):
        c.stop(x, 2, "pak256_airport_paving")
    c.street((0, 1), (14, 1))
    c.stop(6, 1, "pak256_bus_stop")
    for i, x in enumerate((1, 3, 9, 11)):
        c.house(x, 0, ["pak256_house_small", "pak256_shop", "pak256_house_wide", "pak256_house_dormer"][i])


def capture_views(g, out, tag, names=VIEWS):
    for name in names:
        (ox, oy), x, y, zoom = VIEWS[name]
        g.capture_at(os.path.join(out, f"{tag}-{name}.png"), ox + x, oy + y, zoom)


def state(g, site, nr):
    """nr 番目（1 始まり）の編成の「状態 x y」。"""
    r = g.sq(f'local n = 0; foreach (cv in world.get_convoy_list()) {{ n++; if (n == {nr}) {{ local p = cv.get_pos(); '
             'return cv.get_state() + " " + p.x + " " + p.y; } } return "-1 0 0"')
    return [int(v) for v in r.split()]


def motion(g, big, small, out, log):
    """走る飛行機を追って撮り（回転なし）、地図を 180 度回してから着いたヘリの停まる位置を撮る。"""
    plane(g, small, (11, 3), [(small, 6, 3, 0), (big, -2, 4, 0)], "pak256_airliner", log)
    g.sq("debug.set_game_speed(1); return 1")
    seen, shot, limit = None, 0, time.monotonic() + 240
    while shot < 60 and time.monotonic() < limit:
        st, x, y = state(g, big, 1)
        # 大きい空港の上にいる間だけ、升が変わるたびに撮る
        if BIG[0] - 12 <= x <= BIG[0] + 34 and BIG[1] + 3 <= y <= BIG[1] + 18 and (x, y) != seen:
            g.capture_at(os.path.join(out, f"follow-{shot:02d}.png"), x, y, 3)
            log.append(f"follow-{shot:02d}: 状態 {st} ({x - BIG[0]},{y - BIG[1]})")
            seen, shot = (x, y), shot + 1
        time.sleep(0.3)
    rotate(g)
    rotate(g)
    plane(g, big, (-7, 4), [(big, 18, 4, 100), (big, -2, 4, 0)], "pak256_helicopter", log)
    g.sq("debug.set_game_speed(16); return 1")
    limit = time.monotonic() + 240
    while time.monotonic() < limit:
        st, x, y = state(g, big, 2)
        if (x, y) == (BIG[0] + 18, BIG[1] + 4) and st == 7:
            break
        time.sleep(2)
    g.sq("debug.pause(); return 1")
    log.append(f"回した後に着いたヘリ: 状態 {st} ({x - BIG[0]},{y - BIG[1]})")
    g.capture_at(os.path.join(out, "heli-r2-arrived.png"), BIG[0] + 18, BIG[1] + 5, 3)


def rotate(g):
    g.sq(f"gui.click({ROTATE[0]}, {ROTATE[1]}); return 1")
    time.sleep(3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("port", type=int)
    ap.add_argument("--night", action="store_true")
    ap.add_argument("--motion", action="store_true", help="建てた後、走る飛行機と回した後のヘリだけを撮る")
    ap.add_argument("--out", default="work/airport-full")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    log = []
    with Game(a.env, "flat_1024_left_3", a.port, night=a.night, drive="right", simuconf_extra=["show_names = 0"]) as g:
        big, small = Site(g, BIG, log), Site(g, SMALL, log)
        g.sq(f"return command_x(tool_add_city).work(player_x(1), coord3d({BIG[0] - 20},{BIG[1] - 25},0))", player_nr=PUB)
        build_big(big)
        build_small(small)
        big.check_halt("大きい空港", (1, 4),
                       [(x, 1) for x in range(0, 12)] + [(x, 2) for x in range(0, 12)]
                       + [(3, 4), (7, 4), (5, 4), (9, 4), (-2, 4), (12, 4), (13, 3), (4, 0), (5, 0)])
        small.check_halt("小さい空港", (6, 3), [(5, 3), (5, 2), (6, 2), (6, 1)])
        if a.motion:
            motion(g, big, small, a.out, log)
            with open(os.path.join(a.out, "log-motion.txt"), "w", encoding="utf-8", newline="\n") as f:
                f.write("\n".join(log) + "\n")
            print("\n".join(log))
            return
        for x, name in ((1, "pak256_airliner_large"), (5, "pak256_airliner_a300"), (9, "pak256_airliner_md90")):
            plane(g, big, (-7, 4), [(big, x, 4, 100), (big, -2, 4, 0)], name, log)
        plane(g, big, (-7, 4), [(big, 18, 4, 100), (big, -2, 4, 0)], "pak256_helicopter", log)
        plane(g, small, (11, 3), [(small, 9, 3, 100), (small, 6, 3, 0)], "pak256_airliner_dc3", log)
        plane(g, big, (14, 5), [(big, 12, 4, 100), (big, -2, 4, 0)], "pak256_airliner", log)
        g.settle(60)
        plane(g, small, (11, 3), [(small, 6, 3, 0), (big, -2, 4, 0)], "pak256_airliner", log)
        print("\n".join(log), flush=True)
        if a.night:
            g.settle(30)
            g.pause_at_night(BIG[0] + 5, BIG[1] + 3)
            capture_views(g, a.out, "night-r0")
            rotate(g)
            rotate(g)
            capture_views(g, a.out, "night-r2")
        else:
            g.sq("debug.set_game_speed(1); return 1")
            g.jump(BIG[0] + 4, BIG[1] + 8, 6)
            for i in range(16):
                g.capture(os.path.join(a.out, f"move-{i:02d}.png"))
                time.sleep(2)
            g.sq("debug.pause(); return 1")
            g.jump(BIG[0] + 5, BIG[1] + 3, 3)
            g.sq(f"gui.click({AIR_MENU[0]}, {AIR_MENU[1]}); return 1")
            time.sleep(2)
            g.capture(os.path.join(a.out, "menu-air.png"), keep_mark=True)
            for r in range(4):
                capture_views(g, a.out, f"day-r{r}")
                rotate(g)
            g.climate(BIG[0] - 30, BIG[1] - 30, BIG[0] + 50, SMALL[1] + 30, "arctic", player_nr=PUB)
            g.sq("debug.set_game_speed(16); return 1")
            time.sleep(5)
            g.sq("debug.pause(); return 1")
            capture_views(g, a.out, "snow-r0")
        log.append("編成: " + g.sq('local r=""; foreach (cv in world.get_convoy_list()) { local p = cv.get_pos(); '
                                 'r+=cv.id+":"+cv.get_state()+"@"+p.x+","+p.y+" | "; } return r'))
    print(log[-1])
    with open(os.path.join(a.out, "log-night.txt" if a.night else "log-day.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log) + "\n")


if __name__ == "__main__":
    main()
