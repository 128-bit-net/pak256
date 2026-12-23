"""#1048: ship-sea.png の「桟橋と旅客船」の撮影。MIT License。

../2026-11-27_spec-ship-air-screens/shoot.py の ship と同じ場面で、カメラを桟橋に固定して撮り続け、
旅客船が桟橋の近くにいるコマを選ぶ。貨物船は同じ桟橋で荷を積んで重なるので、走らせない。
リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-24_site-screens/sea_shoot.py <検証環境> <ポート> <出力フォルダ>
"""
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(out, exist_ok=True)

with Game(env, "flat_512_left_v64", port, work=out + "/_w", simuconf_extra=["show_names = 0"]) as g:
    with open("tools/vehicle_check/ship.nut", encoding="utf-8") as f:
        nut = f.read()
    cargo = "start(55, 94, -1, cargo,"
    assert cargo in nut
    print(g.sq("\n".join(x for x in nut.splitlines() if not x.startswith(cargo)), timeout=120), flush=True)
    g.settle(25)
    g.sq("gui.set_zoom(3); gui.close_all_windows(); gui.jump(coord3d(49,82,-1)); debug.set_game_speed(2); return 1")
    for i in range(150):
        time.sleep(1.0)
        rows = g.sq('local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); s+=p.x+" "+p.y+";"; } return s')
        ferry = tuple(int(v) for v in rows.split(";")[0].split())
        if ferry[0] == 49 and ferry[1] <= 83:
            g.capture(f"{out}/sea_{i:03d}_{ferry[1]}.png")
            print(i, ferry, flush=True)
