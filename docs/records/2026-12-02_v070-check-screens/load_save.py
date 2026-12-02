"""v0.6.0 の zip で作った保存データを読み、地図の物の一覧・停留所・編成・設定を出して走らせる。MIT License。

道路名の書き換えは止め（遊ぶ人の読み込みと同じ）、本体の警告を残す。
使い方（リポジトリの直下から）:
  python -X utf8 docs/records/2026-12-02_v070-check-screens/load_save.py <保存データを置いた環境の写し> <ポート> <v060 か ci> <land か ship>
v0.6.0 の保存データは架線を張って作ってあるので、路面電車も走る。
"""
import json
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: E402,F401,F403

env, port, side, kind = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
tag = f"load_{side}_{kind}"
work = f"{V}/{tag}"
REGION = (30, 40, 180, 380) if kind == "land" else (30, 55, 130, 115)
SPOTS = {"land": [("bus", 61, 60, 0), ("truck", 119, 60, 0), ("rail", 93, 110, 0), ("tram_stop", 65, 150, 0),
                  ("tram_own", 96, 159, 0), ("signal", 54, 200, 0), ("monorail", 47, 240, 0), ("air", 68, 363, 0)],
         "ship": [("ship", 50, 86, -1), ("canal", 85, 104, 0)]}[kind]

with Game(env, f"v060_{kind}", port, work=work, keep=True, rewrite_roads=False, sound="load", extra_args=DEBUG,
          simuconf_extra=["show_names = 0"], **pak(side)) as g:
    g.capture(f"{V}/{tag}_first.png")  # 読み込んだ直後（足りない物の窓があれば映る）
    print("[settings]", g.sq(SETTINGS), flush=True)
    read_setting(g, tag)
    for cid, row in sorted(convoys(g).items()):
        print("  [t0]", cid, row, flush=True)
    print("[halts]", g.sq(HALTS), flush=True)
    objs = objects(g, *REGION)
    with open(f"{V}/{tag}_objects.json", "w", encoding="utf-8") as f:
        json.dump(objs, f, ensure_ascii=False, indent=1)
    print("[objects]", len(objs), "種類,", sum(objs.values()), "個", flush=True)
    for name, x, y, z in SPOTS:
        shot(g, x, y, f"{V}/{tag}_{name}.png", z)
    poll(g, 12)
    window_shot(g, 15, f"{V}/{tag}_convoys.png")
    time.sleep(2)
os.makedirs(f"{V}/logs", exist_ok=True)
shutil.copyfile(f"{work}/simu.log", f"{V}/logs/{tag}.log")
if g.left_over:
    sys.exit(1)
print("done", tag, flush=True)
