"""道路の橋（pak256_road_bridge）を、下の道をまたいで東西・南北に架けて、温暖と雪で撮る。MIT License。
引数は 検証環境 出力のフォルダ ポート pak のフォルダ。リポジトリの直下で流す。
"""
import sys
import time

sys.path.insert(0, "tools")
import game  # noqa: E402

env, out, port, pak = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
SNOW = 360
ROAD, BRIDGE = "ami_road_trunk_base", "pak256_road_bridge"

with game.Game(env, "flat_512_left_v64", port, pak_dir=pak, drive="right", simuconf_extra=["show_names = 0"]) as g:
    for dx in (0, SNOW):
        # 東西の橋: (44,40)-(52,40)。下を南北の道がくぐる
        print(g.road(48 + dx, 36, 48 + dx, 44, way="pak256_road_inter"))
        print(g.sq(f'return command_x(tool_build_bridge).work(player_x(0), coord3d({45 + dx},40,0), coord3d({51 + dx},40,0), "{BRIDGE}")'))
        # 南北の橋: (70,32)-(70,42)
        print(g.road(66 + dx, 37, 74 + dx, 37, way="pak256_road_inter"))
        print(g.sq(f'return command_x(tool_build_bridge).work(player_x(0), coord3d({70 + dx},34,0), coord3d({70 + dx},40,0), "{BRIDGE}")'))
        for x, y in ((48, 40), (70, 37)):
            # 地面の高さと、その升の道路がある高さ（橋の床）を出す
            print((x + dx, y), g.sq(f'local s = square_x({x + dx},{y}); local r = "ground=" + s.get_ground_tile().z + " way="; '
                                    f'for (local z = -2; z <= 8; z++) {{ local t = s.get_tile_at_height(z); '
                                    f'if (t != null && t.has_way(wt_road)) r += z + " " }} return r'))
    time.sleep(2)
    for tag, x, y in (("ew", 48, 40), ("ns", 70, 37)):
        for climate, dx in (("warm", 0), ("snow", SNOW)):
            g.jump(x + dx, y, 3)
            time.sleep(1)
            g.capture(f"{out}/{tag}_{climate}.png")
    print("done")
