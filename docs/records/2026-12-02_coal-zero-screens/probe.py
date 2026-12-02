"""#286: 石炭の線路で運んだ量が 0 のままになる条件を探す。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-02_coal-zero-screens/probe.py <検証環境> <ポート> <出力フォルダ> --lines 1 --minutes 5
    python -X utf8 docs/records/2026-12-02_coal-zero-screens/probe.py <検証環境> <ポート> <出力フォルダ> --lines 4 --minutes 6

--lines 1: 石炭の 1 本だけ。--lines 4: #250 と同じ 4 本（石炭・丸太・板・家具）を一度に置く。
駅は貨物の駅 pak256_freight_station（#282）。20 秒ごとに、編成の読み（積載・運んだ量・収入）、
駅がつないだ産業（get_factory_list。最初の 1 回）、炭鉱の出力・発電所の入力の貯まりを出す。
--prod: 産業の生産量（4 桁の先頭 2 桁を除いた値。既定 50）。--wait: 積む駅で積む割合（既定 0）。
"""
import argparse
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("env")
ap.add_argument("port", type=int)
ap.add_argument("out")
ap.add_argument("--lines", type=int, default=1)
ap.add_argument("--minutes", type=int, default=5)
ap.add_argument("--prod", type=int, default=50)
ap.add_argument("--wait", type=int, default=0)
ap.add_argument("--speed", type=int, default=16)
ap.add_argument("--no-link", action="store_true")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
SAVE = "flat_512_left_v64"
LOCO, COAL, LOG, MIX = "pak256_diesel_loco", "pak256_coal_wagon", "pak256_log_wagon", "pak256_mixed_wagon"
WAY, FREIGHT = "ami_rail_ballast", "pak256_freight_station"
OX, OY, LEN = 100, 150, 40
LINES = (
    ("coal", OX, OY, ("pak256_coal_mine", 2), ("pak256_coal_kraftwerk", 3), [LOCO, COAL, COAL]),
    ("holz", OX, OY - 14, ("pak256_forest_plantation", 3), ("pak256_sawmill", 2), [LOCO, LOG, LOG]),
    ("bretter", OX + 30, OY - 19, None, ("pak256_furniture_factory", 2), [LOCO, LOG]),
    ("moebel", OX + 60, OY - 24, None, ("pak256_furniture_store", 2), [LOCO, MIX, MIX]),
)[:args.lines]


def at(x, y):
    return f"coord3d({x},{y},0)"


def pick_code():
    return ('local pick = function(name) { foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) '
            'if (v.get_name() == name) return v; return null; };')


def build_consist(depot_expr, names, sched):
    entries = ", ".join(f"schedule_entry_x({at(x, y)}, {load}, 0)" for x, y, load in sched)
    lines = [pick_code(), f"local depot = {depot_expr}; local pl = player_x(0); local out = \"\";",
             "depot.append_vehicle(pl, convoy_x(0), pick(\"%s\"));" % names[0],
             "local list = depot.get_convoy_list(); local cnv = list[list.len() - 1];"]
    for n in names[1:]:
        lines.append("depot.append_vehicle(pl, cnv, pick(\"%s\"));" % n)
    lines.append('out += "len=" + cnv.get_vehicles().len() + ";";')
    lines.append(f"cnv.change_schedule(pl, schedule_x(wt_rail, [{entries}]));")
    lines.append("depot.start_convoy(pl, cnv); return out;")
    return " ".join(lines)


def place_line(g, name, x0, y):
    A, B, dx = x0 + 4, x0 + 34, x0 + 20
    code = ['local pl = player_x(0); local s = "";',
            f's += command_x(tool_build_way).work(pl, {at(x0, y)}, {at(x0 + LEN, y)}, "{WAY}") + " ";']
    for sx in (A, B):
        for i in range(3):
            code.append(f's += command_x(tool_build_station).work(pl, {at(sx + i, y)}, "{FREIGHT}") + " ";')
    code += [f'command_x(tool_build_way).work(pl, {at(dx, y + 1)}, {at(dx, y)}, "{WAY}");',
             'local d = null; foreach (x in building_desc_x.get_building_list(building_desc_x.depot)) '
             'if (x.get_waytype() == wt_rail && x.get_name() == "ami_rail_depot") d = x;',
             f's += command_x.build_depot(pl, {at(dx, y + 1)}, d) + " ";']
    print(f"[{name}] place:", g.sq(" ".join(code), timeout=90))
    return A, B, dx


def stats(g):
    return g.sq('local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); s += c.get_name()+" pos="+p.x+","+p.y; '
                'try { s += " load="+c.get_loading_level(); } catch (e) { s += " load=ERR"; } '
                'try { local t=c.get_transported_goods(); s += " goods(this,prev)="+t[0]+","+t[1]; } catch (e) { s += " goods=ERR"; } '
                'try { local t=c.get_revenue(); s += " rev="+t[0]+","+t[1]; } catch (e) { s += " rev=ERR"; } '
                's += " month="+world.get_time().month+";"; '
                's += ";"; } return s')


def halt_info(g, x, y):
    return g.sq(f'local t = tile_x({x},{y},0); local h = t.get_halt(); if (h == null) return "nohalt"; '
                'local s = h.get_name() + " fab=["; foreach (f in h.get_factory_list()) s += f.get_name() + " "; '
                's += "]"; return s')


def fac_info(g, fx, fy):
    return g.sq(f'local f=factory_x({fx},{fy}); local s=f.get_name()+":"; '
                'foreach (k,v in f.input) s+=" in_"+k+"="+v.get_storage()[0]; '
                'foreach (k,v in f.output) s+=" out_"+k+"="+v.get_storage()[0]; return s')


with Game(args.env, SAVE, args.port, drive="right", simuconf_extra=["show_names = 0"]) as g:
    info = [(ln, place_line(g, *ln[:3])) for ln in LINES]
    placed = {}
    code = ['local pl = player_x(0); local s = "";']
    for name, x0, y, src, dst, _ in LINES:
        for kind, sx in ((src, x0 + 5), (dst, x0 + 35)):
            if kind is None or kind[0] in placed:
                continue
            fname, size = kind
            fy = y - 4 if size == 3 else y - 3
            placed[fname] = (sx, fy)
            code.append(f's += command_x(tool_build_factory).work(pl, {at(sx, fy)}, "00{args.prod},{fname}") + " ";')
    print("factories:", g.sq(" ".join(code), timeout=90), placed)
    if not args.no_link:
        for a, b in (("pak256_coal_mine", "pak256_coal_kraftwerk"), ("pak256_forest_plantation", "pak256_sawmill"),
                     ("pak256_sawmill", "pak256_furniture_factory"), ("pak256_furniture_factory", "pak256_furniture_store")):
            if a in placed and b in placed:
                (ax, ay), (bx, by) = placed[a], placed[b]
                print("link", a, b, g.sq(f'return command_x(tool_link_factory).work(player_x(0), {at(ax, ay)}, {at(bx, by)}, "")'))
    g.settle(40)
    for ln, (A, B, dx) in info:
        name, x0, y = ln[:3]
        print(f"[{name}] haltA", halt_info(g, A + 1, y), "| haltB", halt_info(g, B + 1, y))
    for ln, (A, B, dx) in info:
        name, x0, y, src, dst, consist = ln
        sched = [(A + 1, y, args.wait), (B + 1, y, 0)]
        print(f"[{name}] train:", g.sq(build_consist(f"depot_x({dx}, {y + 1}, 0)", consist, sched), timeout=60))
    g.settle(20)
    g.sq(f"debug.set_game_speed({args.speed}); return 1")
    start = time.time()
    while time.time() - start < args.minutes * 60:
        time.sleep(20)
        print(f"{int(time.time() - start)}s", stats(g), flush=True)
        for fname, (fx, fy) in placed.items():
            if fname in ("pak256_coal_mine", "pak256_coal_kraftwerk"):
                print("  factory", fx, fy, fac_info(g, fx, fy), flush=True)
    print("final:", stats(g))
    g.sq("debug.set_game_speed(1); return 1")
