"""車両の登場と引退の検査（docs/vehicle-eras.md の 2.3）。objects/vehicle/ の表を全部読む。車両を足しても、ここには書き足さない。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"

役の分け方:
- 道路・船・路面電車・モノレール: waytype と積む物（freight）。
- 線路・狭軌・広軌: 上に加えて、描くスクリプトの表の role（機関車・気動車・客車・電車など）。
- 飛行機: 描くスクリプトの表の line（狭胴機 narrow・広胴機 wide・回転翼機 rotor・飛行船 airship・気球 balloon）。
表があるのに描くスクリプトの表に無い車両と、役の決まらない車両は落とす。
"""
import copy
import glob
import os
import sys
import unittest

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vehicle_testlib import VEHICLE_DIR, load_module  # noqa: E402
import lstar  # noqa: E402

YEARS = range(1930, 2051)
NO_RETIRE = 3000
RAIL_LIKE = ("track", "narrowgauge_track", "maglev_track")
RAIL_ROLES = ("railcar", "railcar_trailer", "loco", "mailvan", "coach", "wagon", "emu", "emu_trailer",
              "express_lead", "express_middle", "express_tail",  # 高速の電車（#1089。並びの決まった編成）
              "super_lead", "super_middle", "super_tail")  # 超高速の電車（#1522）
WAYTYPES = RAIL_LIKE + ("road", "water", "tram_track", "monorail_track", "air")
# 引退年が後継の 5〜10 年後の決まりに合わない車両（docs/vehicle-eras.md の 2.3 の 2）。値は引退年
NO_SUCCESSOR = {
    "pak256_railcar_2": 1985,  # 収支の上限。役は電車と機関車 + 客車が受ける（#751）
    "pak256_railcar_trailer_2": 1985,  # 同上
    "pak256_wide_railcar_2": 1985,  # 収支の上限。役は機関車 2 形 + 客車が受ける（#733）
    "pak256_horse_omnibus": 1920,  # 後継のバスと同じ年に引退する。重ねると基準の速さが上がって赤字になる（#1446）
    "pak256_horse_goods_wagon": 1920,  # 同じ理由（家具の運賃は速さで変わる。#1456）
    "pak256_horse_mail": 1920,  # 同じ理由（郵便の運賃。#1456）
    "pak256_narrow_steam_loco": 1950,  # 次の蒸気機関車は無い。役はディーゼル機関車 + 客車が受ける（#1742）
}
# 今の車両の後継に数えない車両（置き換えずに並ぶ物。今の車両の引退年は変えない。#1089）
ALONGSIDE = {"pak256_lowfloor_tram_front", "pak256_lowfloor_tram_middle", "pak256_lowfloor_tram_rear",
             "pak256_ship_container", "pak256_ship_catamaran",
             "pak256_tram_battery_front", "pak256_tram_battery_middle", "pak256_tram_battery_rear"}
# 1930 年より後に始まる役（電車の電動車と付随車は 1950 年から。docs/vehicle-eras.md の 3.1 の順 4）
LATER_ROLES = {"emu": 1950, "emu_trailer": 1950, "express_lead": 1990, "express_middle": 1990, "express_tail": 1990,
               "super_lead": 2000, "super_middle": 2000, "super_tail": 2000}
# 1930 年より後に始まる飛行機の役（郵便は貨物ドローンだけで 2025 年から #1081。家具は大型の貨物ドローンだけで 2035 年から #1169）
LATER_GROUPS = {"air の Post": 2025, "air の Moebel": 2035}
# 車両が 1 つも無くなっても落ちるように、要る役を決めておく（車両の名前ではないので、車両を足しても書き足さない）
REQUIRED_GROUPS = (
    "air の Passagiere", "air の Post", "air の Moebel", "road の Passagiere", "road の Post", "road の Kohle", "road の Holz", "road の Moebel", "road の Oel", "road の Stahl",
    "water の Passagiere", "water の Kohle", "tram_track の Passagiere", "monorail_track の Passagiere", "monorail_track の Moebel",
    "track の Passagiere", "track の Post", "track の Kohle", "track の Holz", "track の Moebel", "track の Oel", "track の Stahl", "track の None",
    "track の diesel の機関車", "track の electric の機関車", "track の客車", "track の旅客の付随車・客車",
    "track の emu", "track の emu_trailer",
    "narrowgauge_track の Passagiere", "narrowgauge_track の Moebel", "narrowgauge_track の Kohle", "narrowgauge_track の Holz",
    "narrowgauge_track の diesel の機関車",
    "maglev_track の Passagiere", "maglev_track の Moebel", "maglev_track の Kohle", "maglev_track の Holz", "maglev_track の Oel", "maglev_track の Stahl", "maglev_track の diesel の機関車",
)
# 描くスクリプトと、車両の辞書の並び
SCRIPTS = (("rail", "draw_trains.py", "VEHICLES"), ("narrow", "draw_narrow.py", "VEHICLES"), ("wide", "draw_wide.py", "VEHICLES"),
           ("road", "draw_vehicles.py", "VEHICLES"), ("monorail", "draw_monorail.py", "VEHICLES"), ("tram", "draw_tram.py", "SPECS"),
           ("water", "draw_ships.py", "VEHICLES"), ("air", "draw_aircraft.py", "PRODUCTION"), ("air", "draw_aircraft.py", "ROTORCRAFT"),
           ("air", "draw_aircraft.py", "AIRSHIPS"),
           ("air", "draw_aircraft.py", "BALLOONS"))


def load_specs():
    """車両の name → 描くスクリプトの辞書。"""
    specs = {}
    for folder, script, attr in SCRIPTS:
        mod = load_module(f"eras_{folder}", "vehicle", folder, script)
        for spec in getattr(mod, attr):
            specs[spec["name"]] = spec
    return specs


def load_tables():
    """objects/vehicle/ の表（yaml）の全部。"""
    tables = []
    for path in sorted(glob.glob(os.path.join(VEHICLE_DIR, "**", "*.yaml"), recursive=True)):
        with open(path, encoding="utf-8") as f:
            tables.append(yaml.safe_load(f))
    return tables


def vehicles(tables, specs):
    """表と辞書を合わせた、検査で使う形。辞書に無い車両は spec が None。"""
    out = []
    for t in tables:
        spec = specs.get(t["name"])
        out.append(dict(
            name=t["name"], spec=spec is not None, waytype=t["waytype"], freight=t["freight"], power=t["power"], payload=t["payload"],
            engine=t.get("engine_type"), intro=t["intro_year"], retire=t.get("retire_year", NO_RETIRE),
            prev=list(t.get("constraint", {}).get("prev", {}).values()),
            role=(spec or {}).get("role"), line=(spec or {}).get("line"),
        ))
    return out


def on_sale(group, year):
    """登場 ≦ 年 < 引退。"""
    return [v for v in group if v["intro"] <= year < v["retire"]]


def role_errors(v):
    """役が決まらない・表の中身と役が合わない車両の理由。"""
    name, way = v["name"], v["waytype"]
    if not v["spec"]:
        return [f"{name}: 描くスクリプトの車両の辞書に無い"]
    if way not in WAYTYPES:
        return [f"{name}: 知らない waytype {way}"]
    if way == "air":
        return [] if v["line"] in ("narrow", "wide", "rotor", "airship", "balloon") else [f"{name}: line が narrow・wide・rotor・airship・balloon でない（{v['line']}）"]
    if way not in RAIL_LIKE:
        return []
    role = v["role"]
    if role not in RAIL_ROLES:
        return [f"{name}: role が決まっていない（{role}）"]
    powered = role in ("loco", "railcar", "emu", "express_lead", "express_tail", "super_lead", "super_middle", "super_tail")
    ok = (v["power"] > 0) == powered
    if role == "loco":
        ok = ok and v["payload"] == 0 and v["freight"] == "None" and v["engine"] in ("steam", "diesel", "electric")
    elif role == "mailvan":
        ok = ok and v["freight"] == "Post"
    elif role == "wagon":
        ok = ok and v["freight"] not in ("Passagiere", "Post", "None")
    else:
        ok = ok and (role != "railcar" or v["engine"] == "diesel")  # 電気の旅客の自走車は emu
        ok = ok and v["freight"] == "Passagiere" and (role not in ("emu", "emu_trailer") or v["power"] == 0 or v["engine"] == "electric")
        ok = ok and (role not in ("express_lead", "express_tail", "super_lead", "super_middle", "super_tail") or v["engine"] == "electric")
    return [] if ok else [f"{name}: role {role} と表の中身が合わない"]


def groups(v):
    """車両が入る役の (名前, 始まる年)。どの役も、始まる年から 2050 年まで買える車両が要る。"""
    way = v["waytype"]
    out = [(f"{way} の {v['freight']}", LATER_GROUPS.get(f"{way} の {v['freight']}", 1930))]
    if way in RAIL_LIKE and v["role"] == "loco" and v["engine"] in ("diesel", "electric"):
        out.append((f"{way} の {v['engine']} の機関車", 1930))
    if way == "track" and v["freight"] == "Passagiere" and v["power"] == 0:
        if v["role"] == "coach":
            out.append(("track の客車", 1930))
        out.append(("track の旅客の付随車・客車", 1930))
    if way in RAIL_LIKE and v["role"] in LATER_ROLES:
        out.append((f"{way} の {v['role']}", LATER_ROLES[v["role"]]))
    return out


def line_of(v):
    """後継を探す範囲。線路の貨車は役（wagon）が同じでも積む物が違えば後継でないので、積む物も見る。"""
    if v["waytype"] not in RAIL_LIKE:
        return (v["waytype"], v["freight"])
    return (v["waytype"], v["role"], v["freight"] if v["role"] == "wagon" else None)


def coverage_errors(vs):
    out = []
    by_group = {}
    for v in vs:
        for key in groups(v):
            by_group.setdefault(key, []).append(v)
    names = {name for name, _ in by_group}
    out += [f"{name}: 買える車両が 1 つも無い" for name in REQUIRED_GROUPS if name not in names]
    for (name, start), members in by_group.items():
        first = min([start] + [v["intro"] for v in members])  # 1930 年より前に登場する役は、その年から（#1801）
        missing = [y for y in range(first, YEARS.stop) if not on_sale(members, y)]
        if missing:
            out.append(f"{name}: {missing[0]} 年に買える車両が無い")
    # 旅客を運ぶ列車: 自走する旅客車か、機関車 + その後ろにつながる客車・付随車（気動車は 1985 年に無くなる。#751）
    for way in RAIL_LIKE:
        here = [v for v in vs if v["waytype"] == way]
        if not here:
            continue
        passengers = [v for v in here if v["freight"] == "Passagiere"]
        cars = [v for v in passengers if v["power"] > 0]
        trailers = [v for v in passengers if v["power"] == 0]
        locos = [v for v in here if v["role"] == "loco"]
        for year in range(min([YEARS.start] + [v["intro"] for v in passengers]), YEARS.stop):
            names = {v["name"] for v in on_sale(locos, year)}
            if not on_sale(cars, year) and not any(names & set(t["prev"]) for t in on_sale(trailers, year)):
                out.append(f"{way}: {year} 年に買える旅客を運ぶ動力のある列車が無い")
                break
    return out


def retire_errors(vs):
    """引退年は後継の登場年 + 5〜10 年で、同じ役・同じ動力の後継がある車両には引退年がある。飛行機は例外（L* で決める。test_air.py）。"""
    out = []
    for v in vs:
        if v["waytype"] == "air":
            continue
        later = [s for s in vs if line_of(s) == line_of(v) and s["intro"] > v["intro"] and s["name"] not in ALONGSIDE]
        if v["retire"] == NO_RETIRE:
            if any(s["engine"] == v["engine"] for s in later):
                out.append(f"{v['name']}: 後継があるのに引退年が無い")
            continue
        if NO_SUCCESSOR.get(v["name"]) == v["retire"]:
            continue
        if not any(5 <= v["retire"] - s["intro"] <= 10 for s in later):
            out.append(f"{v['name']}: 引退年 {v['retire']} の 5〜10 年前に登場する後継が無い")
    return out


def generation_errors(vs):
    """同じ年に 1 つの役に 3 世代以上を重ねない（飛行機の胴の線ごと。docs/vehicle-eras.md の 2.3 の 3）。"""
    out = []
    for line in ("narrow", "wide"):
        planes = [v for v in vs if v["line"] == line]
        crowded = [y for y in YEARS if len(on_sale(planes, y)) > 2]
        if crowded:
            out.append(f"飛行機の {line}: {crowded[0]} 年に 3 世代以上ある")
    return out


def errors(vs):
    bad = [e for v in vs for e in role_errors(v)]
    return bad or coverage_errors(vs) + retire_errors(vs) + generation_errors(vs)


class VehicleErasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.specs = load_specs()
        cls.vehicles = vehicles(load_tables(), cls.specs)

    def test_every_table_and_every_spec(self):
        self.assertEqual({v["name"] for v in self.vehicles}, set(self.specs))

    def test_eras(self):
        self.assertEqual(errors(self.vehicles), [])

    def test_1900_has_trains_cars_and_ships(self):
        """1900 年の地図で、客車・郵便車・貨車と船、機関車と路面電車が買える（#1406・#1407）。"""
        on_1900 = on_sale(self.vehicles, 1900)
        self.assertIn(("track", "loco"), {(v["waytype"], v["role"]) for v in on_1900})
        self.assertIn(("tram_track", "Passagiere"), {(v["waytype"], v["freight"]) for v in on_1900})
        self.assertIn("pak256_oil_wagon", {v["name"] for v in on_sale(self.vehicles, 1921)})
        for way, freights in (("track", ("Passagiere", "Post", "Kohle", "Holz", "Moebel", "Stahl")), ("water", ("Passagiere", "Kohle"))):
            have = {v["freight"] for v in on_sale([v for v in self.vehicles if v["waytype"] == way], 1900)}
            self.assertEqual([f for f in freights if f not in have], [], way)

    def test_1920s_road_vehicles(self):
        """1920〜1929 年の道路で、旅客・郵便と主な貨物を運べる（石油は産業の始まる 1921 年から。#1446）。"""
        road = [v for v in self.vehicles if v["waytype"] == "road"]
        for year in range(1920, 1930):
            have = {v["freight"] for v in on_sale(road, year)}
            want = ["Passagiere", "Post", "Kohle", "Holz", "Moebel", "Stahl"] + (["Oel"] if year >= 1921 else [])
            self.assertEqual([f for f in want if f not in have], [], year)

    def test_exceptions_are_used(self):
        by = {v["name"]: v for v in self.vehicles}
        self.assertEqual({n: by[n]["retire"] for n in NO_SUCCESSOR}, NO_SUCCESSOR)

    def broken(self, edit):
        """壊した写しの失敗の理由。"""
        vs = copy.deepcopy(self.vehicles)
        edit({v["name"]: v for v in vs}, vs)
        return "\n".join(errors(vs))

    def test_removing_a_successor_fails(self):
        for successor, old in (("pak256_city_bus", "pak256_bus"), ("pak256_liner", "pak256_ferry"), ("pak256_emu_2", "pak256_emu"),
                               ("pak256_city_tram", "pak256_tram"), ("pak256_passenger_coach_2", "pak256_passenger_coach")):
            out = self.broken(lambda by, vs: vs.remove(by[successor]))
            self.assertIn(f"{old}: 引退年", out, successor)

    def test_a_gap_fails(self):
        out = self.broken(lambda by, vs: by["pak256_city_tram"].update(intro=1970))
        self.assertIn("tram_track の Passagiere: 1963 年に買える車両が無い", out)
        out = self.broken(lambda by, vs: by["pak256_tram_1900"].update(retire=1925))
        self.assertIn("tram_track の Passagiere: 1925 年に買える車両が無い", out)

    def test_a_gap_after_2040_fails(self):
        """2040 年より後の空白も落ちる（#1801）。収支の検査（lstar.py）も同じ年まで見る。"""
        out = self.broken(lambda by, vs: by["pak256_mail_ship"].update(retire=2045))
        self.assertIn("water の Post: 2045 年に買える車両が無い", out)
        self.assertEqual(lstar.LAST_YEAR, YEARS[-1])

    def test_removing_a_retire_year_fails(self):
        for name in ("pak256_railcar_trailer", "pak256_large_ferry", "pak256_diesel_loco", "pak256_railcar", "pak256_mail_truck"):
            self.assertIn(f"{name}: 後継があるのに引退年が無い", self.broken(lambda by, vs: by[name].update(retire=NO_RETIRE)), name)

    def test_removing_a_whole_role_fails(self):
        for key in (("air", "Passagiere"), ("road", "Post"), ("track", "Kohle")):
            out = self.broken(lambda by, vs: vs.__setitem__(slice(None), [v for v in vs if (v["waytype"], v["freight"]) != key]))
            self.assertIn(f"{key[0]} の {key[1]}: 買える車両が 1 つも無い", out, key)

    def test_a_vehicle_without_a_role_fails(self):
        new = dict(self.vehicles[0], name="pak256_new", waytype="track", spec=True, role=None)
        self.assertIn("pak256_new: role が決まっていない", self.broken(lambda by, vs: vs.append(new)))
        self.assertIn("pak256_new: 描くスクリプトの車両の辞書に無い", self.broken(lambda by, vs: vs.append(dict(new, spec=False))))
        self.assertIn("pak256_airliner: line", self.broken(lambda by, vs: by["pak256_airliner"].update(line=None)))
        self.assertIn("pak256_emu_2: role railcar", self.broken(lambda by, vs: by["pak256_emu_2"].update(role="railcar")))
        self.assertIn("pak256_coal_wagon: role loco", self.broken(lambda by, vs: by["pak256_coal_wagon"].update(role="loco")))
        self.assertIn("pak256_express_emu_lead: role express_lead", self.broken(lambda by, vs: by["pak256_express_emu_lead"].update(engine="diesel")))

    def test_three_generations_fail(self):
        self.assertIn("3 世代以上", self.broken(lambda by, vs: by["pak256_airliner"].update(retire=NO_RETIRE)))


if __name__ == "__main__":
    unittest.main()
