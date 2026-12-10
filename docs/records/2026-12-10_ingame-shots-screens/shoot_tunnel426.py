"""雪の気候のトンネルの口（線路・道路・モノレール）と、モノレールの西の口の連続撮影（#426）。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-10_ingame-shots-screens/shoot_tunnel426.py <検証環境> <出力のフォルダ> <ポート>
本体の口の絵は「高さが雪線以上か、升の気候が arctic」で雪の絵（obj/tunnel.cc）。丘を作る grid_raise は気候を高さで決め直すので、
地形とトンネルの後に、口のまわりの気候を arctic に塗り直す（game.Game.climate）。
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-10_ingame-shots-screens")
from lib426 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
NUT = "docs/records/2026-12-10_ingame-shots-screens/portal_loop.nut"
extra = paks("rail.pak256_rail", "rail.pak256_rail_tunnel", "rail.pak256_rail_depot",
             "road.pak256_road_city", "road.pak256_road_tunnel",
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
    # 東西の口: 線路・モノレール（列車が走る）と道路。丘は x=ox+10〜15、西の口 ox+9、東の口 ox+15
    for dx in (0, SNOW):
        ox = 100 + dx
        for tag, d, oy in (("rail", RAIL, 100), ("mono", MONO, 130)):
            print(tag, dx, g.sq_file(NUT, head=head(ox, oy, d), timeout=90), flush=True)
        oy = 160
        s.grid(ox + 10, ox + 15, oy - 2, oy + 3, times=2)
        s.way("pak256_road_city", ox, oy, ox + 9, oy)
        s.sq(f'return command_x(tool_build_tunnel).work(player_x(0), coord3d({ox + 9},{oy},0), "pak256_road_tunnel")')
        s.way("pak256_road_city", ox + 15, oy, ox + 26, oy)
    # 南北の口（道路）: 丘は y=oy+10〜15
    for dx in (0, SNOW):
        ox, oy = 100 + dx, 190
        s.grid(ox - 2, ox + 3, oy + 10, oy + 15, times=2)
        s.way("pak256_road_city", ox, oy, ox, oy + 9)
        s.sq(f'return command_x(tool_build_tunnel).work(player_x(0), coord3d({ox},{oy + 9},0), "pak256_road_tunnel")')
        s.way("pak256_road_city", ox, oy + 15, ox, oy + 26)
    # 雪の側の気候を塗り直す
    for y0, y1 in ((95, 167), (190, 220)):
        print("climate", g.climate(SNOW + 100, y0, SNOW + 127, y1, "arctic", player_nr=1), flush=True)
    time.sleep(2)
    for tag, x, y in (("tunnel_rail_w", 109, 100), ("tunnel_rail_e", 115, 100), ("tunnel_mono_w", 109, 130), ("tunnel_mono_e", 115, 130),
                      ("tunnel_road_w", 109, 160), ("tunnel_road_e", 115, 160), ("tunnel_road_n", 100, 199), ("tunnel_road_s", 100, 205)):
        s.both(tag, x, y, zooms=((3, ""), (0, "_2x")))
    # モノレールの西の口の連続撮影（温暖の側）。列車が口にかかる間（x=106〜111）を、続けて撮る
    s.g.jump(111, 131, 0)  # 2 倍。西の口の下の縁が画面の中ほどに来るように、南東へずらして飛ぶ
    n, t0 = 0, time.time()
    s.sq("debug.set_game_speed(1); return 1", quiet=True)
    while n < 40 and time.time() - t0 < 240:
        xs = s.sq('local r = ""; foreach (c in world.get_convoy_list()) { local p = c.get_pos(); if (p.y == 130 && p.x < 200) r += p.x; } return r', quiet=True)
        if xs and 105 <= int(xs) <= 112:
            g.capture(f"{out}/west_{n:02d}.png", keep_mark=True)
            print("frame", n, xs, round(time.time() - t0, 2), flush=True)
            n += 1
        else:
            time.sleep(0.1)
    print("frames", n)
    print("done")
