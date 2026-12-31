"""食品工場の煙（向き 0〜3。昼・雪・夜）と雪の畑を撮る（#1608）。MIT License。

    python -X utf8 docs/records/2026-12-31_food-chain-balance/shots.py --env <検証環境> --port 47842 --out work/1608/shots [--night]

農場と食品工場の間に停留所を 1 つ置く（両方が範囲に入るので、穀物が車両なしで工場に届き、工場が動いて煙を出す）。
--night は別の起動で、同じ場面を撮る（雪の側は、夜でも撮る）。
"""
import argparse
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from game import Game  # noqa: E402

FARM, FACTORY = "pak256_grain_farm", "pak256_food_factory"
SHOP = "pak256_food_store_1900"
ROAD, STOP = "pak256_road_concrete", "pak256_truck_stop_brick"
Y = 60
# (名前, x の始まり, 高さ z)。雪は降雪の台地（x が 512 以上・高さ 8）
SIDES = (("summer", 40, 0), ("snow", 532, 8))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", required=True)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--night", action="store_true")
    ap.add_argument("--pak", help="build/pak の代わりに使う pak のフォルダ")
    args = ap.parse_args()
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    tag = "night" if args.night else "day"
    with Game(args.env, "flat_1024_left_3", args.port, start_year=1900, drive="right", night=args.night,
              simuconf_extra=["show_names = 0"], pak_dir=args.pak) as g:
        places = []
        for side, x0, z in SIDES:
            for rot in range(4):
                x, y = x0, Y + rot * 18
                code = ['local pl = player_x(0); local s = "";',
                        f's += command_x(tool_build_way).work(pl, coord3d({x - 2},{y + 2},{z}), coord3d({x + 6},{y + 2},{z}), "{ROAD}") + " ";',
                        f's += command_x(tool_build_station).work(pl, coord3d({x + 1},{y + 2},{z}), "{STOP}") + " ";',
                        # 農場の畑は近くの空き地を取るので、工場を先に置く
                        f's += command_x(tool_build_factory).work(pl, coord3d({x},{y + 3},{z}), "0{rot}800,{FACTORY}") + " ";',
                        f's += command_x(tool_build_factory).work(pl, coord3d({x},{y},{z}), "00999,{FARM}") + " ";',
                        f's += command_x(tool_link_factory).work(pl, coord3d({x},{y},{z}), coord3d({x},{y + 3},{z}), "") + " ";',
                        # 店も停留所の範囲に置いて加工食品を受けさせる（置かないと倉庫が満ちて、工場が止まり煙が出ない）
                        f's += command_x(tool_build_way).work(pl, coord3d({x - 2},{y + 6},{z}), coord3d({x + 6},{y + 6},{z}), "{ROAD}") + " ";',
                        f's += command_x(tool_build_station).work(pl, coord3d({x + 1},{y + 6},{z}), "{STOP}") + " ";',
                        f's += command_x(tool_build_factory).work(pl, coord3d({x + 0},{y + 7},{z}), "00999,{SHOP}") + " ";',
                        f's += command_x(tool_link_factory).work(pl, coord3d({x},{y + 3},{z}), coord3d({x + 0},{y + 7},{z}), "") + " ";',
                        f's += command_x(tool_build_factory).work(pl, coord3d({x + 3},{y + 7},{z}), "00999,{SHOP}") + " ";',
                        f's += command_x(tool_link_factory).work(pl, coord3d({x},{y + 3},{z}), coord3d({x + 3},{y + 7},{z}), "") + " ";',
                        'return s']
                print(side, rot, g.sq(" ".join(code), timeout=90), flush=True)
                places.append((side, rot, x, y, z))
        g.settle(40)
        g.sq("debug.set_game_speed(16); return 1")
        time.sleep(60)
        g.sq("debug.set_game_speed(1); return 1")
        for side, rot, x, y, z in places:
            print(side, rot, "生産/在庫", g.sq(f'local f = factory_x({x}, {y + 3}); local s = ""; '
                  'foreach (k, o in f.output) s += o.get_produced()[0] + "/" + o.get_storage()[0]; return s'), flush=True)
        for side, rot, x, y, z in places:
            # 煙は昇って消えるので、3 回撮る
            for k in range(3):
                g.sq("debug.set_game_speed(1); return 1")
                time.sleep(2.0)
                g.capture_at(os.path.join(out, f"{tag}_{side}_{rot}_{k}.png"), x + 1, y + 3)
        g.sq("debug.set_game_speed(1); return 1")


if __name__ == "__main__":
    main()
