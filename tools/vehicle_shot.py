"""走っている車両と飛行機の前後の絵を、直す前と後の pak で撮って左右に並べる（#776）。MIT License。

    python -X utf8 tools/vehicle_shot.py <検証環境> <ポート> --before <pak のフォルダか zip> --after <同> --table <表の .py>
    python -X utf8 tools/vehicle_shot.py <検証環境> <ポート> --after <同> --table <表の .py> --measure

表の .py は VEHICLES（行の並び）を持つ（docs/game-check.md の「走る車両と飛行機を前後で撮る」）。

    VEHICLES = [
        {"name": "steam", "kind": "rail", "vehicle": "pak256_steam_loco", "tail": ["pak256_passenger_coach"]},
        {"name": "bus", "kind": "road", "vehicle": "pak256_bus"},
        {"name": "dc3", "kind": "air", "vehicle": "pak256_airliner_dc3"},
    ]

線路・道路（路面電車・モノレールを含む）は駅の外で一時停止して、手前へ来る向き（e = 画面の右下へ）と奥へ行く向き（w = 左上へ）を撮る。
飛行機は駅（駐機場）に止めて撮る。--night は夜の明るさに固定して撮り、--zoom は拡大を選び（x1・x2 が既定。half・quarter は縮小）、
--variant 名前=pak は後の右に案を足して並べる（何度でも。#1055）。--measure は撮らずに、運んだ数と収入だけを読む。
待っている間、車両の位置が --stall 秒変わらなければ、名前と位置を出して落ちる。
"""
import argparse
import os
import runpy
import shutil
import sys
import tempfile
import time

import convoy_stats
import shot_compare as sc
from game import Game, NIGHT_MAX, TILE_RASTER, ZOOM_RATIOS, add_drive_arguments, game_options, map_brightness

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "vehicle_check"))
import air_run  # noqa: E402

# 種類ごとの既定: (waytype, 道, 駅, 車庫)。行の way・station・depot で替えられる。air の道と駅は air.nut が持つ
KINDS = {
    "rail": ("wt_rail", "pak256_rail", "pak256_train_station", "pak256_rail_depot"),
    "narrow": ("wt_narrowgauge", "pak256_narrow_rail", "pak256_narrow_train_station", "pak256_narrow_rail_depot"),
    "wide": ("wt_maglev", "pak256_wide_rail", "pak256_wide_train_station", "pak256_wide_rail_depot"),
    "road": ("wt_road", "pak256_road_city", "pak256_bus_stop", "pak256_road_depot"),
    "tram": ("wt_tram", "pak256_tram_track", "pak256_tram_stop", "pak256_tram_depot"),
    "monorail": ("wt_monorail", "pak256_monorail_track", "pak256_monorail_station", "pak256_monorail_depot"),
    "air": ("wt_air", None, None, "pak256_hangar"),
}
# 路面電車は道路の上の軌道で撮る（軌道の下に敷く道路）。電車なので架線が要る
STREET = {"tram": "pak256_road_city"}
CATENARY = {"rail": "pak256_rail_catenary", "narrow": "pak256_narrow_catenary", "wide": "pak256_wide_catenary", "tram": "pak256_tram_catenary"}
ROW_KEYS = {"name", "kind", "vehicle", "tail", "way", "station", "depot", "catenary"}
OX, OY, BAND = 100, 100, 12  # 1 行目の線の西の端と、行の間隔（隣の行の車両が写らない広さ）
LENGTH = 20  # 線の長さ。駅は両端の 3 升（撮る所に屋根がかからないように離す）
WEST_STOP, EAST_STOP = 3, 19  # 予定表の升（OX からの数。駅の真ん中）
SHOOT_AT = 10  # この升（OX からの数）を越えた所で止める
PASS_SPAN = 5  # 速い車両は問い合わせの間に数升進むので、越えた後この升数までは撮る（駅にかからない範囲）
DIRECTIONS = (("e", 1), ("w", -1))
ZOOMS = ((3, "x1"), (0, "x2"))
ZOOM_CHOICES = {"x1": 3, "x2": 0, "half": 6, "quarter": 8}  # game.ZOOM_RATIOS の番号
CROP = (900, 560)
LOW_ZOOM = 0  # 2 倍。飛んだ升は画面の下の方に来るので、1 升ぶん下を狙って車両を上へ寄せる（下が状態の帯で切れない）
STALL = 60  # 位置がこの秒数変わらなければ落とす
WAIT_LIMIT = 300  # 動いていても、この秒数で条件が来なければ落とす
POLL = 0.05
MEASURE_SPEED = 16
DEFAULT_SAVE = sc.DEFAULT_SAVE


STARTED = time.monotonic()


def say(text):
    """経過の秒を付けて 1 行出す。"""
    print(f"[vehicle_shot] {time.monotonic() - STARTED:4.0f}s {text}", flush=True)


def load_table(path):
    """表の .py を読み、行（dict。省いた値は既定で埋める）の並びを返す。形が違えば ValueError。"""
    if not os.path.isfile(path):
        raise ValueError(f"表のファイルが無い: {path}")
    rows = runpy.run_path(path).get("VEHICLES")
    if not isinstance(rows, (list, tuple)) or not rows:
        raise ValueError(f"表に VEHICLES（空でない一覧）が無い: {path}")
    out, names = [], set()
    for row in rows:
        if not isinstance(row, dict) or not {"name", "kind", "vehicle"} <= set(row) or set(row) - ROW_KEYS:
            raise ValueError(f"行は name・kind・vehicle を持つ dict（ほかのキーは {', '.join(sorted(ROW_KEYS))}）: {row!r}")
        kind = row["kind"]
        if kind not in KINDS:
            raise ValueError(f"kind は {', '.join(KINDS)}: {kind!r}")
        _, way, station, depot = KINDS[kind]
        full = dict({"tail": [], "way": way, "station": station, "depot": depot, "catenary": True if kind == "tram" else None}, **row)
        if kind == "air" and (full["tail"] or full["catenary"] or full["way"] or full["station"]):
            raise ValueError(f"{row['name']}: air は tail・catenary・way・station を指定できない")
        if full["catenary"] is True:
            full["catenary"] = CATENARY.get(kind, CATENARY["rail"])
        if not isinstance(full["tail"], (list, tuple)):
            raise ValueError(f"{row['name']}: tail は名前の一覧: {full['tail']!r}")
        texts = [full["name"], full["vehicle"], *full["tail"]]
        texts += [full[k] for k in ("way", "station", "depot", "catenary") if full[k]]
        for text in texts:  # Squirrel の文字列とファイル名にそのまま入る
            if not isinstance(text, str) or not sc.NAME_RE.fullmatch(text) or text.startswith("."):
                raise ValueError(f"名前は英数と _ . - だけ: {text!r}")
        if full["name"].lower() in names:
            raise ValueError(f"名前が重なる: {full['name']}")
        names.add(full["name"].lower())
        out.append(full)
    return out


def row_y(k):
    return OY + BAND * k


def build_script(row, y):
    """線路・道路の 1 行ぶんの道・架線・駅・車庫を建てる Squirrel。戻りは "ok" かエラーの文。"""
    catenary = ""
    if row["catenary"]:
        catenary = (f'e = command_x.build_wayobj(pl, coord3d({OX},{y},0), coord3d({OX + LENGTH},{y},0), '
                    f'wayobj_desc_x("{row["catenary"]}")); if (e != null) return "catenary: " + e; ')
    street = ""
    if row["kind"] in STREET:  # 道路が先、軌道は後に重ねる。車庫の升（OX）は軌道だけ
        street = (f'e = command_x(tool_build_way).work(pl, coord3d({OX + 1},{y},0), coord3d({OX + LENGTH},{y},0), '
                  f'"{STREET[row["kind"]]}"); if (e != null) return "road: " + e; ')
    return (
        'local pl = player_x(0); local e = null; '
        + street +
        f'e = command_x(tool_build_way).work(pl, coord3d({OX},{y},0), coord3d({OX + LENGTH},{y},0), "{row["way"]}"); '
        'if (e != null) return "way: " + e; '
        + catenary +
        f'foreach (x0 in [{OX + WEST_STOP - 1}, {OX + EAST_STOP - 1}]) for (local i = 0; i < 3; i++) {{ '
        f'e = command_x(tool_build_station).work(pl, coord3d(x0 + i,{y},0), "{row["station"]}"); if (e != null) return "station: " + e; }} '
        'local dd = null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) '
        f'if (d.get_name() == "{row["depot"]}") dd = d; '
        f'if (dd == null) return "no depot {row["depot"]}"; '
        f'e = command_x.build_depot(pl, coord3d({OX},{y},0), dd); if (e != null) return "depot: " + e; '
        'return "ok"')


def start_script(row, y):
    """車庫で編成を組んで出す Squirrel。戻りは "ok <編成の id>" かエラーの文。"""
    wt = KINDS[row["kind"]][0]
    names = [row["vehicle"], *row["tail"]]
    listed = ", ".join(f'"{n}"' for n in names)
    return (
        f'local pl = player_x(0); local depot = depot_x({OX},{y},0); local cnv = null; '
        f'foreach (name in [{listed}]) {{ local car = null; '
        f'foreach (v in vehicle_desc_x.get_available_vehicles({wt})) if (v.get_name() == name) car = v; '
        'if (car == null) return "no vehicle " + name; '
        'if (depot.append_vehicle(pl, cnv == null ? convoy_x(0) : cnv, car) == false) return "cannot append " + name; '
        'if (cnv == null) { local list = depot.get_convoy_list(); cnv = list[list.len() - 1]; } } '
        f'local e = cnv.change_schedule(pl, schedule_x({wt}, [schedule_entry_x(coord3d({OX + EAST_STOP},{y},0), 0, 0), '
        f'schedule_entry_x(coord3d({OX + WEST_STOP},{y},0), 0, 0)])); '
        'if (typeof e == "string") return "schedule: " + e; '  # 成功は true
        'local id = cnv.id; depot.start_convoy(pl, cnv); return "ok " + id')


def air_head(row, y, wait_full):
    """air.nut の先頭に足す変数。wait_full なら A の駅で満載を待たせて出発させず、車庫からも出さない。"""
    air_run.PLANE["name"] = row["vehicle"]
    return (air_run.head().replace(f"AY <- {air_run.AY};", f"AY <- {y};").replace(f"BY <- {air_run.BY};", f"BY <- {y};")
            + f'HANGAR <- "{row["depot"]}"; HOLD <- true; WAIT_A <- {100 if wait_full else 0};\n')


def build_air(g, row, y, wait_full):
    with open(os.path.join(HERE, "vehicle_check", "air.nut"), encoding="utf-8") as f:
        result = g.sq(air_head(row, y, wait_full) + f.read(), timeout=90)
    if not result.rstrip().endswith("ok"):
        raise RuntimeError(f"{row['name']}: 空港を作れない: {result}")


def start_air(g, row, y):
    return ok_id(row, g.sq(f"local d = depot_x({air_run.AX + 11},{y + 5},0); local c = d.get_convoy_list()[0]; "
                           'local id = c.id; d.start_convoy(player_x(0), c); return "ok " + id'))


def ok_id(row, result):
    words = result.split()
    if len(words) != 2 or words[0] != "ok":
        raise RuntimeError(f"{row['name']}: 車両を出せない: {result}")
    return int(words[1])


def position(g, cid):
    """編成の (x, y, 速さ)。"""
    x, y, speed = g.sq(f"local c = convoy_x({cid}); local p = c.get_pos(); "
                       'return p.x + "," + p.y + "," + c.get_speed()').split(",")
    return int(x), int(y), int(speed)


class Stall:
    """位置が limit 秒変わらなければ RuntimeError。"""

    def __init__(self, label, limit, clock=time.monotonic):
        self.label, self.limit, self.clock = label, limit, clock
        self.pos, self.moved = None, clock()

    def see(self, pos):
        if pos != self.pos:
            self.pos, self.moved = pos, self.clock()
        elif self.clock() - self.moved > self.limit:
            raise RuntimeError(f"{self.label}: {self.limit:g} 秒動かない（位置 {pos[0]},{pos[1]}）")


def wait_for(g, cid, label, done, stall=STALL, limit=WAIT_LIMIT, clock=time.monotonic, sleep=time.sleep):
    """done(前の (x, y, 速さ), 今の (x, y, 速さ)) が真になるまで待ち、その位置を返す。動かなければ落ちる。"""
    watch, end = Stall(label, stall, clock), clock() + limit
    prev = position(g, cid)
    while True:
        cur = position(g, cid)
        if done(prev, cur):
            return cur
        watch.see(cur[:2])
        if clock() > end:
            raise RuntimeError(f"{label}: {limit:g} 秒待っても撮る位置に来ない（位置 {cur[0]},{cur[1]}）")
        g.check_fatal()
        prev = cur
        sleep(POLL)


def passing(y, step, target=OX + SHOOT_AT):
    """向き step（+1 は東、-1 は西）で、target の升を越えたところか（前の問い合わせでは手前にいた）。"""
    return lambda prev, cur: (cur[1] == y and (prev[0] - target) * step < 0
                              and 0 <= (cur[0] - target) * step <= PASS_SPAN)


def parked(y):
    """空港 A の駅（3 升）に止まっているか。"""
    x = air_run.AX + 6
    return lambda prev, cur: cur[1] == y + 5 and abs(cur[0] - x) <= 1 and cur[2] == 0 and prev == cur


def shot_names(row, zooms=ZOOMS):
    views = ["park"] if row["kind"] == "air" else [d for d, _ in DIRECTIONS]
    return [f"{row['name']}_{view}_{label}" for view in views for _, label in zooms]


def capture_zooms(g, folder, prefix, x, y, zooms=ZOOMS):
    """両方の拡大で (x, y) の車両を撮る。{名前: 車両の升の中心が来る画面の座標}。"""
    centers = {}
    for zoom, label in zooms:
        name = f"{prefix}_{label}"
        down = 1 if zoom == LOW_ZOOM else 0  # (+1, +1) は画面の真下の升
        cx, cy = g.capture_at(os.path.join(folder, name + ".png"), x + down, y + down, zoom)
        num, den = ZOOM_RATIOS[zoom]
        centers[name] = (cx, cy - down * (TILE_RASTER * num // den // 2))
    return centers


def shoot_row(g, row, k, folder, stall, zooms=ZOOMS):
    y, centers = row_y(k), {}
    if row["kind"] == "air":
        cid = start_air(g, row, y)
        g.sq("debug.set_game_speed(1); return 1")
        x, py, _ = wait_for(g, cid, f"{row['name']} ({row['vehicle']})", parked(y), stall=stall)
        return capture_zooms(g, folder, f"{row['name']}_park", x, py, zooms)
    cid = ok_id(row, g.sq(start_script(row, y), timeout=60))
    for view, step in DIRECTIONS:
        g.sq("debug.set_game_speed(1); return 1")
        x, py, _ = wait_for(g, cid, f"{row['name']} ({row['vehicle']}) {view}", passing(y, step), stall=stall)
        g.sq("debug.pause(); return 1")
        x, py, _ = position(g, cid)
        say(f"{row['name']} {view} 停止 {x},{py}")
        # 奥へ行く向きは、後ろの車両が画面の下に切れないように 1 升ずらす
        centers.update(capture_zooms(g, folder, f"{row['name']}_{view}", x + (step < 0), py, zooms))
    g.sq("debug.set_game_speed(1); return 1")  # pause() はもう一度呼んでも動き出さない
    return centers


def build_all(g, rows, wait_full):
    for k, row in enumerate(rows):
        if row["kind"] == "air":
            build_air(g, row, row_y(k), wait_full)
        else:
            result = g.sq(build_script(row, row_y(k)), timeout=60)
            if result != "ok":
                raise RuntimeError(f"{row['name']}: 場面を作れない: {result}")


def town_script(rows):
    """駅の脇に街と家を置く Squirrel（公共のプレーヤーで流す）。旅客と郵便が出るようにする。"""
    spots = []  # [街を置く x, y, 家の西の x, 家の北の y]
    for k, row in enumerate(rows):
        y = row_y(k)
        if row["kind"] == "air":
            spots += [[ax + 6, y + 8, ax + 3, y + 6] for ax in (air_run.AX, air_run.BX)]
        else:
            spots += [[OX + s, y + 4, OX + s - 2, y + 1] for s in (WEST_STOP, EAST_STOP)]
    listed = ", ".join(str(s).replace(" ", "") for s in spots)
    return (f'local n = 0; foreach (a in [{listed}]) {{ '
            'local e = command_x(tool_add_city).work(player_x(1), coord3d(a[0], a[1], 0)); if (e != null) return "city: " + e; } '
            'foreach (c in city_list_x()) c.change_size(3000); '
            f'foreach (a in [{listed}]) for (local dx = 0; dx < 5; dx++) for (local dy = 0; dy < 2; dy++) '
            'if (command_x(tool_build_house).work(player_x(1), coord3d(a[2] + dx, a[3] + dy, 0), "00pak256_apartment") == null) n++; '
            'return n > 0 ? "ok " + n : "no house"')


def measure_rows(g, rows, seconds, stall, clock=time.monotonic, sleep=time.sleep):
    """全部の行を出して、運んだ数と収入が 0 でなくなるまで（長くて seconds 秒）走らせる。{名前: (数, 収入)}。"""
    ids = {}
    for k, row in enumerate(rows):
        y = row_y(k)
        ids[row["name"]] = start_air(g, row, y) if row["kind"] == "air" else ok_id(row, g.sq(start_script(row, y), timeout=60))
    watches = {name: Stall(name, stall, clock) for name in ids}
    g.sq(f"debug.set_game_speed({MEASURE_SPEED}); return 1")
    end = clock() + seconds
    while True:
        for name, cid in ids.items():
            watches[name].see(position(g, cid)[:2])
        stats = {c.name: c for c in convoy_stats.convoys(g)}
        totals = {}
        for name, cid in ids.items():
            c = stats[g.sq(f"return convoy_x({cid}).get_name()")]
            totals[name] = (sum(c.goods or (0,)), sum(c.revenue or (0,)), c)
        if all(goods and revenue for goods, revenue, _ in totals.values()) or clock() > end:
            break
        g.check_fatal()
        sleep(2)
    g.sq("debug.set_game_speed(1); return 1")
    for name, (_, _, c) in totals.items():
        print(f"[vehicle_shot] {name}: {convoy_stats.describe(c)}", flush=True)
    return {name: (goods, revenue) for name, (goods, revenue, _) in totals.items()}


def check_night(folder, names):
    """撮った画面が夜の暗さであることを確かめる（固定が効かないと、昼の絵が夜として並ぶ）。"""
    for name in names:
        level = map_brightness(os.path.join(folder, name + ".png"))
        if level > NIGHT_MAX:
            raise RuntimeError(f"{name}: 夜の画面が明るい（明るさ {level:.0f}、上限 {NIGHT_MAX}）。昼夜の固定が効いていない")


def parse_variants(values):
    """--variant の「名前=pak」の並びを [(名前, pak)] にする。形が違えば ValueError。"""
    out = []
    for value in values:
        label, sep, path = value.partition("=")
        if not (label.strip() and sep and path):
            raise ValueError(f"--variant は 名前=pak の形: {value!r}")
        out.append((label.strip(), path))
    return out


def run_side(args, rows, pak_dir, folder, work, zooms=ZOOMS):
    """1 つの pak でゲームを起動し、撮る（か測る）。(結果, ゲームの月) を返す。
    結果は、撮るときは {名前: 中心}、測るときは {名前: (数, 収入)}。"""
    with Game(args.env, args.save, args.port, work=work, pak_dir=pak_dir, port_range=args.port_range,
              client=args.mcp_client, simuconf_extra=[*args.simuconf, "show_names = 0"], night=args.night, **game_options(args)) as g:
        build_all(g, rows, wait_full=not args.measure)
        if args.measure:
            towns = g.sq(town_script(rows), player_nr=1, timeout=120)
            if not towns.startswith("ok "):
                raise RuntimeError(f"街を作れない: {towns}")
        say("場面を作った")
        if args.measure:
            g.settle(20)  # 建設中の絵が終わり、街が育って客が出始めるまで（測る値に入るので、秒を変えない）
            result = measure_rows(g, rows, args.seconds, args.stall)
        else:
            g.wait_built()  # 格納庫と駅の建設中の絵が終わるまで
            result = {}
            for k, row in enumerate(rows):
                say(f"{row['name']} を出す")
                result.update(shoot_row(g, row, k, folder, args.stall, zooms))
                if args.night:
                    check_night(folder, shot_names(row, zooms))
        month = g.month()
        g.check_fatal()
    if g.left_over:
        raise RuntimeError(f"ゲームが残った（作業フォルダ {g.work}）")
    return result, month


def main(argv=None):
    ap = argparse.ArgumentParser(description="走る車両と飛行機を、直す前と後の pak で撮って並べる")
    ap.add_argument("env", help="検証環境")
    ap.add_argument("port", type=int, help="MCP のポート（割り当てられた範囲の中）")
    ap.add_argument("--before", help="直す前の pak（直下に *.pak のあるフォルダか、配布の zip）")
    ap.add_argument("--after", required=True, help="直した後の pak（同）")
    ap.add_argument("--table", required=True, help="車両の表の .py（VEHICLES）")
    ap.add_argument("--variant", action="append", default=[], help="後の右に並べる案の「名前=pak」（何度でも）")
    ap.add_argument("--night", action="store_true", help="夜の明るさに固定して撮る")
    ap.add_argument("--zoom", nargs="+", choices=list(ZOOM_CHOICES), default=["x1", "x2"], help="撮る拡大（既定 x1 x2）")
    ap.add_argument("--measure", action="store_true", help="撮らずに、運んだ数と収入だけを読む（--before は省ける）")
    ap.add_argument("--seconds", type=int, default=300, help="--measure で待つ上限の秒（既定 300）")
    ap.add_argument("--stall", type=float, default=STALL, help=f"位置がこの秒数変わらなければ落ちる（既定 {STALL}）")
    ap.add_argument("--out", help="出力のフォルダ（既定は work/<表のファイル名>/）")
    ap.add_argument("--save", default=DEFAULT_SAVE, help=f"保存データの名前（拡張子なし。既定は {DEFAULT_SAVE}）")
    ap.add_argument("--simuconf", action="append", default=[], help="設定に足す行（何度でも）")
    ap.add_argument("--port-range", help="ポートの範囲を変える「下限-上限」")
    ap.add_argument("--mcp-client", default=os.environ.get("MCP_CLIENT"))
    add_drive_arguments(ap)
    ap.set_defaults(drive="right")
    args = ap.parse_args(argv)
    if not args.before and not args.measure:
        ap.error("撮るときは --before が要る")
    sides = [s for s in sc.SIDES if getattr(args, s)]
    out = os.path.abspath(args.out or os.path.join(ROOT, "work", os.path.splitext(os.path.basename(args.table))[0]))
    extracted = None
    try:
        rows = load_table(args.table)
        variants = parse_variants(args.variant)
        if variants and args.measure:
            raise ValueError("--variant は撮るときだけ")
        zooms = tuple((ZOOM_CHOICES[z], z) for z in args.zoom)
        os.makedirs(out, exist_ok=True)
        shots = [] if args.measure else [(name,) for row in rows for name in shot_names(row, zooms)]
        if shots:
            import PIL.Image  # noqa: F401  Pillow が無ければ、撮り終えた後でなく起動の前に止める
            sc.clean_outputs(out, shots)
        extracted = tempfile.mkdtemp(prefix=sc.EXTRACTED, dir=out)
        paks = {side: sc.resolve_pak(getattr(args, side), os.path.join(extracted, side)) for side in sides}
        labels = dict(sc.LABELS)
        for i, (label, path) in enumerate(variants, 1):
            side = f"variant{i}"
            sides.append(side)
            labels[side] = label
            paks[side] = sc.resolve_pak(path, os.path.join(extracted, side))
        results, months = {}, {}
        for side in sides:
            folder = os.path.join(out, side)
            if shots:
                os.makedirs(folder, exist_ok=True)
            print(f"[vehicle_shot] {labels[side]}: {paks[side]}", flush=True)
            results[side], months[side] = run_side(args, rows, paks[side], folder, os.path.join(out, f"_game_{args.port}"), zooms)
        if shots and len(set(months.values())) != 1:
            print(f"[vehicle_shot] 注意: 並べる画面でゲームの月が違う（{'・'.join(str(months[s]) for s in sides)}）。"
                  "季節で変わる絵は比べられない", file=sys.stderr, flush=True)
        for name, in shots:
            path = os.path.join(out, name + ".png")
            sc.compose(os.path.join(out, "before", name + ".png"), os.path.join(out, "after", name + ".png"),
                       path, name, results["before"][name], CROP,
                       extra=[(labels[s], os.path.join(out, s, name + ".png")) for s in sides if s.startswith("variant")])
            print(f"[vehicle_shot] {path}", flush=True)
        if args.measure:
            empty = [f"{labels[s]}の {n}" for s, r in results.items() for n, (goods, revenue) in r.items()
                     if not (goods and revenue)]
            if empty:
                raise RuntimeError(f"運んだ数か収入が 0 のまま: {', '.join(empty)}")
    except (ImportError, ValueError, RuntimeError, OSError) as e:  # GameFatalError は RuntimeError
        sys.exit(f"[vehicle_shot] {e}")
    finally:
        if extracted:
            shutil.rmtree(extracted, ignore_errors=True)


if __name__ == "__main__":
    main()
