"""自前の線路・モノレールの東の口に、列車がかかって止まる場面を温暖と雪で撮る（#421。手順は docs/game-check.md の #412 の節）。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-09_ingame-check-screens/shoot_portal.py <検証環境> <出力のフォルダ> <ポート>
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
import lib421  # noqa: E402
from lib421 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
NUT = "docs/records/2026-12-09_ingame-check-screens/portal_run.nut"
extra = paks("rail.pak256_rail", "rail.pak256_rail_tunnel", "rail.pak256_rail_depot",
             "monorail.pak256_monorail_track", "monorail.pak256_monorail_track_tunnel", "monorail.pak256_monorail_depot")
RAIL = dict(WT="wt_rail", WAY="pak256_rail", TUN="pak256_rail_tunnel", STOP="pak256_train_station",
            DEPOT="pak256_rail_depot", CAR="pak256_railcar", TR="pak256_railcar_trailer")
MONO = dict(WT="wt_monorail", WAY="pak256_monorail_track", TUN="pak256_monorail_track_tunnel",
            STOP="pak256_monorail_station", DEPOT="pak256_monorail_depot", CAR="pak256_monorail", TR="pak256_monorail")


def head(ox, oy, d):
    q = {k: (v if k == "WT" else f'"{v}"') for k, v in d.items()}
    return f"OX <- {ox}; OY <- {oy};\n" + "".join(f"{k} <- {v};\n" for k, v in q.items())


with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    scenes = []
    for dx in (0, SNOW):
        for tag, d, oy in (("rail", RAIL, 100), ("mono", MONO, 130)):
            ox = 100 + dx
            r = g.sq_file(NUT, head=head(ox, oy, d), timeout=90)
            print(tag, dx, "->", r, flush=True)
            scenes.append((tag, "warm" if dx == 0 else "snow", ox, oy))
    s.sq("debug.set_game_speed(8); return 1")
    for _ in range(40):
        states = s.sq("local r=[]; foreach (c in world.get_convoy_list()) r.append(c.get_state()); return r.len()+\":\"+r.reduce(function(a,b){return a+\",\"+b})", quiet=True)
        print("states", states, flush=True)
        if states.endswith(("7,7,7,7")):
            break
        time.sleep(3)
    s.sq("debug.set_game_speed(1); return 1")
    time.sleep(2)
    for tag, climate, ox, oy in scenes:
        for zoom, suffix in ((3, ""), (0, "_2x")):
            s.shoot(f"portal_{tag}_east_train_{climate}{suffix}", ox + 15, oy, zoom)
        for zoom, suffix in ((3, ""),):
            s.shoot(f"portal_{tag}_west_{climate}{suffix}", ox + 9, oy, zoom)
    print("done")
