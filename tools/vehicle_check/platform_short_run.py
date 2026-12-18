"""駅の升数と編成で「ホームが短すぎます」が出る条件を絞る（#651）。MIT License。

狭軌と標準軌の駅（旅客・貨物）を 1・2・3 升で敷き、編成（機関車のみ・機関車 + 貨車 1 両・機関車 + 貨車 2 両・気動車 2 両）を
各線に 1 編成ずつ走らせる。各線は離れた 2 つの駅（別の停留所）を行き来し、予定表は --stop の升（既定は 2 升目。narrow.nut と同じ）。早送りの後、通知の窓を撮り、編成の番号と案を表にして出す。

    python -X utf8 tools/vehicle_check/platform_short_run.py --env <検証環境> --save flat_1024_left_3 --out <撮った絵の場所> --port 47820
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

GAUGES = {
    "narrow": ("pak256_narrow_rail", "pak256_narrow_rail_depot", "wt_narrowgauge",
               {"pass": "pak256_narrow_train_station", "freight": "pak256_narrow_freight_station"},
               {"loco": ["pak256_narrow_diesel_loco"],
                "loco+1": ["pak256_narrow_diesel_loco", "pak256_narrow_mixed_wagon"],
                "loco+2": ["pak256_narrow_diesel_loco", "pak256_narrow_mixed_wagon", "pak256_narrow_mixed_wagon"],
                "railcar2": ["pak256_narrow_railcar", "pak256_narrow_railcar"]}),
    "standard": ("pak256_rail", "pak256_rail_depot", "wt_rail",
                 {"pass": "pak256_train_station", "freight": "pak256_freight_station"},
                 {"loco": ["pak256_diesel_loco"],
                  "loco+1": ["pak256_diesel_loco", "pak256_mixed_wagon"],
                  "loco+2": ["pak256_diesel_loco", "pak256_mixed_wagon", "pak256_mixed_wagon"],
                  "railcar2": ["pak256_railcar", "pak256_railcar_trailer"]}),
}


def cases(args):
    for gauge in args.gauges:
        for n in args.tiles:
            for cname in args.consists:
                yield gauge, n, cname


def build(game, ox, oy, z, rows, kind, stop, load):
    out = []
    for i, (gauge, n, cname) in enumerate(rows):
        way, depot, wt, stations, consists = GAUGES[gauge]
        station = stations["pass" if cname == "railcar2" else kind]
        y = oy + i * 3
        # 駅 A（x = ox+8〜）と駅 B（x = ox+24〜）は別の停留所。予定表は A の stop 升 → B の stop 升
        idx = {"first": 0, "mid": min(1, n - 1), "last": n - 1}[stop]
        first = ox + 8 + idx
        last = ox + 24 + idx
        code = ['local pl=player_x(0); local s="";',
                f'local ds=null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name()=="{depot}") ds=d;',
                # 長い 1 本で引くと、近くの別の線へ寄り道して途中が抜けるので、1 升ずつ引く
                f'for (local x={ox}; x<{ox + 34}; x++) command_x(tool_build_way).work(pl, coord3d(x,{y},{z}), coord3d(x+1,{y},{z}), "{way}");']
        for k in range(n):
            for sx in (ox + 8, ox + 24):
                code.append(f's+=command_x(tool_build_station).work(pl, coord3d({sx + k},{y},{z}), "{station}")+" ";')
        names = consists[cname]
        code.append(f's+=command_x.build_depot(pl, coord3d({ox},{y},{z}), ds)+" ";')
        code.append(f'local pick=function(n){{ foreach (v in vehicle_desc_x.get_available_vehicles({wt})) if (v.get_name()==n) return v; return null; }}; '
                    f'local depot=depot_x({ox},{y},{z}); depot.append_vehicle(pl, convoy_x(0), pick("{names[0]}")); '
                    'local list=depot.get_convoy_list(); local cnv=list[list.len()-1]; ')
        for nm in names[1:]:
            code.append(f'depot.append_vehicle(pl, cnv, pick("{nm}")); ')
        code.append(f'cnv.change_schedule(pl, schedule_x({wt}, [schedule_entry_x(coord3d({first},{y},{z}),{load},0), schedule_entry_x(coord3d({last},{y},{z}),{load},0)])); '
                    'depot.start_convoy(pl, cnv); return s + " id=" + cnv.id + " len=" + cnv.get_vehicles().len()')
        try:
            res = game.sq(" ".join(code), timeout=90)
        except RuntimeError:
            print(game.log_tail(40), flush=True)
            raise
        print(f"[case] {gauge} {kind} tiles={n} {cname} y={y}: {res}", flush=True)
        out.append(res)
        time.sleep(1.5)
    return out


def main():
    ap = argparse.ArgumentParser()
    launch.add_run_arguments(ap)
    ap.add_argument("--gauges", nargs="+", default=["narrow", "standard"])
    ap.add_argument("--tiles", nargs="+", type=int, default=[1, 2, 3])
    ap.add_argument("--consists", nargs="+", default=["loco", "loco+1", "loco+2", "railcar2"])
    ap.add_argument("--kind", default="freight", choices=["pass", "freight"])
    ap.add_argument("--stop", default="mid", choices=["first", "mid", "last"], help="予定表の stop 升（駅の何升目か。東向きに入って先頭＝first）")
    ap.add_argument("--load", type=int, default=0, help="予定表の最低積載（パーセント）。0 なら積まずに出る（行き来する）。100 なら満載まで待つ（駅に居続ける）")
    ap.add_argument("--seconds", type=float, default=60.0)
    ap.set_defaults(drive="right")
    args = ap.parse_args()
    launch.require_env(args)
    os.makedirs(args.out, exist_ok=True)
    rows = list(cases(args))
    with launch.open_game(args, simuconf_extra=["show_names = 0"]) as game:
        build(game, 100, 100, 0, rows, args.kind, args.stop, args.load)
        game.settle(10)
        game.sq("debug.set_game_speed(8); return 1")
        time.sleep(args.seconds)
        game.sq("debug.set_game_speed(1); return 1")
        print("[run]", convoy_stats.show(game), flush=True)
        game.sq("gui.close_all_windows(); return 1")
        game.dialog("messages")
        time.sleep(1)
        game.capture(os.path.join(args.out, "messages.png"))
        game.sq("gui.close_all_windows(); return 1")
    if game.left_over:
        sys.exit(1)


if __name__ == "__main__":
    main()
