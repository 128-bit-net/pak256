"""上のツールバーの各メニュー（線路・道路・路面電車・船など）を開いて、自前のインフラの工具のアイコンを撮る（#421）。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-09_ingame-check-screens/shoot_bars.py <検証環境> <出力のフォルダ> <ポート>
上のツールバーの項目は 48px おき（拡大 3 の 1600x900 画面）。x=168 から 12 項目を順に押して、窓を閉じて撮る。
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
import lib421  # noqa: E402
from lib421 import Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
extra = paks("rail.pak256_rail", "rail.pak256_rail_elev", "rail.pak256_rail_bridge", "rail.pak256_rail_tunnel", "rail.pak256_rail_pier",
             "rail.pak256_rail_depot", "rail.pak256_rail_catenary",
             "road.pak256_road_city", "road.pak256_road_inter", "road.pak256_road_elev", "road.pak256_road_bridge",
             "road.pak256_road_tunnel", "road.pak256_road_pier", "road.pak256_road_depot",
             "monorail.pak256_monorail_track", "monorail.pak256_monorail_track_elev", "monorail.pak256_monorail_track_tunnel",
             "monorail.pak256_monorail_depot", "canal.pak256_canal", "canal.pak256_canal_depot",
             "tram.pak256_tram_track", "tram.pak256_tram_catenary", "tram.pak256_tram_depot")

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    s.sq("gui.set_zoom(3); gui.close_all_windows(); gui.jump(coord3d(100,100,0)); return 1", quiet=True)
    time.sleep(1)
    for i, x in enumerate(range(168, 168 + 48 * 12, 48)):
        s.sq("gui.close_all_windows(); return 1", quiet=True)
        s.sq(f"return gui.click({x}, 24)", quiet=True)
        time.sleep(1)
        g.capture(f"{out}/bar_{i:02d}_x{x}.png", keep_mark=True)
        print("bar", i, x, s.sq("return gui.get_windows().len()", quiet=True), flush=True)
    print("done")
