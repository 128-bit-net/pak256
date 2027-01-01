"""#1710 の見本の撮影。高架 → 鉄橋 → 高架 → コンクリートの橋 → 高架、地上から架ける鉄橋（坂）、街の中、公共の持ち物。架線つき。
夏（z=0）と雪（x+512・z=8）。公共の持ち物は、地上の鉄橋の列（y=84）と街の中の列（y=81）。
最後に、朱で地図を 90 度ずつ回して 4 向きを撮る（turn1〜turn4。turn4 は元の向き）。流し方（先に tools/build.py）: python -X utf8 docs/records/2027-01-01_truss-player-color/scenes.py <検証環境> <撮影先> [night]
狭軌は環境変数 NARROW=1。ポートは環境変数 PORT（省くと 47800）。"""
import os, sys, time
sys.path.insert(0, "tools")
from game import Game

env, out = sys.argv[1], sys.argv[2]
night = "night" in sys.argv
port = int(os.environ.get("PORT", "47800"))
os.makedirs(out, exist_ok=True)
ELEV, CONC, TRESTLE, RAIL, WIRE = "pak256_rail_elev", "pak256_rail_bridge", "pak256_rail_bridge_trestle", "pak256_rail", "pak256_rail_catenary"
if os.environ.get("NARROW"):
    ELEV, CONC, TRESTLE, RAIL, WIRE = ("pak256_narrow_rail_elev", "pak256_narrow_rail_bridge", "pak256_narrow_rail_bridge_trestle",
                                        "pak256_narrow_rail", "pak256_narrow_catenary")
WT = "wt_narrowgauge" if os.environ.get("NARROW") else "wt_rail"
HOUSES = ["pak256_row_shops", "pak256_apartment", "pak256_house_hip", "pak256_apartment_tile", "pak256_house_dormer",
          "pak256_department_store_corner", "pak256_apartment_gable", "pak256_house_garage"]


def way(g, a, b, name, z, nr=0):
    print("way", name, a, b, g.sq(f'return "" + command_x.build_way(player_x({nr}), coord3d({a[0]},{a[1]},{z}), coord3d({b[0]},{b[1]},{z}), '
                                   f'way_desc_x("{name}"), true)', player_nr=nr), flush=True)


def wire(g, a, b, z, nr=0):
    g.sq(f'return "" + command_x.build_wayobj(player_x({nr}), coord3d({a[0]},{a[1]},{z}), coord3d({b[0]},{b[1]},{z}), wayobj_desc_x("{WIRE}"))', player_nr=nr)


def bridge(g, a, b, z, desc, nr=0):
    print("bridge", desc, a, b, g.sq(f'return "" + command_x.build_bridge(player_x({nr}), coord3d({a[0]},{a[1]},{z}), coord3d({b[0]},{b[1]},{z}), '
                                     f'bridge_desc_x("{desc}"))', player_nr=nr), flush=True)


def viaduct(g, y, x0, z, nr=0):
    """高架 5 升・鉄橋・高架 5 升・コンクリートの橋・高架 4 升"""
    way(g, (x0, y), (x0 + 5, y), ELEV, z, nr)
    way(g, (x0 + 13, y), (x0 + 18, y), ELEV, z, nr)
    way(g, (x0 + 24, y), (x0 + 28, y), ELEV, z, nr)
    bridge(g, (x0 + 5, y), (x0 + 13, y), z + 2, TRESTLE, nr)
    bridge(g, (x0 + 18, y), (x0 + 24, y), z + 2, CONC, nr)
    wire(g, (x0, y), (x0 + 28, y), z + 2, nr)


with Game(env, "flat_1024_left_3", port, simuconf_extra=["show_names = 0"], drive="right", night=night) as g:
    for dx, z in (((0, 0),) if night else ((0, 0), (512, 8))):
        x = 60 + dx
        viaduct(g, 70, x, z)
        way(g, (x, 76), (x + 2, 76), RAIL, z)
        way(g, (x + 9, 76), (x + 12, 76), RAIL, z)
        bridge(g, (x + 3, 76), (x + 8, 76), z, TRESTLE)     # 地上から架ける（坂）
        wire(g, (x, 76), (x + 12, 76), z)
        viaduct(g, 84, x, z, nr=1)                           # 公共の持ち物
        way(g, (x + 30, 76), (x + 34, 76), ELEV, z)          # 街の中
        way(g, (x + 42, 76), (x + 46, 76), ELEV, z)
        bridge(g, (x + 34, 76), (x + 42, 76), z + 2, TRESTLE)
        wire(g, (x + 30, 76), (x + 46, 76), z + 2)
        print(g.sq(f'return "" + command_x(tool_add_city).work(player_x(1), coord3d({x+52},90,{z}))', player_nr=1), flush=True)
        way(g, (x + 30, 81), (x + 34, 81), ELEV, z, 1)      # 街の中の公共の持ち物
        way(g, (x + 42, 81), (x + 46, 81), ELEV, z, 1)
        bridge(g, (x + 34, 81), (x + 42, 81), z + 2, TRESTLE, 1)
        wire(g, (x + 30, 81), (x + 46, 81), z + 2, 1)
        spots = [(x + i, yy) for i in range(31, 46) for yy in (73, 74, 78, 79)]
        for i, (hx, hy) in enumerate(spots):
            g.sq(f'return "" + command_x(tool_build_house).work(player_x(1), coord3d({hx},{hy},{z}), "10{HOUSES[i % len(HOUSES)]}")', player_nr=1)
    g.wait_month(6)
    g.settle(25)
    shots = [("line", 72, 72, 3), ("join_near", 66, 70, 1), ("concrete_near", 79, 70, 1), ("line_half", 74, 74, 6), ("slope", 66, 77, 3),
             ("town", 98, 77, 3), ("public", 72, 85, 3), ("snow_line", 584, 72, 3), ("snow_slope", 578, 77, 3),
             ("town_public", 98, 82, 3), ("public_half", 74, 86, 6), ("snow_public", 584, 85, 3)]
    colors = (("blue", (19, 143)), ("red", (67, 167)), ("yellow", (91, 143)))
    for color, pos in colors:
        g.sq("gui.close_all_windows(); return gui.open_dialog_tool(10)")
        time.sleep(1)
        g.sq("gui.click(200,100)")
        time.sleep(1)
        g.sq(f"gui.click({pos[0]},{pos[1]})")
        time.sleep(1)
        for name, sx, sy, zoom in shots:
            if night and name.startswith("snow"):
                continue
            g.capture_at(f"{out}/{color}_{name}.png", sx, sy, zoom)
    if not night:
        g.sq("gui.close_all_windows(); return gui.open_dialog_tool(10)")
        time.sleep(1)
        g.sq("gui.click(200,100)")
        time.sleep(1)
        g.sq("gui.click(67,167)")
        time.sleep(1)
        for i in range(1, 5):
            g.sq("gui.close_all_windows(); return gui.click(1511, 24)")   # 地図の回転（docs/game-check.md）
            time.sleep(8)
            g.capture_at(f"{out}/turn{i}.png", 66, 77, 3)
    g.check_fatal()
