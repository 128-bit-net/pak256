"""物の名前の決まりと、古い名前から新しい名前への表（docs/naming.md）。MIT License。

使い方（先に tools/build.py を流す。名前は build/dat と build/dat_infra の dat から読む）:
    python -X utf8 tools/naming.py            tools/name_renames.tsv を書き直す
    python -X utf8 tools/naming.py --count    種類ごとの数を出す（書かない）
"""
import argparse
import collections
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = os.path.join(ROOT, "tools", "name_renames.tsv")
PREFIX = "pak256_"

# 名前を変えない種類。本体が名前で探すか（地面・GUI・貨物）、compat.tab の読み替えが効かない（街の車・歩行者・踏切）
KEEP_KINDS = {"ground", "misc", "cursor", "menu", "symbol", "good", "citycar", "pedestrian", "crossing"}
# 道の種類 → 系統。車両の水と空は、乗り物の系統
SYSTEM = {"track": "rail", "narrowgauge_track": "narrow", "maglev_track": "wide", "monorail_track": "monorail",
          "road": "road", "tram_track": "tram", "power": "power"}
VEHICLE_SYSTEM = {"water": "ship", "air": "air"}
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
    # 同じ物の呼び方をそろえる
    "road_choose": "road_choosesignal",
    "powerline": "power_line",
    "monorail_station": "monorail_train_station",
    "monorail_station_elev": "monorail_train_station_elev",
    "monorail": "monorail_emu",
    "horse_mail": "road_horse_mail",
    "post_truck": "road_mail_van_1957",
    "post_truck_2": "road_mail_van_1995",
    "city_tram": "tram_city_car",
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
    "bus": "road_bus_1947",
    "bus_1930": "road_bus_1920",
    **{f"{g}_truck": f"road_{g}_truck_1947" for g in ("coal", "furniture", "log", "steel", "mail")},
    **{f"{g}_truck_1930": f"road_{g}_truck_1920" for g in ("coal", "furniture", "log", "steel", "mail")},
    **{f"{g}_truck_2": f"road_{g}_truck_1960" for g in ("coal", "furniture", "log")},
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


def read_objects(bases=("build/dat", "build/dat_infra")):
    """dat の物を {キー: 値} の一覧で返す。"""
    found = []
    for base in bases:
        paths = sorted(glob.glob(os.path.join(ROOT, base, "**", "*.dat"), recursive=True))
        for path in paths:
            current = {}
            with open(path, encoding="utf-8-sig", errors="replace") as f:
                lines = f.read().splitlines()
            for line in lines + ["---"]:
                if line.startswith("-"):
                    if current.get("obj"):
                        found.append(current)
                    current = {}
                elif not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    current[key.strip().lower()] = value.strip()
    if not found:
        sys.exit("[naming] dat が無い（先に tools/build.py を流す）")
    return found


def system_of(obj):
    """物の系統の候補（名前の pak256_ の次に来る語）。系統を付けない物は空。"""
    kind = obj["obj"].lower()
    waytype = obj.get("waytype", "").lower()
    if kind == "building" and obj.get("type", "").lower() in ("habour", "dock"):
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--count", action="store_true", help="数を出すだけで表を書かない")
    args = ap.parse_args(argv)
    objects = read_objects()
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
        with open(TABLE, "w", encoding="utf-8", newline="\n") as f:
            f.write("# 種類\t古い名前\t新しい名前（tools/naming.py が書く。手で直さない）\n")
            f.writelines(f"{kind}\t{old}\t{new}\n" for kind, old, new in changed)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
