"""物の名前の決まりと、古い名前から新しい名前への表（docs/naming.md）。MIT License。

名前は objects/ と infra/ の表（.yaml）と dat から読む（組まなくてよい）。

使い方:
    python -X utf8 tools/naming.py            tools/name_renames.tsv を書き直す（名前を付け替える前だけ）
    python -X utf8 tools/naming.py --count    種類ごとの数を出す（書かない）
    python -X utf8 tools/naming.py --check    新しく足した物の名前が決まりに合うかを見る（書かない）
"""
import argparse
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import datgen  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = os.path.join(ROOT, "tools", "name_renames.tsv")
RELEASED = os.path.join(ROOT, "tools", "released_objects.json")
PREFIX = "pak256_"

# 名前を変えない種類。本体が名前で探すか（地面・GUI・貨物）、compat.tab の読み替えが効かない（街の車・歩行者・踏切）
KEEP_KINDS = {"ground", "misc", "cursor", "menu", "symbol", "good", "citycar", "pedestrian", "crossing"}
# 道の種類 → 系統。車両の水と空は、乗り物の系統
SYSTEM = {"electrified_track": "rail", "schiene_tram": "tram", "track": "rail", "narrowgauge_track": "narrow", "maglev_track": "wide", "monorail_track": "monorail",
          "road": "road", "tram_track": "tram", "power": "power"}
VEHICLE_SYSTEM = {"water": "ship", "air": "air"}
# 名前を変えない種類のうち、新しく足す物も頭をそろえる種類
KEEP_PREFIX = {"citycar": "citycar_", "pedestrian": "pedestrian_", "crossing": "crossing_"}
WATER_SYSTEMS = ("canal", "river", "port")
AIR_SYSTEMS = ("airport", "airfield")

# 決まりの前置きだけでは直らない物（世代・呼び方・大型の空港）。古い名前 → 新しい名前（どちらも pak256_ を除く）
OVERRIDES = {
    # 大型の空港（系統 airport_large を前に）
    "airport_large": "airport_large_stop",
    "airport_large_busy": "airport_large_stop_busy",
    "runway_large": "airport_large_runway",
    "runway_large_crossing": "airport_large_runway_crossing",
    "runway_shoulder_corner": "airport_large_runway_shoulder_corner",
    "runway_shoulder_ew_n": "airport_large_runway_shoulder_ew_n",
    "runway_shoulder_ew_s": "airport_large_runway_shoulder_ew_s",
    "runway_shoulder_ns_e": "airport_large_runway_shoulder_ns_e",
    "runway_shoulder_ns_w": "airport_large_runway_shoulder_ns_w",
    "taxiway_large": "airport_large_taxiway",
    "taxiway_shoulder_nw": "airport_large_taxiway_shoulder_nw",
    "taxiway_shoulder_se": "airport_large_taxiway_shoulder_se",
    "taxiway_shoulder_outer_nw": "airport_large_taxiway_shoulder_outer_nw",
    "taxiway_shoulder_outer_se": "airport_large_taxiway_shoulder_outer_se",
    "hangar_3x3": "airport_large_hangar",
    "hangar_3x3_bay": "airport_large_hangar_bay",
    # ふつうの空港
    "airport": "airport_stop",
    "airport_no_tower": "airport_stop_no_tower",
    "heliport_single": "airport_heliport",
    "taxiway_grass": "airfield_taxiway",
    # 同じ物の呼び方をそろえる（モノレールの車両は下の「次の世代の案がある物」）
    "road_choose": "road_choosesignal",
    "powerline": "power_line",
    "monorail_station": "monorail_train_station",
    "monorail_station_elev": "monorail_train_station_elev",
    "horse_mail": "road_horse_mail",
    "post_truck": "road_mail_van_1957",
    "post_truck_2": "road_mail_van_1995",
    "lowfloor_tram_front": "tram_lowfloor_front",
    "lowfloor_tram_middle": "tram_lowfloor_middle",
    "lowfloor_tram_rear": "tram_lowfloor_rear",
    "cargo_ship": "ship_cargo",
    "mail_ship": "ship_mail",
    "large_ferry": "ship_ferry_large",
    "large_berth": "port_berth_large",
    "large_berth_busy": "port_berth_large_busy",
    "large_jetty": "port_jetty_large",
    # 世代は登場年（dat の intro_year）
    "tram": "tram_car_1930",
    "tram_1900": "tram_car_1900",
    "city_tram": "tram_car_1955",
    # 年代表（docs/vehicle-eras.md の 3 章）に、同じ部品名の次の世代の案がある物も年を付ける
    "oil_truck": "road_oil_truck_1921",
    "narrow_diesel_loco": "narrow_diesel_loco_1930",
    "narrow_railcar": "narrow_railcar_1930",
    "monorail": "monorail_emu_1930",
    "monorail_cargo_motor": "monorail_cargo_motor_1930",
    "bus": "road_bus_1947",
    "bus_1930": "road_bus_1920",
    **{f"{g}_truck": f"road_{g}_truck_1947" for g in ("coal", "furniture", "log", "steel", "mail")},
    **{f"{g}_truck_1930": f"road_{g}_truck_1920" for g in ("coal", "furniture", "log", "steel", "mail")},
    **{f"{g}_truck_2": f"road_{g}_truck_1960" for g in ("coal", "furniture", "log")},
    **{f"{g}_truck_3": f"road_{g}_truck_1995" for g in ("coal", "furniture", "log")},
    "steam_loco": "rail_steam_loco_1930",
    "steam_loco_1900": "rail_steam_loco_1900",
    "diesel_loco": "rail_diesel_loco_1930",
    "diesel_loco_2": "rail_diesel_loco_1960",
    "electric_loco": "rail_electric_loco_1930",
    "electric_loco_2": "rail_electric_loco_1956",
    "emu": "rail_emu_1950",
    "emu_2": "rail_emu_1971",
    "emu_trailer": "rail_emu_trailer_1950",
    "emu_trailer_2": "rail_emu_trailer_1971",
    "railcar": "rail_railcar_1930",
    "railcar_2": "rail_railcar_1953",
    "railcar_trailer": "rail_railcar_trailer_1930",
    "railcar_trailer_2": "rail_railcar_trailer_1953",
    "passenger_coach": "rail_passenger_coach_1900",
    "passenger_coach_2": "rail_passenger_coach_1951",
    "wide_diesel_loco": "wide_diesel_loco_1930",
    "wide_diesel_loco_2": "wide_diesel_loco_1960",
    "wide_railcar": "wide_railcar_1930",
    "wide_railcar_2": "wide_railcar_1953",
    "wide_steam_loco_1900": "wide_steam_loco",
    "wide_rail_depot": "wide_rail_depot_1930",
    "station_stairs": "rail_station_stairs_1950",
    "station_stairs_old": "rail_station_stairs_1900",
    **{f"airliner{s}": f"air_airliner_{y}" for s, y in (
        ("", 1930), ("_dc3", 1935), ("_constellation", 1942), ("_prop", 1947), ("_comet", 1952), ("_jet", 1958),
        ("_727", 1966), ("_dc10", 1971), ("_a300", 1975), ("_md90", 1993), ("_large", 1998), ("_a350", 2018))},
    "builders_yard": "builders_yard_1960",
    "builders_yard_1880": "builders_yard_1856",
    "food_store": "food_store_1960",
    "food_store_1900": "food_store_1870",
    "furniture_store": "furniture_store_1940",
    "furniture_store_1900": "furniture_store_1836",
    "gas_station": "gas_station_1970",
    "gas_station_1930": "gas_station_1921",
}


def parse_dat(text):
    """dat の中身の物を {キー: 値} の一覧で返す。"""
    found, current = [], {}
    for line in text.splitlines() + ["---"]:
        if line.startswith("-"):
            if current.get("obj"):
                found.append(current)
            current = {}
        elif not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            current[key.strip().lower()] = value.strip()
    return found


def read_objects():
    """objects/ と infra/ の表と dat の物を返す。"""
    found = []
    for folder in build.object_dirs() + build.object_dirs(build.INFRA):
        for name in sorted(os.listdir(folder)):
            path = os.path.join(folder, name)
            if name.lower().endswith(".yaml"):
                found += parse_dat(datgen.yaml_to_dat(path))
            elif name.lower().endswith(".dat"):
                with open(path, encoding="utf-8-sig", errors="replace") as f:
                    found += parse_dat(f.read())
    return found


def system_of(obj):
    """物の系統の候補（名前の pak256_ の次に来る語）。系統を付けない物は空。"""
    kind = obj["obj"].lower()
    waytype = obj.get("waytype", "").lower()
    if kind == "building" and obj.get("type", "").lower() in ("habour", "harbour", "dock"):
        return ("port", "canal")
    if kind == "vehicle" and waytype in VEHICLE_SYSTEM:
        return (VEHICLE_SYSTEM[waytype],)
    if waytype == "water":
        # 既定（前置きが無いとき）は先頭。道・橋・車庫は canal、建物は港
        return ("port",) + WATER_SYSTEMS if kind == "building" else WATER_SYSTEMS
    if waytype == "air":
        return AIR_SYSTEMS
    if waytype in SYSTEM:
        return (SYSTEM[waytype],)
    return ()


def new_name(obj):
    """今の名前から、決まりに合う名前を返す（変えないときは今の名前）。"""
    name = obj.get("name", "")
    if obj["obj"].lower() in KEEP_KINDS or not name.startswith(PREFIX):
        return name
    rest = name[len(PREFIX):]
    if rest in OVERRIDES:
        return PREFIX + OVERRIDES[rest]
    systems = system_of(obj)
    if systems and not any(rest == s or rest.startswith(s + "_") for s in systems):
        return f"{PREFIX}{systems[0]}_{rest}"
    return name


def renames(objects):
    """[(種類, 古い名前, 新しい名前)] を返す。"""
    return sorted({(o["obj"].lower(), o["name"], new_name(o)) for o in objects if o.get("name") and new_name(o) != o["name"]})


def compat_old_names():
    with open(os.path.join(ROOT, "compat.tab"), encoding="utf-8-sig") as f:
        lines = [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]
    return set(lines[0::2])


def collisions(objects):
    """新しい名前どうし・今の名前・compat.tab の古い名前との重なりを文の一覧で返す。"""
    out = []
    after = collections.Counter((o["obj"].lower(), new_name(o)) for o in objects if o.get("name"))
    before = collections.Counter((o["obj"].lower(), o["name"]) for o in objects if o.get("name"))
    for key, count in sorted(after.items()):
        if count > max(1, before[key]):
            out.append(f"{key[0]} {key[1]}: 同じ名前になる物が {count} 個")
    changed = renames(objects)
    olds = {old for _, old, _ in changed} | compat_old_names()
    for kind, old, new in changed:
        if new in olds:
            out.append(f"{kind} {old} → {new}: 新しい名前が、古い名前か compat.tab の古い名前と同じ")
    return out


def read_table(path=TABLE):
    """tools/name_renames.tsv を [(種類, 古い名前, 新しい名前)] で返す。"""
    with open(path, encoding="utf-8") as f:
        return [tuple(line.rstrip("\n").split("\t")) for line in f if line.strip() and not line.startswith("#")]


def released_names():
    """公開した版の (種類, 名前)。"""
    with open(RELEASED, encoding="utf-8") as f:
        return {tuple(key.split(" ", 1)) for key in json.load(f)["objects"]}


def known_names():
    """決まりを当てない (種類, 名前)。公開した版の物と、表の古い名前・新しい名前。"""
    known = released_names()
    for kind, old, new in read_table():
        known |= {(kind, old), (kind, new)}
    return known


def refusal(objects, changed, table, released):
    """表を書き直してはいけないときに理由を返す。書いてよければ空。"""
    names = {(o["obj"].lower(), o.get("name")) for o in objects}
    if not changed or any((kind, new) in names and (kind, old) not in names for kind, old, new in table):
        return "付け替えた後は表を書き直さない"
    listed = {(kind, old) for kind, old, _ in table}
    strangers = [f"{kind} {old}" for kind, old, _ in changed
                 if (kind, old) not in listed and (kind, old) not in released and old[len(PREFIX):] not in OVERRIDES]
    if strangers:
        return "新しく足した物は決まりの名前で足す（表には足さない）: " + "、".join(strangers)
    return ""


def violations(objects, known):
    """known に無い（新しく足した）物のうち、決まりに合わない名前を文の一覧で返す。"""
    out = []
    for obj in objects:
        kind, name = obj["obj"].lower(), obj.get("name", "")
        if not name or (kind, name) in known:
            continue
        if kind in KEEP_KINDS:
            head = KEEP_PREFIX.get(kind)
            if head and not name.startswith(PREFIX + head):
                out.append(f"{kind} {name}: 名前は {PREFIX}{head} で始める")
            continue
        if not name.startswith(PREFIX):
            out.append(f"{kind} {name}: 名前は {PREFIX} で始める")
            continue
        wanted = new_name(obj)
        if wanted != name:
            out.append(f"{kind} {name}: 系統が前に無い（例: {wanted}）")
        if kind in ("vehicle", "factory") and re.search(r"_\d{1,3}(?=_|$)", name[len(PREFIX):]):
            out.append(f"{kind} {name}: 世代は番号でなく登場年で付ける")
        for year in re.findall(r"_(\d{4})(?=_|$)", name):
            if year != obj.get("intro_year"):
                out.append(f"{kind} {name}: 名前の年が intro_year={obj.get('intro_year')} と違う")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--count", action="store_true", help="数を出すだけで表を書かない")
    mode.add_argument("--check", action="store_true", help="新しく足した物の名前を見る")
    args = ap.parse_args(argv)
    objects = read_objects()
    if args.check:
        problems = violations(objects, known_names())
        for p in problems:
            print("[naming]", p)
        print(f"[naming] 決まりに合わない名前は {len(problems)} 件（docs/naming.md）")
        return 1 if problems else 0
    changed = renames(objects)
    total = collections.Counter(kind for kind, _ in {(o["obj"].lower(), o["name"]) for o in objects if o.get("name")})
    moved = collections.Counter(kind for kind, _, _ in changed)
    for kind in sorted(total):
        print(f"{kind}: {moved[kind]}/{total[kind]}")
    print(f"合計: {len(changed)}/{sum(total.values())}")
    problems = collisions(objects)
    for p in problems:
        print("重なり:", p)
    names = {o.get("name") for o in objects}
    for old in sorted(OVERRIDES):
        if PREFIX + old not in names:
            print("表の行に当たる物が無い:", old)
    if not args.count:
        reason = refusal(objects, changed, read_table() if os.path.exists(TABLE) else [], released_names())
        if reason:
            sys.exit(f"[naming] 表を書かない。{reason}")
        with open(TABLE, "w", encoding="utf-8", newline="\n") as f:
            f.write("# 種類\t古い名前\t新しい名前（tools/naming.py が書く。手で直さない）\n")
            f.writelines(f"{kind}\t{old}\t{new}\n" for kind, old, new in changed)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
