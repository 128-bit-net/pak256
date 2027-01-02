"""狭軌の車両の確かめ（docs/vehicles.md の「狭軌の車両」・#637）。MIT License。

本体を起動し、narrow.nut で狭軌の周回線（旅客の駅 2 つ・車庫・信号・街の道路との踏切）と、気動車・機関車 + 混載貨車の 2 つの編成を置く。
駅に停まった編成、踏切を渡る編成、信号の手前で止まった編成、車庫の前を撮り、早送りの後で、編成ごとの運んだ数と収支、財務の窓を出す。
標準軌の車両が狭軌に入らない確かめの結果（narrow.nut の最後の行）も出す。

    python -X utf8 tools/vehicle_check/narrow_run.py --env <検証環境> --save flat_1024_left_3 --out <撮った絵の場所> --port 47800
    python -X utf8 tools/vehicle_check/narrow_run.py --env <検証環境> --save flat_1024_left_3 --out <撮った絵の場所> --port 47800 --snow
    python -X utf8 tools/vehicle_check/narrow_run.py --env <検証環境> --save flat_1024_left_3 --out <撮った絵の場所> --port 47800 --freight-chain
    python -X utf8 tools/vehicle_check/narrow_run.py --env <検証環境> --save flat_1024_left_3 --out <撮った絵の場所> --port 47800 --reject

--freight-chain は、木材の連鎖（植林地 → 製材所 → 家具工場 → 家具店。wood_run.py の置き方）の植林地 → 製材所と製材所 → 家具工場をトラックで運び、
家具工場 → 家具店を、狭軌の機関車 + 混載貨車が狭軌の貨物の駅（工場の脇と店の脇）の間で運ぶ（混載貨車の積み降ろしの確かめ）。--reject は標準軌の機関車が狭軌の車庫から出ても走れないことを見る。
--snow は雪の台地（x=512〜・高さ 8）に敷く（街は置かない）。ゲームの用意・起動・閉じ方は tools/game.py（docs/game-check.md）。
pak は build/pak/ の物（先に tools/build.py）。--pak で別のフォルダの pak を使える。
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import launch  # noqa: E402
import convoy_stats  # noqa: E402
import wood_run  # noqa: E402  木材の連鎖の置き方（freight）

W, H = 24, 8
STATION_TOP, STATION_BOTTOM = 5, 15  # 駅の西の端（OX からの差）
CROSSING_X = 9


def jump(game, out, name, x, y, z):
    game.sq(f"gui.close_all_windows(); gui.jump(coord3d({x},{y},{z})); return 1")
    time.sleep(0.4)
    game.capture(os.path.join(out, name + ".png"))


def watch(game, args, ox, oy, z, out):
    """速さ 4 で見て、駅に停まった編成・踏切を渡る編成・信号の手前で止まった編成を見つけて撮る。"""
    want = {"station": None, "crossing": None, "signal": None}
    stations = ((ox + STATION_TOP, oy), (ox + STATION_BOTTOM, oy + H))
    signals = ((ox + 14, oy), (ox + 20, oy), (ox, oy + 3), (ox, oy + 6))
    game.sq("debug.set_game_speed(4); gui.set_zoom(3); return 1")
    end = time.time() + args.watch
    stopped_seen = []
    while time.time() < end and not all(want.values()):
        for c in convoy_stats.convoys(game):
            at_station = any(abs(c.y - sy) <= 0 and sx <= c.x <= sx + 3 for sx, sy in stations)
            if c.speed == 0 and at_station and want["station"] is None:
                want["station"] = (c.x, c.y)
            elif c.speed == 0 and not at_station and want["signal"] is None:
                near = [p for p in signals if abs(c.x - p[0]) + abs(c.y - p[1]) <= 3]
                if near:
                    want["signal"] = (c.x, c.y)
                    stopped_seen.append((c.x, c.y, near[0]))
            elif c.speed > 0 and abs(c.x - (ox + CROSSING_X)) <= 1 and abs(c.y - (oy + H)) <= 0 and want["crossing"] is None:
                want["crossing"] = (c.x, c.y)
            else:
                continue
            for key, pos in want.items():
                if pos == (c.x, c.y) and not os.path.exists(os.path.join(out, f"{key}.png")):
                    game.sq("debug.set_game_speed(1); return 1")
                    jump(game, out, key, c.x, c.y, z)
                    print(f"[narrow] {key} {c.name} pos={c.x},{c.y} speed={c.speed} load={c.load}", flush=True)
                    game.sq("debug.set_game_speed(4); return 1")
        time.sleep(0.2)
    print("[narrow] 撮れた:", {k: v for k, v in want.items()}, "信号の手前で止まった所:", stopped_seen, flush=True)


def side(game, args, ox, oy, z, out):
    """標準軌と狭軌の車両を、同じ並びの駅に止めて並べて撮る（上から: 標準軌の気動車 + 付随車、狭軌の気動車 2 両、標準軌の機関車 + 混載貨車 2 両、
    狭軌の機関車 + 混載貨車 2 両）。駅は満載まで待つ予定表（街が無いので旅客は来ず、貨車も空のまま）で、編成は駅に止まり続ける。"""
    lines = [  # (y の差, 道, 車庫, 駅, wt, 編成)
        (0, "pak256_rail", "pak256_rail_depot", "pak256_train_station", "wt_rail", ["pak256_railcar", "pak256_railcar_trailer"]),
        (5, "pak256_narrow_rail", "pak256_narrow_rail_depot", "pak256_narrow_train_station", "wt_narrowgauge", ["pak256_narrow_railcar", "pak256_narrow_railcar"]),
        (10, "pak256_rail", "pak256_rail_depot", "pak256_freight_station", "wt_rail", ["pak256_diesel_loco", "pak256_mixed_wagon", "pak256_mixed_wagon"]),
        (15, "pak256_narrow_rail", "pak256_narrow_rail_depot", "pak256_narrow_freight_station", "wt_narrowgauge", ["pak256_narrow_diesel_loco", "pak256_narrow_mixed_wagon", "pak256_narrow_mixed_wagon"]),
    ]
    for dy, way, depot, station, wt, consist in lines:
        y = oy + dy
        code = ['local pl=player_x(0); local s="";',
                f'local ds=null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name()=="{depot}") ds=d;',
                f's+=command_x(tool_build_way).work(pl, coord3d({ox},{y},{z}), coord3d({ox + 16},{y},{z}), "{way}")+" ";']
        for i in range(3):
            code.append(f's+=command_x(tool_build_station).work(pl, coord3d({ox + 8 + i},{y},{z}), "{station}")+" ";')
        code.append(f's+=command_x.build_depot(pl, coord3d({ox},{y},{z}), ds)+" ";')
        code.append(f'local pick=function(n){{ foreach (v in vehicle_desc_x.get_available_vehicles({wt})) if (v.get_name()==n) return v; return null; }}; '
                    f'local depot=depot_x({ox},{y},{z}); depot.append_vehicle(pl, convoy_x(0), pick("{consist[0]}")); '
                    'local list=depot.get_convoy_list(); local cnv=list[list.len()-1]; ')
        for name in consist[1:]:
            code.append(f'depot.append_vehicle(pl, cnv, pick("{name}")); ')
        code.append(f'cnv.change_schedule(pl, schedule_x({wt}, [schedule_entry_x(coord3d({ox + 9},{y},{z}),100,0), schedule_entry_x(coord3d({ox + 10},{y},{z}),100,0)])); depot.start_convoy(pl, cnv); '
                    'return s + " len=" + cnv.get_vehicles().len()')
        print(f"[side] {way}:", game.sq(" ".join(code), timeout=90), flush=True)
    game.settle(20)
    game.sq("debug.set_game_speed(8); gui.set_zoom(3); return 1")
    end = time.time() + 240
    while time.time() < end:
        rows = convoy_stats.convoys(game)
        if len(rows) == 4 and all(c.speed == 0 and ox + 8 <= c.x <= ox + 11 for c in rows):
            break
        time.sleep(1)
    print("[side]", convoy_stats.show(game), flush=True)
    game.sq("debug.set_game_speed(1); return 1")
    time.sleep(2)
    for name, dy in (("side_railcar", 2), ("side_freight", 12), ("side_all", 8)):
        game.sq(f"gui.close_all_windows(); gui.set_zoom({3 if name != 'side_all' else 4}); gui.jump(coord3d({ox + 9},{oy + dy},{z})); return 1")
        time.sleep(0.6)
        game.capture(os.path.join(out, name + ".png"))


def station_houses(game, box):
    """旅客の駅の周りに街の建物を並べる（station_houses.nut）。box は (西, 北, 東, 南)。戻りはスクリプトの出力。"""
    head = f"BOX <- [{', '.join(str(v) for v in box)}];\n"
    return game.sq_file(os.path.join(HERE, "station_houses.nut"), head=head, player_nr=1, timeout=90)


def place_freight_chain(game, ox, loco="pak256_narrow_diesel_loco"):
    """木材の連鎖を置き、最後の区間（家具工場 → 家具店）の狭軌の機関車 + 混載貨車を出す。(産業の表, 駅の西の端 2 つ, 線の y) を返す。"""
    oy = wood_run.OY
    ns = argparse.Namespace(table_production=False, wait_full=False)
    fact, roads, stops = wood_run.layout("spur")
    wood_run.place(game, ns, ox, fact, roads, stops)
    # 先の 2 区間（木材・板）はトラック。家具のトラックは出さない（家具は狭軌の貨車が運ぶ）
    dx, dy = ox + 10, oy + 12
    code = ['local pl=player_x(0); local s="";',
            'local desc=null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name()=="pak256_road_depot") { desc=d; break; }',
            f'command_x(tool_build_way).work(pl, coord3d({dx},{dy - 1},0), coord3d({dx},{dy},0), "pak256_road_city");',
            f's+=command_x.build_depot(pl, coord3d({dx},{dy},0), desc)+" ";', f'local depot=depot_x({dx}, {dy}, 0);']
    for veh, a, b in ((wood_run.LOG, 0, 1), (wood_run.LOG, 1, 2)):
        ax, ay = ox + fact[a][5][0], oy + fact[a][5][1]
        bx, by = ox + fact[b][4][0], oy + fact[b][4][1]
        code.append(f'{{ local veh=null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_road)) if (v.get_name()=="{veh}") veh=v; '
                    f'depot.append_vehicle(pl, convoy_x(0), veh); local list=depot.get_convoy_list(); local cnv=list[list.len()-1]; '
                    f'cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(coord3d({ax},{ay},0),0,0), schedule_entry_x(coord3d({bx},{by},0),0,0)])); '
                    'depot.start_convoy(pl, cnv); }')
    print("[chain] trucks:", game.sq(" ".join(code) + " return s", timeout=90), flush=True)
    # 狭軌の線: 工場の北 2 升の線（y = oy + 6）に、東西 18〜37。車庫は西の端、貨物の駅は工場の脇（x=22〜24）と店の脇（x=33〜35）
    y = oy + 6
    sa, sb = ox + 22, ox + 33
    narrow = ['local pl=player_x(0); local s="";',
              'local ds=null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name()=="pak256_narrow_rail_depot") ds=d;',
              f'for (local x={ox + 17}; x<{ox + 37}; x++) s+=command_x(tool_build_way).work(pl, coord3d(x,{y},0), coord3d(x+1,{y},0), "pak256_narrow_rail")+" ";']
    for st in (sa, sb):
        for i in range(3):
            narrow.append(f's+=command_x(tool_build_station).work(pl, coord3d({st + i},{y},0), "pak256_narrow_freight_station")+" ";')
    narrow.append(f's+=command_x.build_depot(pl, coord3d({ox + 17},{y},0), ds)+" ";')
    print("[chain] narrow:", game.sq(" ".join(narrow) + " return s", timeout=90), flush=True)
    game.settle(30)
    consist = ('local pick=function(n){ foreach (v in vehicle_desc_x.get_available_vehicles(wt_narrowgauge)) if (v.get_name()==n) return v; return null; }; '
               f'local depot=depot_x({ox + 17},{y},0); local pl=player_x(0); depot.append_vehicle(pl, convoy_x(0), pick("{loco}")); '
               'local list=depot.get_convoy_list(); local cnv=list[list.len()-1]; '
               'depot.append_vehicle(pl, cnv, pick("pak256_narrow_mixed_wagon")); depot.append_vehicle(pl, cnv, pick("pak256_narrow_mixed_wagon")); '
               f'cnv.change_schedule(pl, schedule_x(wt_narrowgauge, [schedule_entry_x(coord3d({sa + 1},{y},0),25,0), schedule_entry_x(coord3d({sb + 1},{y},0),0,0)])); '
               'depot.start_convoy(pl, cnv); return cnv.get_vehicles().len()')
    print("[chain] consist len:", game.sq(consist, timeout=60), flush=True)
    return fact, (sa, sb), y


def freight_chain(game, args):
    """木材の連鎖を置き、最後の区間（家具工場 → 家具店）を狭軌の機関車 + 混載貨車で運ぶ。"""
    ox = args.ox
    fact, (sa, sb), y = place_freight_chain(game, ox, args.loco)
    game.sq("gui.close_all_windows(); gui.set_zoom(3); debug.set_game_speed(16); return 1")
    start = time.time()
    shot = False
    while time.time() - start < args.minutes * 60:
        time.sleep(15)
        print(f"{int(time.time() - start)}s", wood_run.stocks(game, ox, fact), flush=True)
        rows = [c for c in convoy_stats.convoys(game) if "narrow" in c.name or "狭軌" in c.name]
        print("  ", "; ".join(convoy_stats.describe(c) for c in rows), flush=True)
        for c in rows:
            moved = c.goods and sum(c.goods) > 0
            if c.load > 0 and c.speed > 0 and not shot:
                game.sq("debug.set_game_speed(1); return 1")
                jump(game, args.out, "freight_loaded", c.x, c.y, 0)
                print(f"[narrow] 積んで走る {c.name} pos={c.x},{c.y} load={c.load}", flush=True)
                shot = True
                game.sq("debug.set_game_speed(16); return 1")
            if moved:
                print("[narrow] 運んだ（運んだ数・収入あり）:", convoy_stats.describe(c), flush=True)
                if time.time() - start > 120:
                    args.minutes = 0
    game.sq("debug.set_game_speed(1); return 1")
    jump(game, args.out, "freight_station_a", sa + 1, y, 0)
    jump(game, args.out, "freight_station_b", sb + 1, y, 0)
    print("[narrow] final:", "; ".join(convoy_stats.describe(c) for c in convoy_stats.convoys(game)), flush=True)
    game.dialog("finances")
    time.sleep(1)
    game.capture(os.path.join(args.out, "freight_finances.png"))
    game.sq("gui.close_all_windows(); return 1")


def main():
    ap = argparse.ArgumentParser()
    launch.add_run_arguments(ap)
    ap.add_argument("--snow", action="store_true", help="雪の台地（x=612〜・高さ 8）に敷く（街は置かない）")
    ap.add_argument("--reject", action="store_true",
                    help="標準軌の機関車を狭軌の車庫から出して、走り出せない（車庫の外へ動かない）ことを見る（ほかの編成は出さない）")
    ap.add_argument("--side", action="store_true", help="標準軌と狭軌の車両を同じ並びの駅に止めて並べて撮る（標準軌の気動車・機関車・貨車と狭軌の 3 台）")
    ap.add_argument("--freight-chain", action="store_true", help="木材の連鎖の最後の区間を狭軌の貨車で運ぶ（混載貨車の積み降ろし）")
    ap.add_argument("--minutes", type=int, default=12, help="--freight-chain で走らせる実時間の分の上限（速さ 16）")
    ap.add_argument("--ox", type=int, default=100, help="--freight-chain の区画の西の端（wood_run.py と同じ）")
    ap.add_argument("--cars", type=int, default=2, help="気動車の両数")
    ap.add_argument("--car", default="pak256_narrow_railcar", help="気動車の name")
    ap.add_argument("--loco", default="pak256_narrow_diesel_loco", help="機関車の name")
    ap.add_argument("--start-year", type=int, help="年代設定を有効にして始める年（省くと保存データのまま）")
    ap.add_argument("--extra", type=int, default=2, help="機関車 + 混載貨車 1 両の編成を続けて出す数（信号の手前で待つ場面を作る）")
    ap.add_argument("--freight", type=int, default=2, help="機関車が引く混載貨車の両数")
    ap.add_argument("--watch", type=float, default=300.0, help="撮る場面を探す実時間の秒")
    ap.add_argument("--run", type=float, default=90.0, help="収支を見る前の早送りの秒（速さ 64）")
    ap.set_defaults(drive="right")  # 記録（段 1〜4）と同じ右側通行。左のままにするなら --drive left
    args = ap.parse_args()
    launch.require_env(args)
    os.makedirs(args.out, exist_ok=True)
    if args.freight_chain:
        with launch.open_game(args, start_year=args.start_year, simuconf_extra=["show_names = 0"]) as game:
            freight_chain(game, args)
        if game.left_over:
            sys.exit(1)
        return
    ox, oy, z = (612, 100, 8) if args.snow else (100, 100, 0)
    if args.side:
        with launch.open_game(args, start_year=args.start_year, simuconf_extra=["show_names = 0"]) as game:
            side(game, args, ox, oy, z, args.out)
        if game.left_over:
            sys.exit(1)
        return
    with launch.open_game(args, start_year=args.start_year) as game:
        cars, freight = (0, 0) if args.reject else (args.cars, args.freight)
        head = f"OX <- {ox}; OY <- {oy}; Z <- {z}; CARS <- {cars}; FREIGHT <- {freight}; EXTRA <- {0 if args.reject else args.extra}; REJECT <- {int(args.reject)}; CAR_NAME <- \"{args.car}\"; LOCO_NAME <- \"{args.loco}\";\n"
        print("[narrow]", game.sq_file(os.path.join(HERE, "narrow.nut"), head=head, timeout=120), flush=True)
        if not args.snow:
            # 街は線路を敷いた後に置く（先に置くと、街の建物が線の通り道をふさぐことがある）
            print("[city]", game.sq_file(os.path.join(HERE, "narrow_city.nut"), head=head, player_nr=1), flush=True)
            print("[houses]", station_houses(game, (ox, oy - 2, ox + W, oy + H + 2)), flush=True)
        if args.reject:
            game.sq("debug.set_game_speed(8); return 1")
            for _ in range(4):
                time.sleep(10)
                print("[narrow] 標準軌の機関車:", convoy_stats.show(game), flush=True)
            game.sq("debug.set_game_speed(1); return 1")
            jump(game, args.out, "reject", ox - 1, oy + 1, z)
            return
        game.settle(25)
        game.sq("debug.set_game_speed(1); gui.set_zoom(3); return 1")
        jump(game, args.out, "depot", ox - 1, oy + 1, z)
        watch(game, args, ox, oy, z, args.out)
        game.sq("debug.set_game_speed(64); return 1")
        time.sleep(args.run)
        game.sq("debug.set_game_speed(1); return 1")
        print("[narrow]", convoy_stats.show(game), flush=True)
        game.dialog("finances")
        time.sleep(1)
        game.capture(os.path.join(args.out, "finances.png"))
        game.sq("gui.close_all_windows(); return 1")
    if game.left_over:
        sys.exit(1)


if __name__ == "__main__":
    main()
