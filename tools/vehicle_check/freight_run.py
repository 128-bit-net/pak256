"""貨物の線路の確かめ（#282・#305。記録 docs/records/2026-12-02_v070-check-screens/freight_shoot.py の道具版）。MIT License。

用意したゲームの作業フォルダで本体を起動し、線路・駅・車庫を置いて、機関車と貨車を走らせて撮る。

    python -X utf8 tools/vehicle_check/freight_run.py --env <検証環境> --port 47940 --out <撮った絵の場所> --scene side
    python -X utf8 tools/vehicle_check/freight_run.py --env <検証環境> --port 47940 --out <撮った絵の場所> --scene lines --minutes 8
    python -X utf8 tools/vehicle_check/freight_run.py --env <検証環境> --port 47940 --out <撮った絵の場所> --scene mail --minutes 6
    python -X utf8 tools/vehicle_check/freight_run.py --env <検証環境> --port 47940 --out <撮った絵の場所> --scene mail --mail mail-only
    python -X utf8 tools/vehicle_check/freight_run.py --env <検証環境> --port 47850 --out <撮った絵の場所> --scene furniture --minutes 25
    python -X utf8 tools/vehicle_check/freight_run.py --env <検証環境> --port 47850 --out <撮った絵の場所> --scene furniture --gauge wide

- side: 1 本の線路に旅客の駅（3 タイル）と貨物の駅（3 タイル）を並べ、止まった列車と一緒に撮る。
- lines: 石炭（炭鉱 → 発電所）と木材（植林地 → 製材所）の線路を置き、機関車 + 貨車を走らせて、運んだ数と収入を読む。駅は貨物の駅。
- furniture: 植林地 → 製材所 → 家具工場 → 家具店の連鎖に線路を 3 本置き（木材・板は長物用の貨車、家具は混載用の貨車）、家具が運ばれて収入になるまで
  （--minutes が上限）走らせる。製材所と家具工場は、前の線路の東の駅と次の線路の西の駅の間に置く。板（2 番の編成）と家具（3 番）の積んだ姿を撮る。
  --gauge wide / narrow は、最後の「家具工場 → 家具店」だけを広軌・狭軌の機関車 + 混載貨車にする（木材と板は標準軌の長物用の貨車）。
- mail: 街 2 つの間を、機関車 + 郵便車 + 付随車が往復する。駅は旅客の駅（郵便も扱う）。数は旅客と郵便の合計。
  `--mail mail-only` は機関車 + 郵便車だけで、運んだ数と収入が郵便だけの値になる（旅客を乗せる車両が無い）。
  1 本の線に 2 編成を同時に入れると両端の駅で向かい合って止まるので、2 つの編成は別々の実行で測る。

--minutes を省くと、場面ごとの既定（DEFAULT_MINUTES）で走らせる。終了コードは、測る編成の運んだ数か収入が 0 のとき 1
（時間が足りないだけのときも 1。出力に「時間が足りない」と出る。--minutes を増やして流し直す）。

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
DEFAULT_MINUTES = {"side": 0, "lines": 8, "mail": 6, "furniture": 25}  # 実時間の分（速さ 16。furniture は上限で、家具が収入になれば早く止まる）
# 軌間ごとの線路・車庫・駅・機関車・混載貨車（waytype は Squirrel の名前。広軌は wt_maglev、狭軌は wt_narrowgauge）
GAUGES = {
    "std": {"way": WAY, "depot": "pak256_rail_depot", "station": FREIGHT, "wt": "wt_rail",
            "loco": LOCO, "mixed": "pak256_mixed_wagon"},
    "wide": {"way": "pak256_wide_rail", "depot": "pak256_wide_rail_depot", "station": "pak256_wide_freight_station",
             "wt": "wt_maglev", "loco": "pak256_wide_diesel_loco", "mixed": "pak256_wide_mixed_wagon"},
    "narrow": {"way": "pak256_narrow_rail", "depot": "pak256_narrow_rail_depot", "station": "pak256_narrow_freight_station",
               "wt": "wt_narrowgauge", "loco": "pak256_narrow_diesel_loco", "mixed": "pak256_narrow_mixed_wagon"},
}
# lines の線路: (名前, 西の端 x, y, 積む産業と一辺, 降ろす産業と一辺, 編成, 積む駅での待ち)
OX, OY = 100, 150
LEN = 40
LINES = (
    ("coal", OX, OY, ("pak256_coal_mine", 2), ("pak256_coal_kraftwerk", 3), [LOCO, COAL, COAL], 0),
    ("holz", OX, OY - 14, ("pak256_forest_plantation", 3), ("pak256_sawmill", 2), [LOCO, LOG, LOG], 0),
)


def at(x, y):
    return f"coord3d({x},{y},0)"


def pick_code(wt="wt_rail"):
    return ('local pick = function(name) { foreach (v in vehicle_desc_x.get_available_vehicles(%s)) ' % wt +
            'if (v.get_name() == name) return v; return null; };')


def build_consist(depot_expr, names, sched, wt="wt_rail"):
    """車庫から編成を出す Squirrel。names の先頭が機関車。sched は (x, y, 積む待ち) の並び。wt は軌間の waytype（GAUGES の "wt"）。"""
    entries = ", ".join(f"schedule_entry_x({at(x, y)}, {load}, 0)" for x, y, load in sched)
    lines = [pick_code(wt), f"local depot = {depot_expr}; local pl = player_x(0); local out = \"\";",
             "depot.append_vehicle(pl, convoy_x(0), pick(\"%s\"));" % names[0],
             "local list = depot.get_convoy_list(); local cnv = list[list.len() - 1];"]
    for n in names[1:]:
        lines.append("depot.append_vehicle(pl, cnv, pick(\"%s\"));" % n)
    lines.append('out += "len=" + cnv.get_vehicles().len() + ";";')
    lines.append(f"cnv.change_schedule(pl, schedule_x({wt}, [{entries}]));")
    lines.append("depot.start_convoy(pl, cnv); return out;")
    return " ".join(lines)


def depot_code(dx, y, gauge="std"):
    g = GAUGES[gauge]
    return (f'command_x(tool_build_way).work(pl, {at(dx, y + 1)}, {at(dx, y)}, "{g["way"]}"); '
            'local d = null; foreach (x in building_desc_x.get_building_list(building_desc_x.depot)) '
            f'if (x.get_waytype() == {g["wt"]} && x.get_name() == "{g["depot"]}") d = x; '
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
def place_line(g, name, x0, y, gauge="std"):
    gg = GAUGES[gauge]
    a, b = x0 + 4, x0 + 34
    code = ['local pl = player_x(0); local s = "";']
    if gauge == "std":
        code.append(f's += command_x(tool_build_way).work(pl, {at(x0, y)}, {at(x0 + LEN, y)}, "{gg["way"]}") + " ";')
    else:  # 広軌・狭軌は 1 タイルずつ敷く（wide_run.py・narrow_run.py と同じ）
        code.append(f'for (local x = {x0}; x < {x0 + LEN}; x++) s += command_x(tool_build_way).work(pl, coord3d(x, {y}, 0), '
                    f'coord3d(x + 1, {y}, 0), "{gg["way"]}") + " ";')
    for sx in (a, b):
        for i in range(3):
            code.append(f's += command_x(tool_build_station).work(pl, {at(sx + i, y)}, "{gg["station"]}") + " ";')
    code.append(depot_code(x0 + 20, y, gauge))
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
    """積んだ編成が走っている所を 1 枚ずつ撮る。want が None なら線ごとに 2 枚、番号の集合なら編成の番号ごとに 1 枚。

    撮る前に一時停止して荷の数と位置を読み直す（読んでから撮るまでに荷を降ろすことがある。#1012・#1033）。
    """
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
            g.sq("debug.pause(); return 1")
            try:
                now = next((n for n in convoy_stats.convoys(g) if n.number == c.number), None)
                if now is None or now.speed == 0 or now.load == 0:
                    continue    # 止めるまでに降ろした・停まった。次の回で探し直す
                g.sq(f"gui.close_all_windows(); gui.jump({at(now.x, now.y)}); return 1")
                time.sleep(0.3)
                label = (labels or {}).get(c.number, len(seen))
                g.capture(path(out, f"{prefix}_loaded_{label}_{now.x}_{now.y}"))
                seen[key] = 1
                print("[shot]", key, flush=True)
            finally:
                g.sq("debug.set_game_speed(2); return 1")
    return seen


def resolve_minutes(scene, minutes):
    """--minutes を省いた（None）ときは、場面ごとの既定（DEFAULT_MINUTES）。"""
    return DEFAULT_MINUTES[scene] if minutes is None else minutes


def verdict(rows, number, label, minutes):
    """編成 number（番号は名前の「(n)」）の運んだ数と収入が 0 でないか。戻りは (ok, 1 行の文)。ゲームを使わない（試験がある）。

    運んだ数も収入も 0 のときは、走らせた時間（minutes 分）が足りないだけかもしれないので、そう書く。
    """
    c = {r.number: r for r in rows}.get(number)
    if c is None:
        return False, f"{label}: 編成 {number} 番が見つからない"
    if c.goods is None or c.revenue is None:
        return False, f"{label}: 運んだ数か収入が読めない（{convoy_stats.describe(c)}）"
    goods, revenue = sum(c.goods), sum(c.revenue)
    detail = f"運んだ数 {c.goods[0]}/{c.goods[1]}・収入 {c.revenue[0]}/{c.revenue[1]}（今月/先月）"
    if goods > 0 and revenue > 0:
        return True, f"{label}: {detail}"
    if goods == 0 and revenue <= 0:
        return False, (f"{label}: 運んだ数も収入も 0（{minutes} 分では時間が足りないだけかもしれない。"
                       "経過の表で積んで走っていたかを見て、--minutes を増やして流し直す）")
    if goods > 0:
        return False, f"{label}: 運んだが収入が 0 以下（{detail}。運賃が付いていない）"
    return False, f"{label}: 収入があるのに運んだ数が 0（{detail}。読み取りの食い違い）"


def remember(best, rows):
    """走っている間の読みのうち、運んだ数と収入が一番多かった行を、編成の番号ごとに best に残す。

    運んだ数・収入は今月と先月の 2 か月分しか持たないので、長く走らせると、運んだ後に 2 か月何も運ばない間があれば
    最後の読みは 0/0 に戻る（--minutes が長い lines で、木材が 0 に見えた。#796）。そのため、最後の読みだけで 0 と決めない。
    """
    for c in rows:
        if c.goods is None or c.revenue is None:
            continue
        key = (sum(c.goods) > 0 and sum(c.revenue) > 0, sum(c.goods), sum(c.revenue))  # 運んで収入もある読みを先に
        old = best.get(c.number)
        if old is None or key > (sum(old.goods) > 0 and sum(old.revenue) > 0, sum(old.goods), sum(old.revenue)):
            best[c.number] = c
    return best


def settled(best, rows):
    """最後の読み rows の各行を、best にもっと多い読みがあればそれに替えた並び。"""
    return [best.get(c.number, c) if c.goods is not None else c for c in rows]


def report(rows, checks, minutes):
    """checks は 編成の番号 → 名前。1 行ずつ出して、全部 0 でなければ 0、1 つでも 0 なら 1（終了コード）。"""
    ok = True
    for number, label in checks.items():
        good, text = verdict(rows, number, label, minutes)
        print(("[ok] " if good else "[NG] ") + text, flush=True)
        ok = ok and good
    return 0 if ok else 1


def run_scene(g, out, args, specs, items, links, prefix, overview, stop=None, want=None, labels=None):
    """線路・駅・車庫・産業・リンクを置き、編成を走らせて、運んだ数と収入を読む。最後の編成の行の並びを返す。

    specs は LINES と同じ形の線路の並び（編成の番号は並びの順。8 つ目に軌間の名前を足せる。省くと std）。
    stop は編成の行の並び → 真で、args.minutes より前に止める条件。
    """
    info = []
    for name, x0, y, src, dst, consist, load, *rest in specs:
        gauge = rest[0] if rest else "std"
        info.append(((name, x0, y, consist, load, gauge), place_line(g, name, x0, y, gauge)))
    placed = place_factories(g, items)
    link_factories(g, placed, links)
    g.settle(40)
    g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump({at(*overview)}); return 1")
    time.sleep(1.5)
    g.capture(path(out, f"{prefix}_overview"))
    for (name, x0, y, consist, load, gauge), (a, b, dx) in info:
        sched = [(a + 1, y, load), (b + 1, y, 0)]
        code = build_consist(f"depot_x({dx}, {y + 1}, 0)", consist, sched, GAUGES[gauge]["wt"])
        print(f"[{name}] train:", g.sq(code, timeout=60))
    g.settle(20)
    g.sq("gui.set_zoom(3); debug.set_game_speed(16); return 1")
    start = time.time()
    after = 0
    best = {}
    while time.time() - start < args.minutes * 60:
        time.sleep(20)
        rows = convoy_stats.convoys(g)
        remember(best, rows)
        print(f"{int(time.time() - start)}s", "; ".join(convoy_stats.describe(c) for c in rows), flush=True)
        if stop and (after or stop(rows)):
            after += 1  # 条件を満たした後も 3 回（約 1 分）読んで、経過の表を数行にする
            if after > 3:
                print("stop: 条件を満たした", flush=True)
                break
    rows = convoy_stats.convoys(g)
    print("final:", "; ".join(convoy_stats.describe(c) for c in rows))
    g.sq("debug.set_game_speed(1); return 1")
    shoot_loaded(g, out, prefix, want, labels)
    g.dialog("finances")
    time.sleep(2)
    g.capture(path(out, f"{prefix}_finances"))
    g.sq("gui.close_all_windows(); return 1")
    return settled(remember(best, rows), rows)


def lines(g, out, args):
    rows = run_scene(g, out, args, LINES, lines_items(LINES),
                     (("pak256_coal_mine", "pak256_coal_kraftwerk"), ("pak256_forest_plantation", "pak256_sawmill")),
                     "lines", (OX + 6, OY - 1))
    return report(rows, {1: "石炭（1 番）", 2: "木材（2 番）"}, args.minutes)


# ---------------- furniture ----------------
# 植林地 → 製材所 → 家具工場 → 家具店の連鎖。線路は 3 本（西から東へ 30 タイルずつ、y を 3 ずつずらす）。
# 製材所と家具工場は、前の線路の東の駅（北側）と次の線路の西の駅（南側）の間に置き、両方の駅が隣り合う。
MIXED = "pak256_mixed_wagon"
FX = 30


STORES = ("pak256_furniture_store", "pak256_furniture_store_1900")  # 終わりの家具店（今の形と 1939 年までの形。--store）


def furniture_specs(gauge="std", store=STORES[0]):
    """3 本の線路。木材と板は標準軌の長物用の貨車、家具（最後の線路）は gauge の混載貨車。"""
    g = GAUGES[gauge]
    return (
        ("holz", OX, OY, ("pak256_forest_plantation", 3), ("pak256_sawmill", 2), [LOCO, LOG, LOG], 0),
        ("bretter", OX + FX, OY + 3, ("pak256_sawmill", 2), ("pak256_furniture_factory", 2), [LOCO, LOG, LOG], 0),
        ("moebel", OX + 2 * FX, OY + 6, ("pak256_furniture_factory", 2), (store, 2),
         [g["loco"], g["mixed"], g["mixed"]], 0, gauge),
    )


FURNITURE = furniture_specs()
FURNITURE_LINKS = (("pak256_forest_plantation", "pak256_sawmill"), ("pak256_sawmill", "pak256_furniture_factory"),
                   ("pak256_furniture_factory", "pak256_furniture_store"))
FURNITURE_LABELS = {1: "holz", 2: "bretter", 3: "moebel"}


def furniture_items(specs):
    """植林地と家具店は線路の北、製材所と家具工場は 2 本の線路の間（前の線路の東の駅 x0+35 の南）。"""
    (_, ax, ay, *_), (_, bx, by, *_), (_, cx, cy, *_) = specs
    return [("pak256_forest_plantation", ax + 5, ay - 4),
            ("pak256_sawmill", ax + 35, ay + 1),
            ("pak256_furniture_factory", bx + 35, by + 1),
            (specs[2][4][0], cx + 35, cy - 3)]


def moebel_done(rows):
    """混載貨車の編成（3 番）が、家具を運び（運んだ数）、収入を得た（今月か先月）。"""
    c = {r.number: r for r in rows}.get(3)
    return bool(c and c.goods and c.revenue and sum(c.goods) > 0 and sum(c.revenue) > 0)


def furniture(g, out, args):
    specs = furniture_specs(args.gauge, args.store)
    links = FURNITURE_LINKS[:2] + (("pak256_furniture_factory", args.store),)
    prefix = "furniture" if args.gauge == "std" else f"furniture_{args.gauge}"  # 標準軌の名前は #762 のまま
    rows = run_scene(g, out, args, specs, furniture_items(specs), links, prefix, (OX + FX + 6, OY + 1),
                     stop=moebel_done, want={2, 3}, labels=FURNITURE_LABELS)
    return report(rows, {3: f"家具（3 番、{args.gauge}）"}, args.minutes)


# ---------------- mail ----------------
MAIL_LABELS = {"mixed": "郵便と旅客（機関車 + 郵便車 + 付随車）", "mail-only": "郵便だけ（機関車 + 郵便車）"}
MAIL_CONSISTS = {  # 編成の中身。mail-only は旅客を乗せる車両が無いので、運んだ数が郵便だけの数になる
    "mixed": [LOCO, MAIL, TRAILER],
    "mail-only": [LOCO, MAIL],
}


def mail_done(rows):
    """編成（1 番）が、運び（運んだ数）、収入を得た（今月か先月）。"""
    c = {r.number: r for r in rows}.get(1)
    return bool(c and c.goods and c.revenue and sum(c.goods) > 0 and sum(c.revenue) > 0)


def mail(g, out, args):
    with open(os.path.join(HERE, "rail.nut"), encoding="utf-8") as f:
        nut = f.read()
    cut = nut.index("local car = pick(")
    head = f'OX <- 40; OY <- 60; WAY <- "{WAY}"; CITIES <- 1; CARS <- 1; TRAILER <- 0;\n'
    tail = build_consist("depot", MAIL_CONSISTS[args.mail], [(47, 60, 0), (93, 60, 0)])
    print("[mail]", g.sq(head + nut[:cut] + tail.replace("local depot = depot;", ""), timeout=90))
    g.settle(25)
    g.sq("debug.set_game_speed(16); gui.set_zoom(3); return 1")
    start = time.time()
    after = 0
    best = {}
    while time.time() - start < args.minutes * 60:
        time.sleep(20)
        rows = convoy_stats.convoys(g)
        remember(best, rows)
        print(f"{int(time.time() - start)}s", "; ".join(convoy_stats.describe(c) for c in rows), flush=True)
        if after or mail_done(rows):
            after += 1  # 条件を満たした後も 3 回（約 1 分）読んで、経過の表を数行にする
            if after > 3:
                print("stop: 条件を満たした", flush=True)
                break
    rows = convoy_stats.convoys(g)
    g.sq("debug.set_game_speed(1); return 1")
    g.dialog("finances")
    time.sleep(2)
    g.capture(path(out, "mail_finances"))
    g.sq("gui.close_all_windows(); return 1")
    return report(settled(remember(best, rows), rows), {1: MAIL_LABELS[args.mail]}, args.minutes)


def main(argv=None):
    ap = argparse.ArgumentParser()
    launch.add_run_arguments(ap, save=SAVE)
    ap.add_argument("--scene", choices=SCENES, default="lines")
    ap.add_argument("--minutes", type=int, default=None,
                    help="lines・mail・furniture で走らせる実時間の分の上限（速さ 16）。省くと場面ごとの既定（DEFAULT_MINUTES）")
    ap.add_argument("--mail", choices=tuple(MAIL_CONSISTS), default="mixed",
                    help="mail の編成。mixed は機関車 + 郵便車 + 付随車（数は旅客と郵便の合計）、mail-only は機関車 + 郵便車だけ（郵便だけの数）")
    ap.add_argument("--gauge", choices=tuple(GAUGES), default="std", help="furniture の最後の線路（家具工場 → 家具店）の軌間")
    ap.add_argument("--store", choices=STORES, default=STORES[0], help="furniture の終わりの家具店")
    ap.add_argument("--timeline", action="store_true", help="作業用の写しの年代設定を有効にする（収支・運賃は有効にして測る。docs/game-check.md。#811）")
    ap.set_defaults(drive="right")  # 記録（freight_shoot.py）と同じ。左のままにするなら --drive left
    args = ap.parse_args(argv)
    launch.require_env(args)
    args.minutes = resolve_minutes(args.scene, args.minutes)
    if args.timeline:
        import balance_run
        balance_run.patch_prepare()
    os.makedirs(args.out, exist_ok=True)
    with launch.open_game(args, simuconf_extra=["show_names = 0"]) as g:
        code = {"side": side, "lines": lines, "mail": mail, "furniture": furniture}[args.scene](g, args.out, args)
    if g.left_over or code:
        sys.exit(1)


if __name__ == "__main__":
    main()
