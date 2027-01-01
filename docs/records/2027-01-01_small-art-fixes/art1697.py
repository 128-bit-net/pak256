"""#1697 坑口(狭軌・運河)と跳ね橋の場面。python art1697.py <検証環境> <pak> <出力先> <ポート> [night]"""
import os
import sys

sys.path.insert(0, "tools")
from game import Game

env, pak, out, port = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
night = "night" in sys.argv[5:]
os.makedirs(out, exist_ok=True)
Y = 120
TUNNELS = (("narrow", "pak256_narrow_rail"), ("canal", "pak256_canal"))

with Game(env, "flat_1024_left_3", port, simuconf_extra=["show_names = 0"], drive="right", pak_dir=pak, night=night) as g:
    def run(code):
        r = g.sq("return " + code)
        if r not in ("", "null", "None", None):
            print("ERR", code[:90], r)

    def way(a, b, c, d, z, name):
        run(f'command_x(tool_build_way).work(player_x(0), coord3d({a},{b},{z}), coord3d({c},{d},{z}), "{name}")')

    shots = []
    for sx, z, season in ((0, 0, "summer"), (512, 8, "snow")):
        for i, (kind, name) in enumerate(TUNNELS):
            x0 = 60 + sx + i * 40
            for k in range(2):
                g.sq('local p = player_x(1); '
                     f'for (local x = {x0 + 5}; x <= {x0 + 9}; x++) for (local y = {Y - 2}; y <= {Y + 3}; y++) command_x.grid_raise(p, coord3d(x, y, {z + k})); '
                     f'for (local x = {x0 + 18}; x <= {x0 + 23}; x++) for (local y = {Y - 2}; y <= {Y + 2}; y++) command_x.grid_raise(p, coord3d(x, y, {z + k})); return ""',
                     player_nr=1)
            way(x0, Y, x0 + 4, Y, z, name)
            run(f'command_x(tool_build_tunnel).work(player_x(0), coord3d({x0 + 4},{Y},{z}), "{name}_tunnel")')
            way(x0 + 10, Y, x0 + 13, Y, z, name)
            way(x0 + 20, Y - 8, x0 + 20, Y - 3, z, name)
            run(f'command_x(tool_build_tunnel).work(player_x(0), coord3d({x0 + 20},{Y - 3},{z}), "{name}_tunnel")')
            way(x0 + 20, Y + 3, x0 + 20, Y + 7, z, name)
            shots += [(f"{kind}_{season}_{n}", cx, cy) for n, cx, cy in
                      (("ew_w", x0 + 4, Y), ("ew_e", x0 + 10, Y), ("ns_n", x0 + 20, Y - 3), ("ns_s", x0 + 20, Y + 3))]
        # 跳ね橋: 南北の運河を東西の道が渡る(ew の道)、東西の運河を南北の道が渡る
        for j, road in enumerate(("pak256_road_inter", "pak256_road_cobble")):
            x0 = 60 + sx + j * 20
            y0 = Y + 40
            way(x0 + 4, y0, x0 + 4, y0 + 8, z, "pak256_canal")
            way(x0, y0 + 4, x0 + 8, y0 + 4, z, road)
            way(x0 + 10, y0 + 4, x0 + 18, y0 + 4, z, "pak256_canal")
            way(x0 + 14, y0, x0 + 14, y0 + 8, z, road)
            short = road.rsplit("_", 1)[1]
            shots += [(f"{short}_{season}_ew", x0 + 4, y0 + 4), (f"{short}_{season}_ns", x0 + 14, y0 + 4)]
    g.settle(5)
    for name, cx, cy in shots:
        for zoom, suf in ((0, "x2"), (3, "x1"), (6, "half")):
            g.capture_at(f"{out}/{name}_{suf}.png", cx, cy, zoom)
    g.check_fatal()
