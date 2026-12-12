"""#499: PR 用に高架の直線・坂・駅を南北と東西で撮る（右側通行）。worktree の直下で流す。
使い方: python -X utf8 docs/records/2026-12-12_elevated-leg-notch-screens/shoot.py <検証環境> <出力> <ポート> <pak のフォルダ>
"""
import os
import sys
import time

sys.path.insert(0, "tools")
import game  # noqa: E402

env, out, port, pak = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
os.makedirs(out, exist_ok=True)
# (印, 高架, 置く y の中心, 軌道の型, 駅)
KINDS = [("road", "pak256_road_elev", 60, "wt_road", ["pak256_bus_stop", "pak256_truck_stop"]),
         ("rail", "pak256_rail_elev", 130, "wt_rail", ["pak256_train_station_elev", "pak256_freight_station_elev"]),
         ("mono", "pak256_monorail_track_elev", 200, "wt_monorail", ["pak256_monorail_station_elev"])]

with game.Game(env, "flat_512_left_v64", port, drive="right", simuconf_extra=["show_names = 0"], pak_dir=pak) as g:
    def way(name, x1, y1, x2, y2):
        print(name, (x1, y1, x2, y2), repr(g.road(x1, y1, x2, y2, way=name, z=0)), flush=True)

    def raise_(x1, x2, y1, y2):
        print(g.sq(f"for (local x = {x1}; x <= {x2}; x++) for (local y = {y1}; y <= {y2}; y++) "
                   "command_x.grid_raise(player_x(0), coord3d(x, y, 0)); return 1"))

    def station(name, x, y):
        print(name, (x, y), g.sq(f'return command_x(tool_build_station).work(player_x(0), coord3d({x}, {y}, 2), "{name}")'),
              flush=True)

    for tag, name, oy, wt, stations in KINDS:
        way(name, 40, oy, 56, oy)              # 東西の直線
        way(name, 70, oy - 8, 70, oy + 10)     # 南北の直線
        raise_(108, 110, oy - 3, oy + 4)
        way(name, 100, oy, 118, oy)            # 東西の坂
        raise_(137, 144, oy - 1, oy + 1)
        way(name, 140, oy - 8, 140, oy + 10)   # 南北の坂
        for i, stn in enumerate(stations):
            x = 170 + i * 30
            way(name, x, oy, x + 16, oy)               # 東西の駅
            for k in range(6, 10):
                station(stn, x + k, oy)
            way(name, x + 20, oy - 8, x + 20, oy + 8)  # 南北の駅
            for k in range(-2, 2):
                station(stn, x + 20, oy + k)
    time.sleep(2)

    def shot(tag, x, y):
        g.jump(x + 1, y + 1, 0)
        time.sleep(1.0)
        g.capture(f"{out}/{tag}.png")

    for tag, name, oy, wt, stations in KINDS:
        shot(f"{tag}_ew", 48, oy)
        shot(f"{tag}_ns", 70, oy)
        shot(f"{tag}_slope_ew", 108, oy)
        shot(f"{tag}_slope_ns", 140, oy)
        for i, stn in enumerate(stations):
            x = 170 + i * 30
            shot(f"{tag}_station{i}_ew", x + 8, oy)
            shot(f"{tag}_station{i}_ns", x + 20, oy)
    print("done")
