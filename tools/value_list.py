"""サイトの「値の早見表」（site/spec/values.md）の表を、車両と道の表から作る。MIT License。

    python -X utf8 tools/value_list.py           # 頁の表を書き直す
    python -X utf8 tools/value_list.py --check   # 書き直さずに、頁と元が合っているかだけを見る（違えば終了コード 1）

- 表の読み方・名前の訳・印の間の書き直しは vehicle_list.py、L* は lstar.py の物を使う。
- 値は dat に書く数のまま出す。
"""
import argparse
import sys

import lstar
import vehicle_list as L
from datgen import DatError

PAGE = L.os.path.join(L.ROOT, "site", "spec", "values.md")
COMMAND = "python -X utf8 tools/value_list.py"
VEHICLE_HEADER = ("名前", "購入費<br>`cost`", "運行費<br>`runningcost`", "速さ<br>`speed`", "出力<br>`power`", "`gear`",
                  "重さ<br>`weight`", "運ぶ物と量", "登場", "引退", "登場の年の `L*`")
WAY_HEADER = ("名前", "種類", "建設費<br>`cost`", "維持費<br>`maintenance`", "速さ<br>`topspeed`", "登場", "引退")
KINDS = {"way": "地上", "bridge": "橋", "tunnel": "トンネル"}  # 並べる順。高架は system_type=1 の way
ELEVATED = "高架"


class Values:
    def __init__(self, source, objs):
        self.source, self.objs = source, objs
        self.vehicles, self.goods, self.speedbonus = lstar.load_vehicles(), lstar.load_goods(), lstar.load_speedbonus()

    def lstar(self, name):
        """その車両 1 台で走るときの、登場の月の L*。単独で走って積む物でなければ "—"。"""
        v = self.vehicles[name]
        if not v.get("power", 0) or not v.get("payload", 0):
            return "—"
        x = lstar.lstar(self.vehicles, self.goods, self.speedbonus, name, None, 0, lstar.month_of(v, "intro"))
        return f"{x:.0%}"

    def vehicle_rows(self, way):
        for v in self.source.of_way(way):
            yield (self.source.ja(v["name"]), v["cost"], v["runningcost"], v["speed"], v.get("power", "0"), v.get("gear", "100"),
                   v.get("weight", "0"), self.source.cargo(v), L.when(v, "intro"), L.when(v, "retire"), self.lstar(v["name"]))

    def way_rows(self, waytype):
        def kind(o):
            return ELEVATED if o["obj"] == "way" and o.get("system_type") == "1" else KINDS[o["obj"]]
        order = [KINDS["way"], ELEVATED, KINDS["bridge"], KINDS["tunnel"]]
        ways = [o for o in self.objs if o["obj"] in KINDS and o.get("waytype") == waytype]
        for o in sorted(ways, key=lambda o: (order.index(kind(o)), int(o["intro_year"]), int(o["topspeed"]), o["name"])):
            yield (self.source.ja(o["name"]), kind(o), o["cost"], o["maintenance"], o["topspeed"], L.when(o, "intro"), L.when(o, "retire"))

    def blocks(self):
        """{頁の表の名前: 中身}。"""
        def table(header, rows):
            align = ["---"] + ["---" if h in ("種類", "運ぶ物と量") else "--:" for h in header[1:]]
            rows = [header, align] + list(rows)
            return "\n".join(f"| {' | '.join(r)} |" for r in rows)
        return {"道路の車両": table(VEHICLE_HEADER, self.vehicle_rows("road")), "道路の道": table(WAY_HEADER, self.way_rows("road"))}


def load():
    objs = L.load_objects()
    return Values(L.Source(objs, L.load_names(), L.load_rotorcraft()), objs)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="書き直さずに、頁と元が合っているかを見る")
    args = ap.parse_args(argv)
    try:
        with open(PAGE, encoding="utf-8") as f:
            page = f.read()
        blocks = load().blocks()
        diff = L.differences(page, blocks)
        if diff and not args.check:
            with open(PAGE, "w", encoding="utf-8", newline="\n") as f:
                f.write(L.rewrite(page, blocks))
    except (L.ListError, DatError) as e:
        sys.exit(f"[value_list] {e}")
    for line in diff:
        print(f"[value_list] {line}")
    if diff and args.check:
        print(f"[value_list] 頁と元が違う。{COMMAND} で書き直す")
        return 1
    print("[value_list] " + ("書き直した" if diff else "頁と元は同じ"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
