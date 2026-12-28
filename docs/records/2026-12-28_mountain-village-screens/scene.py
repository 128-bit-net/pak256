"""#1465 山あいの村と小さい駅の場面を、今の物だけで建てて撮る台本。MIT License。

部品を足した後に、同じ構図で撮り直すのに使う。先に `python -X utf8 tools/build.py` で pak を組む。
リポジトリの直下で流す。

    python -X utf8 docs/records/2026-12-28_mountain-village-screens/scene.py <検証環境> <ポート> [--out work/1465/shots]

座標は原点からの相対。x は画面の右下、y は画面の左下へ増える（x+y が小さいほど奥）。
"""
import argparse
import os
import random
import sys

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

OX, OY = 200, 200
PUB = 1
VIEWS = (("near", 3, 5, 3), ("trestle", 3, 21, 1), ("all", 6, 7, -1))


class Ctx:
    def __init__(self, g):
        self.g, self.log = g, []

    def run(self, label, code, pl=0):
        try:
            out = self.g.sq(code, player_nr=pl, timeout=120)
        except RuntimeError as e:
            out = f"ERR {e}"
        if out != "ok":
            self.log.append(f"{label}: {out}")

    def do(self, label, expr, pl=0):
        self.run(label, f"local e = {expr}; return e == null ? \"ok\" : (\"\" + e)", pl)

    def at(self, x, y):
        return f"square_x({OX + x},{OY + y}).get_ground_tile()"

    def flat(self, x, y):
        return f"coord3d({OX + x},{OY + y},0)"

    def way(self, x1, y1, x2, y2, name, pl=0):
        self.do(f"way {name} {x1},{y1}-{x2},{y2}",
                f'command_x.build_way(player_x({pl}), {self.at(x1, y1)}, {self.at(x2, y2)}, way_desc_x("{name}"), true)', pl)

    def house(self, x, y, name, rot="A"):
        self.do(f"house {name} {x},{y}",
                f'command_x(tool_build_house).work(player_x({PUB}), {self.at(x, y)}, "1{rot}{name}")', PUB)

    def tree(self, x, y, name):
        self.do(f"tree {x},{y}", f'command_x(tool_plant_tree).work(player_x({PUB}), {self.at(x, y)}, "11,{name}")', PUB)


def terrain(c):
    """奥と左右に尾根を作る。同じ線の点を 1 回ずつ上げると 1 段ずつ高くなる。"""
    ups = []
    for k, y in ((1, -9), (2, -12), (3, -15)):
        ups += [(x, y, 1) for x in range(-18, 38)]
    ups += [(x, -15, 1) for x in (-12, -11, -10, 4, 5, 6, 7, 22, 23, 24, 25)]
    ups += [(x, y, 1) for x in range(-18, -13) for y in range(-7, 16)]
    ups += [(x, y, 1) for x in range(32, 37) for y in range(-7, 14)]
    # 谷を挟む 2 段の台（橋の下に川を通す）
    ups += [(x, y, 1) for x in (15, 16, 17, 18, 19, 24, 25, 26, 27, 28) for y in (0, 1)]
    ups += [(x, y, 1) for x in (16, 17, 18, 25, 26, 27) for y in (0, 1)]
    body = "local r = command_x(tool_raise_land); local pl = player_x(1);\n"
    for x, y, n in ups:
        body += (f"for (local i = 0; i < {n}; i++) r.work(pl, coord3d({OX + x},{OY + y},"
                 f"square_x({OX + x},{OY + y}).get_ground_tile().z));\n")
    c.run("地形", body + 'return "ok"', PUB)


def build(c):
    terrain(c)
    # 線路と谷を渡るトレッスル橋
    c.way(-12, 0, 18, 0, "pak256_rail")
    c.way(24, 0, 34, 0, "pak256_rail")
    c.do("橋", f'command_x.build_bridge(player_x(0), {c.at(18, 0)}, {c.at(24, 0)}, bridge_desc_x("pak256_rail_bridge_trestle"))')
    # 川（谷を奥から手前へ）。橋を架けた後に流す
    c.way(21, -6, 21, 14, "pak256_river_10", PUB)
    # 小さい駅: 上屋の無いホーム 2 升と、小さい駅舎
    for x in (3, 4):
        c.do(f"停留所 {x}", f'command_x(tool_build_station).work(player_x(0), {c.flat(x, 0)}, "pak256_train_station_open")')
    c.do("駅舎", f'command_x(tool_build_station).work(player_x(0), {c.flat(3, 1)}, "pak256_station_house_small")')
    # 道: 村の通り（土）、山へ上がる道、駅への道
    c.way(-9, 4, 16, 4, "pak256_road_dirt")
    c.way(3, 2, 3, 4, "pak256_road_dirt")
    c.way(-3, -5, -3, 4, "pak256_road_dirt")
    c.way(7, 4, 7, 12, "pak256_road_dirt")
    # 街（住宅を置くため。村から離れた所に作る）
    c.do("街", f'command_x(tool_add_city).work(player_x({PUB}), coord3d({OX - 30},{OY + 40},0))', PUB)
    houses = ["pak256_house_small", "pak256_house_bungalow", "pak256_house_dormer", "pak256_house_wide", "pak256_house_split_roof"]
    spots = [(-7, 3), (-6, 5), (-5, 3), (-1, 3), (0, 5), (1, 3), (5, 5), (6, 3), (9, 3), (10, 5), (12, 3), (13, 5),
             (-1, -2), (1, -3), (7, -2), (8, -4), (8, 7), (6, 8), (8, 10), (-2, -4)]
    for i, (x, y) in enumerate(spots):
        c.house(x, y, "pak256_shop" if (x, y) == (5, 5) else houses[(i * 3) % len(houses)])
    # 車庫と列車
    c.do("車庫", f'command_x(tool_build_depot).work(player_x(0), {c.flat(-12, 0)}, "pak256_rail_depot")')
    trees(c)


def trees(c):
    rnd = random.Random(1465)
    kinds = ["pak256_cedar", "pak256_cedar", "pak256_pine", "pak256_zelkova", "pak256_birch"]
    used = set()
    # 奥の山: 固まりを多めに
    for cx, cy, n in ((-10, -11, 22), (-2, -12, 24), (6, -11, 22), (14, -12, 24), (22, -11, 22), (30, -11, 20),
                      (-15, -4, 16), (-15, 5, 16), (34, -3, 14), (34, 6, 14), (-6, -7, 6), (15, -5, 8),
                      (28, 6, 8), (14, 9, 6), (-11, 9, 7)):
        for _ in range(n):
            x, y = cx + rnd.randint(-2, 2), cy + rnd.randint(-2, 2)
            if (x, y) in used or y in (0, 1, 4) or x == 21:
                continue
            used.add((x, y))
            for _ in range(3):
                c.tree(x, y, rnd.choice(kinds))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("port", type=int)
    ap.add_argument("--out", default="work/1465/shots")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    with Game(a.env, "flat_1024_left_3", a.port, drive="right", screensize="2560x1440",
              simuconf_extra=["show_names = 0"], step_year=True) as g:
        c = Ctx(g)
        build(c)
        g.step_years(6, timeout=300)
        g.wait_month(6)
        g.settle(15)
        print("\n".join(c.log))
        for label, zoom, x, y in VIEWS:
            g.capture_at(os.path.join(a.out, f"{label}.png"), OX + x, OY + y, zoom)


if __name__ == "__main__":
    main()
