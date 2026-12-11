"""MIT License。v0.9.0 で別置きの橋脚（#480 で外した物）を置いた保存データを作り、各版の zip で読んで、升の上の物を出して撮る。

使い方（リポジトリの直下から）:
  python -X utf8 docs/records/2026-12-12_v0100-check-screens/piers.py make <検証環境> <ポート>
  python -X utf8 docs/records/2026-12-12_v0100-check-screens/piers.py load <保存データを置いた環境の写し> <ポート> <v070 か ci>
zip の展開先は work/a08/<v070 か ci>/x/pak256（v070 には v0.9.0 の zip を置く）。保存データは work/a08/saves/v070_pier.sve。
"""
import os
import shutil
import sys
import time

sys.path.insert(0, "tools")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "2026-12-02_v070-check-screens"))
from game import Game  # noqa: E402
import common  # noqa: E402

# 線路の道・橋脚と高架: (橋脚, 高架, y)。x は 40〜58。3 本目と 4 本目は橋脚だけ
LINES = (("pak256_road_pier", "pak256_road_elev", 40), ("pak256_rail_pier", "pak256_rail_elev", 50),
         ("pak256_road_pier", None, 60), ("pak256_rail_pier", None, 66))
CROSS = ('local n=0; for (local y=36; y<=70; y++) for (local x=36; x<=62; x++) { '
         'local t=square_x(x,y).get_ground_tile(); if (t.find_object(mo_crossing)!=null) n++; } return n')


def report(g, tag):
    print(f"[{tag}] 物:", common.objects(g, 36, 36, 62, 70), flush=True)
    print(f"[{tag}] 踏切の升:", g.sq(CROSS), flush=True)
    g.sq("gui.set_zoom(3); gui.close_all_windows(); gui.jump(coord3d(52,52,0)); return 1")
    time.sleep(3)
    g.capture(f"work/a08/pier_{tag}.png")


def main():
    mode, env, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
    if mode == "make":
        work = "work/a08/mk_pier"
        with Game(env, "flat_512_left_v64", port, work=work, keep=True, drive="right",
                  simuconf_extra=["show_names = 0"], pak_dir="work/a08/v070/x/pak256") as g:
            for pier, elev, y in LINES:
                for way in (pier, elev):
                    if way:
                        r = g.sq(f'return command_x(tool_build_way).work(player_x(0), coord3d(40,{y},0), '
                                 f'coord3d(58,{y},0), "{way}")')
                        print("[build]", way, y, r, flush=True)
            g.settle(10)
            report(g, "made")
            print("[save]", g.sq('world.save_game("v070_pier"); return 1', timeout=90), flush=True)
            time.sleep(8)
        os.makedirs("work/a08/saves", exist_ok=True)
        shutil.copyfile(f"{work}/save/v070_pier.sve", "work/a08/saves/v070_pier.sve")
    else:
        side = sys.argv[4]
        work = f"work/a08/load_{side}_pier"
        with Game(env, "v070_pier", port, work=work, keep=True, rewrite_roads=False, simuconf_extra=["show_names = 0"],
                  extra_args=["-log", "-debug", "3"], pak_dir=f"work/a08/{side}/x/pak256") as g:
            g.capture(f"work/a08/pier_{side}_first.png")
            report(g, side)
        shutil.copyfile(f"{work}/simu.log", f"work/a08/load_{side}_pier.log")
    if g.left_over:
        sys.exit(1)
    print("done", flush=True)


if __name__ == "__main__":
    main()
