"""#1748 の done の画像: 高架の曲線・分岐・斜め・行き止まり・丘の坂、橋の端、高架と橋と鉄橋のつなぎ目。夏・雪・夜、青・朱・3 色目・公共、1 倍・2 倍・1/2。
流し方（リポジトリの直下で、先に tools/build.py）: python -X utf8 docs/records/2027-01-01_deck-accent-color/scenes.py <検証環境> <撮影先> [--night]"""
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game

env, out = sys.argv[1], sys.argv[2]
night = "--night" in sys.argv
port = int(os.environ.get("PORT", "47800"))
os.makedirs(out, exist_ok=True)
log = []


def way(g, a, b, name, z, nr=0):
    r = g.sq(f'return "" + command_x.build_way(player_x({nr}), coord3d({a[0]},{a[1]},{z}), coord3d({b[0]},{b[1]},{z}), way_desc_x("{name}"), true)', player_nr=nr)
    log.append(("way", name, a, b, r))


def bridge(g, a, b, z, desc, nr=0):
    r = g.sq(f'return "" + command_x.build_bridge(player_x({nr}), coord3d({a[0]},{a[1]},{z}), coord3d({b[0]},{b[1]},{z}), bridge_desc_x("{desc}"))', player_nr=nr)
    log.append(("bridge", desc, a, b, r))


def scene(g, ox, oy, h, nr=0):
    """高さ h の平らな地面の (ox, oy) を左上に、30x24 升の見本を置く。"""
    P = lambda x, y: (ox + x, oy + y)
    e, br, tr = "pak256_rail_elev", "pak256_rail_bridge", "pak256_rail_bridge_trestle"
    d = h + 2
    # 東西の列: 行き止まり - 高架 - 鉄橋 - 高架 - 橋 - 高架 - 曲線
    for a, b in ((0, 3), (9, 12), (17, 20)):
        way(g, P(a, 0), P(b, 0), e, h, nr)
    bridge(g, P(3, 0), P(9, 0), d, tr, nr)
    bridge(g, P(12, 0), P(17, 0), d, br, nr)
    # 曲線から南北の列: 高架 - 鉄橋 - 高架 - 橋 - 高架
    way(g, P(20, 0), P(20, 3), e, h, nr)
    for a, b in ((8, 11), (16, 19)):
        way(g, P(20, a), P(20, b), e, h, nr)
    bridge(g, P(20, 3), P(20, 8), d, tr, nr)
    bridge(g, P(20, 11), P(20, 16), d, br, nr)
    # 分岐と斜めと行き止まり
    way(g, P(1, 6), P(14, 6), e, h, nr)
    way(g, P(7, 6), P(7, 11), e, h, nr)
    way(g, P(1, 10), P(5, 15), e, h, nr)
    way(g, P(11, 15), P(15, 10), e, h, nr)
    # 地上から上る橋（坂の端）
    way(g, P(0, 19), P(2, 19), "pak256_rail_light", h, nr)
    bridge(g, P(3, 19), P(7, 19), h, tr, nr)
    way(g, P(8, 19), P(9, 19), "pak256_rail_light", h, nr)
    way(g, P(11, 19), P(12, 19), "pak256_rail", h, nr)
    bridge(g, P(13, 19), P(17, 19), h, br, nr)
    way(g, P(18, 19), P(19, 19), "pak256_rail", h, nr)
    way(g, P(24, 0), P(24, 1), "pak256_rail_light", h, nr)
    bridge(g, P(24, 2), P(24, 6), h, tr, nr)
    way(g, P(24, 7), P(24, 8), "pak256_rail_light", h, nr)
    way(g, P(24, 11), P(24, 12), "pak256_rail", h, nr)
    bridge(g, P(24, 13), P(24, 17), h, br, nr)
    way(g, P(24, 18), P(24, 19), "pak256_rail", h, nr)


# 名前: 見本の中の升
VIEWS = {"row": (6, 0), "row2": (15, 0), "corner": (20, 2), "col": (20, 9), "col2": (20, 15), "junction": (8, 7),
         "diag": (4, 12), "diag2": (13, 12), "slope": (5, 19), "slope2": (15, 19), "slope3": (24, 4), "slope4": (24, 15)}
kw = {"night": True} if night else {}
with Game(env, "flat_1024_left_3", port, simuconf_extra=["show_names = 0"], drive="right", **kw) as g:
    places = {"summer": (60, 60, 0), "snow": (572, 60, 8), "public": (60, 100, 0)}
    if night:
        places = {"night": (60, 60, 0)}
    for season, (ox, oy, h) in places.items():
        scene(g, ox, oy, h, 1 if season == "public" else 0)
    g.wait_month(6)
    g.settle(15)
    g.wait_month(6)
    for row in log:
        if row[4] not in ("null", None):
            print("failed", row, flush=True)
    colors = {"blue": None, "red": (67, 167), "third": (139, 167)}
    if night:
        colors = {"blue": None, "red": (67, 167)}
    for color, pos in colors.items():
        if pos:
            g.sq("gui.close_all_windows(); return gui.open_dialog_tool(10)")
            time.sleep(1)
            g.sq("gui.click(200,100)")
            time.sleep(1)
            g.sq(f"gui.click({pos[0]},{pos[1]})")
            time.sleep(1)
            g.sq("gui.close_all_windows()")
        for season, (ox, oy, h) in places.items():
            if season == "public" and color != "blue":
                continue
            zooms = {"1x": 3, "2x": 0, "half": 4} if color != "third" else {"1x": 3}
            for name, (x, y) in VIEWS.items():
                for label, zoom in zooms.items():
                    g.capture_at(f"{out}/{season}_{color}_{name}_{label}.png", ox + x, oy + y, zoom)
    g.check_fatal()
print("shots done", flush=True)
