"""貨物の線路の確かめ（#282・#305。記録 docs/records/2026-12-02_v070-check-screens/freight_shoot.py の道具版）。MIT License。

用意したゲームの作業フォルダで本体を起動し、線路・駅・車庫を置いて、機関車と貨車を走らせて撮る。

    python -X utf8 tools/vehicle_check/freight_run.py --env <検証環境> --port 47940 --out <撮った絵の場所> --scene side
    python -X utf8 tools/vehicle_check/freight_run.py --env <検証環境> --port 47940 --out <撮った絵の場所> --scene lines --minutes 8
    python -X utf8 tools/vehicle_check/freight_run.py --env <検証環境> --port 47940 --out <撮った絵の場所> --scene mail --minutes 6
    python -X utf8 tools/vehicle_check/freight_run.py --env <検証環境> --port 47850 --out <撮った絵の場所> --scene furniture --minutes 25

- side: 1 本の線路に旅客の駅（3 タイル）と貨物の駅（3 タイル）を並べ、止まった列車と一緒に撮る。
- lines: 石炭（炭鉱 → 発電所）と木材（植林地 → 製材所）の線路を置き、機関車 + 貨車を走らせて、運んだ数と収入を読む。駅は貨物の駅。
- furniture: 植林地 → 製材所 → 家具工場 → 家具店の連鎖に線路を 3 本置き（木材・板は長物用の貨車、家具は混載用の貨車）、家具が運ばれて収入になるまで
  （--minutes が上限）走らせる。製材所と家具工場は、前の線路の東の駅と次の線路の西の駅の間に置く。板（2 番の編成）と家具（3 番）の積んだ姿を撮る。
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
sys.path.insert(0, HERE)
import launch  # noqa: E402
import convoy_stats  # noqa: E402

SAVE = "flat_1024_left_3"
LOCO, MAIL, COAL, LOG = "pak256_diesel_loco", "pak256_mail_van", "pak256_coal_wagon", "pak256_log_wagon"
TRAILER = "pak256_railcar_trailer"
WAY = "pak256_rail"
PAX, FREIGHT = "pak256_train_station", "pak256_freight_station"
SCENES = ("side", "lines", "mail", "furniture")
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


def place_factories(g, items):
    """産業を置く。items は (名前, 西北の角 x, y)。生産量は 50 に固定。戻りは名前 → (x, y)。"""
    placed = {}
    code = ['local pl = player_x(0); local s = "";']
    for fname, fx, fy in items:
        placed[fname] = (fx, fy)
        code.append(f's += command_x(tool_build_factory).work(pl, {at(fx, fy)}, "0050,{fname}") + " ";')
    print("factories:", g.sq(" ".join(code), timeout=90))
    return placed


def link_factories(g, placed, pairs):
    """pairs の (供給元, 供給先) をつなぐ（供給の経路。tool_link_factory）。"""
    for a, b in pairs:
        ax, ay = placed[a]
        bx, by = placed[b]
        print("link", a, b, g.sq(f'return command_x(tool_link_factory).work(player_x(0), {at(ax, ay)}, {at(bx, by)}, "")'))


def lines_items(specs):
    """lines 場面の産業の位置: 線路の北に、積む産業は西の駅の隣、降ろす産業は東の駅の隣。"""
    items = []
    for name, x0, y, src, dst, *_ in specs:
        for (fname, size), sx in ((src, x0 + 5), (dst, x0 + 35)):
            items.append((fname, sx, y - 4 if size == 3 else y - 3))
    return items


def shoot_loaded(g, out, prefix, want=None, labels=None, seconds=240):
    """積んだ編成が走っている所を 1 枚ずつ撮る。want が None なら線ごとに 2 枚、番号の集合なら編成の番号ごとに 1 枚。"""
    seen = {}
    end = time.time() + seconds
    g.sq("debug.set_game_speed(2); return 1")
    while time.time() < end and len(seen) < (len(want) if want else 2):
        for c in convoy_stats.convoys(g):
            if want and c.number not in want:
                continue
            key = c.number if want else (c.name[:10], "loaded" if c.load > 0 else "empty", c.y)
            if key in seen or c.speed == 0 or c.load == 0:
                continue
            g.sq(f"gui.close_all_windows(); gui.jump({at(c.x, c.y)}); return 1")
            time.sleep(0.3)
            label = (labels or {}).get(c.number, len(seen))
            g.capture(path(out, f"{prefix}_loaded_{label}_{c.x}_{c.y}"))
            seen[key] = 1
            print("[shot]", key, flush=True)
    return seen


def run_scene(g, out, args, specs, items, links, prefix, overview, stop=None, want=None, labels=None):
    """線路・駅・車庫・産業・リンクを置き、編成を走らせて、運んだ数と収入を読む。

    specs は LINES と同じ形の線路の並び（編成の番号は並びの順）。stop は編成の行の並び → 真で、args.minutes より前に止める条件。
    """
    info = []
    for name, x0, y, src, dst, consist, load in specs:
        info.append(((name, x0, y, consist, load), place_line(g, name, x0, y)))
    placed = place_factories(g, items)
    link_factories(g, placed, links)
    g.settle(40)
    g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump({at(*overview)}); return 1")
    time.sleep(1.5)
    g.capture(path(out, f"{prefix}_overview"))
    for (name, x0, y, consist, load), (a, b, dx) in info:
        sched = [(a + 1, y, load), (b + 1, y, 0)]
        print(f"[{name}] train:", g.sq(build_consist(f"depot_x({dx}, {y + 1}, 0)", consist, sched), timeout=60))
    g.settle(20)
    g.sq("gui.set_zoom(3); debug.set_game_speed(16); return 1")
    start = time.time()
    after = 0
    while time.time() - start < args.minutes * 60:
        time.sleep(20)
        rows = convoy_stats.convoys(g)
        print(f"{int(time.time() - start)}s", "; ".join(convoy_stats.describe(c) for c in rows), flush=True)
        if stop and (after or stop(rows)):
            after += 1  # 条件を満たした後も 3 回（約 1 分）読んで、経過の表を数行にする
            if after > 3:
                print("stop: 条件を満たした", flush=True)
                break
    print("final:", convoy_stats.show(g))
    g.sq("debug.set_game_speed(1); return 1")
    shoot_loaded(g, out, prefix, want, labels)
    g.dialog("finances")
    time.sleep(2)
    g.capture(path(out, f"{prefix}_finances"))
    g.sq("gui.close_all_windows(); return 1")


def lines(g, out, args):
    run_scene(g, out, args, LINES, lines_items(LINES),
              (("pak256_coal_mine", "pak256_coal_kraftwerk"), ("pak256_forest_plantation", "pak256_sawmill")),
              "lines", (OX + 6, OY - 1))


# ---------------- furniture ----------------
# 植林地 → 製材所 → 家具工場 → 家具店の連鎖。線路は 3 本（西から東へ 30 タイルずつ、y を 3 ずつずらす）。
# 製材所と家具工場は、前の線路の東の駅（北側）と次の線路の西の駅（南側）の間に置き、両方の駅が隣り合う。
MIXED = "pak256_mixed_wagon"
FX = 30
FURNITURE = (
    ("holz", OX, OY, ("pak256_forest_plantation", 3), ("pak256_sawmill", 2), [LOCO, LOG, LOG], 0),
    ("bretter", OX + FX, OY + 3, ("pak256_sawmill", 2), ("pak256_furniture_factory", 2), [LOCO, LOG, LOG], 0),
    ("moebel", OX + 2 * FX, OY + 6, ("pak256_furniture_factory", 2), ("pak256_furniture_store", 2), [LOCO, MIXED, MIXED], 0),
)
FURNITURE_LINKS = (("pak256_forest_plantation", "pak256_sawmill"), ("pak256_sawmill", "pak256_furniture_factory"),
                   ("pak256_furniture_factory", "pak256_furniture_store"))
FURNITURE_LABELS = {1: "holz", 2: "bretter", 3: "moebel"}


def furniture_items(specs):
    """植林地と家具店は線路の北、製材所と家具工場は 2 本の線路の間（前の線路の東の駅 x0+35 の南）。"""
    (_, ax, ay, *_), (_, bx, by, *_), (_, cx, cy, *_) = specs
    return [("pak256_forest_plantation", ax + 5, ay - 4),
            ("pak256_sawmill", ax + 35, ay + 1),
            ("pak256_furniture_factory", bx + 35, by + 1),
            ("pak256_furniture_store", cx + 35, cy - 3)]


def moebel_done(rows):
    """混載貨車の編成（3 番）が、家具を運び（運んだ数）、収入を得た（今月か先月）。"""
    c = {r.number: r for r in rows}.get(3)
    return bool(c and c.goods and c.revenue and sum(c.goods) > 0 and sum(c.revenue) > 0)


def furniture(g, out, args):
    run_scene(g, out, args, FURNITURE, furniture_items(FURNITURE), FURNITURE_LINKS, "furniture", (OX + FX + 6, OY + 1),
              stop=moebel_done, want={2, 3}, labels=FURNITURE_LABELS)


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
    launch.add_run_arguments(ap, save=SAVE)
    ap.add_argument("--scene", choices=SCENES, default="lines")
    ap.add_argument("--minutes", type=int, default=8, help="lines・mail・furniture で走らせる実時間の分（速さ 16。furniture は上限）")
    ap.set_defaults(drive="right")  # 記録（freight_shoot.py）と同じ。左のままにするなら --drive left
    args = ap.parse_args(argv)
    launch.require_env(args)
    os.makedirs(args.out, exist_ok=True)
    with launch.open_game(args, simuconf_extra=["show_names = 0"]) as g:
        {"side": side, "lines": lines, "mail": mail, "furniture": furniture}[args.scene](g, args.out, args)
    if g.left_over:
        sys.exit(1)


if __name__ == "__main__":
    main()
