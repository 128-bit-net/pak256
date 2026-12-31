"""サイトの「値の早見表」（site/spec/values*.md）の表を、pak の元の表と config/simuconf.tab から作る。MIT License。

    python -X utf8 tools/value_list.py           # 頁の表を書き直す
    python -X utf8 tools/value_list.py --check   # 書き直さずに、頁と元が合っているかだけを見る（違えば終了コード 1）

- 表の読み方・名前の訳・印の間の書き直しは vehicle_list.py、L* は lstar.py の物を使う。
- 値は dat に書く単位の数で出す。dat に書いていない値（本体の既定か simuconf.tab から来る物）には DEFAULT の印を付ける。
- 駅などの建設費と維持費の式は本体の descriptor/building_desc.cc と descriptor/writer/building_writer.cc、ゲームの画面で確かめた場所は docs/layout.md の「値の早見表の頁」。
"""
import argparse
import os
import sys

import lstar
import vehicle_list as L
from datgen import DatError

SPEC = os.path.join(L.ROOT, "site", "spec")
PAGES = ("values.md", "values-ways.md", "values-buildings.md")
COMMAND = "python -X utf8 tools/value_list.py"
DEFAULT = "†"
# 本体の makeobj が intro_year の無い物に入れる年（descriptor/intro_dates.h の DEFAULT_INTRO_DATE）
DEFAULT_INTRO_YEAR = 1900

# 道の種類の節の呼び名（vehicle_list.WAYS に送電線を足す）
WAY_NAMES = dict(L.WAYS, power="送電線")
VEHICLE_HEADER = ("名前", "購入費<br>`cost`", "運行費<br>`runningcost`", "速さ<br>`speed`", "出力<br>`power`", "`gear`",
                  "重さ<br>`weight`", "運ぶ物と量", "登場", "引退", "登場の年の `L*`")
WAY_HEADER = ("名前", "種類", "建設費<br>`cost`", "維持費<br>`maintenance`", "速さ<br>`topspeed`", "登場", "引退")
BUILDING_HEADER = ("名前", "種類", "建設費<br>`cost`", "維持費<br>`maintenance`", "`level`", "容量", "升", "扱う物", "登場", "引退")
SIGN_HEADER = ("名前", "道の種類", "建設費<br>`cost`", "維持費<br>`maintenance`", "登場", "引退")
TEXT_COLUMNS = ("名前", "種類", "運ぶ物と量", "扱う物", "道の種類")

# 建物の type → 呼び名（並べる順）。載せない type は EXCLUDED_BUILDINGS（会社の本社と、街・観光の建物）
BUILDING_KINDS = {"stop": "駅・停留所・空港", "habour": "港（斜面）", "dock": "港（平らな岸）", "extension": "駅の建物", "depot": "車庫"}
EXCLUDED_BUILDINGS = ("hq", "res", "com", "ind", "cur", "tow", "mon", "fac")
# 川（本体の決める道。プレーヤーは敷けない）
RIVER_STYPE = "255"


def intro(o):
    """登場の年の書き方。dat に無ければ本体の既定に印を付ける。"""
    return L.when(o, "intro") if "intro_year" in o else f"{DEFAULT_INTRO_YEAR}{DEFAULT}"


class Values:
    def __init__(self, source, objs, config):
        self.source, self.objs, self.config = source, objs, config
        self.vehicles, self.goods, self.speedbonus = lstar.load_vehicles(), lstar.load_goods(), lstar.load_speedbonus()

    def setting(self, key):
        if key not in self.config:
            raise L.ListError(f"config/simuconf.tab に {key} が無い")
        return int(self.config[key])

    # ---- 車両 ----

    def lstar(self, v):
        """その車両 1 台で走るときの、登場の月の L*。連結の相手が要る物・積まない物・並びの決まった編成は "—"。"""
        name = v["name"]
        if (not int(v.get("power", 0)) or not int(v.get("payload", 0)) or name in lstar.PAIR_ONLY or name in lstar.FORMATIONS
                or name in lstar.FORMATION_PARTS or self.source.coupling(v, "prev") or self.source.coupling(v, "next")):
            return "—"
        x = lstar.lstar(self.vehicles, self.goods, self.speedbonus, name, None, 0, lstar.month_of(self.vehicles[name], "intro"))
        return f"{x:.0%}"

    def vehicle_rows(self, way):
        def value(v, key, default):
            return v[key] if key in v else f"{default}{DEFAULT}"
        for v in self.source.of_way(way):
            yield (self.source.ja(v["name"]), value(v, "cost", 0), value(v, "runningcost", 0), v["speed"], value(v, "power", 0),
                   value(v, "gear", 100), value(v, "weight", 0), self.source.cargo(v), L.when(v, "intro"), L.when(v, "retire"),
                   self.lstar(v))

    # ---- 道・橋・トンネル・架線 ----

    def is_way(self, o):
        return o["obj"] in ("way", "bridge", "tunnel", "way-object") and not (o["obj"] == "way" and o.get("system_type") == RIVER_STYPE)

    def way_kind(self, o):
        """(並べる順, 呼び名)。"""
        if o["obj"] == "bridge":
            return 3, "橋"
        if o["obj"] == "tunnel":
            return 4, "トンネル"
        if o["obj"] == "way-object":
            return 5, "架線"
        stype, way = o.get("system_type", "0"), o["waytype"]
        kinds = {("air", "1"): (1, "滑走路"), ("power", "64"): (4, "地下"), ("track", "7"): (2, "重ね用")}
        if (way, stype) in kinds:
            return kinds[way, stype]
        if stype == "1":
            return 2, "高架"
        if stype != "0":
            raise L.ListError(f"{o['name']}: system_type={stype} の呼び名が決まっていない（way_kind）")
        return 0, "地上"

    def way_rows(self, waytype):
        ways = [o for o in self.objs if self.is_way(o) and o["waytype"] == waytype]
        for o in sorted(ways, key=lambda o: (self.way_kind(o)[0], int(o.get("intro_year", DEFAULT_INTRO_YEAR)), int(o.get("topspeed", 0)), o["name"])):
            yield (self.source.ja(o["name"]), self.way_kind(o)[1], o["cost"], o["maintenance"], o.get("topspeed", "—"),
                   intro(o), L.when(o, "retire"))

    # ---- 駅・港・駅の建物・車庫 ----

    def buildings(self):
        out = []
        for o in self.objs:
            if o["obj"] != "building" or o.get("type") in EXCLUDED_BUILDINGS:
                continue
            if o.get("type") not in BUILDING_KINDS:
                raise L.ListError(f"{o['name']}: 建物の type={o.get('type')} を載せるか決まっていない（BUILDING_KINDS）")
            # 港（habour・dock）は dat に waytype を書かない（本体は水路と数える）
            out.append(dict(o, waytype="water") if o["type"] in ("habour", "dock") else o)
        return out

    def stored_level(self, o):
        """本体が費用と容量に使う level。平らな岸の港（type=dock）だけは dat の値より 1 小さい（building_writer.cc）。"""
        level = int(o.get("level", 1))
        return level - 1 if o["type"] == "dock" else level

    def price(self, o):
        """(建設費, 維持費)。dat の単位（1/100 クレジット）の文。1 升あたり。"""
        level = self.stored_level(o)
        way = o.get("waytype")
        if "cost" in o:
            cost = o["cost"]
        else:
            kind = o["type"]
            if kind == "depot":
                key = {"road": "cost_depot_road", "water": "cost_depot_ship", "air": "cost_depot_air"}.get(way, "cost_depot_rail")
                cost = f"{self.setting(key) * 100}{DEFAULT}"
            else:
                key = {"habour": "cost_multiply_dock", "dock": "cost_multiply_dock", "extension": "cost_multiply_post"}.get(kind)
                if key is None:
                    key = {"road": "cost_multiply_roadstop", "water": "cost_multiply_dock",
                           "air": "cost_multiply_airterminal"}.get(way, "cost_multiply_station")
                cost = f"{self.setting(key) * level * 100}{DEFAULT}"
        maint = o["maintenance"] if "maintenance" in o else f"{self.setting('maintenance_building') * level}{DEFAULT}"
        return cost, maint

    def building_rows(self, waytype):
        order = list(BUILDING_KINDS)
        group = [o for o in self.buildings() if o.get("waytype") == waytype]
        for o in sorted(group, key=lambda o: (order.index(o["type"]), int(o.get("intro_year", DEFAULT_INTRO_YEAR)), int(o.get("level", 1)), o["name"])):
            cost, maint = self.price(o)
            size = [int(n) for n in o["dims"].split(",")[:2]]
            what = "・".join(label for key, label in (("enables_pax", "旅客"), ("enables_post", "郵便"), ("enables_ware", "貨物"))
                            if int(o.get(key, 0)))
            capacity = "—" if o["type"] == "depot" or not what else (
                o["capacity"] if "capacity" in o else f"{self.stored_level(o) * 32}{DEFAULT}")
            yield (self.source.ja(o["name"]), BUILDING_KINDS[o["type"]], cost, maint,
                   o["level"] if "level" in o else f"1{DEFAULT}", capacity, f"{size[0]}×{size[1]}", what or "—",
                   intro(o), L.when(o, "retire"))

    # ---- 信号・標識 ----

    def sign_rows(self):
        order = list(WAY_NAMES)
        signs = [o for o in self.objs if o["obj"] == "roadsign"]
        for o in sorted(signs, key=lambda o: (order.index(o["waytype"]), int(o.get("intro_year", DEFAULT_INTRO_YEAR)), int(o["cost"]), o["name"])):
            yield (self.source.ja(o["name"]), WAY_NAMES[o["waytype"]], o["cost"], o.get("maintenance", f"0{DEFAULT}"),
                   intro(o), L.when(o, "retire"))

    # ---- 頁 ----

    def example(self):
        """1 物ぶんの dat の例（バスの行）。"""
        v = self.source.vehicles["pak256_bus"]
        keys = ("cost", "runningcost", "speed", "power", "gear", "weight", "payload", "intro_year", "retire_year")
        return "\n".join(["```", *(f"{k}={v[k]}" for k in keys if k in v), "```"])

    def blocks(self):
        """{頁のファイル名: {表の名前: 中身}}。"""
        def table(header, rows):
            rows = list(rows)
            if not rows:
                raise L.ListError(f"表が空（{header[0]}）")
            align = ["---" if h in TEXT_COLUMNS else "--:" for h in header]
            return "\n".join(f"| {' | '.join(r)} |" for r in [header, align, *rows])

        def sections(header, ways, rows):
            return {WAY_NAMES[w]: table(header, rows(w)) for w in ways}

        def known(objs, names, what):
            unknown = {o.get("waytype") for o in objs} - set(names)
            if unknown:
                raise L.ListError(f"{what}: 知らない道の種類 {sorted(map(str, unknown))}。節を足す")
            return [w for w in names if any(o.get("waytype") == w for o in objs)]

        ways = [o for o in self.objs if self.is_way(o)]
        return {
            "values.md": {"例": self.example(), **sections(VEHICLE_HEADER, known(self.source.vehicles.values(), L.WAYS, "車両"),
                                                             self.vehicle_rows)},
            "values-ways.md": sections(WAY_HEADER, known(ways, WAY_NAMES, "道"), self.way_rows),
            "values-buildings.md": {**sections(BUILDING_HEADER, known(self.buildings(), L.WAYS, "建物"), self.building_rows),
                                    "信号と標識": table(SIGN_HEADER, self.sign_rows())},
        }


def load_config():
    """config/simuconf.tab の {キー: 値の文}。後に書いた行が勝つ。"""
    out = {}
    with open(os.path.join(L.ROOT, "config", "simuconf.tab"), encoding="utf-8") as f:
        for line in f:
            line = line.split("#")[0].strip()
            if "=" in line:
                key, value = line.split("=", 1)
                out[key.strip()] = value.strip()
    return out


def load():
    objs = L.load_objects()
    return Values(L.Source(objs, L.load_names(), L.load_rotorcraft()), objs, load_config())


def read_page(name):
    with open(os.path.join(SPEC, name), encoding="utf-8") as f:
        return f.read()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="書き直さずに、頁と元が合っているかを見る")
    args = ap.parse_args(argv)
    changed = []
    try:
        for name, blocks in load().blocks().items():
            page = read_page(name)
            diff = L.differences(page, blocks)
            if not diff:
                continue
            changed.append(name)
            for line in diff:
                print(f"[value_list] {name}: {line}")
            if not args.check:
                with open(os.path.join(SPEC, name), "w", encoding="utf-8", newline="\n") as f:
                    f.write(L.rewrite(page, blocks))
    except (L.ListError, DatError) as e:
        sys.exit(f"[value_list] {e}")
    if changed and args.check:
        print(f"[value_list] 頁と元が違う。{COMMAND} で書き直す")
        return 1
    print("[value_list] " + (f"書き直した（{'・'.join(changed)}）" if changed else "頁と元は同じ"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
