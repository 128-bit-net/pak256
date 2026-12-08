"""判断 119-2 の見本を撮る。引数: pak、出力の頭、ポート。worktree の直下から流す。"""
import sys
import time

sys.path.insert(0, "tools")
import game  # noqa: E402

pak, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
W = "pak256_monorail_track_elev"
G = "pak256_monorail_track"
R = "pak256_road_inter"
extra = [pak, "build/pak_infra/road.pak256_road_inter.pak", "build/pak_infra/monorail.pak256_monorail_track.pak"]

with game.Game("F:/Simutrans/addon_check", "flat_512_left_v64", port, extra_paks=extra, drive="right") as g:
    def way(name, x1, y1, x2, y2, z=0):
        print("way", name, (x1, y1, x2, y2, z), g.road(x1, y1, x2, y2, way=name, z=z))

    def sq(code):
        print("sq", code, g.sq(code))

    way(R, 48, 34, 48, 46)            # 直線を直角にまたぐ
    way(W, 40, 40, 56, 40)
    way(R, 40, 56, 56, 56)            # 道路に沿う
    way(W, 40, 56, 56, 56)
    way(W, 68, 32, 68, 50)            # 南北
    way(R, 62, 41, 74, 41)
    way(W, 80, 40, 86, 40)            # 曲がり
    way(W, 86, 40, 86, 46)
    way(W, 40, 70, 48, 78)            # 斜め
    way(W, 80, 60, 92, 60)            # 丁字
    way(W, 86, 60, 86, 66)
    way(W, 100, 60, 112, 60)          # 十字
    way(W, 106, 54, 106, 66)
    sq("return command_x.set_slope(player_x(0), coord3d(66,80,0), slope.all_up_slope)")   # 線の下の 1 段の台
    way(W, 60, 80, 72, 80)
    for x in range(90, 95):           # 2 段の台地と地上の軌道
        for z in (0, 1):
            sq(f"return command_x.set_slope(player_x(0), coord3d({x},80,{z}), slope.all_up_slope)")
    way(W, 82, 80, 89, 80)
    way(G, 89, 80, 94, 80, z=2)
    time.sleep(3)
    for name, x, y in (("cross_ew", 48, 40), ("along", 49, 57), ("cross_ns", 68, 41), ("curve", 85, 41), ("diag", 44, 74),
                       ("tee", 86, 61), ("cross4", 106, 60), ("hill", 66, 80), ("plateau", 89, 80)):
        for suffix, zoom in (("", 3), ("_2x", 0)):
            g.jump(x, y, zoom)
            time.sleep(1)
            g.capture(f"{out}_{name}{suffix}.png")
    print("done")
