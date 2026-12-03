"""配布の zip の中身だけで、右側通行で場面を置き、走らせて保存する。MIT License。

使い方（リポジトリの直下から）:
  python -X utf8 docs/records/2026-12-03_v080-check-screens/make_save.py <検証環境> <ポート> <land か ship か freight> [v070 か ci（既定 v070）]
land・ship の場面は v0.7.0 の記録の scenes.py。freight は貨物の線路（freight_run.py の lines の置き方）と木材の道路（wood_run.py）。
展開先は work/a08/<v070 か ci>/x/pak256（docs/records/2026-11-26_v040-check-screens/prep_zips.py）。保存データは work/a08/saves/。
"""
import os
import shutil
import sys
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "2026-12-02_v070-check-screens"))
sys.path.insert(0, "tools")
sys.path.insert(0, "tools/vehicle_check")
from game import Game  # noqa: E402
import freight_run as fr  # noqa: E402
import wood_run as wr  # noqa: E402
import convoy_stats  # noqa: E402
import scenes  # noqa: E402


def freight(g):
    """貨物の駅・機関車と貨車（線路）と、トラックの荷役所・長物用と混載用のトラック（道路）。"""
    info = [((n, x0, y, c, load), fr.place_line(g, n, x0, y)) for n, x0, y, _s, _d, c, load in fr.LINES]
    placed, code = {}, ['local pl = player_x(0); local s = "";']
    for _n, x0, y, src, dst, *_ in fr.LINES:
        for (fname, size), sx in ((src, x0 + 5), (dst, x0 + 35)):
            fy = y - 4 if size == 3 else y - 3
            placed[fname] = (sx, fy)
            code.append(f's += command_x(tool_build_factory).work(pl, {fr.at(sx, fy)}, "0050,{fname}") + " ";')
    print("factories:", g.sq(" ".join(code), timeout=90), flush=True)
    for a, b in (("pak256_coal_mine", "pak256_coal_kraftwerk"), ("pak256_forest_plantation", "pak256_sawmill")):
        print("link", a, g.sq(f'return command_x(tool_link_factory).work(player_x(0), {fr.at(*placed[a])}, {fr.at(*placed[b])}, "")'))
    g.settle(40)
    for (_n, _x0, y, consist, load), (a, b, dx) in info:
        print("train:", g.sq(fr.build_consist(f"depot_x({dx}, {y + 1}, 0)", consist, [(a + 1, y, load), (b + 1, y, 0)]), timeout=60))
    ox = 170
    args = types.SimpleNamespace(table_production=False, wait_full=False)
    fact, roads, stops = wr.layout("spur")
    wr.place(g, args, ox, fact, roads, stops)
    g.settle(40)
    wr.trucks(g, args, ox, fact)


def main():
    env, port, kind = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    side = sys.argv[4] if len(sys.argv) > 4 else "v070"
    name, work = f"{side}_{kind}", f"work/a08/mk_{side}_{kind}"
    with Game(env, "flat_512_left_v64", port, work=work, keep=True, drive="right", simuconf_extra=["show_names = 0"],
              pak_dir=f"work/a08/{side}/x/pak256") as g:
        if kind == "land":
            scenes.land(g, catenary=1)
        elif kind == "ship":
            scenes.ship(g)
        else:
            freight(g)
        g.settle(30)
        g.sq("debug.set_game_speed(16); return 1")
        for _ in range(12):
            time.sleep(15)
            print(convoy_stats.show(g), flush=True)
        g.sq("debug.set_game_speed(1); return 1")
        print("[loading]", g.sq('local s=""; foreach (c in world.get_convoy_list()) s += c.id+":"+c.get_loading_level()+" "; return s'))
        print("[save]", g.sq(f'world.save_game("{name}"); return 1', timeout=90), flush=True)
        time.sleep(8)
    os.makedirs("work/a08/saves", exist_ok=True)
    shutil.copyfile(f"{work}/save/{name}.sve", f"work/a08/saves/{name}.sve")
    if g.left_over:
        sys.exit(1)
    print("done", name, flush=True)


if __name__ == "__main__":
    main()
