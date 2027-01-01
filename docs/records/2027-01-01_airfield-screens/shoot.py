"""#1716 の確かめ（OTRP v65）。草地の発着場を置いて撮り、客を運ぶかを測る。
引数: 検証環境 pakのフォルダ ポート 場面（photo・night・pax1900・pax1910・plane・rot（道具のカーソル・飛行船の 4 向き・地図を回した向き））"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ["PAK256_GAME_EXE"] = "sim-WinGDI64-OTRPv65.exe"
from game import Game, jump_center  # noqa: E402

env, pak, port, scene = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
OUT = os.path.join(ROOT, "work", "airfield-shots")
os.makedirs(OUT, exist_ok=True)

# 停まる升 (x, y) と、格納庫の升への向き (dx, dy)。格納庫の向きが 4 通りになる
PADS = [[4, 6, 2, 0], [16, 6, 0, 2], [28, 6, -2, 0], [40, 8, 0, -2]]

PUT = r'''
local pl = player_x(0);
local s = "";
local d = null;
foreach (q in building_desc_x.get_building_list(building_desc_x.depot)) if (q.get_name() == "pak256_airfield_hangar") d = q;
foreach (a in PADS) {
  local x = X0 + a[0], y = Y0 + a[1];
  local e = command_x(tool_build_way).work(pl, coord3d(x, y, Z0), coord3d(x + a[2], y + a[3], Z0), "pak256_taxiway_grass");
  local f = command_x(tool_build_station).work(pl, coord3d(x, y, Z0), "pak256_airfield_stop");
  local h = command_x.build_depot(pl, coord3d(x + a[2], y + a[3], Z0), d);
  if (e != null || f != null || h != null) s += x + "," + y + " way=" + e + " stop=" + f + " depot=" + h + " ";
}
return "put " + s;
'''
# i 番目の発着場の格納庫から車両を出して、自分の乗り場に停める（WAIT が 100 なら客を待って動かない）
CAR = r'''
local pl = player_x(0);
local v = null;
foreach (q in vehicle_desc_x.get_available_vehicles(wt_air)) if (q.get_name() == VEHICLE) v = q;
if (v == null) return "no vehicle " + VEHICLE;
local a = PADS[I], b = PADS[J];
local depot = depot_x(X0 + a[0] + a[2], Y0 + a[1] + a[3], Z0);
depot.append_vehicle(pl, convoy_x(0), v);
local list = depot.get_convoy_list();
local cnv = list[list.len() - 1];
local sc = schedule_x(wt_air, [schedule_entry_x(coord3d(X0 + a[0], Y0 + a[1], Z0), WAIT, 0), schedule_entry_x(coord3d(X0 + b[0], Y0 + b[1], Z0), WAIT, 0)]);
sc.flags = sc.flags | 128;
cnv.change_schedule(pl, sc);
depot.start_convoy(pl, cnv);
return "car " + VEHICLE;
'''
TOWN = ('local e = command_x(tool_add_city).work(player_x(1), coord3d(CX, CY, Z0)); if (e != null) return "city: " + e; '
        'local l = city_list_x(); local n = 0; foreach (c in l) n++; foreach (k, c in l) if (k == n - 1) c.change_size(CS); return "town"')


def head(x0, y0, z0=0, pads=PADS):
    return f"X0 <- {x0}; Y0 <- {y0}; Z0 <- {z0}; PADS <- {pads};\n"


def run(g, code, **kw):
    r = g.sq(code, timeout=90, **kw)
    print(r, flush=True)
    return r


def car(g, h, i, j, vehicle, wait):
    run(g, h + f'VEHICLE <- "{vehicle}"; I <- {i}; J <- {j}; WAIT <- {wait};\n' + CAR)


def town(g, x, y, z, size):
    run(g, TOWN.replace("CX", str(x)).replace("CY", str(y)).replace("Z0", str(z)).replace("CS", str(size)), player_nr=1)


def shot(g, name, x, y, zoom=3):
    g.capture_at(os.path.join(OUT, name + ".png"), x, y, zoom=zoom)


def park(g, h):
    for i, v in enumerate(("pak256_balloon", "pak256_airship", "pak256_balloon", "pak256_airship")):
        if i < 3:
            car(g, h, i, (i + 1) % 4, v, 100)


opts = dict(pak_dir=pak, simuconf_extra=["show_names = 0"])
if scene in ("photo", "night"):
    with Game(env, "flat_1024_left_3", port, start_year=1910, night=scene == "night", **opts) as g:
        x0, y0 = 100, 100
        sides = ((x0, y0, 0),) if scene == "night" else ((x0, y0, 0), (x0 + 512, y0, 8))
        for sx, sy, sz in sides:
            run(g, head(sx, sy, sz) + PUT)
        town(g, x0 + 10, y0 + 18, 0, 600)
        g.wait_built()
        for sx, sy, sz in sides:
            park(g, head(sx, sy, sz))
        g.settle(10, speed=4)
        if scene == "night":
            for i, (px, py) in enumerate(((5, 6), (16, 7), (27, 6), (40, 7))):
                g.pause_at_night()
                shot(g, f"night_{i}", x0 + px, y0 + py)
        else:
            for sx, sy, tag in ((x0, y0, "summer"), (x0 + 512, y0, "snow")):
                for i, (px, py) in enumerate(((5, 6), (16, 7), (27, 6), (40, 7))):
                    shot(g, f"{tag}_{i}", sx + px, sy + py)
                shot(g, f"{tag}_half", sx + 16, sy + 7, zoom=7)
            shot(g, "edge_1x", x0 + 5, y0 + 8)
            # 踏み跡のつなぎ目（輪・曲がり・分岐・十字・行き止まり）と坂
            J = r'''
local pl = player_x(0); local s = "";
foreach (a in [[0,0,8,0],[8,0,8,6],[8,6,0,6],[0,6,0,0],[4,0,4,8],[0,3,11,3]]) {
  local e = command_x(tool_build_way).work(pl, coord3d(X0+a[0], Y0+a[1], Z0), coord3d(X0+a[2], Y0+a[3], Z0), "pak256_taxiway_grass");
  if (e != null) s += "" + e + " ";
}
return "joints " + s;
'''
            for sx, sy, sz, tag in ((x0, y0 + 40, 0, "summer"), (x0 + 512, y0 + 40, 8, "snow")):
                run(g, head(sx, sy, sz) + J)
                shot(g, f"joint_{tag}", sx + 5, sy + 4)
            for sx, sy, sz, tag in ((x0 + 40, y0 + 40, 0, "summer"), (x0 + 552, y0 + 40, 8, "snow")):
                run(g, head(sx, sy, sz) + r'''
local pl = player_x(1); local s = "";
for (local i = 4; i <= 7; i++) for (local j = 2; j <= 5; j++) { local e = command_x.grid_raise(pl, coord3d(X0+i, Y0+j, Z0)); if (e != null) s += "" + e + " "; }
local e = command_x(tool_build_way).work(player_x(0), coord3d(X0, Y0+3, Z0), coord3d(X0+11, Y0+3, Z0), "pak256_taxiway_grass");
return "slope raise=" + s + " way=" + e;
''', player_nr=1)
                shot(g, f"slope_{tag}", sx + 5, sy + 3)
            # 航空の道具の並び（アイコン）
            g.sq("gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d(%d,%d,0)); gui.click(552, 24); return 1" % (x0 + 5, y0 + 6))
            time.sleep(2)
            g.capture(os.path.join(OUT, "toolbar.png"))
elif scene.startswith("pax"):
    year = int(scene[3:])
    vehicle = "pak256_balloon" if year == 1900 else "pak256_airship"
    pads = [[0, 0, 2, 0], [40, 0, -2, 0]]
    with Game(env, "flat_1024_left_3", port, start_year=year, **opts) as g:
        h = head(100, 100, 0, pads)
        run(g, h + PUT)
        town(g, 100, 107, 0, 1500)
        town(g, 140, 107, 0, 1500)
        g.wait_built()
        car(g, h, 0, 1, vehicle, 0)
        stat = ('local s = "year=" + world.get_time().year + "/" + world.get_time().month; foreach (c in world.get_convoy_list()) { local t = 0; '
                'foreach (v in c.get_transported_goods()) t += v; local p = c.get_pos(); s += " pos=" + p.x + "," + p.y + " transported=" + t; } return s')
        for _ in range(4):
            g.settle(20)
            run(g, stat)
        shot(g, f"pax{year}", 103, 103)
elif scene == "plane":
    # 乗り場は 1929 年に置き、1 年進めて旅客機（1930 年から）を停める
    with Game(env, "flat_1024_left_3", port, start_year=1929, step_year=True, **opts) as g:
        h = head(100, 100)
        run(g, h + PUT)
        g.step_years(1)
        g.wait_built()
        car(g, h, 0, 1, "pak256_airliner", 100)
        car(g, h, 2, 3, "pak256_airliner", 100)
        g.settle(8, speed=4)
        shot(g, "plane", 105, 106)
        shot(g, "plane_2", 127, 106)
elif scene == "rot":
    with Game(env, "flat_1024_left_3", port, start_year=1910, **opts) as g:
        h = head(100, 100)
        run(g, h + PUT)
        run(g, 'local e = command_x(tool_build_way).work(player_x(0), coord3d(100,130,0), coord3d(103,130,0), "pak256_taxiway_grass"); return "way=" + e')
        g.wait_built()
        # 道具のカーソル（航空のメニューは左から道・撤去・格納庫・発着場）
        for name, x, tile in (("cursor_way", 24, (101, 133)), ("cursor_hangar", 120, (102, 136)), ("cursor_stop", 168, (106, 136))):
            g.sq("gui.close_all_windows(); gui.click(552, 24); return 1")
            time.sleep(2)
            g.sq(f"gui.click({x}, 103); return 1")
            time.sleep(2)
            g.sq(f"gui.set_zoom(3); gui.jump(coord3d({tile[0]},{tile[1]},0)); return 1")
            time.sleep(2)
            cx, cy = jump_center(3, g.screensize)
            g.sq(f"gui.click({cx}, {cy}); return 1")
            time.sleep(2)
            g.capture(os.path.join(OUT, name + ".png"), keep_mark=True)
        for i in range(4):   # 飛行船を 4 向きに停める
            car(g, h, i, (i + 1) % 4, "pak256_airship", 100)
        g.settle(10, speed=4)
        for i, (px, py) in enumerate(((4, 6), (16, 7), (28, 6), (40, 7))):
            shot(g, f"ship_{i}", 100 + px, 100 + py)
        g.sq("gui.close_all_windows(); gui.click(1511, 24); return 1")   # 地図を 90 度回す
        time.sleep(2)
        shot(g, "rot_1", 105, 106)
