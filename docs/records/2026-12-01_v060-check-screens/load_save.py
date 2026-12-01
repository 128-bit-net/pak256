"""v0.5.0 の zip で作った保存データを読み、地図の物の一覧・停留所・編成・設定を出して走らせる。MIT License。

道路名の書き換えは止め（遊ぶ人の読み込みと同じ）、本体の警告を残す。
使い方（リポジトリの直下から）:
  python -X utf8 docs/records/2026-12-01_v060-check-screens/load_save.py <保存データを置いた環境の写し> <ポート> <v050 か ci> <land か ship>
land を ci で読むときは、止まった路面電車の軌道と車庫の前に架線（ami_tram_catenary）を張って、走り出すかも見る。
"""
import json
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: E402,F401,F403
import scenes  # noqa: E402

env, port, side, kind = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
tag = f"load_{side}_{kind}"
work = f"{V}/{tag}"
REGION = (30, 40, 180, 380) if kind == "land" else (30, 55, 130, 115)
SPOTS = {"land": [("bus", 61, 60, 0), ("truck", 119, 60, 0), ("rail", 93, 110, 0), ("tram_stop", 65, 150, 0),
                  ("tram_own", 96, 159, 0), ("signal", 54, 200, 0), ("monorail", 47, 240, 0), ("air", 68, 363, 0)],
         "ship": [("ship", 50, 86, -1), ("canal", 85, 104, 0)]}[kind]

# 架線: tram.nut の軌道を敷いた区間と車庫の前（tram.nut の CATENARY=1 と同じ区間）
OX, OY = scenes.TRAM["OX"], scenes.TRAM["OY"]
SEGMENTS = [((OX, OY), (OX + 16, OY)), ((OX + 16, OY), (OX + 16, OY + 8)), ((OX + 16, OY + 8), (OX + 16, OY + 14)),
            ((OX + 16, OY + 14), (OX + 36, OY + 14)), ((OX + 36, OY + 14), (OX + 36, OY + 8)), ((OX - 3, OY), (OX, OY))]

with Game(env, f"v050_{kind}", port, work=work, keep=True, rewrite_roads=False, sound="load", extra_args=DEBUG,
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
    if kind == "land" and side == "ci":
        for i, ((x1, y1), (x2, y2)) in enumerate(SEGMENTS):
            code = (f'local e=command_x.build_wayobj(player_x(0), coord3d({x1},{y1},0), coord3d({x2},{y2},0), '
                    'wayobj_desc_x("ami_tram_catenary")); return e==null ? "ok" : e')
            print("[catenary]", i, g.sq(code), flush=True)
        poll(g, 8)
        shot(g, 65, 150, f"{V}/{tag}_after_catenary.png")
        window_shot(g, 15, f"{V}/{tag}_convoys_after.png")
    time.sleep(2)
os.makedirs(f"{V}/logs", exist_ok=True)
shutil.copyfile(f"{work}/simu.log", f"{V}/logs/{tag}.log")
if g.left_over:
    sys.exit(1)
print("done", tag, flush=True)
