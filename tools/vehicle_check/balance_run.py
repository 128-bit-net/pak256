"""収支の確かめ（docs/balance.md の 3 章・#350）。MIT License。

1 回の起動で 1 場面を作り、ゲームの年月で区切って 2・3 年目の 24 か月の収支を読み、JSON に書く。
月ごとの履歴（今月を除く 11 か月まで）を読むたびに月の番号ごとに集めるので、読む間隔が揺れても月は抜けない。

    python -X utf8 tools/vehicle_check/balance_run.py --env <検証環境> --port 47920 --pak <config/ のある pak のフォルダ> --scene rail --out work/balance/now_rail.json

場面は SCENES。何場面も流すときは 1 場面ずつ呼び、--skip-done を付ける（止まっても、済んだ場面を飛ばして続けられる）。--year を付けると、何も置く前に早送りで年を進める（手本が 1930 年に無い物の場面）。
産業の生産量は、--productivity-root の objects/industry の表の値（既定はこのリポジトリ）。
"""
import argparse
import bz2
import glob
import gzip
import hashlib
import json
import os
import re
import sys
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import game  # noqa: E402
import launch  # noqa: E402
import convoy_stats  # noqa: E402
import freight_run as fr  # noqa: E402
import air_run  # noqa: E402
import wood_run as wr  # noqa: E402

SCENES = ("rail", "rail1", "mail", "lines", "wood", "tram", "monorail", "ship", "air", "coach", "bus", "wide")
PASSENGER_SCENES = ("rail", "rail1", "mail", "tram", "monorail", "ship", "air", "coach", "bus", "wide")
COACH_CONSIST = {"names": "pak256_diesel_loco_2,pak256_passenger_coach,pak256_passenger_coach,pak256_passenger_coach", "catenary": 0, "wide": 0}  # --consist・--catenary で替える
# 停留所の届く範囲（2 升）の空いた升を共同住宅で埋め、乗客を増やす。街だけでは乗る人が少なく、収入が 1 か月に数クレジットになるため
FILL = ('local pu = player_x(1); local n = 0; foreach (h in halt_list_x()) foreach (t in h.get_tile_list()) '
        'for (local dy = -2; dy <= 2; dy++) for (local dx = -2; dx <= 2; dx++) { local sq = square_x(t.x + dx, t.y + dy); if (!sq.is_valid()) continue; '
        'local gr = sq.get_ground_tile(); if (command_x(tool_build_house).work(pu, coord3d(t.x + dx, t.y + dy, gr.z), "00pak256_apartment") == null) n++; } return n')
FIRST, LAST = 13, 36  # 走り始めの次の月を 1 か月目として、数える月


def read(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read()


# 保存データの設定の並び: 地図の南北の大きさ(4)・allow_player_change(1)・use_timeline(1)・starting_year(2)（本体の settings_t::rdwr）
TIMELINE_RE = re.compile(rb"\x00[\x02\x04]\x00\x00[\x00\x01](.)\x8a\x07", re.S)  # 大きさ 512 か 1024、開始年 1930 の地図


def with_timeline(data):
    """保存データ（展開した中身）の use_timeline を 1 にする。場所が 1 つに決まらなければ ValueError。

    検証の地図（flat_1024_left_3。前の flat_512_left_v64 も）は年代設定が無効で、その地図では基準の速さが speedbonus.tab の値にならず、本体の固定の値になる。
    """
    found = list(TIMELINE_RE.finditer(data[:20000]))
    if len(found) != 1:
        raise ValueError(f"use_timeline の場所が {len(found)} か所")
    at = found[0].start(1)
    return data[:at] + b"\x01" + data[at + 1:]


def enable_timeline(sve):
    with open(sve, "rb") as f:
        raw = f.read()
    codec = gzip if raw.startswith(b"\x1f\x8b") else bz2 if raw.startswith(b"BZh") else None
    data = with_timeline(codec.decompress(raw) if codec else raw)
    with open(sve, "wb") as f:
        f.write(codec.compress(data) if codec else data)


def patch_prepare():
    """game.py が作業フォルダに写した保存データで、年代設定を有効にする。"""
    original = game.prepare_workdir

    def prepare(env, work, save, *args, **kwargs):
        result = original(env, work, save, *args, **kwargs)
        found = glob.glob(os.path.join(work, "save", save + ".sve"))
        if len(found) != 1:
            raise RuntimeError(f"作業フォルダに保存データが無い: {save}")
        enable_timeline(found[0])
        return result

    game.prepare_workdir = prepare


def productivity(root):
    out = {}
    for path in glob.glob(os.path.join(root, "objects", "industry", "*", "*.yaml")):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        name = re.search(r"(?m)^name:\s*(\S+)", text)
        value = re.search(r"(?m)^productivity:\s*(\d+)", text)
        if name and value:
            out[name[1]] = int(value[1])
    return out


def run_nut(g, head, name, player_nr=0):
    result = g.sq(head + read(name), timeout=120, player_nr=player_nr)
    print(f"[{name}]", result, flush=True)
    if not result.rstrip().endswith("ok"):
        sys.exit(f"{name} が最後まで通らなかった")


# ---------------- 場面 ----------------
SHIP_NAME = {}  # --ship で替える（ship の場面の旅客船。省くと pak256_ferry。貨物船は pak256_cargo_ship のまま。#731）
RAIL_NAMES = {}  # --head・--coach で替える（rail・rail1 の場面の先頭の車両と客車。省くと rail.nut の既定の気動車と付随車。#713）


def rail(g, prod, trailer=1):
    names = "".join(f'{key} <- "{value}"; ' for key, value in (("HEAD", RAIL_NAMES.get("head")), ("COACH", RAIL_NAMES.get("coach"))) if value)
    run_nut(g, f'OX <- 40; OY <- 60; WAY <- "{fr.WAY}"; CITIES <- 1; CARS <- 1; TRAILER <- {trailer}; {names}\n', "rail.nut")


def rail1(g, prod):
    rail(g, prod, trailer=0)


def wide(g, prod):
    """広軌の旅客車の単車（#726）。rail1 と同じ場面（街 2 つの間・停留所の間 約 46 升）を広軌の線路・駅・車庫で組み、--head の広軌の車両（省くと pak256_wide_railcar_2）が往復する。"""
    head = RAIL_NAMES.get("head") or "pak256_wide_railcar_2"
    run_nut(g, f'OX <- 40; OY <- 60; WAY <- "pak256_wide_rail"; STATION <- "pak256_wide_train_station"; DEPOT <- "pak256_wide_rail_depot"; '
               f'WT <- wt_maglev; CITIES <- 1; CARS <- 1; TRAILER <- 0; HEAD <- "{head}"; COACH <- "{head}";\n', "rail.nut")


def mail(g, prod):
    nut = read("rail.nut")
    cut = nut.index("local car = pick(")
    head = f'OX <- 40; OY <- 60; WAY <- "{fr.WAY}"; CITIES <- 1; CARS <- 1; TRAILER <- 0;\n'
    tail = fr.build_consist("depot", [fr.LOCO, fr.MAIL, fr.TRAILER], [(47, 60, 0), (93, 60, 0)])
    print("[mail]", g.sq(head + nut[:cut] + tail.replace("local depot = depot;", ""), timeout=120), flush=True)


def lines(g, prod):
    placed, info = {}, []
    for name, x0, y, src, dst, consist, load in fr.LINES:
        info.append(((name, x0, y, consist, load), fr.place_line(g, name, x0, y)))
    code = ['local pl = player_x(0); local s = "";']
    for name, x0, y, src, dst, *_ in fr.LINES:
        for (fname, size), sx in ((src, x0 + 5), (dst, x0 + 35)):
            fy = y - 4 if size == 3 else y - 3
            placed[fname] = (sx, fy)
            code.append(f's += command_x(tool_build_factory).work(pl, {fr.at(sx, fy)}, "00{prod[fname]},{fname}") + " ";')
    print("factories:", g.sq(" ".join(code) + " return s", timeout=120), flush=True)
    for a, b in (("pak256_coal_mine", "pak256_coal_kraftwerk"), ("pak256_forest_plantation", "pak256_sawmill")):
        print("link", g.sq(f'return command_x(tool_link_factory).work(player_x(0), {fr.at(*placed[a])}, {fr.at(*placed[b])}, "")'))
    g.settle(20)
    for (name, x0, y, consist, load), (a, b, dx) in info:
        sched = [(a + 1, y, load), (b + 1, y, 0)]
        print(f"[{name}] train:", g.sq(fr.build_consist(f"depot_x({dx}, {y + 1}, 0)", consist, sched), timeout=60))


def wood(g, prod):
    args = types.SimpleNamespace(table_production=True, wait_full=False)
    wr.TABLE_PRODUCTIVITY.update({k: v for k, v in prod.items() if k in wr.TABLE_PRODUCTIVITY})
    fact, roads, stops = wr.layout("spur")
    wr.place(g, args, 100, fact, roads, stops)
    g.settle(20)
    wr.trucks(g, args, 100, fact)


def tram(g, prod):
    head = 'OX <- 60; OY <- 60; CARS <- 1; CATENARY <- 1; CAR <- "pak256_tram";\n'
    run_nut(g, head, "tram.nut")
    print("[city]", g.sq(head + read("tram_cities.nut"), timeout=90, player_nr=1), flush=True)


def monorail(g, prod):
    head = "OX <- 40; OY <- 60;\n"
    run_nut(g, head, "monorail.nut")
    run_nut(g, head, "monorail_city.nut", player_nr=1)


def ship(g, prod):
    nut = read("ship.nut")
    if SHIP_NAME.get("name"):  # ship.nut の旅客船（pick("pak256_ferry")）だけ替える
        assert nut.count('pick("pak256_ferry")') == 1
        nut = nut.replace('pick("pak256_ferry")', f'pick("{SHIP_NAME["name"]}")')
    for name in ("pak256_coal_mine", "pak256_coal_kraftwerk"):
        nut = nut.replace(f'"0050,{name}"', f'"00{prod[name]},{name}"')
    result = g.sq(nut, timeout=180)
    print("[ship]", result, flush=True)
    if not result.rstrip().endswith("ok"):
        sys.exit("ship.nut が最後まで通らなかった")


def bus(g, prod):
    """道路の旅客（#721）。road_stop_bus.nut の街 2 つ（東西 40 升）・バス停・車庫・--head の 1 台（省くと pak256_bus。トラックは除く）。"""
    nut = read("road_stop_bus.nut")
    assert "local ax = 60, ay = 60, bx = 100, by = 60;" in nut
    old = 'foreach (name in ["pak256_bus", "pak256_mail_truck"])'
    assert old in nut
    nut = nut.replace(old, f'foreach (name in ["{RAIL_NAMES.get("head") or "pak256_bus"}"])')
    result = g.sq(nut, timeout=120)
    print("[bus]", result, flush=True)
    if not result.rstrip().endswith("ok"):
        sys.exit("road_stop_bus.nut が最後まで通らなかった")


def coach(g, prod):
    """機関車 + 客車の旅客の編成（#699）。街 2 つの間（rail の場面と同じ。停留所の間 約 46 升）を、--consist の編成（先頭が機関車）が往復する。"""
    nut = read("rail.nut")
    cut = nut.index("local car = pick(")
    head = f'OX <- 40; OY <- 60; WAY <- "{fr.WAY}"; CITIES <- 1; CARS <- 1; TRAILER <- 0; CATENARY <- {COACH_CONSIST["catenary"]};\n'
    tail = fr.build_consist("depot", COACH_CONSIST["names"].split(","), [(47, 60, 0), (93, 60, 0)])
    if COACH_CONSIST["wide"]:  # 広軌の編成（#733）: 広軌の線路・駅・車庫で組み、車両の一覧と予定表も広軌（wt_maglev）にする
        head += ('WAY <- "pak256_wide_rail"; STATION <- "pak256_wide_train_station"; DEPOT <- "pak256_wide_rail_depot"; WT <- wt_maglev;\n')
        head = head.replace('WAY <- "pak256_rail"; ', "", 1)
        tail = tail.replace("wt_rail", "WT")
    print("[coach]", g.sq(head + nut[:cut] + tail.replace("local depot = depot;", ""), timeout=120), flush=True)


def air(g, prod):
    """空港 2 つ（air_run.py の air.nut。滑走路の西の端 (60,100) と (150,100)。90 升離れる）と街・共同住宅で、--plane の機 1 機を往復させる（#704）。"""
    air_run.setup(g)


# ---------------- 測る ----------------
# 1 回の答え: 年月の番号|積載率…;会社の収入,走行費,維持費…  金額は本体が換算したクレジット
HISTORY = ('local t = world.get_time(); local s = "" + (t.year * 12 + t.month); '
           'local j = function(a) { local r = ""; foreach (v in a) r += v + ","; return r; }; '
           'foreach (c in world.get_convoy_list()) s += "#" + c.get_name() + "|" + c.get_loading_level() + "|" + j(c.get_revenue()) '
           '+ "|" + j(c.get_cost()) + "|" + j(c.get_profit()) + "|" + j(c.get_transported_goods()) + "|" + j(c.get_traveled_distance()); '
           'local p = player_x(0); s += "@" + j(p.get_income()) + "|" + j(p.get_vehicle_maint()) + "|" + j(p.get_maintenance()); return s')
CONSISTS = ('local s = ""; foreach (c in world.get_convoy_list()) { s += c.get_name() + "|"; '
            'foreach (v in c.get_vehicles()) s += v.get_name() + ":" + v.get_cost() + ","; s += ";"; } return s')
KEYS = ("revenue", "cost", "profit", "transported", "distance")
PLAYER_KEYS = ("income", "vehicle_maint", "maintenance")


def numbers(text):
    return [float(v) for v in text.split(",") if v]


def parse_history(text):
    """HISTORY の答えを (年月の番号, {編成名: (積載率, {項目: 履歴})}, {会社の項目: 履歴}) にする。"""
    body, player = text.split("@")
    head, *rows = body.split("#")
    convoys = {}
    for row in rows:
        name, load, *series = row.split("|")
        convoys[name] = (int(load), dict(zip(KEYS, map(numbers, series))))
    return int(head), convoys, dict(zip(PLAYER_KEYS, map(numbers, player.split("|"))))


def measure(g, speed):
    start, _, _ = parse_history(g.sq(HISTORY))
    months, player, loads = {}, {}, {}
    g.sq(f"debug.set_game_speed({speed}); return 1")
    last_change, seen = time.time(), start
    while True:
        time.sleep(1.5)
        g.check_fatal()
        now, convoys, money = parse_history(g.sq(HISTORY, timeout=60))
        if now != seen:
            seen, last_change = now, time.time()
        elif time.time() - last_change > 180:
            sys.exit("180 秒たっても月が進まない")
        for name, (load, series) in convoys.items():
            if FIRST <= now - start <= LAST:
                loads.setdefault(name, []).append(load)
            for k in range(1, len(series["revenue"])):
                n = now - k - start  # 走り始めた月は 0
                if FIRST <= n <= LAST:
                    months.setdefault(name, {})[n] = {key: series[key][k] for key in KEYS}
        for k in range(1, len(money["income"])):
            n = now - k - start
            if FIRST <= n <= LAST:
                player[n] = {key: money[key][k] for key in PLAYER_KEYS}
        if now - start > LAST:
            break
    g.sq("debug.set_game_speed(1); return 1")
    return months, player, loads


def run_options(args):
    """結果を変える引数。--skip-done は、これが同じ結果だけを済みにする。
    フォルダは手元の絶対パスを JSON に残さないように、ハッシュで持つ。"""
    folder = lambda p: p and hashlib.sha256(os.path.abspath(p).encode()).hexdigest()[:16]
    options = {"save": args.save, "drive": args.drive, "speed": args.speed,
               "pak": folder(args.pak), "productivity_root": folder(args.productivity_root)}
    if getattr(args, "scene", None) in ("rail", "rail1", "bus", "wide") and (getattr(args, "head", None) or getattr(args, "coach", None)):  # 替えた車両は、rail の場面の結果だけを分ける
        options["head"], options["coach"] = getattr(args, "head", None), getattr(args, "coach", None)
    if getattr(args, "scene", None) == "ship" and getattr(args, "ship", None):  # 替えた旅客船は ship の場面の結果だけを分ける（既定は入れない）
        options["ship"] = args.ship
    if getattr(args, "scene", None) == "air":  # 飛ばす機は、air の場面の結果だけを分ける（ほかの場面の済みの結果を変えない）
        options["plane"] = args.plane
    if getattr(args, "scene", None) == "coach":  # 編成は coach の場面の結果だけを分ける
        options["consist"] = args.consist
        if getattr(args, "catenary", 0):  # 0（既定）は入れない（#699 の済みの結果の --skip-done を変えない）
            options["catenary"] = args.catenary
        if getattr(args, "wide", 0):  # 0（既定）は入れない（済みの結果の --skip-done を変えない）
            options["wide"] = args.wide
    return options


def is_done(path, scene, year, options):
    """--out の JSON が、同じ場面・年・引数の結果としてあるか。"""
    try:
        with open(path, encoding="utf-8") as f:
            result = json.load(f)
    except (OSError, ValueError):
        return False
    return (isinstance(result, dict) and "months" in result
            and (result.get("scene"), result.get("year"), result.get("options")) == (scene, year, options))


def write_result(path, result):
    """一時ファイルに書いてから置き換える（途中で止まっても、欠けた JSON が残らない）。"""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)


def main(argv=None):
    ap = argparse.ArgumentParser()
    launch.add_run_arguments(ap, save=fr.SAVE)
    ap.add_argument("--scene", choices=SCENES, required=True)
    ap.add_argument("--skip-done", action="store_true", help="--out に同じ場面・年・引数の結果があれば、起動せずに終わる")
    ap.add_argument("--year", type=int, default=1930)
    ap.add_argument("--year-timeout", type=int, default=900, help="--year まで早送りする待ちの上限（秒）。1998 年までは約 30 分（1 年約 25 秒）")
    ap.add_argument("--speed", type=int, default=64)
    ap.add_argument("--plane", default="pak256_airliner", help="air の場面で飛ばす機の名前")
    ap.add_argument("--ship", help="ship の場面の旅客船の名前（省くと pak256_ferry。pak256_large_ferry・pak256_liner など。貨物船は替えない。--year は、その船が買える年にする（pak256_liner は 1950 年から）")
    ap.add_argument("--head", help="rail・rail1 の場面の先頭の車両の名前（省くと pak256_railcar）。bus の場面は走らせる 1 台（省くと pak256_bus）。wide の場面は広軌の 1 台（省くと pak256_wide_railcar_2）")
    ap.add_argument("--coach", help="rail の場面でつなぐ客車の名前（省くと pak256_railcar_trailer）")
    ap.add_argument("--consist", default=COACH_CONSIST["names"], help="coach の場面の編成（, で区切る。先頭が機関車か電動車）")
    ap.add_argument("--wide", type=int, default=0, help="coach の場面で 1 なら広軌の線路・駅・車庫で組む（広軌の機関車 + 客車。#733）")
    ap.add_argument("--catenary", type=int, default=0, help="coach の場面で 1 なら線路と車庫に架線を張る（電車・電気機関車。#714）")
    ap.add_argument("--productivity-root", default=ROOT)
    ap.set_defaults(drive="right")
    args = ap.parse_args(argv)
    if args.skip_done and is_done(args.out, args.scene, args.year, run_options(args)):
        print(f"[balance_run] {args.out} に結果があるので飛ばす", flush=True)
        return
    launch.require_env(args)
    prod = productivity(args.productivity_root)
    patch_prepare()
    air_run.PLANE["name"] = args.plane
    SHIP_NAME["name"] = args.ship
    RAIL_NAMES.update(head=args.head, coach=args.coach)
    COACH_CONSIST["names"] = args.consist
    COACH_CONSIST["catenary"] = args.catenary
    COACH_CONSIST["wide"] = args.wide
    with launch.open_game(args, simuconf_extra=["show_names = 0"]) as g:
        if g.sq("return world.use_timeline()") != "true":
            sys.exit("年代設定が有効にならなかった")
        year = int(g.sq("return world.get_time().year"))
        if args.year > year:
            # 年を進める道具（tool_step_year）はスクリプトから呼べないので、何も置く前の地図を早送りする
            g.sq("debug.set_game_speed(1000); return 1")
            end = time.time() + args.year_timeout
            slow = False
            while year < args.year and time.time() < end:
                time.sleep(2)
                if not slow and args.year - year <= 1:  # 目標の年を越えないよう、近づいたら遅くする（1000 だと 1 回の待ちで数年進む）
                    g.sq("debug.set_game_speed(150); return 1")
                    slow = True
                g.check_fatal()
                year = int(g.sq("return world.get_time().year", timeout=60))
            g.sq("debug.set_game_speed(1); return 1")
        if year != args.year:
            sys.exit(f"年が合わない: {year}")
        base = parse_history(g.sq(HISTORY))[2]["maintenance"][0]
        globals()[args.scene](g, prod)
        if args.scene in PASSENGER_SCENES:
            print("[houses]", g.sq(FILL, timeout=120), flush=True)
        consists = {}
        for item in filter(None, g.sq(CONSISTS).split(";")):
            name, vehicles = item.split("|")
            consists[name] = [(v.split(":")[0], int(v.split(":")[1])) for v in vehicles.split(",") if v]
        months, player, loads = measure(g, args.speed)
        print("final:", convoy_stats.show(g), flush=True)
    result = {"options": run_options(args), "scene": args.scene, "year": args.year, "timeline": True, "base_maintenance": base, "consists": consists,
              "months": months, "player": player,
              "load": {k: sum(v) / len(v) for k, v in loads.items()}}
    write_result(args.out, result)
    for name, rows in months.items():
        total = {key: sum(r[key] for r in rows.values()) for key in KEYS}
        print(f"[result] {args.scene} {name} months={len(rows)} {total} load={result['load'][name]:.0f}", flush=True)
    if g.left_over:
        sys.exit(1)


if __name__ == "__main__":
    main()
