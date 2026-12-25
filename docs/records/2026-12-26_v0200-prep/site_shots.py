"""#1239: サイトの画面 3 枚（鉄鋼の産業・ツールバー・ヘリポート）を撮る（使い捨て）。MIT License。

python -X utf8 work/1239/site_shots.py <検証環境> <ポート> <scene|toolbar>
撮った画面は work/1239/shots/。切り出しは site_crop.py。
"""
import json
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, what = sys.argv[1], int(sys.argv[2]), sys.argv[3]
OUT = os.path.abspath("work/1239/shots")
os.makedirs(OUT, exist_ok=True)
IX, IY = 100, 120  # 産業の原点（鉄鉱山の北西の角）
FACT = (("pak256_iron_mine", 0, 0), ("pak256_coal_mine", 4, -3), ("pak256_steel_mill", 5, 0), ("pak256_builders_yard", 4, 5))
PROD = {"pak256_iron_mine": 800, "pak256_coal_mine": 80, "pak256_steel_mill": 350, "pak256_builders_yard": 400}
HX, HY = 200, 200  # 格納庫つきの形の乗り場の升


def c(x, y):
    return f"coord3d({x},{y},0)"


def do(g, label, code):
    r = g.sq(f"local pl=player_x(0); return {code}", timeout=60)
    print(label, repr(r), flush=True)


def way(g, a, b, name):
    do(g, f"{name} {a}-{b}", f'command_x(tool_build_way).work(pl, {c(*a)}, {c(*b)}, "{name}")')


def pad(g, inner, outer):
    """離着陸場を外へ 2 升引き、外側の 1 升を取る。"""
    way(g, inner, outer, "pak256_heliport")
    do(g, f"撤去 {outer}", f'command_x(tool_remove_way).work(pl, {c(*outer)}, {c(*outer)}, "" + wt_air)')


def hangar(g, x, y):
    do(g, "hangar", '(function() { local d=null; foreach (b in building_desc_x.get_building_list(building_desc_x.depot)) '
       f'if (b.get_name()=="pak256_hangar") d=b; return command_x.build_depot(player_x(0), {c(x, y)}, d) }})()')


def stop(g, x, y, name):
    do(g, name, f'command_x(tool_build_station).work(pl, {c(x, y)}, "{name}")')


def heliports(g):
    x, y = HX, HY
    # 格納庫つきの形（4×2）
    pad(g, (x - 1, y), (x - 2, y))
    pad(g, (x + 2, y), (x + 3, y))
    way(g, (x - 1, y), (x + 2, y), "pak256_taxiway")
    way(g, (x + 1, y), (x + 1, y + 1), "pak256_taxiway")
    stop(g, x, y, "pak256_heliport_through")
    hangar(g, x + 1, y + 1)
    # 格納庫なしの形（3×1）
    y = HY + 4
    pad(g, (x - 1, y), (x - 2, y))
    pad(g, (x + 1, y), (x + 2, y))
    way(g, (x - 1, y), (x + 1, y), "pak256_taxiway")
    stop(g, x, y, "pak256_heliport_through")
    # 今の 3 升の形（3×2）
    x, y = HX + 3, HY + 3
    way(g, (x, y - 1), (x + 2, y - 1), "pak256_heliport")
    way(g, (x, y), (x + 2, y), "pak256_taxiway")
    way(g, (x + 1, y), (x + 1, y - 1), "pak256_taxiway")
    stop(g, x, y, "pak256_heliport_stop")
    hangar(g, x + 2, y)


def helicopter(g):
    print("heli", g.sq(
        f"local pl=player_x(0); local depot=depot_x({HX + 1},{HY + 1},0); local v=null; "
        'foreach (d in vehicle_desc_x.get_available_vehicles(wt_air)) if (d.get_name()=="pak256_helicopter") v=d; '
        "depot.append_vehicle(pl, convoy_x(0), v); local l=depot.get_convoy_list(); local cnv=l[l.len()-1]; "
        f"cnv.change_schedule(pl, schedule_x(wt_air, [schedule_entry_x({c(HX, HY)},100,0), schedule_entry_x({c(HX + 3, HY + 3)},0,0)])); "
        'depot.start_convoy(pl, cnv); return "ok"', timeout=60))


MILL = (IX + 5, IY)
ROW = IY - 1  # 仮の道路の列
STOPS = {"iron": IX + 1, "coal": IX + 3, "mill": IX + 7}
DEPOT = IX + 9


def stock(g):
    return json.loads(g.sq(f'local f=factory_x({MILL[0]},{MILL[1]}); local s=""; foreach (k,v in f.input) s+=(s==""?"":",")+v.get_storage()[0]; '
                           'return "["+s+"]"'))


def output(g):
    return g.sq(f'local f=factory_x({MILL[0]},{MILL[1]}); local s=""; foreach (k,v in f.output) s+=k+" "+v.get_storage()[0]+" 生産 "+v.get_produced()[0]; return s')


def feed(g):
    """製鉄所に原料を入れる（煙は生産中だけ出る）。仮の道路とトラックで運び、終わったら全部撤去する。"""
    way(g, (IX, ROW), (DEPOT, ROW), "pak256_road_city")
    for x in (*STOPS.values(), DEPOT):
        way(g, (x, ROW), (x, ROW - 1), "pak256_road_city")
    for x in STOPS.values():
        stop(g, x, ROW - 1, "pak256_truck_stop")
    for name in ("pak256_iron_mine", "pak256_coal_mine"):
        dx, dy = next((a, b) for n, a, b in FACT if n == name)
        do(g, "link", f'command_x(tool_link_factory).work(pl, {c(IX + dx, IY + dy)}, {c(*MILL)}, "")')
    do(g, "depot", '(function() { local d=null; foreach (b in building_desc_x.get_building_list(building_desc_x.depot)) '
       f'if (b.get_name()=="pak256_road_depot") d=b; return command_x.build_depot(player_x(0), {c(DEPOT, ROW - 1)}, d) }})()')
    g.settle(8)
    for src in ("iron", "coal", "iron", "coal"):
        print("truck", g.sq(
            f"local pl=player_x(0); local depot=depot_x({DEPOT},{ROW - 1},0); local v=null; "
            'foreach (d in vehicle_desc_x.get_available_vehicles(wt_road)) if (d.get_name()=="pak256_coal_truck") v=d; '
            "depot.append_vehicle(pl, convoy_x(0), v); local l=depot.get_convoy_list(); local cnv=l[l.len()-1]; "
            f"cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x({c(STOPS[src], ROW - 1)},100,0), schedule_entry_x({c(STOPS['mill'], ROW - 1)},0,0)])); "
            'depot.start_convoy(pl, cnv); return "ok"', timeout=60))
    g.sq("debug.set_game_speed(16); return 1")
    for _ in range(80):
        time.sleep(1)
        s = stock(g)
        if len(s) > 1 and min(s) >= 12:
            break
    g.sq("debug.set_game_speed(1); return 1")
    print("製鉄所の在庫", s, "month", g.month(), flush=True)
    print("sell", g.sq('local pl=player_x(0); local n=0; local a=[]; foreach (k in world.get_convoy_list()) a.append(k); '
                       'foreach (k in a) if (k.get_waytype()==wt_road) { k.destroy(pl); n++; } return n'))
    time.sleep(3)
    for x in (*STOPS.values(), DEPOT):
        do(g, "remove", f'command_x(tool_remover).work(pl, {c(x, ROW - 1)})')
        do(g, "remove way", f'command_x(tool_remove_way).work(pl, {c(x, ROW - 1)}, {c(x, ROW)}, "" + wt_road)')
    do(g, "remove way", f'command_x(tool_remove_way).work(pl, {c(IX, ROW)}, {c(DEPOT, ROW)}, "" + wt_road)')
    print("残り", g.sq(f'local n=0; for (local x={IX - 1}; x<={DEPOT + 1}; x++) for (local y={ROW - 2}; y<={ROW + 1}; y++) '
                       'if (square_x(x,y).get_ground_tile().has_way(wt_road)) n++; return n'))


def scene():
    with Game(env, "flat_1024_left_3", port, drive="right", work=os.path.join(OUT, "_w"), screensize="1720x1100",
              simuconf_extra=["show_names = 0"]) as g:
        for name, x, y in FACT:
            do(g, name, f'command_x(tool_build_factory).work(pl, {c(IX + x, IY + y)}, "00{PROD[name]},{name}")')
        heliports(g)
        g.settle(25)
        helicopter(g)
        g.wait_month(5)
        feed(g)
        time.sleep(12)  # 煙が等速で立つまで
        print("month", g.month(), "在庫", stock(g))
        centers = {}
        for i in range(24):
            centers["steel"] = g.capture_at(os.path.join(OUT, f"steel_{i}.png"), IX + 5, IY + 2, zoom=3)
            print(i, stock(g), output(g), flush=True)
            time.sleep(1.3)
        centers["heliport"] = g.capture_at(os.path.join(OUT, "heliport.png"), HX + 2, HY + 3, zoom=3)
        print(centers, g.month())
        with open(os.path.join(OUT, "centers.json"), "w") as f:
            json.dump(centers, f)
    return g.left_over


def toolbar():
    with Game(env, "flat_1024_left_3", port, drive="right", work=os.path.join(OUT, "_w2"),
              simuconf_extra=["show_names = 0"]) as g:
        g.sq("gui.close_all_windows(); return 1")
        time.sleep(1.5)
        g.jump(100, 100)
        time.sleep(2)
        g.sq("gui.click(216, 24); return 1")
        time.sleep(1.5)
        g.capture(os.path.join(OUT, "toolbar.png"), keep_mark=True)
    return g.left_over


sys.exit(1 if {"scene": scene, "toolbar": toolbar}[what]() else 0)
