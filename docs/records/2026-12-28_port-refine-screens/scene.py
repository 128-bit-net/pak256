"""#1448 港の部品（護岸・クレーン・荷さばき場）をそろえて見る場面。前からある岸壁・倉庫と、街の道・建物を隣に置く。MIT License。

先に `python -X utf8 tools/build.py` で pak を組む。リポジトリの直下で流す。

    python -X utf8 docs/records/2026-12-28_port-refine-screens/scene.py <検証環境> <ポート> [--snow] [--night] [--out work/port-refine] [--tag after]

#1391 の場面（records/2026-12-28_port-yard-screens/scene.py）の港に、荷役クレーン 2 種と、左に護岸（縁石・柵・舗装・角）と街の建物を足す。
座標は原点からの相対。x は画面の右下、y は画面の左下。海は y>=-1（手前）、陸は奥。
"""
import argparse
import importlib.util
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


R = os.path.join("docs", "records")
S = load("scene", os.path.join(R, "2026-12-27_port-survey-screens", "scene.py"))
sys.modules["scene"] = S
Y = load("yard_scene", os.path.join(R, "2026-12-28_port-yard-screens", "scene.py"))

FENCE, CURB, PAVING = "pak256_seawall_fence", "pak256_seawall_curb", "pak256_seawall_paving"
# 護岸の列（x -13..-2、岸壁の左）。名前,向き。向き 0 = 水が南
SHORE = {x: (f"{FENCE},0" if x <= -8 else f"{CURB},0") for x in range(-13, -1)}
SHORE[-13] = "pak256_seawall_fence_corner,3"   # 西と南が水（西の辺は芝の上の角になる。向きを見る）
HOUSES = ["pak256_shop", "pak256_house_small", "pak256_store", "pak256_house_wide", "pak256_shop_convenience",
          "pak256_house_garage", "pak256_store_terrace", "pak256_house_dormer"]
VIEWS = {"shore": (-7, -3), "yard": (2, -3), "right": (11, -3), "wide": (0, -3)}


def build(c):
    Y.FRONT[2] = "pak256_cargo_yard_crane"
    Y.QUAYS[6] = "pak256_quay_crane"
    Y.build(c, True, False)
    # 停留所の隣にしか置けないので、岸壁の側（右）から順に置く。護岸の後ろ 2 列は舗装を広く続ける（左は散歩道、右は荷さばき場）
    for x in range(-2, -14, -1):
        c.stop(x, -2, SHORE[x])
        for y in (-3, -4):
            c.stop(x, y, PAVING if x <= -8 else "pak256_cargo_yard")
    # 街の道と建物（護岸と荷さばき場の後ろ）
    c.street(-15, -5, -8, -5)
    for i, x in enumerate(range(-15, -2)):
        if x >= -7:
            c.house(x, -7, HOUSES[i % len(HOUSES)])
        else:
            c.house(x, -6, HOUSES[i % len(HOUSES)])
            c.house(x, -7, HOUSES[(i + 3) % len(HOUSES)])
    for y in (-2, -3, -4):
        c.tree(-15, y)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("port", type=int)
    ap.add_argument("--snow", action="store_true")
    ap.add_argument("--night", action="store_true")
    ap.add_argument("--out", default="work/port-refine")
    ap.add_argument("--tag", default="before")
    ap.add_argument("--views", default="shore:3,yard:3,right:3,wide:6")
    a = ap.parse_args()
    ox, oy, flat_until, x0, x1 = 250, 130, 14, -22, 30
    dx, z = (S.SNOW_X, S.SNOW_Z) if a.snow else (0, 0)
    tag = a.tag + ("-snow" if a.snow else "") + ("-night" if a.night else "-day")
    os.makedirs(a.out, exist_ok=True)
    with Game(a.env, "flat_1024_left_3", a.port, night=a.night, drive="right", screensize="2560x1440",
              simuconf_extra=["show_names = 0"]) as g:
        c = S.Ctx(g, ox + dx, oy, z, flat_until)
        S.terraform(c, x0, x1, 18, flat_until)
        if a.snow:
            g.climate(c.ox + x0, c.oy - 20, c.ox + x1, c.oy - 2, "arctic", z=z)
            g.climate(c.ox + flat_until, c.oy - 1, c.ox + x1, c.oy - 1, "arctic", z=z)
        g.sq(f'return command_x(tool_add_city).work(player_x(1), coord3d({ox + dx + 150},{oy + 150},{z}))', player_nr=S.PUB)
        build(c)
        g.settle(70)
        g.wait_month(0 if a.snow else 6)
        time.sleep(8)
        print("\n".join(c.log))
        if a.night:
            g.pause_at_night(c.ox + VIEWS["yard"][0], c.oy + VIEWS["yard"][1])
        for view in a.views.split(","):
            label, zoom = view.split(":")
            x, y = VIEWS[label]
            g.capture_at(os.path.join(a.out, f"{tag}-{label}.png"), c.ox + x, c.oy + y, int(zoom))


if __name__ == "__main__":
    main()
