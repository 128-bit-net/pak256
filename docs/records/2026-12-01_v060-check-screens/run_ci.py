"""今の配布の zip の中身だけで、右側通行にして場面を置き、車両・街の車・歩行者・煙を走らせて撮る。MIT License。

使い方（リポジトリの直下から）:
  python -X utf8 docs/records/2026-12-01_v060-check-screens/run_ci.py <検証環境> <ポート> <land か ship>
画像は work/a06/ci_<land か ship>_*.png。音は読み込むだけで鳴らさない（sound="load"）。
"""
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: E402,F401,F403
import scenes  # noqa: E402

env, port, kind = sys.argv[1], int(sys.argv[2]), sys.argv[3]
tag = f"ci_{kind}"
work = f"{V}/{tag}"


def find(g, kind_const, x0, y0, x1, y1):
    code = (f'local s=""; for (local y={y0}; y<={y1}; y++) for (local x={x0}; x<={x1}; x++) {{ '
            f'local t=square_x(x,y).get_ground_tile(); if (t.find_object({kind_const})!=null) s+=x+","+y+" "; }} return s')
    return [tuple(int(v) for v in p.split(",")) for p in g.sq(code, timeout=60).split()]


def catch(g, label, kind_const, box, tries=40):
    """kind_const の物を box の中に探して、見つけたらすぐ撮る。"""
    for _ in range(tries):
        got = find(g, kind_const, *box)
        if got:
            x, y = got[len(got) // 2]
            shot(g, x, y, f"{V}/{tag}_{label}.png", wait=0.3)
            print(f"[{label}] {len(got)} タイル。撮った所 {x},{y}", flush=True)
            return True
        time.sleep(2)
    print(f"[{label}] 見つからない", flush=True)
    return False


def vehicle_shots(g):
    """編成ごとに、今いる所へ飛んで撮る（実時間の速さ）。"""
    for cid in sorted(convoys(g), key=int):
        for _ in range(20):  # 車庫の中・停車中なら、走り出すのを待つ
            name, pos, speed, depot, _g = convoys(g)[cid]
            if speed > 5 and not depot:
                break
            time.sleep(1)
        x, y, z = (int(v) for v in pos.split(","))
        shot(g, x, y, f"{V}/{tag}_v{cid}.png", z, wait=0.2)
        print(f"[vehicle {cid}] {name} {pos} 速さ {speed}", flush=True)


with Game(env, "flat_512_left_v64", port, work=work, keep=True, sound="load", extra_args=DEBUG,
          simuconf_extra=["show_names = 0"], **pak("ci")) as g:
    set_right_hand(g, tag)
    if kind == "land":
        scenes.land(g, catenary=1)
        for i, name in enumerate(["pak256_citycar_sedan", "pak256_citycar_small", "pak256_citycar_large"]):
            code = f'local e=command_x(tool_add_citycar).work(player_x(1), tile_x({72 + 3 * i},60,0), "{name}"); return e==null ? "ok" : e'
            print("[citycar]", name, g.sq(code, player_nr=1), flush=True)
        shot(g, 75, 60, f"{V}/{tag}_citycar_added.png", wait=0.3)
    else:
        scenes.ship(g)
    g.settle(30)
    poll(g, 12)
    vehicle_shots(g)
    if kind == "land":
        catch(g, "citycar", "mo_city_car", (50, 54, 130, 66))
        catch(g, "pedestrian", "mo_pedestrian", (50, 54, 130, 66))
        print("[citycar tiles]", len(find(g, "mo_city_car", 30, 40, 180, 380)), flush=True)
        for i in range(3):  # 発電所の煙突の煙
            shot(g, 139, 58, f"{V}/{tag}_smoke_plant{i}.png", wait=2.0)
        rail = [cid for cid, v in convoys(g).items() if "気動車" in v[0]]
        for i in range(3):  # 気動車の煙
            name, pos, speed, depot, _g = convoys(g)[sorted(rail, key=int)[0]]
            x, y, z = (int(v) for v in pos.split(","))
            shot(g, x, y, f"{V}/{tag}_smoke_rail{i}.png", z, wait=0.2)
            time.sleep(3)
        shot(g, 65, 150, f"{V}/{tag}_tram_stop.png")
        shot(g, 54, 200, f"{V}/{tag}_signal.png")
        shot(g, 66, 200, f"{V}/{tag}_signal2.png")
    else:
        for i in range(4):  # 船の煙
            name, pos, speed, depot, _g = convoys(g)["1" if i % 2 == 0 else "3"]
            x, y, z = (int(v) for v in pos.split(","))
            shot(g, x, y, f"{V}/{tag}_smoke_ship{i}.png", z, wait=0.2)
            time.sleep(4)
        shot(g, 50, 86, f"{V}/{tag}_harbor.png", -1)
    window_shot(g, 15, f"{V}/{tag}_convoys.png")
    window_shot(g, 5, f"{V}/{tag}_finances.png")
    print("[settings]", g.sq(SETTINGS), flush=True)
    read_setting(g, tag + "_end")
os.makedirs(f"{V}/logs", exist_ok=True)
shutil.copyfile(f"{work}/simu.log", f"{V}/logs/{tag}.log")
if g.left_over:
    sys.exit(1)
print("done", tag, flush=True)
