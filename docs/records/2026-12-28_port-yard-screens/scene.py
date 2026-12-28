"""#1391 港の荷さばき場の場面（岸壁・大型の船着き場・線路・道路と組んだ港）を建てて撮る台本。MIT License。

先に `python -X utf8 tools/build.py` で pak を組む。リポジトリの直下で流す。

    python -X utf8 docs/records/2026-12-28_port-yard-screens/scene.py <検証環境> <ポート> [--before] [--snow] [--night] [--views all:3,all:6]

--before は荷さばき場を置かない（足す前の場面）。--mix は置き場の向きを混ぜる。座標は原点からの相対。x は画面の右下、y は画面の左下。海は y>=0（手前）、陸は奥。
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-12-27_port-survey-screens"))
sys.path.insert(0, "tools")
import scene as S  # noqa: E402  (#1390 の台本の Ctx・terraform)
from game import Game  # noqa: E402

P, C, G = "pak256_cargo_yard", "pak256_cargo_yard_containers", "pak256_cargo_yard_goods"
L, D, T, B = (P + k for k in ("_lamp", "_containers_low", "_tanks", "_bulk"))
# 岸壁の後ろの荷さばき場 2 列の並び（x = -1 から）。FRONT が岸壁の隣（y=-3）、BACK がその奥（y=-4）
BACK = [T, T, L, C, C, L, D, D, L, B, B, L, G, G, P]
FRONT = [P, L, G, G, L, C, C, L, D, D, L, B, B, L, P]
QUAYS = ["pak256_quay"] * 6 + ["pak256_quay_plain", "pak256_quay_busy", "pak256_quay_moor", "pak256_quay",
                               "pak256_quay_busy", "pak256_quay_plain"]


def build(c, yard, mix):
    def put(x, y, name):
        # mix は置き場の向きを升ごとに変える（遊ぶときは Ctrl を押して道具を選び、向きを選ぶ）
        c.stop(x, y, f"{name},{(x * 3 + y) % 4}" if mix and name != P else name)

    # 岸壁 12 升（左の 6 升は同じ上屋）
    for x, name in enumerate(QUAYS):
        c.stop(x, -2, name)
    # 荷さばき場 2 列（岸壁の後ろ）と、岸壁の右の端の続きの 2 升
    if yard:
        for x, name in enumerate(FRONT, -1):
            put(x, -3, name)
        for x, name in enumerate(BACK, -1):
            put(x, -4, name)
        c.stop(12, -2, P)
        put(13, -2, G)
        c.stop(-1, -2, P)
    # 大型の船着き場（坂の岸）。後ろの列は荷さばき場
    for x in (17, 18, 19):
        c.stop(x, -1, "pak256_large_berth")
    if yard:
        for x, name in zip((17, 18, 19), (T, L, B)):
            put(x, -2, name)
    # 道路とトラック乗り場、線路と貨物駅、倉庫
    c.street(-8, -5, 22, -5)
    for x in (3, 4):
        c.stop(x, -5, "pak256_truck_stop")
    c.way(-8, -6, 14, -6, "pak256_rail")
    for x in range(6, 11):
        c.stop(x, -6, "pak256_freight_station")
    c.depot(-8, -6, "pak256_rail_depot")
    c.depot(-8, -5, "pak256_road_depot")
    for i, x in enumerate(range(-3, 16)):
        c.house(x, -7, ["pak256_warehouse", "pak256_workshop", "pak256_warehouse", "pak256_factory"][i % 4])
    c.water_depot(24, 0)
    c.water_depot(-14, -1)
    c.convoy("貨物列車", (-8, -6), "wt_rail", ["pak256_diesel_loco", "pak256_coal_wagon", "pak256_coal_wagon", "pak256_coal_wagon"],
             [(8, -6, 100), (-8, -6, 0)])
    c.convoy("トラック", (-8, -5), "wt_road", ["pak256_coal_truck"], [(3, -5, 100), (-8, -5, 0)])
    c.convoy("貨物船（岸壁）", (-14, -1), "wt_water", ["pak256_cargo_ship"], [(7, -1, 100), (-12, -1, 0)])
    c.convoy("大型フェリー", (24, 0), "wt_water", ["pak256_large_ferry"], [(18, 0, 100), (22, 0, 0)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("port", type=int)
    ap.add_argument("--before", action="store_true")
    ap.add_argument("--mix", action="store_true")
    ap.add_argument("--snow", action="store_true")
    ap.add_argument("--night", action="store_true")
    ap.add_argument("--out", default="work/port-yard")
    ap.add_argument("--views", default="all:3")
    a = ap.parse_args()
    ox, oy, flat_until, x0, x1, whole = 250, 130, 14, -18, 30, (8, -3)
    dx, z = (S.SNOW_X, S.SNOW_Z) if a.snow else (0, 0)
    tag = ("before" if a.before else "mix" if a.mix else "after") + ("-snow" if a.snow else "") + ("-night" if a.night else "-day")
    os.makedirs(a.out, exist_ok=True)
    with Game(a.env, "flat_1024_left_3", a.port, night=a.night, drive="right", screensize="2560x1440",
              simuconf_extra=["show_names = 0"]) as g:
        c = S.Ctx(g, ox + dx, oy, z, flat_until)
        S.terraform(c, x0, x1, 18, flat_until)
        if a.snow:
            g.climate(c.ox + x0, c.oy - 20, c.ox + x1, c.oy - 2, "arctic", z=z)
            g.climate(c.ox + flat_until, c.oy - 1, c.ox + x1, c.oy - 1, "arctic", z=z)
        g.sq(f'return command_x(tool_add_city).work(player_x(1), coord3d({ox + dx + 150},{oy + 150},{z}))', player_nr=S.PUB)
        build(c, not a.before, a.mix)
        g.settle(70)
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
