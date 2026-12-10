"""上のツールバーの線路・道路・モノレールのメニューを開き、各項目を選んでカーソルを撮る（#426）。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-10_ingame-shots-screens/shoot_bars2.py <検証環境> <出力のフォルダ> <ポート>
メニューの窓の位置は gui.get_windows() の bounds から決める。項目は窓の左から 48px おき。項目を選んだ後に地図の中心を押す
（道・橋・トンネルは 1 回目の押下で始点になり、カーソルの絵が出る。停留所は押した升に建つので、先に道を敷いておき、
建ち終わってから撮る。撮れるのは建った駅で、カーソルの絵そのものではない）。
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
             "monorail.pak256_monorail_depot")
MENUS = (("rail", 216), ("road", 264), ("mono", 456))
# 停留所の項目の番号（この pak の組での並び）と、建てる升
STATIONS = {"rail": {10: (98, 116), 11: (102, 116)}, "road": {8: (98, 124), 9: (102, 124)}, "mono": {8: (100, 100), 9: (100, 108)}}
M, ME = "pak256_monorail_track", "pak256_monorail_track_elev"

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    # 停留所を建てる線路（地上と高架）。中心の升（100, 100）の東西
    s.way(M, 96, 100, 104, 100)
    s.way(ME, 96, 108, 104, 108)
    s.way("pak256_rail", 96, 116, 104, 116)
    s.way("pak256_road_city", 96, 124, 104, 124)
    cx, cy = game.jump_center(3, g.screensize)
    for tag, bx in MENUS:
        # メニューを開き、窓の枠を読む
        s.sq("gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d(100,100,0)); return 1", quiet=True)
        time.sleep(1)
        s.sq(f"return gui.click({bx}, 24)", quiet=True)
        time.sleep(1)
        b = s.sq('local w = gui.get_windows()[0].client_bounds; return w.x + "," + w.y + "," + w.w + "," + w.h').split(",")
        wx, wy, ww = int(b[0]), int(b[1]), int(b[2])
        n = ww // 48
        print(tag, "menu", (wx, wy, ww), "items", n, flush=True)
        g.capture(f"{out}/menu_{tag}.png", keep_mark=True)
        with open(f"{out}/menu_{tag}.txt", "w") as f:
            f.write(f"{wx} {wy} {ww}")
        for i in range(n):
            ix = wx + 24 + 48 * i
            if ix + 24 > 1600:
                print(tag, i, "画面の外（メニューが右で切れている）", flush=True)
                continue
            s.sq("gui.close_all_windows(); gui.set_zoom(3); return 1", quiet=True)
            tx, ty = STATIONS[tag].get(i, (100, 140))
            s.sq(f"gui.jump(coord3d({tx},{ty},0)); return 1", quiet=True)
            time.sleep(0.5)
            s.sq(f"return gui.click({bx}, 24)", quiet=True)
            time.sleep(0.5)
            s.sq(f"return gui.click({ix}, {wy + 24})", quiet=True)
            time.sleep(0.5)
            g.capture(f"{out}/{tag}_{i:02d}_sel.png", keep_mark=True)
            s.sq(f"return gui.click({cx}, {cy})", quiet=True)
            time.sleep(1.0)
            if i in STATIONS[tag]:  # 建設中の縞が消えるまで進める
                s.sq("debug.set_game_speed(64); return 1", quiet=True)
                time.sleep(5)
                s.sq("debug.set_game_speed(1); return 1", quiet=True)
                time.sleep(0.5)
            g.capture(f"{out}/{tag}_{i:02d}_cur.png", keep_mark=True)
            print(tag, i, "windows:", s.sq("return gui.get_windows().len()", quiet=True), flush=True)
    for y in (100, 108):
        print("station tile", y, s.sq(f'local t = tile_x(100,{y},{0 if y == 100 else 2}); local r = ""; local b = t.find_object(mo_building); '
                                      f'if (b) r = b.get_desc().get_name(); return r', quiet=True))
    print("done")
