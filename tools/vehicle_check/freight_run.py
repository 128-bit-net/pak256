"""貨物の線路の確かめ（#282・#305。記録 docs/records/2026-12-02_v070-check-screens/freight_shoot.py の道具版）。MIT License。

用意したゲームの作業フォルダで本体を起動し、線路・駅・車庫を置いて、機関車と貨車を走らせて撮る。

    python -X utf8 tools/vehicle_check/freight_run.py --env <検証環境> --port 47940 --out <撮った絵の場所> --scene side
    python -X utf8 tools/vehicle_check/freight_run.py --env <検証環境> --port 47940 --out <撮った絵の場所> --scene lines --minutes 8
    python -X utf8 tools/vehicle_check/freight_run.py --env <検証環境> --port 47940 --out <撮った絵の場所> --scene mail --minutes 6

- side: 1 本の線路に旅客の駅（3 タイル）と貨物の駅（3 タイル）を並べ、止まった列車と一緒に撮る。
- lines: 石炭（炭鉱 → 発電所）と木材（植林地 → 製材所）の線路を置き、機関車 + 貨車を走らせて、運んだ数と収入を読む。駅は貨物の駅。
- mail: 街 2 つの間を、機関車 + 郵便車 + 付随車が往復する。駅は旅客の駅（郵便も扱う）。

右側通行への切り替えと、マウスの升の印の撮り直しは tools/game.py が行う（既定は --drive right。記録に写さない。docs/game-check.md）。
pak は build/pak/（先に tools/build.py）。配布の zip には pak256 の道と車庫がまだ無いので、zip を --pak に指定すると止まる（#335 まで）。
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from game import Game, add_drive_arguments, add_pak_argument, game_options  # noqa: E402
import convoy_stats  # noqa: E402

SAVE = "flat_512_left_v64"
LOCO, MAIL, COAL, LOG = "pak256_diesel_loco", "pak256_mail_van", "pak256_coal_wagon", "pak256_log_wagon"
TRAILER = "pak256_railcar_trailer"
WAY = "pak256_rail"
PAX, FREIGHT = "pak256_train_station", "pak256_freight_station"
SCENES = ("side", "lines", "mail")
# lines の線路: (名前, 西の端 x, y, 積む産業と一辺, 降ろす産業と一辺, 編成, 積む駅での待ち)
OX, OY = 100, 150
LEN = 40
LINES = (
    ("coal", OX, OY, ("pak256_coal_mine", 2), ("pak256_coal_kraftwerk", 3), [LOCO, COAL, COAL], 0),
    ("holz", OX, OY - 14, ("pak256_forest_plantation", 3), ("pak256_sawmill", 2), [LOCO, LOG, LOG], 0),
)


def at(x, y):
    return f"coord3d({x},{y},0)"


def pick_code():
    return ('local pick = function(name) { foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) '
            'if (v.get_name() == name) return v; return null; };')


def build_consist(depot_expr, names, sched):
    """車庫から編成を出す Squirrel。names の先頭が機関車。sched は (x, y, 積む待ち) の並び。"""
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


def depot_code(dx, y):
    return (f'command_x(tool_build_way).work(pl, {at(dx, y + 1)}, {at(dx, y)}, "{WAY}"); '
            'local d = null; foreach (x in building_desc_x.get_building_list(building_desc_x.depot)) '
            'if (x.get_waytype() == wt_rail && x.get_name() == "pak256_rail_depot") d = x; '
            f's += command_x.build_depot(pl, {at(dx, y + 1)}, d) + " ";')


def path(out, name):
    return os.path.join(out, name + ".png")


# ---------------- side ----------------
def side(g, out, args):
    y, x0 = 100, 98
    code = ['local pl = player_x(0); local s = "";',
            f's += command_x(tool_build_way).work(pl, {at(x0, y)}, {at(x0 + 26, y)}, "{WAY}") + " ";']
    for i in range(3):
        code.append(f's += command_x(tool_build_station).work(pl, {at(x0 + 4 + i, y)}, "{PAX}") + " ";')
        code.append(f's += command_x(tool_build_station).work(pl, {at(x0 + 14 + i, y)}, "{FREIGHT}") + " ";')
    code.append(depot_code(x0 + 10, y))
    print("[side] place:", g.sq(" ".join(code), timeout=90))
    g.settle(30)
    g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump({at(x0 + 11, y)}); return 1")
    time.sleep(1.5)
    g.capture(path(out, "side_static"))
    # 貨車と郵便車の 2 両を引く機関車を、貨物の駅（x0+15）と旅客の駅（x0+5）で止める
    print("[side] train:", g.sq(build_consist(f"depot_x({x0 + 10}, {y + 1}, 0)", [LOCO, MAIL, COAL],
                                              [(x0 + 15, y, 0), (x0 + 5, y, 0)]), timeout=60))
    g.settle(10)
    g.sq("debug.set_game_speed(4); return 1")
    seen = set()
    t0 = time.time()
    while time.time() - t0 < 240 and len(seen) < 2:
        rows = convoy_stats.convoys(g)
        if rows:
            c = rows[0]
            for key, sx in (("freight", x0 + 15), ("pax", x0 + 5)):
                if key not in seen and abs(c.x - sx) <= 1 and c.speed == 0:
                    g.sq("debug.set_game_speed(1); return 1")
                    g.sq(f"gui.close_all_windows(); gui.jump({at(sx, y)}); return 1")
                    time.sleep(1.5)
                    g.capture(path(out, f"side_train_at_{key}"))
                    seen.add(key)
                    print("[shot]", key, c.x, c.y, flush=True)
                    g.sq("debug.set_game_speed(4); return 1")
        time.sleep(0.3)
    print("seen:", sorted(seen))
    g.sq("debug.set_game_speed(1); gui.close_all_windows(); return 1")


# ---------------- lines ----------------
def place_line(g, name, x0, y):
    a, b = x0 + 4, x0 + 34
    code = ['local pl = player_x(0); local s = "";',
            f's += command_x(tool_build_way).work(pl, {at(x0, y)}, {at(x0 + LEN, y)}, "{WAY}") + " ";']
    for sx in (a, b):
        for i in range(3):
            code.append(f's += command_x(tool_build_station).work(pl, {at(sx + i, y)}, "{FREIGHT}") + " ";')
    code.append(depot_code(x0 + 20, y))
    print(f"[{name}] place:", g.sq(" ".join(code), timeout=90))
    return a, b, x0 + 20


def lines(g, out, args):
    info = []
    for name, x0, y, src, dst, consist, load in LINES:
        info.append(((name, x0, y, consist, load), place_line(g, name, x0, y)))
    placed = {}
    code = ['local pl = player_x(0); local s = "";']
    for name, x0, y, src, dst, *_ in LINES:
        for kind, sx in ((src, x0 + 5), (dst, x0 + 35)):
            fname, size = kind
            fy = y - 4 if size == 3 else y - 3
            placed[fname] = (sx, fy)
            code.append(f's += command_x(tool_build_factory).work(pl, {at(sx, fy)}, "0050,{fname}") + " ";')
    print("factories:", g.sq(" ".join(code), timeout=90))
    for a, b in (("pak256_coal_mine", "pak256_coal_kraftwerk"), ("pak256_forest_plantation", "pak256_sawmill")):
        ax, ay = placed[a]
        bx, by = placed[b]
        print("link", a, b, g.sq(f'return command_x(tool_link_factory).work(player_x(0), {at(ax, ay)}, {at(bx, by)}, "")'))
    g.settle(40)
    g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump({at(OX + 6, OY - 1)}); return 1")
    time.sleep(1.5)
    g.capture(path(out, "lines_overview"))
    for (name, x0, y, consist, load), (a, b, dx) in info:
        sched = [(a + 1, y, load), (b + 1, y, 0)]
        print(f"[{name}] train:", g.sq(build_consist(f"depot_x({dx}, {y + 1}, 0)", consist, sched), timeout=60))
    g.settle(20)
    g.sq("gui.set_zoom(3); debug.set_game_speed(16); return 1")
    start = time.time()
    while time.time() - start < args.minutes * 60:
        time.sleep(20)
        print(f"{int(time.time() - start)}s", convoy_stats.show(g), flush=True)
    print("final:", convoy_stats.show(g))
    g.sq("debug.set_game_speed(1); return 1")
    # 積んだ編成を撮る
    seen = {}
    end = time.time() + 240
    g.sq("debug.set_game_speed(2); return 1")
    while time.time() < end and len(seen) < 2:
        for c in convoy_stats.convoys(g):
            key = (c.name[:10], "loaded" if c.load > 0 else "empty", c.y)
            if key in seen or c.speed == 0 or c.load == 0:
                continue
            g.sq(f"gui.close_all_windows(); gui.jump({at(c.x, c.y)}); return 1")
            time.sleep(0.3)
            g.capture(path(out, f"lines_loaded_{len(seen)}_{c.x}_{c.y}"))
            seen[key] = 1
            print("[shot]", key, flush=True)
    g.dialog("finances")
    time.sleep(2)
    g.capture(path(out, "lines_finances"))
    g.sq("gui.close_all_windows(); return 1")


# ---------------- mail ----------------
def mail(g, out, args):
    with open(os.path.join(HERE, "rail.nut"), encoding="utf-8") as f:
        nut = f.read()
    cut = nut.index("local car = pick(")
    head = f'OX <- 40; OY <- 60; WAY <- "{WAY}"; CITIES <- 1; CARS <- 1; TRAILER <- 0;\n'
    tail = build_consist("depot", [LOCO, MAIL, TRAILER], [(47, 60, 0), (93, 60, 0)])
    print("[mail]", g.sq(head + nut[:cut] + tail.replace("local depot = depot;", ""), timeout=90))
    g.settle(25)
    g.sq("debug.set_game_speed(16); gui.set_zoom(3); return 1")
    start = time.time()
    while time.time() - start < args.minutes * 60:
        time.sleep(20)
        print(f"{int(time.time() - start)}s", convoy_stats.show(g), flush=True)
    g.sq("debug.set_game_speed(1); return 1")
    g.dialog("finances")
    time.sleep(2)
    g.capture(path(out, "mail_finances"))
    g.sq("gui.close_all_windows(); return 1")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", default=os.environ.get("PAK256_GAME_ENV"))
    ap.add_argument("--save", default=SAVE)
    ap.add_argument("--out", required=True)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--scene", choices=SCENES, default="lines")
    ap.add_argument("--minutes", type=int, default=8, help="lines・mail で走らせる実時間の分（速さ 16）")
    ap.add_argument("--mcp-client", default=os.environ.get("MCP_CLIENT"))
    add_pak_argument(ap)
    add_drive_arguments(ap)
    ap.set_defaults(drive="right")  # 記録（freight_shoot.py）と同じ。左のままにするなら --drive left
    args = ap.parse_args(argv)
    if not args.env:
        sys.exit("検証環境を --env か PAK256_GAME_ENV で渡す")
    os.makedirs(args.out, exist_ok=True)
    with Game(args.env, args.save, args.port, client=args.mcp_client, pak_dir=args.pak,
              simuconf_extra=["show_names = 0"], **game_options(args)) as g:
        {"side": side, "lines": lines, "mail": mail}[args.scene](g, args.out, args)
    if g.left_over:
        sys.exit(1)


if __name__ == "__main__":
    main()
