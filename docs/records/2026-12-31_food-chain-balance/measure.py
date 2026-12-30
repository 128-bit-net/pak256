"""食品の連鎖と今ある連鎖を、同じ地図・同じ車両の組で走らせて収支を測る（#1608）。MIT License。

    python -X utf8 docs/records/2026-12-31_food-chain-balance/measure.py --env <検証環境> --port 47840 \
        --out work/1608 --mode road --year 1900

1 回の起動で 1 組（道路か鉄道 × 1900 年か 1960 年）。6 本の線を並べる: 穀物・加工食品（食品の連鎖）、石炭（穀物と同じばら積みの車両）、
木材・板・家具（加工食品と同じ混載の車両を家具の区間で使う）。どの線も停留所の間は 30 タイル。
数えるのは、走り始めの次の月を 1 か月目とした 13〜36 か月目（tools/vehicle_check/balance_run.py と同じ）。
"""
import argparse
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "vehicle_check"))
import balance_run as br  # noqa: E402
import convoy_stats  # noqa: E402
from game import Game  # noqa: E402

LEN, X0 = 40, 100
# 線: (名前, x のずれ, y, 積む産業と一辺, 降ろす産業と一辺, 貨物の車両の組)
LEGS = (
    ("grain", 0, 100, ("food_chain/grain_farm", 2), ("food_chain/food_factory", 3), "bulk"),
    ("canned", 30, 105, ("food_chain/food_factory", 3), ("food_chain/food_store", 2), "mixed"),
    ("coal", 0, 130, ("coal_chain/coal_mine", 2), ("coal_chain/coal_power_plant", 3), "bulk"),
    ("holz", 0, 160, ("wood_chain/forest_plantation", 3), ("wood_chain/sawmill", 2), "log"),
    ("bretter", 30, 164, ("wood_chain/sawmill", 2), ("wood_chain/furniture_factory", 2), "log"),
    ("moebel", 60, 168, ("wood_chain/furniture_factory", 2), ("wood_chain/furniture_store", 2), "mixed"),
)
CHAINS = (("grain", "canned"), ("coal",), ("holz", "bretter", "moebel"))
# 車両・道・停留所・車庫。年ごとに、その年に買える物
ROAD = {
    1900: {"way": "pak256_road_concrete", "stop": "pak256_truck_stop_brick", "depot": "pak256_road_depot_brick",
           "bulk": ["pak256_horse_wagon"], "mixed": ["pak256_horse_goods_wagon"], "log": ["pak256_horse_log_wagon"]},
    1960: {"way": "pak256_road_inter", "stop": "pak256_truck_stop", "depot": "pak256_road_depot",
           "bulk": ["pak256_coal_truck_2"], "mixed": ["pak256_furniture_truck_2"], "log": ["pak256_log_truck_2"]},
}
RAIL = {
    1900: {"way": "pak256_rail", "stop": "pak256_freight_station_brick", "depot": "pak256_rail_depot",
           "head": "pak256_steam_loco_1900", "bulk": "pak256_coal_wagon", "mixed": "pak256_mixed_wagon", "log": "pak256_log_wagon"},
    1960: {"way": "pak256_rail", "stop": "pak256_freight_station", "depot": "pak256_rail_depot",
           "head": "pak256_diesel_loco", "bulk": "pak256_coal_wagon", "mixed": "pak256_mixed_wagon", "log": "pak256_log_wagon"},
}
# 運河（--mode canal）は、ばら積みの 2 本（穀物と石炭）だけを貨物船 1 隻ずつで走らせる
CANAL = {1900: {"way": "pak256_canal", "stop": "pak256_canal_wharf", "depot": "pak256_canal_depot", "bulk": ["pak256_cargo_ship"]}}
# 農地の加算の平均（始めの 8〜11 枚の平均 9.75 枚 × 5）
FIELD_PRODUCTION = {"food_chain/grain_farm": 49}
WAGONS, TRUCKS = 2, 2  # 鉄道は機関車 + 貨車 2 両の 1 編成、道路は 1 台の車 2 台


def at(x, y):
    return f"coord3d({x},{y},0)"


def factory_table(key):
    """表（.yaml）の名前と、道具に渡す月の生産量。

    地図が自分で建てる産業の月の生産量は、(生産量 + 幅の半分 + 農地の分) の 2 倍（bits_per_month 19 は 1 か月の長さが 2 倍）。
    道具に渡した数はそのまま月の生産量になり、農地の加算も乗らないので、ここで 2 倍にして農地の分を足す。
    """
    with open(os.path.join(ROOT, "objects", "industry", key + ".yaml"), encoding="utf-8") as f:
        text = f.read()
    value = lambda k: re.search(rf"(?m)^{k}:\s*(\S+)", text).group(1)
    return value("name"), 2 * (int(value("productivity")) + int(value("range")) // 2 + FIELD_PRODUCTION.get(key, 0))


def place_factories(g, legs):
    placed = {}
    code = ['local pl = player_x(0); local s = "";']
    for leg, dx, y, (src, ssize), (dst, dsize), _ in legs:
        a, b = X0 + dx + 4, X0 + dx + 34
        for key, size, x, fy in ((src, ssize, a + 1, y - 4 if ssize == 3 else y - 3),
                                 (dst, dsize, b + 1, None)):
            if key in placed:
                continue
            if fy is None:
                # 次の線があれば、この産業は次の線の積む駅との間（南側）に置く。無ければ北側
                feeds = any(other[3][0] == key for other in legs)
                fy = y + 1 if feeds else (y - 4 if size == 3 else y - 3)
            name, prod = factory_table(key)
            placed[key] = (x, fy)
            # tool_build_factory の指定は「気候を無視するか(0)・向き(0)・生産量」に続けて名前
            code.append(f's += "{name}:" + command_x(tool_build_factory).work(pl, {at(x, fy)}, "00{prod},{name}") + " ";')
    print("factories:", g.sq(" ".join(code), timeout=90), flush=True)
    for leg, dx, y, (src, _), (dst, _), _ in legs:
        (ax, ay), (bx, by) = placed[src], placed[dst]
        print("link", leg, g.sq(f'return command_x(tool_link_factory).work(player_x(0), {at(ax, ay)}, {at(bx, by)}, "")'), flush=True)
    return placed


WT = {"road": "wt_road", "rail": "wt_rail", "canal": "wt_water"}


def place_line(g, mode, kit, leg, dx, y):
    x0 = X0 + dx
    a, b, depot = x0 + 4, x0 + 34, x0 + 20
    wt = WT[mode]
    code = ['local pl = player_x(0); local s = "";',
            f's += command_x(tool_build_way).work(pl, {at(x0, y)}, {at(x0 + LEN, y)}, "{kit["way"]}") + " ";']
    for sx in (a, b):
        for i in range(3):
            code.append(f's += command_x(tool_build_station).work(pl, {at(sx + i, y)}, "{kit["stop"]}") + " ";')
    code.append(f'command_x(tool_build_way).work(pl, {at(depot, y + 1)}, {at(depot, y)}, "{kit["way"]}"); '
                'local d = null; foreach (x in building_desc_x.get_building_list(building_desc_x.depot)) '
                f'if (x.get_waytype() == {wt} && x.get_name() == "{kit["depot"]}") d = x; '
                f's += command_x.build_depot(pl, {at(depot, y + 1)}, d) + " ";')
    print(f"[{leg}] place:", g.sq(" ".join(code), timeout=90), flush=True)
    return a, b, depot


def start_convoys(g, mode, kit, leg, y, ends, cargo):
    a, b, depot = ends
    wt = WT[mode]
    names = kit[cargo] if mode != "rail" else [kit["head"]] + [kit[cargo]] * WAGONS
    sched = f"schedule_x({wt}, [schedule_entry_x({at(a + 1, y)}, 0, 0), schedule_entry_x({at(b + 1, y)}, 0, 0)])"
    code = [f'local pick = function(name) {{ foreach (v in vehicle_desc_x.get_available_vehicles({wt})) '
            'if (v.get_name() == name) return v; return null; };',
            f'local depot = depot_x({depot}, {y + 1}, 0); local pl = player_x(0); local out = "";']
    for _ in range(TRUCKS if mode == "road" else 1):  # 鉄道と運河は 1 つずつ
        code.append(f'depot.append_vehicle(pl, convoy_x(0), pick("{names[0]}")); '
                    '{ local list = depot.get_convoy_list(); local cnv = list[list.len() - 1];')
        code += [f'depot.append_vehicle(pl, cnv, pick("{n}"));' for n in names[1:]]
        code.append(f'out += "len=" + cnv.get_vehicles().len() + ";"; cnv.change_schedule(pl, {sched}); '
                    'depot.start_convoy(pl, cnv); }')
    code.append("return out;")
    print(f"[{leg}] train:", g.sq(" ".join(code), timeout=60), flush=True)


def factory_stats(g, placed):
    """産業ごとの、貨物の生産・消費の月の履歴（今月から順に）。"""
    code = ['local s = ""; local j = function(a) { local r = ""; foreach (v in a) r += v + ","; return r; };']
    for key, (x, y) in placed.items():
        code.append(f'{{ local f = factory_x({x}, {y}); s += "#{key}"; '
                    'foreach (n, o in f.output) s += "|out:" + n + "=" + j(o.get_produced()); '
                    'foreach (n, i in f.input) s += "|in:" + n + "=" + j(i.get_consumed()); }')
    code.append("return s")
    return g.sq(" ".join(code), timeout=60)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", required=True)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", choices=("road", "rail", "canal"), required=True)
    ap.add_argument("--year", type=int, choices=(1900, 1960), required=True)
    ap.add_argument("--pak", help="build/pak の代わりに使う pak のフォルダ")
    args = ap.parse_args()
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    tag = f"{args.mode}_{args.year}"
    kit = {"road": ROAD, "rail": RAIL, "canal": CANAL}[args.mode][args.year]
    lines = [l for l in LEGS if args.mode != "canal" or l[0] in ("grain", "coal")]
    with Game(args.env, "flat_1024_left_3", args.port, start_year=args.year, drive="right",
              simuconf_extra=["show_names = 0"], pak_dir=args.pak) as g:
        print("year", g.sq("return world.get_time().year"), "timeline", g.sq("return world.use_timeline()"), flush=True)
        ends = {leg: place_line(g, args.mode, kit, leg, dx, y) for leg, dx, y, *_ in lines}
        placed = place_factories(g, lines)
        if args.mode == "canal":  # 加工食品の受け手が無いと工場が穀物を求めないので、工場の停留所の南に店を置く
            (fx, fy), (name, prod) = placed["food_chain/food_factory"], factory_table("food_chain/food_store")
            sy = LEGS[0][2] + 1
            print("store", g.sq(f'local pl = player_x(0); return command_x(tool_build_factory).work(pl, {at(fx, sy)}, "00{prod},{name}") + " " + '
                                f'command_x(tool_link_factory).work(pl, {at(fx, fy)}, {at(fx, sy)}, "")'), flush=True)
        g.settle(40)
        for leg, dx, y, _, _, cargo in lines:
            start_convoys(g, args.mode, kit, leg, y, ends[leg], cargo)
        g.settle(10)
        print(convoy_stats.show(g), flush=True)
        for leg, x, y in (("food", X0 + 36, 101), ("moebel", X0 + 96, 166)):
            g.capture_at(os.path.join(out, f"{tag}_{leg}.png"), x, y)
        months, player, loads = br.measure(g, 64)
        stats = factory_stats(g, placed)
        g.capture_at(os.path.join(out, f"{tag}_food_end.png"), X0 + 36, 101)
        g.dialog("finances")
        time.sleep(2)
        g.capture(os.path.join(out, f"{tag}_finances.png"))
        final = convoy_stats.show(g)
        print("final:", final, flush=True)
    # 編成の番号（名前の "(n)"）は作った順
    order = [leg for leg, *_ in lines for _ in range(TRUCKS if args.mode == "road" else 1)]
    legs = {leg: {key: 0 for key in br.KEYS} for leg, *_ in lines}
    for name, rows in months.items():
        number = int(re.match(r"\((\d+)\)", name).group(1))
        for key in br.KEYS:
            legs[order[number - 1]][key] += sum(r[key] for r in rows.values())
    result = {"mode": args.mode, "year": args.year, "months": br.LAST - br.FIRST + 1, "legs": legs,
              "factories": stats, "final": final, "load": {k: sum(v) / len(v) for k, v in loads.items()}}
    with open(os.path.join(out, f"{tag}.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(f"[load] {tag}", result["load"], flush=True)
    for leg, total in legs.items():
        print(f"[result] {tag} {leg} " + " ".join(f"{k}={v:.0f}" for k, v in total.items()), flush=True)
    for chain in (c for c in CHAINS if all(l in legs for l in c)):
        print(f"[chain] {tag} {'+'.join(chain)} " +
              " ".join(f"{k}={sum(legs[c][k] for c in chain):.0f}" for k in ("revenue", "cost", "profit", "transported")), flush=True)
    print("[factories]", stats, flush=True)


if __name__ == "__main__":
    main()
