"""軌間の違う 2 編成が、重ねたタイルで互いに止め合うかの確かめ（#360）。MIT License。

check.py が書いた gauge360.sve を読み、重ねた区間の 66..68（y = 240）に線路の駅を置いて、気動車をそこで満載待ち（来ない旅客を待つ）にする。
気動車が駅にいる間に、試しの狭軌の車両が同じタイルを通るかを見る。

使い方: python -X utf8 docs/records/2026-12-04_gauge-screens/check_block.py <検証環境> <pak256> work/360trial/trial.pak work/360 --port <ポート>
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from game import Game  # noqa: E402

SETUP = r"""
local pl = player_x(0);
local s = "";
foreach (x in [66,67,68]) { local r = command_x(tool_build_station).work(pl, coord3d(x,240,0), "pak256_train_station"); if (r != null) s += "駅" + x + r; }
local c = convoy_x(1);
c.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(coord3d(67,240,0), 100, 0), schedule_entry_x(coord3d(81,240,0), 0, 0)]));
return s + "ok";
"""
POLL = ('local s=""; foreach (id in [1,2]) { local c=convoy_x(id); local p=c.get_pos(); '
        's+=id+","+p.x+","+p.y+","+c.get_speed()+","+c.get_state()+";"; } return s')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("pak")
    ap.add_argument("trial")
    ap.add_argument("out")
    ap.add_argument("--port", type=int, required=True)
    a = ap.parse_args()
    env2 = os.path.join(ROOT, "work", "360env")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "docs", "records", "2026-11-26_v040-check-screens", "mkenv.py"),
                    a.env, os.path.join(a.out, "gauge360.sve"), env2], check=True)
    with Game(env2, "gauge360", a.port, pak_dir=a.pak, extra_paks=[a.trial], rewrite_roads=False, drive="right",
              simuconf_extra=["show_names = 0"]) as g, open(os.path.join(a.out, "block.tsv"), "w", encoding="utf-8") as f:
        print(g.sq(SETUP))
        g.sq("debug.set_game_speed(4); return 1")
        f.write("t\tid\tx\ty\tspeed\tstate\n")
        t0 = time.time()
        shot = False
        for _ in range(150):
            r = g.sq(POLL)
            t = time.time() - t0
            parts = [p.split(",") for p in r.strip(";").split(";")]
            for p in parts:
                f.write(f"{t:.1f}\t" + "\t".join(p) + "\n")
            a1, a2 = parts
            # 気動車が駅（66..68）にいて、狭軌の車両が 65..69 にいたら撮る
            if not shot and a1[2] == "240" and 66 <= int(a1[1]) <= 68 and a2[2] == "240" and 65 <= int(a2[1]) <= 69:
                g.sq("debug.set_game_speed(1); gui.close_all_windows(); gui.set_zoom(0); gui.jump(coord3d(67,240,0)); return 1")
                time.sleep(1)
                g.capture(os.path.join(a.out, "shot_block_2x.png"))
                g.sq("debug.set_game_speed(4); return 1")
                shot = True
            time.sleep(0.5)
    shutil.rmtree(env2, ignore_errors=True)


if __name__ == "__main__":
    main()
