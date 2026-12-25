"""#1239 の 2: 鉄鉱山・炭鉱 → 製鉄所 → 建材店を道路と線路で運び、量と収入を数える（使い捨て）。

python -X utf8 work/1239/steel_run.py --env <検証環境> --port 47820 --out work/1239/steel
"""
import argparse
import os
import sys
import time

sys.path.insert(0, "tools")
sys.path.insert(0, os.path.join("tools", "vehicle_check"))
import launch  # noqa: E402
import convoy_stats  # noqa: E402
import freight_run as fr  # noqa: E402

OX, OY = 100, 120
PROD = {"pak256_iron_mine": 800, "pak256_coal_mine": 80, "pak256_steel_mill": 350, "pak256_builders_yard": 400}
# (名前, 西北の角 x, y)。どれも上の辺が y=6
FACT = (("pak256_iron_mine", 1, 6), ("pak256_coal_mine", 8, 6), ("pak256_steel_mill", 18, 6), ("pak256_builders_yard", 32, 6))
ROAD_STOPS = {"iron": (2, 10), "coal": (8, 10), "mill_in": (19, 10), "mill_out": (21, 10), "yard": (32, 10)}
SPURS = (((2, 11), (2, 10)), ((8, 11), (8, 8)), ((19, 11), (19, 10)), ((21, 11), (21, 10)), ((32, 11), (32, 8)))
RAIL_Y = 5


def at(x, y):
    return f"coord3d({OX + x},{OY + y},0)"


def place(g):
    code = ['local pl=player_x(0); local s="";',
            f's+=command_x(tool_build_way).work(pl, {at(2, 11)}, {at(32, 11)}, "pak256_road_city")+" ";']
    for a, b in SPURS:
        code.append(f's+=command_x(tool_build_way).work(pl, {at(*a)}, {at(*b)}, "pak256_road_city")+" ";')
    code.append(f's+=command_x(tool_build_way).work(pl, {at(12, RAIL_Y)}, {at(42, RAIL_Y)}, "pak256_rail")+" ";')
    for name, x, y in FACT:
        code.append(f's+=command_x(tool_build_factory).work(pl, {at(x, y)}, "00{PROD[name]},{name}")+" ";')
    for a, b in ((0, 2), (1, 2), (2, 3)):
        code.append(f's+=command_x(tool_link_factory).work(pl, {at(FACT[a][1], FACT[a][2])}, {at(FACT[b][1], FACT[b][2])}, "")+" ";')
    # 道の停留所は枝の先（炭鉱と建材店は産業の下の端の升まで伸ばす）
    road_stops = {"iron": (2, 10), "coal": (8, 8), "mill_in": (19, 10), "mill_out": (21, 10), "yard": (32, 8)}
    for x, y in road_stops.values():
        code.append(f's+=command_x(tool_build_station).work(pl, {at(x, y)}, "pak256_truck_stop")+" ";')
    for sx in (18, 31):
        for i in range(3):
            code.append(f's+=command_x(tool_build_station).work(pl, {at(sx + i, RAIL_Y)}, "pak256_freight_station")+" ";')
    print("place:", g.sq(" ".join(code) + " return s", timeout=120))
    return road_stops


def trucks(g, stops):
    dx, dy = 12, 12
    code = ['local pl=player_x(0);',
            'local desc=null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) '
            'if (d.get_name()=="pak256_road_depot") { desc=d; break; }',
            f'command_x(tool_build_way).work(pl, {at(dx, 11)}, {at(dx, dy)}, "pak256_road_city");',
            f'local s=""+command_x.build_depot(pl, {at(dx, dy)}, desc);',
            f'local depot=depot_x({OX + dx}, {OY + dy}, 0);']
    for veh, a, b in (("pak256_coal_truck", "iron", "mill_in"), ("pak256_coal_truck", "coal", "mill_in"),
                      ("pak256_steel_truck", "mill_out", "yard")):
        code.append(f'{{ local veh=null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_road)) '
                    f'if (v.get_name()=="{veh}") veh=v; depot.append_vehicle(pl, convoy_x(0), veh); '
                    f'local list=depot.get_convoy_list(); local cnv=list[list.len()-1]; '
                    f'cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x({at(*stops[a])},100,0), '
                    f'schedule_entry_x({at(*stops[b])},0,0)])); depot.start_convoy(pl, cnv); s+=" "+veh.get_name(); }}')
    print("trucks:", g.sq(" ".join(code) + " return s", timeout=90))


def train(g):
    code = ['local pl=player_x(0); local s="";', fr.depot_code(OX + 25, OY + RAIL_Y - 1 - 0, "std")]
    # depot_code は線路の南に車庫を置くので、ここでは北に置く
    code = ['local pl=player_x(0);',
            f'command_x(tool_build_way).work(pl, {at(25, RAIL_Y)}, {at(25, RAIL_Y - 1)}, "pak256_rail");',
            'local d=null; foreach (x in building_desc_x.get_building_list(building_desc_x.depot)) '
            'if (x.get_name()=="pak256_rail_depot") d=x;',
            f'return ""+command_x.build_depot(pl, {at(25, RAIL_Y - 1)}, d)']
    print("rail depot:", g.sq(" ".join(code), timeout=90))
    print("train:", g.sq(fr.build_consist(f"depot_x({OX + 25}, {OY + RAIL_Y - 1}, 0)",
                                          [fr.LOCO, "pak256_steel_wagon", "pak256_steel_wagon"],
                                          [(OX + 19, OY + RAIL_Y, 100), (OX + 32, OY + RAIL_Y, 0)]), timeout=60))


TOTALS = ('local s=""; foreach (c in world.get_convoy_list()) { local n=c.get_vehicles(); local g=0; local r=0; '
          'foreach (v in c.get_transported_goods()) g+=v; foreach (v in c.get_revenue()) r+=v; '
          's+=c.get_name()+" ["+n[n.len()-1].get_name()+"] goods="+g+" revenue="+r+"; "; } return s')


def stocks(g):
    pos = ",".join(f"[{OX + x},{OY + y}]" for _, x, y in FACT)
    return g.sq(f'local s=""; foreach (a in [{pos}]) {{ local f=factory_x(a[0],a[1]); s+=f.get_raw_name()+":"; '
                'foreach (k,v in f.input) s+=" in_"+k+"="+v.get_storage()[0]; '
                'foreach (k,v in f.output) s+=" out_"+k+"="+v.get_storage()[0]; s+="; " } return s')


def main():
    ap = argparse.ArgumentParser()
    launch.add_run_arguments(ap, save="flat_1024_left_3")
    ap.add_argument("--minutes", type=float, default=9)
    ap.set_defaults(drive="right")
    args = ap.parse_args()
    launch.require_env(args)
    os.makedirs(args.out, exist_ok=True)
    with launch.open_game(args, simuconf_extra=["show_names = 0"]) as g:
        stops = place(g)
        g.settle(30)
        trucks(g, stops)
        train(g)
        print("year:", g.sq("return world.get_time().year+'/'+world.get_time().month".replace("'/'", '"/"')))
        g.sq("debug.set_game_speed(16); return 1")
        t0 = time.time()
        while time.time() - t0 < args.minutes * 60:
            time.sleep(45)
            print(f"{int(time.time() - t0)}s", stocks(g), flush=True)
            print("   ", g.sq(TOTALS), flush=True)
        print("final:", g.sq(TOTALS))
        print("final stocks:", stocks(g))
        g.sq("debug.set_game_speed(1); return 1")
        g.capture_at(os.path.join(args.out, "overview.png"), OX + 20, OY + 8, zoom=5)


if __name__ == "__main__":
    main()
