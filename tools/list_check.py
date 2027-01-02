"""ゲームの MCP の list_addons で、メニューに出るか・値・年ごとの空白を dat と照らす（docs/game-check.md の「ゲームの中の一覧を照らす」）。MIT License。

dat は、このリポジトリの objects/ と infra/ の元（表は dat にして読む。組まなくてよい）。ゲームに入れた pak が、この元から組んだ物であること。

    python -X utf8 tools/list_check.py --env <検証環境> --port <ポート>          # build/pak/ を照らす（--pak でフォルダを指せる）

ゲームは 2 回起動する。1 回目は年代設定の無い地図で全部の物の名前と値を照らし、2 回目は年代設定を有効にして、年ごとの買える物を照らす。
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import datgen  # noqa: E402
import game  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAVE = "flat_1024_left_3"  # 年代設定が無効の地図
KINDS = ("vehicle", "way", "wayobj", "sign", "bridge", "tunnel", "station", "depot")
YEARS = (1900, 1950, 2000, 2050)  # ゲームで照らす年。空白の表の全部の年は、dat だけから test_list_check.py が見る
OBJ_KINDS = {"vehicle": "vehicle", "way": "way", "way-object": "wayobj", "roadsign": "sign", "bridge": "bridge", "tunnel": "tunnel"}
STATION_TYPES = ("stop", "extension", "dock", "habour")
FIRST_INTRO, NEVER = (1900, 1), (2999, 1)  # intro_year・retire_year の無い物（makeobj の既定）

# dat にあるのに一覧に載らなくてよい物（名前 → 理由）。どれも icon が無く、本体の道具の並びに自動では出ない
_RIVER = "川。地図を作るときに敷かれ、プレイヤーは建てない（icon と cursor が無い）"
NOT_LISTED = {
    "pak256_river_10": _RIVER,
    "pak256_river_20": _RIVER,
    "pak256_river_30": _RIVER,
    "pak256_power_conduits": "地下の送電線の中の道。送電線のトンネルの道具が置く（icon が空）",
    "pak256_seawall_paving": "駅前広場の舗装と同じ見た目なので、並びから消した（#1470。前の版で置いた物のために残す）",
    # 大型の空港の物は icon が無く、大型の欄の行（config/menuconf.tab の toolbar[14]）で出す（#1780）
    **{name: "大型の空港の欄の行だけで出す（#1780）" for name in (
        "pak256_runway_large", "pak256_runway_large_crossing", "pak256_runway_shoulder_ns_w", "pak256_runway_shoulder_ns_e",
        "pak256_runway_shoulder_ew_n", "pak256_runway_shoulder_ew_s", "pak256_runway_shoulder_corner", "pak256_taxiway_large",
        "pak256_taxiway_shoulder_nw", "pak256_taxiway_shoulder_se", "pak256_taxiway_shoulder_outer_nw",
        "pak256_taxiway_shoulder_outer_se", "pak256_airport_large", "pak256_airport_large_busy", "pak256_hangar_3x3",
        "pak256_approach_lights", "pak256_runway_overrun")},
}
# 一覧の値が dat と違ってよい物（(名前, 値の名前) → 理由）
DIFFERENCES = {}

# 年ごとの空白の表: (種類, 道) → 1900 年より後に始まる物の、買える物が 1 つも無い期間の終わりの年と理由。ここに無い組は、
# 1900 年からどの年にも買える物がある（test_list_check.py が dat からこの表を作り直して照らす）
_EARLY = "この道の車両が 1930 年から（docs/records/2026-12-31_infra-intro-years.md）"
_ROAD = "道路の高架・トンネルは 1930 年から（同じ記録）"
YEAR_GAPS = {
    **{(kind, "monorail_track"): (1930, _EARLY) for kind in ("way", "bridge", "tunnel", "depot", "stop", "vehicle")},
    **{(f"signal:{flags}", "monorail_track"): (1930, _EARLY)
       for flags in ("is_signal", "is_signal+free_route", "is_presignal", "is_prioritysignal", "is_longblocksignal")},
    ("wayobj", "track"): (1930, "電気の動力車が 1930 年から（同じ記録）"),
    ("wayobj", "narrowgauge_track"): (1930, "電気の動力車が 1930 年から（同じ記録）"),
    ("wayobj", "maglev_track"): (1930, "広軌は電化しないので、電気の動力車は無い（docs/vehicle-eras.md の 0 章）"),
    ("tunnel", "road"): (1930, _ROAD),
    ("tunnel", "power"): (1920, "地下の送電線は 1920 年から（同じ記録）"),
}
SIGNAL_FLAGS = ("is_signal", "is_presignal", "is_prioritysignal", "is_longblocksignal", "free_route")

# 一覧の値の名前 → dat のキー（種類ごと）
NUMBERS = {
    "vehicle": {"cost": "cost", "maintenance": "fixed_cost", "running_cost": "runningcost", "topspeed_kmh": "speed"},
    "way": {"cost": "cost", "maintenance": "maintenance", "topspeed_kmh": "topspeed"},
    "wayobj": {"cost": "cost", "maintenance": "maintenance", "topspeed_kmh": "topspeed"},
    "sign": {"cost": "cost", "maintenance": "maintenance"},
    "bridge": {"cost": "cost", "maintenance": "maintenance", "topspeed_kmh": "topspeed"},
    "tunnel": {"cost": "cost", "maintenance": "maintenance", "topspeed_kmh": "topspeed"},
    "station": {"cost": "cost", "maintenance": "maintenance"},
    "depot": {"cost": "cost", "maintenance": "maintenance"},
}


# dat の waytype → 一覧の waytype（同じ名前の物はそのまま）
WAYTYPES = {"tram_track": "tram", "monorail_track": "monorail", "maglev_track": "maglev",
            "narrowgauge_track": "narrowgauge", "power": "powerline"}


def listed_waytype(kind, obj):
    """一覧に出る道の種類。本体は、路面の架線と標識・信号を線路の物として持ち、system_type=7 の線路を路面の道にする。"""
    way = obj["waytype"].lower()
    if kind in ("wayobj", "sign") and way == "tram_track":
        return "track"
    if kind == "way" and way == "track" and obj.get("system_type") == "7":
        return "tram"
    return WAYTYPES.get(way, way)


def parse_dat(text):
    """dat の文を、物ごとの {キー: 値} の並びにする（キーは小文字）。物は '-' の行で分かれる。"""
    out, obj = [], {}
    for line in text.splitlines() + ["-"]:
        line = line.strip()
        if line.startswith("-"):
            if "obj" in obj:
                out.append(obj)
            obj = {}
        elif line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            obj[key.strip().lower()] = value.strip()
    return out


def source_objects(root=ROOT):
    """objects/ と infra/ の物を全部読む。"""
    out = []
    for base in (os.path.join(root, "objects"), os.path.join(root, "infra")):
        for folder in build.object_dirs(base):
            for name in sorted(os.listdir(folder)):
                path, low = os.path.join(folder, name), name.lower()
                if low.endswith(".yaml"):
                    out += parse_dat(datgen.yaml_to_dat(path))
                elif low.endswith(".dat"):
                    with open(path, encoding="utf-8") as f:
                        out += parse_dat(f.read())
    return out


def kind_of(obj):
    """list_addons のどの種類に載る物か。載らない種類（街の建物・踏切・木など）は None。"""
    if obj["obj"] == "building":
        building = obj.get("type", "").lower()
        return "depot" if building == "depot" else "station" if building in STATION_TYPES else None
    return OBJ_KINDS.get(obj["obj"].lower())


def listed_objects(objects):
    """list_addons に載るはずの物を {(種類, 名前): dat} にする。"""
    return {(kind_of(o), o["name"]): o for o in objects if kind_of(o)}


def date(obj, key, default):
    year = obj.get(f"{key}_year")
    return (int(year), int(obj.get(f"{key}_month", 1))) if year else default


def year_month(text):
    year, month = text.split("-")
    return int(year), int(month)


def expected(kind, obj, ticks_per_month):
    """dat から、一覧の値を作る。dat に無いキーの値は比べない。標識・信号の値段は 100 倍、維持費は月の長さで換算した値で出る。"""
    values = {"intro": date(obj, "intro", FIRST_INTRO), "retire": date(obj, "retire", NEVER)}
    if obj.get("waytype"):
        values["waytype"] = listed_waytype(kind, obj)
    if kind in ("station", "depot"):
        # 停留所の値段・維持費は level で決まる。makeobj は type=dock（平らな岸の港）だけ level を 1 小さく書く
        values["level"] = int(obj.get("level", 1)) - (obj.get("type", "").lower() == "dock")
    if kind == "vehicle":
        values["maintenance"] = 0  # fixed_cost が無いときの makeobj の既定
    for listed, key in NUMBERS[kind].items():
        if key in obj:
            number = int(obj[key])
            if kind == "sign" and listed == "cost":
                number *= 100
            if listed == "maintenance":
                number = number * ticks_per_month // (1 << 18)
            values[listed] = number
    return values


def compare(kind, lists, objects, ticks_per_month):
    """種類 kind の一覧（名前 → 項目）と dat を照らして、違いの行を返す。"""
    problems = []
    want = {name: obj for (k, name), obj in objects.items() if k == kind}
    for name, obj in sorted(want.items()):
        if name not in lists:
            if name not in NOT_LISTED:
                problems.append(f"{kind} {name}: 一覧に載らない（メニューに出ない。icon・cursor を見る）")
            continue
        for key, value in expected(kind, obj, ticks_per_month).items():
            got = lists[name][key]
            if key in ("intro", "retire"):
                got = year_month(got)
            if got != value and (name, key) not in DIFFERENCES:
                problems.append(f"{kind} {name}: {key} が違う（dat から {value}、ゲーム {got}）")
    problems += [f"{kind} {name}: 除く一覧（NOT_LISTED）にあるのに一覧に載る" for name in sorted(set(lists) & set(NOT_LISTED))]
    problems += [f"{kind} {name}: dat に無いのに一覧に載る" for name in sorted(set(lists) - set(want))]
    return problems


def available(obj, year, month=1):
    now = (year, month)
    return date(obj, "intro", FIRST_INTRO) <= now < date(obj, "retire", NEVER)


def group(kind, obj):
    """空白の表の (種類, 道)。表で見ない物は None。"""
    way = obj.get("waytype", "")
    if kind == "station":
        building = obj.get("type", "").lower()
        if building == "extension":  # 付属の建物は無くても停留所が使える
            return None
        return (building, way or "water") if building != "stop" else ("stop", way)
    if kind == "sign":
        flags = "+".join(f for f in SIGNAL_FLAGS if obj.get(f) == "1")
        return (f"signal:{flags}", way) if flags else None
    return kind, way


def year_gaps(objects):
    """(種類, 道) ごとの、1900 年から後で買える物が 1 つも無い期間 [(始まりの年月, 終わりの年月)]。終わりが無ければ NEVER。"""
    groups = {}
    for (kind, name), obj in objects.items():
        key = group(kind, obj)
        if key and name not in NOT_LISTED:
            groups.setdefault(key, []).append((date(obj, "intro", FIRST_INTRO), date(obj, "retire", NEVER)))
    result = {}
    for key, spans in groups.items():
        points = sorted({FIRST_INTRO} | {p for span in spans for p in span if FIRST_INTRO < p < NEVER})
        gaps = []
        for start, end in zip(points, points[1:] + [NEVER]):
            if not any(intro <= start < retire for intro, retire in spans):
                if gaps and gaps[-1][1] == start:
                    gaps[-1] = (gaps[-1][0], end)
                else:
                    gaps.append((start, end))
        result[key] = gaps
    return result


def read_lists(g, kinds=KINDS):
    """一覧を {種類: {名前: 項目}} にする。"""
    return {kind: {a["name"]: a for a in g.call_tool("list_addons", {"type": kind})["addons"]} for kind in kinds}


def check_all(g, objects):
    """年代設定の無い地図で、全部の物の名前と値を照らす。"""
    ticks = int(g.sq("return world.get_time().ticks_per_month"))
    result = {kind: g.call_tool("list_addons", {"type": kind}) for kind in KINDS}
    if any(r["use_timeline"] for r in result.values()):
        raise RuntimeError("年代設定が有効な地図では、全部の物を照らせない")
    print("[list_check] 一覧の数: " + "、".join(f"{k} {r['count']}" for k, r in result.items()), flush=True)
    return [p for kind, r in result.items()
            for p in compare(kind, {a["name"]: a for a in r["addons"]}, objects, ticks)]


def check_years(g, objects, years=YEARS):
    """年代設定のある地図（Game(start_year=years[0], step_year=True)）で、年ごとに買える物の名前を照らす。"""
    problems = []
    for year in years:
        g.step_years(year - int(g.sq("return world.get_time().year")))
        month = int(g.sq("return world.get_time().month")) + 1
        lists = read_lists(g)
        for kind in KINDS:
            want = {name for (k, name), obj in objects.items() if k == kind and available(obj, year, month)
                    and name not in NOT_LISTED}
            got = set(lists[kind])
            problems += [f"{year} 年の {kind}: 買えるはずの {n} が無い" for n in sorted(want - got)]
            problems += [f"{year} 年の {kind}: 買えないはずの {n} が載る" for n in sorted(got - want)]
    return problems


def closed(g):
    if g.left_over:
        raise RuntimeError("ゲームのプロセスが残った")


def run(env, port, objects=None, **options):
    """ゲームを 2 回起動して照らし、違いの行を返す。options は game.Game に渡す。"""
    objects = listed_objects(source_objects()) if objects is None else objects
    with game.Game(env, SAVE, port, **options) as g:
        problems = check_all(g, objects)
    closed(g)
    with game.Game(env, SAVE, port, start_year=YEARS[0], step_year=True, **options) as g:
        problems += check_years(g, objects)
    closed(g)
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description="ゲームの中の一覧（list_addons）を dat と照らす")
    ap.add_argument("--env", default=os.environ.get("PAK256_GAME_ENV"), help="本体の検証環境（PAK256_GAME_ENV でも）")
    ap.add_argument("--port", type=int, required=True, help="MCP のポート")
    game.add_pak_argument(ap)
    args = ap.parse_args(argv)
    if not args.env:
        sys.exit("[list_check] --env か PAK256_GAME_ENV で検証環境を渡す")
    problems = run(args.env, args.port, pak_dir=args.pak)
    for p in problems:
        print(f"[list_check] {p}")
    print(f"[list_check] {'問題 ' + str(len(problems)) + ' 件' if problems else '問題なし'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
