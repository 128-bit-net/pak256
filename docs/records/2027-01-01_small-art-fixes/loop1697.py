"""#1697 石畳の曲がりの見本の場面。使い方（リポジトリの直下）: python loop1697.py <検証環境> <pak のフォルダ> <出力先> <ポート> [night]"""
import os
import sys

sys.path.insert(0, "tools")
from game import Game

env, pak, out, port = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
night = "night" in sys.argv[5:]
os.makedirs(out, exist_ok=True)
Y = 300


def layout(g, x0, z, way):
    x, y = x0, Y
    road = lambda a, b, c, d: g.road(a, b, c, d, way, z=z)
    # 四角い輪（曲がり 4 向き）と、T 字・交差点
    road(x, y, x + 4, y)
    road(x + 4, y, x + 4, y + 4)
    road(x, y + 4, x + 4, y + 4)
    road(x, y, x, y + 4)
    road(x + 2, y, x + 2, y - 3)
    road(x + 4, y + 2, x + 7, y + 2)
    road(x + 6, y, x + 6, y + 4)
    road(x + 5, y + 6, x + 5, y + 8)  # 曲がりのすぐ隣が坂
    print(g.sq('return "" + command_x(tool_build_way).work(player_x(0), coord3d(%d,%d,%d), coord3d(%d,%d,%d), "%s")' % (x + 5, y + 6, z, x + 9, y + 6, z + 1, way)))
    # 連続した斜めの道（2 つの向き）
    for k in range(6):
        road(x + 13 + k, y + k - 2, x + 14 + k, y + k - 2)
        road(x + 14 + k, y + k - 2, x + 14 + k, y + k - 1)
        road(x + 13 + k, y + 14 - k, x + 14 + k, y + 14 - k)
        road(x + 14 + k, y + 14 - k, x + 14 + k, y + 13 - k)


def raise_ground(g, x0, z):
    # (x0+6) から東を 1 段上げる（坂の升ができる）
    return g.sq('local p = player_x(1); for (local x = %d; x <= %d; x++) for (local y = %d; y <= %d; y++) '
                'command_x.grid_raise(p, coord3d(x, y, %d)); return ""' % (x0 + 7, x0 + 10, Y + 6, Y + 7, z), player_nr=1)


with Game(env, "flat_1024_left_3", port, simuconf_extra=["show_names = 0"], drive="right", pak_dir=pak,
          night=night) as g:
    ways = ("pak256_road_cobble",) if night else ("pak256_road_cobble", "pak256_road_dirt")
    for sx, z, season in ((0, 0, "summer"), (512, 8, "snow")):
        if night and season == "snow":
            continue
        for i, way in enumerate(ways):
            x0 = 60 + sx + i * 40
            print(raise_ground(g, x0, z))
            layout(g, x0, z, way)
        g.settle(3)
        if night:
            g.pause_at_night(60, Y)
        for i, way in enumerate(ways):
            x0 = 60 + sx + i * 40
            tag = f"{way.split('_')[-1]}_{season}{'_night' if night else ''}"
            for name, cx, cy, zoom in (("loop_x1", x0 + 2, Y + 2, 3), ("loop_x2", x0 + 5, Y + 5, 0), ("loop_half", x0 + 7, Y + 3, 6),
                                       ("diag_x1", x0 + 16, Y + 1, 3), ("diag2_x1", x0 + 16, Y + 12, 3)):
                g.capture_at(f"{out}/{tag}_{name}.png", cx, cy, zoom)
    g.check_fatal()
