"""産業・商店の向きの見本を撮る台本（#1418）。向きを足した物の確かめに使い回す。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-28_four-directions-screens/shoot.py <検証環境> <ポート> <出力フォルダ>
出力は判定に使う図（1-向きと地図の回転〜4-雪）と、煙（製材所）と滑車（炭鉱）の動く絵（gif）。約 5 分。
夜の絵は、ここで残る dirs.sve を「--night」のゲーム（game.py）で開いて同じ位置を撮る。
ほかの産業・商店を撮るときは、下の名前と位置を差し替える（駅・線路は煙と滑車を動かすための物）。
"""
import os
import shutil
import sys
import time

from PIL import Image

sys.path.insert(0, os.path.abspath("tools"))
import game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
os.makedirs(out, exist_ok=True)
WAY, FREIGHT, DEPOT = "pak256_rail", "pak256_freight_station", "pak256_rail_depot"
TRAIN = ["pak256_diesel_loco", "pak256_log_wagon", "pak256_log_wagon"]
YS = (100, 118, 136, 154)          # 向きごとの線の y
X0, LEN = 90, 40
SAWX, FORX, FURX = 125, 95, 131
MINES = [(60, 100 + 8 * n) for n in range(4)]
SHOPX, SHOPY = 60, 140
SNOW = (60, 170)                   # 降雪の升に置く組の左上
CASES = (("s", 0, 1), ("e", 1, 0), ("n", 0, -1), ("w", -1, 0), ("se", 1, 1), ("none", None, None), ("sw", -1, 1), ("ne", 1, -1), ("nw", -1, -1))


def at(x, y):
    return f"coord3d({x},{y},0)"


def build(g):
    pl = "player_x(0)"
    print("city", g.sq("return command_x(tool_add_city).work(player_x(1), coord3d(200,200,0))", player_nr=1))
    for n, y in enumerate(YS):
        code = [f'local pl = {pl}; local s = "";',
                f's += command_x(tool_build_way).work(pl, {at(X0, y)}, {at(X0 + LEN, y)}, "{WAY}") + " ";']
        for sx in (X0 + 4, X0 + 33):
            for i in range(3):
                code.append(f's += command_x(tool_build_station).work(pl, {at(sx + i, y)}, "{FREIGHT}") + " ";')
        dx = X0 + 20
        code += [f'command_x(tool_build_way).work(pl, {at(dx, y + 1)}, {at(dx, y)}, "{WAY}");',
                 'local d = null; foreach (x in building_desc_x.get_building_list(building_desc_x.depot)) '
                 f'if (x.get_name() == "{DEPOT}") d = x;',
                 f's += command_x.build_depot(pl, {at(dx, y + 1)}, d) + " ";',
                 f's += command_x(tool_build_factory).work(pl, {at(FORX, y - 4)}, "00200,pak256_forest_plantation") + " ";',
                 f's += command_x(tool_build_factory).work(pl, {at(SAWX, y - 3)}, "0{n}200,pak256_sawmill") + " ";',
                 f's += command_x(tool_build_factory).work(pl, {at(FURX, y - 3)}, "00200,pak256_furniture_factory") + " ";',
                 'return s']
        print("line", n, g.sq(" ".join(code), timeout=90))
        print("link", g.sq(f'return command_x(tool_link_factory).work({pl}, {at(FORX, y - 4)}, {at(SAWX, y - 3)}, "")'),
              g.sq(f'return command_x(tool_link_factory).work({pl}, {at(SAWX, y - 3)}, {at(FURX, y - 3)}, "")'))
    for n, (x, y) in enumerate(MINES):
        print("mine", n, g.sq(f'return command_x(tool_build_factory).work({pl}, {at(x, y)}, "0{n}200,pak256_coal_mine")'))
    for i, (name, dx, dy) in enumerate(CASES):
        x, y = SHOPX + 5 * i, SHOPY
        if dx:                                   # 角は 2 本、道なしは引かない
            g.city_road(x + dx, y - 1, x + dx, y + 1)
        if dy:
            g.city_road(x - 1, y + dy, x + 1, y + dy)
        print("shop", name, g.sq(f'return command_x(tool_build_house).work(player_x(1), {at(x, y)}, "1Apak256_shop")', player_nr=1))
    # 降雪の組
    sx, sy = SNOW
    print("snow", g.climate(sx - 2, sy - 2, sx + 40, sy + 14, "arctic"))
    for n in range(4):
        print(g.sq(f'return command_x(tool_build_factory).work({pl}, {at(sx + 4 * n, sy)}, "0{n}200,pak256_sawmill")'),
              g.sq(f'return command_x(tool_build_factory).work({pl}, {at(sx + 4 * n, sy + 6)}, "0{n}200,pak256_coal_mine")'))
        x = sx + 20 + 4 * n
        dx, dy = ((0, 1), (1, 0), (0, -1), (-1, 0))[n]
        if dx:
            g.city_road(x + dx, sy - 1, x + dx, sy + 1)
        else:
            g.city_road(x - 1, sy + dy, x + 1, sy + dy)
        print(g.sq(f'return command_x(tool_build_house).work(player_x(1), {at(x, sy)}, "1Apak256_shop")', player_nr=1))
    for n, y in enumerate(YS):
        sched = ", ".join(f"schedule_entry_x({at(x, y)}, {load}, 0)" for x, load in ((X0 + 5, 30), (X0 + 34, 0)))
        code = ['local pick = function(name) { foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) '
                'if (v.get_name() == name) return v; return null; };',
                f"local depot = depot_x({X0 + 20}, {y + 1}, 0); local pl = player_x(0);",
                f'depot.append_vehicle(pl, convoy_x(0), pick("{TRAIN[0]}"));',
                "local list = depot.get_convoy_list(); local cnv = list[list.len() - 1];"]
        code += [f'depot.append_vehicle(pl, cnv, pick("{t}"));' for t in TRAIN[1:]]
        code += [f"cnv.change_schedule(pl, schedule_x(wt_rail, [{sched}]));", "depot.start_convoy(pl, cnv); return 1;"]
        print("train", g.sq(" ".join(code), timeout=60))


def views():
    """(名前, x, y)。撮る位置は産業・商店の足元の中心。"""
    out = [(f"saw{n}", SAWX + 1, y - 2) for n, y in enumerate(YS)]
    out += [(f"mine{n}", x + 1, y + 1) for n, (x, y) in enumerate(MINES)]
    out += [(f"shop-{name}", SHOPX + 5 * i, SHOPY) for i, (name, _, _) in enumerate(CASES)]
    sx, sy = SNOW
    out += [(f"snowsaw{n}", sx + 4 * n + 1, sy + 1) for n in range(4)]
    out += [(f"snowmine{n}", sx + 4 * n + 1, sy + 7) for n in range(4)]
    out += [(f"snowshop{n}", sx + 20 + 4 * n, sy) for n in range(4)]
    return out


def shot(g, name, x, y, tag, box=(720, 560)):
    path = os.path.join(out, "full.png")
    cx, cy = g.capture_at(path, x, y, 3)
    with Image.open(path) as img:
        cell = img.convert("RGB").crop((cx - box[0] // 2, cy - box[1] * 2 // 3, cx + box[0] // 2, cy + box[1] // 3))
    cell.save(os.path.join(out, f"{tag}-{name}.png"))


def movie(g, name, x, y, tag, count=12, wait=0.3):
    g.jump(x, y, 3)
    cx, cy = g.jump(x, y, 3)
    frames = []
    for _ in range(count):
        time.sleep(wait)
        path = os.path.join(out, "full.png")
        g.capture(path)
        with Image.open(path) as img:
            frames.append(img.convert("RGB").crop((cx - 300, cy - 360, cx + 300, cy + 160)))
    frames[0].save(os.path.join(out, f"{tag}-{name}.gif"), save_all=True, append_images=frames[1:], duration=300, loop=0)


def sheet(name, columns, tags):
    """tags の画像を columns 列に並べた図。"""
    images = [Image.open(os.path.join(out, t + ".png")).convert("RGB") for t in tags]
    w, h = images[0].size
    page = Image.new("RGB", (w * columns, h * ((len(images) + columns - 1) // columns)), (255, 255, 255))
    for i, im in enumerate(images):
        page.paste(im, (w * (i % columns), h * (i // columns)))
    page.thumbnail((2000, 2000))
    page.save(os.path.join(out, name + ".png"))


with game.Game(env, "flat_1024_left_3", port, simuconf_extra=["show_names = 0"]) as g:
    build(g)
    g.settle(30)
    g.sq("debug.set_game_speed(16); return 1")
    time.sleep(45)                     # 列車が丸太を運び、製材所が作り始めるのを待つ
    g.sq("debug.set_game_speed(1); return 1")
    for turn in range(4):
        for name, x, y in views():
            if turn and not (name.startswith("saw") or name.startswith("mine") or name.startswith("shop-s")):
                continue
            shot(g, name, x, y, f"r{turn}")
        # 煙は置いた向きごと、地図を回すたびに撮る。滑車は回す前だけ
        for name, x, y in views():
            if name.startswith("saw") or (turn == 0 and name.startswith("mine")):
                movie(g, name, x, y, f"r{turn}", 24)
        g.sq("return gui.click(1511, 24)")     # 地図を 90 度回すボタン（1600×900 の画面）。台本の座標は変わらない
        time.sleep(3)
    g.sq('return world.save_game("dirs")', timeout=300)
    shutil.copyfile(os.path.join(g.work, "save", "dirs.sve"), os.path.join(out, "dirs.sve"))

sheet("1-sawmill", 4, [f"r{t}-saw{n}" for t in range(4) for n in range(4)])   # 行 = 地図の回転、列 = 置いた向き
sheet("2-coalmine", 4, [f"r{t}-mine{n}" for t in range(2) for n in range(4)])
sheet("3-shop", 3, [f"r0-shop-{c}" for c, _, _ in CASES] + ["r1-shop-s", "r1-shop-se"])
sheet("4-snow", 4, [f"r0-snow{k}{n}" for k in ("saw", "mine", "shop") for n in range(4)])
