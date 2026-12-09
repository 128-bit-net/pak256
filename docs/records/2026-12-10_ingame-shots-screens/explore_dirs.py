"""尾根をまたぐ高架の、各升の通れる向き（ribi）を読む探り（#426）。MIT License。

使い方: python -X utf8 docs/records/2026-12-10_ingame-shots-screens/explore_dirs.py <検証環境> <出力のフォルダ> <ポート>
行 1: 線路を通しで敷く。行 2: 線路を 1 升ずつ敷く。行 3: 道路を 1 升ずつ敷く。各升の z と get_way_dirs を並べる。
"""
import sys

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
import lib421  # noqa: E402
from lib421 import Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
extra = paks("rail.pak256_rail", "rail.pak256_rail_elev", "road.pak256_road_city", "road.pak256_road_elev")


def dirs(s, x, y, wt):
    return s.sq(f'local r = ""; for (local z = 0; z <= 6; z++) {{ local t = tile_x({x},{y},z); '
                f'if (t.is_valid() && t.has_way({wt})) r += z + "/" + t.get_way_dirs({wt}) + " " }} return r', quiet=True).strip()


with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    for tag, y, way, wt, per_tile in (("rail_through", 40, "pak256_rail_elev", "wt_rail", False),
                                      ("rail_pertile", 52, "pak256_rail_elev", "wt_rail", True),
                                      ("road_pertile", 64, "pak256_road_elev", "wt_road", True)):
        s.grid(88, 90, y - 3, y + 4, times=2)
        if per_tile:
            for x in range(80, 98):
                gz = int(s.sq(f"return square_x({x},{y}).get_ground_tile().z", quiet=True))
                s.sq(f'return command_x(tool_build_way).work(player_x(0), coord3d({x},{y},{gz}), coord3d({x + 1},{y},{gz}), "{way}")', quiet=True)
        else:
            s.way(way, 80, y, 98, y)
        for x in range(85, 93):
            print(tag, x, dirs(s, x, y, wt), flush=True)
        if per_tile:
            # 切れた所（87|88 と 89|90）を、高架の z を指定してつなぐ
            for (xa, za), (xb, zb) in (((87, 2), (88, 4)), ((89, 4), (90, 2))):
                for lab, a, b in (("z指定", za, zb), ("始点だけ", za, za)):
                    r = s.sq(f'return command_x(tool_build_way).work(player_x(0), coord3d({xa},{y},{a}), coord3d({xb},{y},{b}), "{way}")', quiet=True)
                    print(tag, "connect", xa, "->", xb, lab, repr(r), "|", dirs(s, xa, y, wt), "|", dirs(s, xb, y, wt), flush=True)
    print("done")
