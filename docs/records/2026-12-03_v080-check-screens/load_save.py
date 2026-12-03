"""v0.7.0 の保存データを、v0.7.0 の zip と今の zip で読み、値を出してから走らせる。MIT License。

使い方（リポジトリの直下から）:
  python -X utf8 docs/records/2026-12-03_v080-check-screens/load_save.py <保存データを置いた環境の写し> <ポート> <v070 か ci> <land か ship か freight>
出力は work/a08/load_<v070 か ci>_<場面>.json（読み込んだ直後の値）と .log（本体の警告）。道路名の書き換えは止める（遊ぶ人の読み込みと同じ）。
"""
import json
import os
import shutil
import sys
import time

sys.path.insert(0, "tools")
sys.path.insert(0, "tools/vehicle_check")
from game import Game  # noqa: E402
import convoy_stats  # noqa: E402

MAINT = 'return player_x(0).get_current_maintenance() + " " + player_x(1).get_current_maintenance()'
SIGNALS = ('local n=0; for (local y=40; y<=380; y++) for (local x=30; x<=220; x++) { '
           'local t=square_x(x,y).get_ground_tile(); if (t.find_object(mo_signal)!=null) n++; } return n')
# 停留所: 最初の升の位置と建物、容量（旅客・郵便・貨物）
HALTS = ('local s=""; foreach (h in halt_list_x()) { local t=h.get_tile_list()[0]; local b=t.find_object(mo_building); '
         's += t.x+","+t.y+"|"+(b==null?"-":b.get_desc().get_name())+"|"+h.get_tile_list().len()+"|"'
         '+h.get_capacity(good_desc_x.passenger)+"|"+h.get_capacity(good_desc_x.mail)+"|"+h.get_capacity(good_desc_x("Kohle"))+";"; } return s')
# 編成ごとの車両の定義の値（名前:定員:最高速度:走る費用）
VEHICLES = ('local s=""; foreach (c in world.get_convoy_list()) { s += c.id+"="; foreach (d in c.get_vehicles()) '
            's += d.get_name()+":"+d.get_capacity()+":"+d.get_topspeed()+":"+d.get_running_cost()+","; s += ";"; } return s')
LOAD = 'local s=""; foreach (c in world.get_convoy_list()) s += c.id+":"+c.get_loading_level()+" "; return s'
POS = 'local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); s += c.id+"="+p.x+","+p.y+";"; } return s'


def main():
    env, port, side, kind = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
    tag = f"load_{side}_{kind}"
    work = f"work/a08/{tag}"
    with Game(env, f"v070_{kind}", port, work=work, keep=True, rewrite_roads=False, simuconf_extra=["show_names = 0"],
              extra_args=["-log", "-debug", "3"], pak_dir=f"work/a08/{side}/x/pak256") as g:
        g.capture(f"work/a08/{tag}_first.png")
        data = {
            "drive_left": g.sq("return settings.get_drive_on_left()"),
            "maintenance": g.sq(MAINT),
            "signals": g.sq(SIGNALS, timeout=90),
            "halts": sorted(filter(None, g.sq(HALTS, timeout=90).split(";"))),
            "vehicles": sorted(filter(None, g.sq(VEHICLES).split(";"))),
            "loading": g.sq(LOAD),
        }
        print(json.dumps(data, ensure_ascii=False, indent=1), flush=True)
        seen, goods = {}, {}
        g.sq("debug.set_game_speed(16); return 1")
        for _ in range(18):
            time.sleep(10)
            for row in filter(None, g.sq(POS).split(";")):
                cid, pos = row.split("=")
                seen.setdefault(cid, set()).add(pos)
            show = convoy_stats.show(g)
            print(show, flush=True)
        g.sq("debug.set_game_speed(1); return 1")
        data["positions"] = {k: len(v) for k, v in sorted(seen.items())}
        data["end"] = convoy_stats.show(g)
        data["end_loading"] = g.sq(LOAD)
        data["end_maintenance"] = g.sq(MAINT)
        print("[positions]", data["positions"])
        g.capture(f"work/a08/{tag}_end.png")
    with open(f"work/a08/{tag}.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    shutil.copyfile(f"{work}/simu.log", f"work/a08/{tag}.log")
    if g.left_over:
        sys.exit(1)
    print("done", tag, flush=True)


if __name__ == "__main__":
    main()
