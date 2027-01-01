"""#1697 歩道つきの街の石畳の曲がり（1900 年。街の道路が石畳の時代）。使い方: python city1697.py <検証環境> <pak> <出力先> <ポート>"""
import os
import sys

sys.path.insert(0, "tools")
from game import Game

env, pak, out, port = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
os.makedirs(out, exist_ok=True)
Y = 340

with Game(env, "flat_1024_left_3", port, simuconf_extra=["show_names = 0"], drive="right", pak_dir=pak,
          start_year=1900) as g:
    for sx, z, season in ((0, 0, "summer"), (512, 8, "snow")):
        x0 = 60 + sx
        for a, b, c, d in ((0, 0, 4, 0), (4, 0, 4, 4), (4, 4, 0, 4), (0, 4, 0, 0)):
            g.city_road(x0 + a, Y + b, x0 + c, Y + d, z=z)
        print(season, g.sq('local s=""; foreach (p in [[%d,%d],[%d,%d]]) { local t = square_x(p[0], p[1]).get_tile_at_height(%d); '
                           'local w = t.find_object(mo_way); s += w.get_desc().get_name() + " " + w.has_sidewalk() + "; " } return s'
                           % (x0, Y, x0 + 2, Y, z)))
        g.settle(3)
        for name, cx, cy, zoom in (("city_x1", x0 + 2, Y + 2, 3), ("city_x2", x0 + 3, Y + 3, 0), ("city_half", x0 + 5, Y + 5, 6)):
            g.capture_at(f"{out}/{season}_{name}.png", cx, cy, zoom)
    g.check_fatal()
