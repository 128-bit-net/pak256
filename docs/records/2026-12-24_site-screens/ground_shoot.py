"""#209 の shoot.py を基にした、#1048 の地面の画面の撮り直し。MIT License。

#1048 の違い: 雪線と壁（ground・hills）は保存データを flat_1024_left_3 にする（高さで決まる気候の帯が前の画面と同じに出る）。
slopes（1 段・2 段の坂の丘だけ）は flat_512_left_v64 のままで、slopes と hills は画面の高さを 1200 にする（900 では丘の下が切れる）。
ページの切り出しは crop.py。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-24_site-screens/ground_shoot.py ground <検証環境> <ポート> <出力の親フォルダ>/tg2_ground
    python -X utf8 docs/records/2026-12-24_site-screens/ground_shoot.py hills  <検証環境> <ポート> <出力の親フォルダ>/tg2_hills
    python -X utf8 docs/records/2026-12-24_site-screens/ground_shoot.py slopes <検証環境> <ポート> <出力の親フォルダ>/tg3
MCP のクライアントは環境変数 MCP_CLIENT（docs/game-check.md）。保存データは slopes が flat_512_left_v64、ほかは
flat_1024_left_3 の写し。#1048 の木の画面は、この台本でなく #209 の shoot.py（flat_512_left_v64）で撮った。
検証用の地図は左側通行なので、設定の窓で右側通行に切り替えて確かめてから撮る（切り替え方は
2026-12-01_signal-right-side-screens/shoot.py と同じ）。

trees: 気候ごとの区画に森を作り、区画ごとの木の名前と本数を数え、4 季節を撮る。1 升に 1 本ずつ植えた木の
       並びを、樹齢が 0・6・12・17 年の夏に撮る（育ちの段の切り替わり）。
ground: 2026-11-26 の気候の地面の地形（terrain.nut）に、雪線を超える台地と壁を足して撮る。terrain.nut の丘は 1 段の坂だけ
        （「2 段の丘」は 1 段の坂の輪が 2 重）。
hills: 上が平らな 3×3 升の丘を 1 段の坂と 2 段の坂で作って同じ見方で撮り、雪線を超える台地の全体を撮る。
       丘と、台地の角の対角の升の、坂の番号と底の高さを log.txt に書く。
出力の log.txt に、設定の値・区画ごとの木の数・樹齢を書く。
"""
import os
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
mode, env, port, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), os.path.abspath(sys.argv[4])
os.makedirs(out, exist_ok=True)
BOXES = {"drive_left": 135, "signals_on_left": 157}  # チェックの、窓の上端からの y（x は左端から 14）
ON, OFF = (96, 144, 184), (248, 248, 248)  # チェックの中心の画素
N, X0, Y0, STEP = 14, 100, 100, 22
# 区画の名前、気候の番号、地面を上げる段数
PLOTS = [("tropic", 2, 0), ("desert", 1, 0), ("mediterran", 3, 0), ("temperate", 4, 0),
         ("tundra", 5, 0), ("arctic", 7, 0), ("temperate_high", 4, 14)]
ROCKY = (100, 130)
GROW = (130, 132)  # 1 升 1 本の並び
SPECIES = ["zelkova", "cedar", "birch", "pine", "palm", "kapok", "acacia", "spruce"]


def log(*a):
    line = " ".join(str(v) for v in a)
    print(line, flush=True)
    with open(os.path.join(out, "log.txt"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def open_settings(g, path):
    for attempt in range(8):
        if attempt % 3 == 0:
            g.sq("gui.close_all_windows(); gui.open_dialog_tool(27); return 1")
        time.sleep(2.5)
        box = g.sq('local r=""; foreach (w in gui.get_windows()) if (w.top) r=w.bounds.x+","+w.bounds.y+","+w.bounds.h; return r')
        if not box:
            continue
        wx, wy, wh = (int(v) for v in box.split(","))
        if wh < 600:
            continue
        g.capture(path)
        im = Image.open(path).convert("RGB")
        if all(im.getpixel((wx + 14, wy + y)) in (ON, OFF) for y in BOXES.values()):
            return im, wx, wy
    raise RuntimeError(f"設定の窓が読めない: {path}")


def close(g):
    g.sq("gui.close_all_windows(); return 1")
    time.sleep(1.5)


def read(g, name):
    im, wx, wy = open_settings(g, os.path.join(out, name))
    values = {k: int(im.getpixel((wx + 14, wy + y)) == ON) for k, y in BOXES.items()}
    values["api_drive_on_left"] = g.sq("return settings.get_drive_on_left()")
    close(g)
    return values


def right_hand(g):
    before = read(g, "setting_before.png")
    im, wx, wy = open_settings(g, os.path.join(out, "setting_open.png"))
    for k, y in BOXES.items():
        if before[k]:
            g.sq(f"gui.click({wx + 14}, {wy + y}); return 1")
            time.sleep(1.5)
    close(g)  # 本体は窓を閉じたときに値を入れる
    after = read(g, "setting_after.png")
    if after["drive_left"] or after["signals_on_left"] or after["api_drive_on_left"] != "false":
        raise RuntimeError(f"切り替わっていない: {after}")
    log("設定: 切り替える前", before, "後", after)


def shot(g, x, y, name, zoom=3, z=0):
    g.sq(f"gui.set_zoom({zoom}); gui.close_all_windows(); gui.jump(coord3d({x},{y},{z})); return 1")
    time.sleep(3)
    g.capture(os.path.join(out, name + ".png"))


def raise_plateau(g, x1, y1, x2, y2, lift):
    g.sq(f"local pl = player_x(0); for (local k = 0; k < {lift}; k++) for (local x = {x1}; x <= {x2}; x++) "
         f"for (local y = {y1}; y <= {y2}; y++) command_x.grid_raise(pl, coord3d(x, y, k)); return 1", timeout=280)


def count_trees(g, x1, y1, x2, y2):
    return g.sq(
        f'local c = {{}}; for (local x = {x1}; x <= {x2}; x++) for (local y = {y1}; y <= {y2}; y++) '
        '{ local t = square_x(x, y).get_ground_tile(); foreach (o in t.get_objects()) if (o.get_type() == mo_tree) '
        '{ local n = o.get_desc().get_name(); if (n in c) c[n]++; else c[n] <- 1 } } '
        'local r = ""; foreach (k, v in c) r += k + "=" + v + " "; return r')


def now(g):
    return int(g.sq("local t = world.get_time(); return t.year * 12 + t.month"))


def wait_until(g, target, speed=256):
    """通算の月（年 × 12 + 月）が target になるまで早送りする。"""
    g.sq(f"debug.set_game_speed({speed}); return 1")
    deadline = time.time() + 1500
    try:
        while now(g) < target:
            if time.time() > deadline:
                raise RuntimeError("月が進まない")
            time.sleep(1)
    finally:
        g.sq("debug.set_game_speed(1); return 1")


def trees(g):
    centers = {}
    for idx, (name, climate, lift) in enumerate(PLOTS):
        x, y = X0 + idx * STEP, Y0
        if lift:
            raise_plateau(g, x - 1, y - 1, x + N + 1, y + N + 1, lift)
        g.climate(x, y, x + N - 1, y + N - 1, climate, z=lift, timeout=120)
        r = g.sq(f'return command_x(tool_forest).work(player_x(0), coord3d({x},{y},{lift}), coord3d({x + N - 1},{y + N - 1},{lift}), "")')
        centers[name] = (x + N // 2, y + N // 2)
        log("森", name, "->", r, count_trees(g, x, y, x + N - 1, y + N - 1))
    x, y = ROCKY
    g.climate(x, y, x + N - 1, y + N - 1, 6, timeout=120)
    r = g.sq(f'return command_x(tool_forest).work(player_x(0), coord3d({x},{y},0), coord3d({x + N - 1},{y + N - 1},0), "")')
    log("森 rocky ->", r, "[", count_trees(g, x, y, x + N - 1, y + N - 1), "]")
    centers["rocky"] = (x + N // 2, y + N // 2)

    # 1 升に 1 本ずつ、種類を列に並べて樹齢 0 で植える（引数の 1 文字目 1 = 気候を見ない、2 文字目 0 = 樹齢 0）
    gx, gy = GROW
    for i, s in enumerate(SPECIES):
        for j in range(4):
            r = g.sq(f'return command_x(tool_plant_tree).work(player_x(1), coord3d({gx + i * 2},{gy + j * 2},0), "10,pak256_{s}")',
                     player_nr=1)
            if r not in ("None", "null", ""):
                log("植えられない", s, j, r)
    planted = now(g)
    grow_center = (gx + 7, gy + 3)
    age = f'foreach (o in square_x({gx},{gy}).get_ground_tile().get_objects()) if (o.get_type() == mo_tree) return o.get_age(); return -1'

    for season, month in (("summer", 6), ("autumn", 9), ("winter", 0), ("spring", 3)):
        g.wait_month(month)
        time.sleep(8)
        for name, (cx, cy) in centers.items():
            lift = 14 if name == "temperate_high" else 0
            shot(g, cx, cy, f"{name}_{season}", z=lift)
        log("撮影", season, "通算の月", now(g))
    g.wait_month(6)
    time.sleep(8)
    shot(g, *grow_center, "grow_start")
    log("育ち start 樹齢(月)", g.sq(age), "植えてから", now(g) - planted)
    for years in (6, 12, 17):
        wait_until(g, planted - planted % 12 + 6 + years * 12)
        time.sleep(8)
        shot(g, *grow_center, f"grow_{years}y")
        log("育ち", years, "年 樹齢(月)", g.sq(age))


def ground(g):
    g.wait_month(6)
    nut = os.path.join(HERE, "..", "2026-11-26_climate-ground-screens", "terrain.nut")
    log("terrain.nut ->", g.sq_file(nut, timeout=280))
    # 雪線を超える台地（周りは温帯の斜面）
    raise_plateau(g, 40, 140, 56, 156, 14)
    # 壁: 地面を段ごと持ち上げる
    r = g.sq('local pl = player_x(0); local r = ""; for (local x = 60; x <= 63; x++) for (local y = 100; y <= 103; y++) '
             '{ local e = command_x.set_slope(pl, coord3d(x, y, 0), slope.all_up_slope); if (e) r += e } '
             'local e2 = command_x.set_slope(pl, coord3d(61, 101, 1), slope.all_up_slope); if (e2) r += e2; return r')
    log("壁 ->", r)
    time.sleep(3)
    for i, name in enumerate(("desert", "tropic", "mediterran", "temperate", "tundra", "rocky", "arctic")):
        shot(g, 103 + 8 * i, 103, f"flat_{name}")
    shot(g, 128, 104, "flat_border", zoom=3)
    for i, name in ((1, "desert"), (4, "temperate"), (6, "rocky"), (7, "arctic")):
        shot(g, 104 + 14 * (i - 1), 124, f"slope1_{name}")
        shot(g, 105 + 14 * (i - 1), 145, f"slope2_{name}")
    for name, x in (("desert", 106), ("temperate", 136), ("arctic", 166), ("tundra", 196)):
        shot(g, x, 176, f"coast_{name}")
    shot(g, 48, 148, "snowline", zoom=8, z=7)
    shot(g, 40, 156, "snowline_near", z=6)
    shot(g, 62, 102, "walls")


def tiles_info(g, tiles):
    """升ごとの「座標:坂の番号@底の高さ」。"""
    items = ", ".join(f"[{x},{y}]" for x, y in tiles)
    return g.sq(f'local r = ""; foreach (p in [{items}]) {{ local t = square_x(p[0], p[1]).get_ground_tile(); '
                'r += p[0] + "," + p[1] + ":" + t.get_slope() + "@" + t.z + " " } return r')


def slopes(g):
    g.wait_month(6)
    for name, x0, lift in (("hill_single", 200, 1), ("hill_double", 214, 2)):
        raise_plateau(g, x0, 160, x0 + 3, 163, lift)
        shot(g, x0 + 2, 162, name)


def hills(g):
    """比べやすい小さい丘（上は平らな 3×3 升）を、1 段の坂と 2 段の坂で作って同じ見方で撮る。
    雪線を超える台地（上は 2×2 升）の全体と、台地の角の升の坂の番号も取る。"""
    g.wait_month(6)
    for name, x0, lift in (("hill_single", 200, 1), ("hill_double", 214, 2)):
        raise_plateau(g, x0, 160, x0 + 3, 163, lift)
        log(name, "坂:", tiles_info(g, [(x0 - 1, 159), (x0 + 1, 159), (x0 + 3, 159), (x0 + 3, 161), (x0 + 3, 163),
                                       (x0 + 1, 163), (x0 - 1, 163), (x0 - 1, 161), (x0 + 1, 161)]))
        shot(g, x0 + 2, 162, name)
    raise_plateau(g, 40, 150, 42, 152, 14)
    log("台地の北の角の対角:", tiles_info(g, [(40 - k, 150 - k) for k in range(1, 8)]))
    log("台地の南の角の対角:", tiles_info(g, [(41 + k, 151 + k) for k in range(1, 8)]))
    log("台地の西の角の対角:", tiles_info(g, [(40 - k, 151 + k) for k in range(1, 8)]))
    log("台地の東の角の対角:", tiles_info(g, [(41 + k, 150 - k) for k in range(1, 8)]))
    for zoom in (6, 7, 8, 9):
        shot(g, 41, 151, f"snow_zoom{zoom}", zoom=zoom, z=7)


SAVE = "flat_512_left_v64" if mode == "slopes" else "flat_1024_left_3"
SIZE = "1600x1200" if mode in ("slopes", "hills") else "1600x900"
with Game(env, SAVE, port, screensize=SIZE, work=os.path.join(out, "_w"), simuconf_extra=["show_names = 0"]) as g:
    g.wait_month(6)
    right_hand(g)
    {"trees": trees, "ground": ground, "hills": hills, "slopes": slopes}[mode](g)
    log("done")
    if g.left_over:
        sys.exit(1)
