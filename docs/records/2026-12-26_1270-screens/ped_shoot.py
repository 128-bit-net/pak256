"""#1270: pedestrians 用。#914 の shoot.py の road の場面で、歩行者がいちばん集まる所を何枚も撮る。MIT License。

リポジトリの直下で: python -X utf8 docs/records/2026-12-26_1270-screens/ped_shoot.py <検証環境> <ポート> <出力フォルダ>
"""
import sys
import time

sys.argv = sys.argv[:4] + ["road"]
src = open("docs/records/2026-12-22_spec-screens/shoot.py", encoding="utf-8").read()
head, tail = src.split("with Game(")
ns = {"__name__": "shoot"}
exec(head, ns)


def scene(g):
    g.sq("foreach (c in city_list_x()) c.change_size(500); return 1")
    ns["nut"](g, "tools/vehicle_check/road_stop_bus.nut")
    g.sq("foreach (c in city_list_x()) c.change_size(500); return 1")
    g.settle(20)
    scan = ('local s=""; for(local x=45;x<=115;x++) for(local y=45;y<=75;y++){ local t=square_x(x,y).get_ground_tile(); '
            'if (t.find_object(mo_pedestrian)) s+=x+","+y+" "; } return s')
    got = 0
    for i in range(300):
        tiles = [tuple(map(int, p.split(","))) for p in g.sq(scan).split()]
        near = lambda c: [t for t in tiles if abs(t[0] - c[0]) <= 2 and abs(t[1] - c[1]) <= 2]
        best = max(tiles, key=lambda c: len(near(c)), default=None)
        if best and len(near(best)) >= 3:
            n = near(best)
            ns["shot"](g, f"ped_{got:02d}", round(sum(t[0] for t in n) / len(n)), round(sum(t[1] for t in n) / len(n)))
            got += 1
            if got >= 40:
                break
        time.sleep(1.0)
    print("peds", got, flush=True)


ns["GROUPS_EXTRA"] = scene
assert "GROUPS[group](g)" in tail
exec("with Game(" + tail.replace("GROUPS[group](g)", "GROUPS_EXTRA(g)"), ns)
