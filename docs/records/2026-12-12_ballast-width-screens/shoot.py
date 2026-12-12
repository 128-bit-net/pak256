"""道床の幅を広げた後の画面を、右側通行で撮る（#497）。MIT License。

    python -X utf8 docs/records/2026-12-12_ballast-width-screens/shoot.py <検証環境> <出力のフォルダ> <ポート>

tools/build.py の後に、リポジトリの直下で流す。全画面（1600x900）を <出力>/full/ に撮り、飛んだ升の周りを切り抜いて
<出力>/<場面>.png に置く。
"""
import os
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
import game  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
SNOW = 360  # flat_512_left_v64 は x>=256 が雪の気候
BRIDGE = "docs/records/2026-12-10_rail-rest-screens/bridge_train.nut"
PORTAL = "tools/vehicle_check/portal_train.nut"
RAIL = "pak256_rail"
os.makedirs(f"{out}/full", exist_ok=True)

with game.Game(env, "flat_512_left_v64", port, drive="right", simuconf_extra=["show_names = 0"]) as g:
    left = g.sq("return settings.get_drive_on_left()")
    print("drive_on_left:", left, flush=True)
    if left != "false":
        raise SystemExit("右側通行になっていない")

    def sq(code):
        r = g.sq(code)
        print(code[:110], "->", r, flush=True)
        return r

    def way(x1, y1, x2, y2, name=RAIL):
        print("way", name, (x1, y1, x2, y2), repr(g.road(x1, y1, x2, y2, way=name)), flush=True)

    def station(x, y):
        sq(f'return command_x(tool_build_station).work(player_x(1), coord3d({x},{y},0), "pak256_train_station")')

    for dx in (0, SNOW):
        way(40 + dx, 40, 62 + dx, 40)                 # 東西の直線
        way(46 + dx, 40, 50 + dx, 44)                 # 分岐と斜め
        way(50 + dx, 44, 58 + dx, 44)
        way(62 + dx, 40, 70 + dx, 48)                 # 斜めの直線
        for x in (55, 56, 57):
            station(x + dx, 40)                       # 駅
    way(70, 70, 70, 90)                               # 南北の直線（南の半分に架線）
    for y in range(80, 90):
        sq(f'return command_x(tool_build_wayobj).work(player_x(1), coord3d(70,{y},0), coord3d(70,{y + 1},0), '
           '"pak256_rail_catenary")')
    way(40, 110, 56, 110, "pak256_rail_elev")         # 高架
    # 坂: 1 段の台をまたぐ線路
    sq("for (local x = 92; x <= 96; x++) for (local y = 36; y <= 45; y++) "
       "command_x.grid_raise(player_x(0), coord3d(x, y, 0)); return 1")
    way(82, 40, 106, 40)
    # 踏切: 街の道路と、街どうしの道路
    way(130, 70, 152, 70)
    way(136, 64, 136, 76, "pak256_road_city")
    way(146, 64, 146, 76, "pak256_road_inter")
    # 跳ね橋: 運河をまたぐ線路
    way(140, 94, 140, 108, "pak256_canal")
    way(132, 101, 150, 101)
    for name, head, script in (("bridge", "OX <- 60; OY <- 180; AX <- 1; H <- 2;\n", BRIDGE),
                               ("portal", "OX <- 100; OY <- 140;\n", PORTAL)):
        print(name, g.sq_file(script, head=head, timeout=90), flush=True)
    sq("debug.set_game_speed(8); return 1")
    for _ in range(40):
        states = g.sq('local r = ""; foreach (c in world.get_convoy_list()) r += c.get_state() + ","; return r')
        print("states", states, flush=True)
        if states == "7,7,":
            break
        time.sleep(3)
    else:
        raise SystemExit("列車が駅で止まらなかった（state 7 にならない）")
    sq("debug.set_game_speed(1); return 1")
    time.sleep(2)

    def shot(name, x, y, zoom=3):
        cx, cy = g.jump(x, y, zoom)
        time.sleep(1.0)
        if zoom == 0:
            cy -= 256  # 2 倍は 1 升南東へ飛んで、目的の升を画面の中ほどに置く
            g.jump(x + 1, y + 1, zoom)
            time.sleep(1.0)
        full = f"{out}/full/{name}.png"
        g.capture(full)
        Image.open(full).crop((cx - 448, cy - 290, cx + 448, cy + 230)).save(f"{out}/{name}.png")
        print("shot", name, flush=True)

    for climate, dx in (("warm", 0), ("snow", SNOW)):
        shot(f"switch_{climate}", 50 + dx, 41)
        shot(f"diag_{climate}", 65 + dx, 45)
        shot(f"station_{climate}", 56 + dx, 40)
    shot("ns_catenary", 70, 80)
    shot("elevated", 48, 110)
    shot("slope", 92, 40)
    shot("crossing_city", 136, 70)
    shot("crossing_inter", 146, 70)
    shot("canal", 140, 101)
    shot("bridge", 76, 180)
    shot("tunnel_east", 115, 140)
    shot("tunnel_west", 109, 140)
    for name, x, y in (("switch", 50, 40), ("station", 55, 40), ("tunnel_east", 115, 140), ("crossing_city", 136, 70),
                       ("canal", 140, 101)):
        shot(f"{name}_2x", x, y, 0)
    # 道床の底の端に近い物: 信号の土台と、斜め・分岐の架線の柱。上の画面に写り込まないように最後に置く
    for x, y in ((44, 40), (70, 74)):
        sq(f'return command_x(tool_build_roadsign).work(player_x(1), coord3d({x},{y},0), "pak256_rail_signal")')
    for x1, y1, x2, y2 in ((62, 40, 70, 48), (46, 40, 58, 44)):
        sq(f'return command_x(tool_build_wayobj).work(player_x(1), coord3d({x1},{y1},0), coord3d({x2},{y2},0), '
           '"pak256_rail_catenary")')
    for name, x, y in (("signal_ew", 44, 40), ("signal_ns", 70, 74), ("catenary_diag", 65, 45), ("catenary_switch", 50, 41)):
        shot(f"{name}_2x", x, y, 0)
    print("done", flush=True)
