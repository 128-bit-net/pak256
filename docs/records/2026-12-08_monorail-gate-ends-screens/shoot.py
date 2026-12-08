"""直線の門を両端にした高架のモノレールを撮る（#333）。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-08_monorail-gate-ends-screens/shoot.py <検証環境> <高架の pak> <出力のフォルダ> <ポート>

温暖の側と、x を 360 足した雪の側に同じ場面を作る。
"""
import os
import sys
import time

sys.path.insert(0, "tools")
import game  # noqa: E402

env, elev, out, port = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
W, G, R = "pak256_monorail_track_elev", "pak256_monorail_track", "pak256_road_inter"
extra = [elev, f"build/pak_infra/monorail.{G}.pak", f"build/pak_infra/road.{R}.pak"]
SNOW = 360
# 撮る場面（名前, x, y）
SCENES = (("cross_ew", 48, 40), ("cross_ns", 68, 41), ("diag_end", 46, 62), ("dead_end", 41, 60),
          ("ridge_ew", 89, 40), ("ridge_ns", 120, 49), ("plateau", 89, 80))
os.makedirs(out, exist_ok=True)

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right") as g:
    def sq(code):
        r = g.sq(code)
        print(code[:140], "->", r)
        return r

    def way(name, x1, y1, x2, y2, z=0):
        print("way", name, (x1, y1, x2, y2, z), repr(g.road(x1, y1, x2, y2, way=name, z=z)))

    def grid(x1, x2, y1, y2):
        sq(f"for (local x = {x1}; x <= {x2}; x++) for (local y = {y1}; y <= {y2}; y++) "
           "command_x.grid_raise(player_x(0), coord3d(x, y, 0)); return 1")

    for dx in (0, SNOW):
        way(R, 48 + dx, 34, 48 + dx, 46)          # 東西の直線が道路を直角にまたぐ
        way(W, 40 + dx, 40, 56 + dx, 40)
        way(W, 68 + dx, 32, 68 + dx, 50)          # 南北の直線が道路を直角にまたぐ
        way(R, 62 + dx, 41, 74 + dx, 41)
        way(W, 46 + dx, 60, 52 + dx, 66)          # 行き止まり → 直線 → 斜め（斜めを先に敷くと階段になる）
        way(W, 40 + dx, 60, 46 + dx, 60)
        grid(88 + dx, 90 + dx, 37, 44)            # 東西の線の尾根
        way(W, 80 + dx, 40, 98 + dx, 40)
        grid(116 + dx, 123 + dx, 48, 50)          # 南北の線の尾根
        way(W, 120 + dx, 40, 120 + dx, 58)
        for x in range(90, 95):                   # 2 段の台地と地上の軌道
            for z in (0, 1):
                sq(f"return command_x.set_slope(player_x(0), coord3d({x + dx},80,{z}), slope.all_up_slope)")
        way(W, 82 + dx, 80, 89 + dx, 80)
        way(G, 89 + dx, 80, 94 + dx, 80, z=2)
        # 道があることと高さ
        for x, y in ((48, 40), (68, 41), (46, 60), (41, 60), (89, 40), (120, 49), (89, 80), (92, 80)):
            sq(f"local r = \"\"; for (local z = 0; z <= 4; z++) {{ local t = tile_x({x + dx},{y},z); "
               f"if (t.is_valid() && t.has_way(wt_monorail)) r += z + \" \" }} return \"({x + dx},{y}) z=\" + r")
    time.sleep(3)
    for name, x, y in SCENES:
        for climate, dx in (("warm", 0), ("snow", SNOW)):
            for suffix, zoom in (("", 3), ("_2x", 0)):
                g.jump(x + dx, y, zoom)
                time.sleep(1)
                g.capture(f"{out}/{name}_{climate}{suffix}.png")
    print("done")
