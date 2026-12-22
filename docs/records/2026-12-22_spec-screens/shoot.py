"""#914: 公開サイトの仕様の頁の画面の撮り直し。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-22_spec-screens/shoot.py <検証環境> <ポート> <出力フォルダ> <組>
組は road・stop・scaleroad・rail・scalerail・tram・gui・buildings・airlarge（時間がたつと冬になるので、組ごとに起動し直す）。MCP のクライアントは環境変数 MCP_CLIENT（docs/game-check.md）。
保存データは flat_1024_left_3 の写しで、右側通行に切り替えて夏（7 月）に撮る。
曲がりの線路・路面電車・モノレールの画面は tools/vehicle_check/ の道具で撮る（出力フォルダの名前は crop.py が読む）:
    python -X utf8 tools/vehicle_check/rail_curve_run.py --env <検証環境> --save flat_1024_left_3 --port <ポート> --drive right --out <親フォルダ>/rail_curve_run
    （tram_run.py・monorail_run.py も同じ形で、--out は <親フォルダ>/tram_run・<親フォルダ>/monorail_run）
出力は撮ったままの画面全体で、ページに載せる切り出しは crop.py。
"""
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, out, group = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]), sys.argv[4]
os.makedirs(out, exist_ok=True)


def shot(g, name, x, y, zoom=3, z=0):
    g.sq(f"gui.close_all_windows(); gui.set_zoom({zoom}); gui.jump(coord3d({x},{y},{z})); return 1")
    time.sleep(1.5)
    g.capture(os.path.join(out, name + ".png"))


def summer(g):
    """建設を待つ間に秋へ進むので、撮る前に夏へ合わせ直す（木の色）。"""
    g.wait_month(6, timeout=520)
    time.sleep(4)


def say(g, label, code, player_nr=0):
    r = g.sq(code, timeout=280, player_nr=player_nr)
    if r not in ("None", "null", "", "1"):
        print(label, "->", r, flush=True)
    return r


def house(g, name, x, y):
    say(g, name, f'return command_x(tool_build_house).work(player_x(1), coord3d({x},{y},0), "00{name}")', player_nr=1)


def plant(g, name, x, y):
    """成木を植える。樹齢は乱数（"11," の 2 文字目の 1）なので、苗木や老木なら抜いて植え直す（樹齢は月。192 以上 576 未満）。"""
    for _ in range(40):
        say(g, name, f'return command_x(tool_plant_tree).work(player_x(1), coord3d({x},{y},0), "11,{name}")', player_nr=1)
        age = g.sq(f"local t = square_x({x},{y}).get_ground_tile().find_object(mo_tree); return t ? t.get_age() : -1").strip()
        if 192 <= int(age) < 576:
            return
        say(g, "remove tree", f"return command_x(tool_remover).work(player_x(1), coord3d({x},{y},0))", player_nr=1)
    print("成木にならなかった:", name, x, y, flush=True)


def nut(g, path, head=""):
    with open(path, encoding="utf-8") as f:
        text = head + f.read()
    print(os.path.basename(path), g.sq(text, timeout=200), flush=True)


def rail(g, x1, y1, x2, y2, name="pak256_rail"):
    say(g, name, f'return command_x(tool_build_way).work(player_x(0), coord3d({x1},{y1},0), coord3d({x2},{y2},0), "{name}")')


def signal(g, x, y):
    say(g, "signal", f'return command_x.build_sign_at(player_x(0), coord3d({x},{y},0), sign_desc_x("pak256_rail_signal"))')


def depot(g, name, x, y, way):
    say(g, "depot way", f'return command_x(tool_build_way).work(player_x(0), coord3d({x},{y},0), coord3d({x},{y - 1},0), "{way}")')
    say(g, name, f'return command_x(tool_build_depot).work(player_x(0), coord3d({x},{y},0), "{name}")')


def park(g, wt, depot_pos, vehicles, stops):
    """車庫から編成を出し、1 つ目の駅で満載待ちにして止める（客も荷も無いので止まったままになる）。"""
    names = ", ".join(f'"{v}"' for v in vehicles)
    (sx, sy), (tx, ty) = stops
    say(g, "convoy", (
        f"local pl = player_x(0); local d = depot_x({depot_pos[0]},{depot_pos[1]},0); local cnv = convoy_x(0); local first = true;"
        f" foreach (n in [{names}]) {{ local v = null; foreach (c in vehicle_desc_x.get_available_vehicles({wt}))"
        f" if (c.get_name() == n) v = c; d.append_vehicle(pl, first ? convoy_x(0) : cnv, v);"
        f" if (first) {{ local l = d.get_convoy_list(); cnv = l[l.len() - 1]; first = false; }} }}"
        f" cnv.change_schedule(pl, schedule_x({wt}, [schedule_entry_x(coord3d({sx},{sy},0), 100, 0),"
        f" schedule_entry_x(coord3d({tx},{ty},0), 0, 0)])); d.start_convoy(pl, cnv); return 1"))


# ---- road: バス停・郵便のトラック・街の車・歩行者と、縮尺の道路の画面 ----
def road(g):
    nut(g, "tools/vehicle_check/road_stop_bus.nut")
    g.sq("foreach (c in city_list_x()) c.change_size(500); return 1")
    g.settle(20)
    cars = ("pak256_citycar_small", "pak256_citycar_sedan", "pak256_citycar_large")
    n = 0
    for x in range(63, 80):
        e = g.sq(f'local e = command_x(tool_add_citycar).work(player_x(1), coord3d({x},60,0), "{cars[n % 3]}");'
                 ' return e == null ? "ok" : e')
        if e.strip().endswith("ok"):
            n += 1
        if n >= 9:
            break
    print("citycars", n, flush=True)
    for i in range(14):
        time.sleep(1.0)
        shot(g, f"cars_{i:02d}", 66 + (i % 4) * 3, 60)
        shot(g, f"stop_{i:02d}", 60, 60)
    scan = ('local s=""; for(local x=45;x<=115;x++) for(local y=45;y<=75;y++){ local t=square_x(x,y).get_ground_tile(); '
            'if (t.find_object(mo_pedestrian)) s+=x+","+y+" "; } return s')
    got = 0
    for i in range(200):
        tiles = [tuple(map(int, p.split(","))) for p in g.sq(scan).split()]
        if not tiles:
            time.sleep(1)
            continue
        x, y = tiles[(i * 5) % len(tiles)]
        shot(g, f"ped_{got:02d}", x, y)
        got += 1
        time.sleep(1)
        if got >= 12:
            break
    print("peds", got, flush=True)


# ---- stop: 街のバス停に停まるバスと郵便のトラック（road-vehicles・road-trucks・road-citycars） ----
def stop_scene(g):
    nut(g, "tools/vehicle_check/road_stop_bus.nut")
    g.sq("foreach (c in city_list_x()) c.change_size(500); return 1")
    g.settle(20)
    cars = ("pak256_citycar_small", "pak256_citycar_sedan", "pak256_citycar_large")
    for i, x in enumerate(range(55, 68)):
        g.sq(f'command_x(tool_add_citycar).work(player_x(1), coord3d({x},60,0), "{cars[i % 3]}"); return 1')
    # バスと郵便のトラックがバス停の近くに来た時を撮る
    near = ('local s=""; foreach (c in world.get_convoy_list()) { local p = c.get_pos(); local n = c.get_vehicles()[0].get_name();'
            ' if (p.y == 60 && p.x >= 56 && p.x <= 64) s += n + ":" + p.x + " "; } return s')
    got = 0
    for i in range(600):
        r = g.sq(near)
        if "pak256_" in r:
            print(got, r, flush=True)
            shot(g, f"near_{got:02d}", 60, 60)
            got += 1
            time.sleep(0.7)
        if got >= 30:
            break
        time.sleep(0.3)


# ---- scaleroad: 縮尺の画面（道路）。道の脇に建物と木を並べ、停留所にバスと石炭のトラックを止める ----
def scale_road(g):
    g.city_road(147, 100, 172, 100)
    for x, name in ((158, "pak256_bus_stop"), (168, "pak256_bus_stop"), (162, "pak256_truck_stop"), (166, "pak256_truck_stop")):
        g.station(x, 100, name)
    say(g, "city", "return command_x(tool_add_city).work(player_x(1), coord3d(160,108,0))", player_nr=1)  # 街が無いと建物を置けない
    for name, x, y in (("pak256_house_small", 157, 99), ("pak256_house_small", 158, 98), ("pak256_shop", 160, 99),
                       ("pak256_apartment", 162, 99), ("pak256_workshop", 163, 102), ("pak256_office", 161, 102)):
        house(g, name, x, y)
    for name, x, y in (("pak256_broadleaf", 159, 98), ("pak256_cedar", 163, 101), ("pak256_birch", 163, 99)):
        plant(g, name, x, y)
    depot(g, "pak256_road_depot", 148, 101, "pak256_road_city")
    g.settle(25)
    park(g, "wt_road", (148, 101), ["pak256_bus"], ((158, 100), (168, 100)))
    park(g, "wt_road", (148, 101), ["pak256_coal_truck"], ((162, 100), (166, 100)))
    g.sq("debug.set_game_speed(8); return 1")
    time.sleep(8)
    g.sq("debug.set_game_speed(1); return 1")
    # 停留所の手前（南側）に街が建てた建物があると、バスが隠れる
    for x in range(154, 161):
        for y in (101, 102):
            g.sq(f"if (square_x({x},{y}).get_ground_tile().find_object(mo_building)) command_x(tool_remover).work(player_x(1), coord3d({x},{y},0)); return 1", player_nr=1)
    summer(g)
    shot(g, "scale_road_a", 160, 100)
    shot(g, "scale_road_b", 161, 100)


# ---- rail: 駅・信号・気動車の見本 ----
def station_line(g, signals):
    rail(g, 98, 100, 126, 100)
    for x in (110, 111, 112):
        g.station(x, 100, "pak256_train_station")
    g.station(122, 100, "pak256_train_station")
    for x in signals:
        signal(g, x, 100)
    say(g, "catenary", 'return command_x.build_wayobj(player_x(0), coord3d(98,100,0), coord3d(126,100,0), '
                       'wayobj_desc_x("pak256_rail_catenary"))')
    depot(g, "pak256_rail_depot", 100, 101, "pak256_rail")


def run_railcar(g):
    park(g, "wt_rail", (100, 101), ["pak256_railcar", "pak256_railcar_trailer"], ((111, 100), (122, 100)))
    g.sq("debug.set_game_speed(8); return 1")
    time.sleep(12)
    g.sq("debug.set_game_speed(1); return 1")


def rails(g):
    station_line(g, (109, 113))
    g.settle(25)
    run_railcar(g)
    summer(g)
    shot(g, "rail_station_z0", 111, 100, zoom=0)
    shot(g, "rail_station_z0b", 112, 100, zoom=0)
    shot(g, "rail_station_z0c", 113, 101, zoom=0)  # 手前の角が下の帯にかからない位置


# ---- scalerail: 縮尺の画面（線路） ----
def scale_rail(g):
    station_line(g, (107, 115))
    say(g, "city", "return command_x(tool_add_city).work(player_x(1), coord3d(108,110,0))", player_nr=1)
    for name, x, y in (("pak256_house_small", 109, 98), ("pak256_shop", 113, 98), ("pak256_workshop", 111, 102)):
        house(g, name, x, y)
    for name, x, y in (("pak256_cedar", 111, 98), ("pak256_broadleaf", 114, 101), ("pak256_cedar", 108, 101)):
        plant(g, name, x, y)
    g.settle(25)
    run_railcar(g)
    summer(g)
    shot(g, "scale_rail_a", 112, 100)
    shot(g, "scale_rail_b", 113, 100)


# ---- airlarge: 大型の滑走路・誘導路と路肩、端の飾り（air-large。組み方は site/spec/air.md の「大型の空港の組み方」） ----
def air_large(g):
    def lay(name, x1, y1, x2, y2):
        say(g, name, f'return command_x(tool_build_way).work(player_x(0), coord3d({x1},{y1},0), coord3d({x2},{y2},0), "pak256_{name}")')

    lay("runway_large", 60, 100, 78, 100)
    lay("runway_shoulder_ew_n", 60, 99, 78, 99)
    for a, b in ((60, 63), (65, 73), (75, 78)):
        lay("runway_shoulder_ew_s", a, 101, b, 101)
    lay("taxiway_large", 64, 100, 64, 104)
    lay("taxiway_large", 74, 100, 74, 104)
    lay("taxiway_large", 64, 104, 75, 104)
    lay("taxiway_large", 70, 104, 70, 107)
    for x in (63, 73):
        lay("taxiway_shoulder_nw", x, 101, x, 103)
    for x in (65, 75):
        lay("taxiway_shoulder_se", x, 101, x, 103)
    lay("taxiway_shoulder_nw", 65, 103, 73, 103)
    lay("taxiway_shoulder_outer_nw", 63, 103, 63, 104)
    lay("taxiway_shoulder_outer_se", 65, 105, 64, 105)
    lay("taxiway_shoulder_se", 65, 105, 69, 105)
    lay("taxiway_shoulder_se", 71, 105, 75, 105)
    lay("taxiway_shoulder_nw", 69, 105, 69, 107)
    lay("taxiway_shoulder_se", 71, 105, 71, 107)
    say(g, "stop", 'return command_x(tool_build_station).work(player_x(0), coord3d(70,107,0), "pak256_airport")')
    say(g, "hangar", 'return command_x(tool_build_depot).work(player_x(0), coord3d(75,104,0), "pak256_hangar")')

    def ext(name, x, y, rot=None):
        n = name if rot is None else f"{name},{rot}"
        say(g, f"{n} {x},{y}", f'return command_x(tool_build_station).work(player_x(0), coord3d({x},{y},0), "pak256_{n}")')

    # 進入灯は 4 升の長さ（向き 1・3 は東西、0 は南北）、端の飾り（過走帯）は 4×3 升。端の飾りは停留所の隣にしか置けないので、
    # 仮の進入灯を駅から両端までつないで過走帯を置き、仮の物を取り除いてから、本物の進入灯を置く
    temp = [(x, 108, 1) for x in (67, 63, 59, 55, 71, 75, 79)] + [(x, y, 0) for x in (55, 83) for y in (104, 100)]
    for x, y, rot in temp:
        ext("approach_lights", x, y, rot)
    ext("runway_overrun", 56, 99, 1)
    ext("runway_overrun", 79, 99, 3)
    for x, y, _ in temp:
        say(g, "remove", f"return command_x(tool_remover).work(player_x(0), coord3d({x},{y},0))")
    ext("approach_lights", 52, 100, 1)
    ext("approach_lights", 83, 100, 3)
    g.settle(25)
    park(g, "wt_air", (75, 104), ["pak256_airliner"], ((70, 107), (70, 107)))
    g.sq("debug.set_game_speed(4); return 1")
    time.sleep(6)
    g.sq("debug.set_game_speed(1); return 1")
    summer(g)
    shot(g, "air_large", 69, 103, zoom=7)


# ---- tram: 道路に重ねた路面軌道（road-tram） ----
def road_tram(g):
    g.city_road(100, 140, 116, 140)
    rail(g, 100, 140, 116, 140, "pak256_tram_track")
    for x in (107, 108):
        say(g, "tram stop", f'return command_x(tool_build_station).work(player_x(0), coord3d({x},140,0), "pak256_tram_stop")')
    say(g, "depot way", 'return command_x(tool_build_way).work(player_x(0), coord3d(97,140,0), coord3d(100,140,0), "pak256_tram_track")')
    say(g, "catenary", 'return command_x.build_wayobj(player_x(0), coord3d(97,140,0), coord3d(116,140,0), '
                       'wayobj_desc_x("pak256_tram_catenary"))')
    say(g, "depot", 'return command_x(tool_build_depot).work(player_x(0), coord3d(97,140,0), "pak256_tram_depot")')
    g.settle(25)
    park(g, "wt_tram", (97, 140), ["pak256_tram"], ((107, 140), (114, 140)))
    g.sq("debug.set_game_speed(8); return 1")
    time.sleep(10)
    g.sq("debug.set_game_speed(1); return 1")
    shot(g, "road_tram_z0", 107, 140, zoom=0)
    shot(g, "road_tram_z0b", 108, 140, zoom=0)
    shot(g, "road_tram_z0c", 109, 141, zoom=0)  # 手前の停留所の端が下の帯にかからない位置


def click(g, x, y, wait=1.5):
    g.sq(f"gui.click({x}, {y}); return 1")
    time.sleep(wait)


def way(g, x1, y1, x2, y2, extra="", z=0):
    say(g, "way", f'return command_x(tool_build_way).work(player_x(0), coord3d({x1},{y1},{z}), coord3d({x2},{y2},{z}), "pak256_road_city{extra}")')


def window(g):
    """いちばん上の窓の左上。"""
    r = g.sq('local r=""; foreach (w in gui.get_windows()) if (w.top) r=w.bounds.x+","+w.bounds.y; return r')
    return tuple(int(v) for v in r.split(","))


def dialog(g, nr):
    g.sq(f"gui.close_all_windows(); gui.open_dialog_tool({nr}); return 1")
    time.sleep(2)


# ---- gui: 建設中の地面・歩道の地面・トンネルの中・向きの矢印 ----
def gui_screens(g):
    say(g, "raise", "local pl = player_x(0); for (local k = 0; k < 2; k++) for (local x = 110; x <= 115; x++) "
                    "for (local y = 119; y <= 123; y++) command_x.grid_raise(pl, coord3d(x, y, 0)); return 1")
    rail(g, 100, 121, 109, 121)
    say(g, "tunnel", 'return command_x(tool_build_tunnel).work(player_x(0), coord3d(109,121,0), "pak256_rail_tunnel")')
    # 歩道のある道。夏は x=104〜118、雪は降雪の台地（x+512・高さ 8）の同じ形
    say(g, "raise", "local pl = player_x(0); for (local x = 110; x <= 112; x++) for (local y = 94; y <= 98; y++) "
                    "command_x.grid_raise(pl, coord3d(x, y, 0)); return 1")
    g.city_road(104, 96, 118, 96)
    say(g, "raise snow", "local pl = player_x(0); for (local x = 622; x <= 624; x++) for (local y = 94; y <= 98; y++) "
                         "command_x.grid_raise(pl, coord3d(x, y, 8)); return 1")
    g.city_road(616, 96, 630, 96, z=8)
    g.station(105, 96, "pak256_bus_stop")
    # 向きの矢印の場面: 夏は 3×3 の道（交差点と曲がり）、雪の台地は一方通行の曲がり
    for k in range(3):
        way(g, 140, 150 + k, 142, 150 + k)
        way(g, 140 + k, 150, 140 + k, 152)
    way(g, 640, 150, 644, 150, ",0,0,0,0", 8)
    way(g, 644, 150, 644, 154, ",0,0,0,0", 8)
    say(g, "city", "return command_x(tool_add_city).work(player_x(1), coord3d(180,130,0))", player_nr=1)
    for x, y, n in ((186, 128, "pak256_house_small"), (186, 130, "pak256_shop"), (186, 132, "pak256_workshop"),
                    (188, 128, "pak256_apartment"), (188, 130, "pak256_office"), (188, 132, "pak256_factory")):
        house(g, n, x, y)
    g.settle(20)
    # 透明度設定で街の建物・全部の建物を隠す
    dialog(g, 7)
    click(g, 157, 90)
    click(g, 15, 120)
    click(g, 637, 166)
    shot(g, "hide_city", 185, 130)
    dialog(g, 7)
    click(g, 157, 90)
    click(g, 637, 166)
    shot(g, "hide_all", 185, 130)
    dialog(g, 7)
    click(g, 157, 90)
    click(g, 15, 120)
    click(g, 637, 166)
    g.sq("gui.close_all_windows(); return 1")
    # 通れる向きの矢印（表示の設定の「交通設定」の show connected directions）
    dialog(g, 7)
    wx, wy = window(g)
    click(g, wx + 302, wy + 32)
    click(g, wx + 15, wy + 297)
    g.capture(os.path.join(out, "display.png"))
    shot(g, "arrow", 141, 151)
    shot(g, "arrow_snow", 643, 151, z=8)
    dialog(g, 7)
    click(g, wx + 302, wy + 32)
    click(g, wx + 15, wy + 297)
    # 建てた直後（停留所の建設中の地面）
    say(g, "road", 'return command_x(tool_build_way).work(player_x(0), coord3d(146,130,0), coord3d(154,130,0), "pak256_road_city")')
    shot(g, "construction_before", 150, 130)
    g.station(147, 130, "pak256_bus_stop")
    g.station(153, 130, "pak256_truck_stop")
    time.sleep(1)
    g.capture(os.path.join(out, "construction.png"))
    g.settle(20)
    shot(g, "sidewalk", 110, 96)
    shot(g, "sidewalk_snow", 622, 96, z=8)
    # 地下の表示（高さの切り取り）
    shot(g, "tunnel_ground", 111, 121)
    click(g, 1272, 24, 3)
    for i, step in enumerate((None, 1320, 1368)):
        if step:
            click(g, step, 24, 3)
        g.capture(os.path.join(out, f"tunnel_{i}.png"))


# ---- buildings: 街（夏・冬）と産業の連鎖 ----
def buildings(g):
    X0, Y0 = 60, 140
    rows = [["pak256_house_small", "pak256_house_wide", "pak256_row_house", "pak256_apartment"],
            ["pak256_shop", "pak256_store", "pak256_office"],
            ["pak256_workshop", "pak256_warehouse", "pak256_factory"]]
    say(g, "city", f"return command_x(tool_add_city).work(player_x(1), coord3d({X0},{Y0},0))", player_nr=1)
    free = [(X0 + dx, Y0 + dy) for dy in range(1, 9, 2) for dx in range(1, 9, 2)]
    for row in rows:
        for n in row:
            while True:
                x, y = free.pop(0)
                r = g.sq(f'return command_x(tool_build_house).work(player_x(1), coord3d({x},{y},0), "00{n}")', player_nr=1)
                if r in ("None", "null", ""):
                    break
                print(" skip", x, y, r, flush=True)
    say(g, "mine", f'return command_x(tool_build_factory).work(player_x(1), coord3d({X0 + 30},{Y0},0), "0050,pak256_coal_mine")', player_nr=1)
    say(g, "plant", f'return command_x(tool_build_factory).work(player_x(1), coord3d({X0 + 35},{Y0},0), "0050,pak256_coal_kraftwerk")', player_nr=1)
    # 木材と家具の連鎖（道路の北の脇に 4 つ）
    say(g, "road", f'return command_x(tool_build_way).work(player_x(0), coord3d(80,204,0), coord3d(112,204,0), "pak256_road_city")')
    for name, x, y in (("pak256_forest_plantation", 82, 200), ("pak256_sawmill", 87, 201),
                       ("pak256_furniture_factory", 92, 201), ("pak256_furniture_store", 97, 201)):
        say(g, name, f'return command_x(tool_build_factory).work(player_x(1), coord3d({x},{y},0), "0050,{name}")', player_nr=1)
    g.settle(25)
    for month, season in ((6, "summer"), (0, "winter")):
        g.wait_month(month)
        time.sleep(6)
        shot(g, f"{season}_town", X0 + 3, Y0 + 3, zoom=4)
        shot(g, f"{season}_industry", X0 + 35, Y0 + 1)
        shot(g, f"{season}_wood", 92, 202, zoom=3)
        shot(g, f"{season}_wood4", 92, 202, zoom=4)
        for z in (4, 5):
            shot(g, f"{season}_chain{z}", 91, 201, zoom=z)


GROUPS = {"road": road, "stop": stop_scene, "scaleroad": scale_road, "rail": rails, "scalerail": scale_rail, "tram": road_tram,
          "gui": gui_screens, "airlarge": air_large, "buildings": buildings}

with Game(env, "flat_1024_left_3", port, work=os.path.join(out, "_w"), drive="right",
          simuconf_extra=["show_names = 0"]) as g:
    g.wait_month(6, timeout=520)
    GROUPS[group](g)
    print("done", flush=True)
if g.left_over:
    sys.exit(1)
