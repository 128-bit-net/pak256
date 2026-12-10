"""雪の気候のトンネルの口（線路・道路・モノレール）の前後の撮影（#445）。場面と座標は #426 の shoot_tunnel426.py と同じ。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-10_tunnel-snow-screens/shoot445.py <検証環境> <出力のフォルダ> <ポート> [<トンネルの pak のフォルダ>]
トンネルの pak のフォルダは、前の絵と比べるときに指定する（省くと build/pak_infra）。
道路は 4 方向、線路とモノレールは東西の口を、温暖と雪で撮る。東の口は等倍と 2 倍。
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-10_ingame-shots-screens")
from lib426 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
tunnels = sys.argv[4] if len(sys.argv) > 4 else "build/pak_infra"
extra = paks("rail.pak256_rail", "rail.pak256_rail_depot", "road.pak256_road_city",
             "monorail.pak256_monorail_track", "monorail.pak256_monorail_depot")
extra += [f"{tunnels}/{n}.pak" for n in ("rail.pak256_rail_tunnel", "road.pak256_road_tunnel",
                                        "monorail.pak256_monorail_track_tunnel")]
NUT = "docs/records/2026-12-10_ingame-shots-screens/portal_loop.nut"
RAIL = dict(WT="wt_rail", WAY="pak256_rail", TUN="pak256_rail_tunnel", STOP="pak256_train_station",
            DEPOT="pak256_rail_depot", CAR="pak256_railcar", TR="pak256_railcar_trailer")
MONO = dict(WT="wt_monorail", WAY="pak256_monorail_track", TUN="pak256_monorail_track_tunnel",
            STOP="pak256_monorail_station", DEPOT="pak256_monorail_depot", CAR="pak256_monorail", TR="pak256_monorail")


def head(ox, oy, d):
    q = {k: (v if k == "WT" else f'"{v}"') for k, v in d.items()}
    return f"OX <- {ox}; OY <- {oy};\n" + "".join(f"{k} <- {v};\n" for k, v in q.items())


with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    # 東西の口: 丘は x=ox+10〜15、西の口 ox+9、東の口 ox+15
    for dx in (0, SNOW):
        ox = 100 + dx
        for d, oy in ((RAIL, 100), (MONO, 130)):
            print(d["WT"], dx, g.sq_file(NUT, head=head(ox, oy, d), timeout=90), flush=True)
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
    # 雪の側の気候を塗り直す（本体は雪線以上か arctic で口の雪の絵を選ぶ）
    for y0, y1 in ((95, 167), (190, 220)):
        print("climate", g.climate(SNOW + 100, y0, SNOW + 127, y1, "arctic", player_nr=1), flush=True)
    s.sq("debug.set_game_speed(1); return 1", quiet=True)
    time.sleep(2)
    for tag, x, y, both_zoom in (("road_e", 115, 160, True), ("road_s", 100, 205, True), ("road_w", 109, 160, True),
                                 ("road_n", 100, 199, True), ("rail_e", 115, 100, True), ("rail_w", 109, 100, True),
                                 ("mono_e", 115, 130, True), ("mono_w", 109, 130, True)):
        s.both(tag, x, y, zooms=((3, ""), (0, "_2x")) if both_zoom else ((3, ""),))
    print("done")
