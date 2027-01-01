"""サイトの「乗り物の一覧」（site/vehicles.md）の表を、車両の表と訳から作る。MIT License。

    python -X utf8 tools/vehicle_list.py           # 頁の表を書き直す
    python -X utf8 tools/vehicle_list.py --check   # 書き直さずに、頁と元が合っているかだけを見る（違えば終了コード 1）

- 元: objects/ の `obj: vehicle` の表（.yaml）と .dat（買えない街の車は `obj: citycar` なので入らない）、貨物の表、車庫（`type=depot` の建物）と架線
  （`own_waytype=electrified_track` の物）の表、text/ja.tab。回転翼機かどうかだけは表に無いので、draw_aircraft.py の ROTORCRAFT から引く。
- 書き直すのは、頁の `<!-- 表: 名前 -->` から `<!-- 表の終わり -->` までの中だけ。見出しと説明の文は手で書く。
- 表どうしが食い違う・知らない道の種類や単位があるときは、当て推量で書かずに止まる。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build  # noqa: E402
import datgen  # noqa: E402
from vehicle_testlib import load_module  # noqa: E402

PAGE = os.path.join(ROOT, "site", "vehicles.md")
COMMAND = "python -X utf8 tools/vehicle_list.py"
END = "<!-- 表の終わり -->"
COUNT = "数"
HEADER = ("名前", "買う車庫", "走らせるのに要る物", "買える年", "引退の年", "運ぶ物と量", "最高速度")
# 道の種類（waytype）→ 頁での呼び名。頁の表の名前にもなる
WAYS = {"road": "道路", "track": "線路", "tram_track": "路面軌道", "monorail_track": "モノレールの軌道", "narrowgauge_track": "狭軌の線路",
        "maglev_track": "広軌の線路", "water": "水路", "air": "空"}
# 貨物の単位（metric）→ 頁での書き方。本体の訳は本体の側にあり、リポジトリに無い
UNITS = {None: "人", "sack": "袋", "tonnen": "t", "paletten": "パレット", "m3": "m³"}
NO_RETIRE = 2999  # 本体の既定の引退の年（書かないとき）。引退しない


class ListError(Exception):
    pass


def marker(name):
    return f"<!-- 表: {name} -->"


def parse_dat(text):
    """dat の文を、物ごとの {キー: 値} の並びにする。"""
    objs, now = [], {}
    for line in text.splitlines():
        if line.startswith("-"):
            objs.append(now)
            now = {}
        elif "=" in line and not line.startswith("#"):
            key, value = line.split("=", 1)
            now[key.strip().lower()] = value.strip()
    return [o for o in objs + [now] if o]


def load_objects():
    """objects/ と infra/ の全部の物。pak に組むのと同じフォルダと直し方（build.py・datgen.py）で読む。"""
    objs = []
    for base in (os.path.join(ROOT, "objects"), os.path.join(ROOT, "infra")):
        for folder in build.object_dirs(base):
            for name in sorted(os.listdir(folder)):
                path = os.path.join(folder, name)
                if name.lower().endswith(".yaml"):
                    objs += parse_dat(datgen.yaml_to_dat(path))
                elif name.lower().endswith(".dat"):
                    with open(path, encoding="utf-8") as f:
                        objs += parse_dat(f.read())
    return objs


def load_names():
    """text/ja.tab の {名前: 訳}。"""
    with open(os.path.join(ROOT, "text", "ja.tab"), encoding="utf-8") as f:
        lines = f.read().lstrip("§").split("\n")
    while lines[0].startswith("#"):
        lines.pop(0)
    return dict(zip(lines[0::2], lines[1::2]))


def load_rotorcraft():
    """回転翼機（ヘリポートを使う物）の名前。"""
    return {s["name"] for s in load_module("list_air", "vehicle", "air", "draw_aircraft.py").ROTORCRAFT}


def when(v, prefix):
    """登場（intro）か引退（retire）の年の書き方。引退の年は、引退しない物を "—" にする。"""
    year = int(v.get(f"{prefix}_year", NO_RETIRE))
    if prefix == "retire" and year >= NO_RETIRE:
        return "—"
    month = int(v.get(f"{prefix}_month", 1))
    return f"{year}" if month == 1 else f"{year} 年 {month} 月"


class Source:
    """表を作る元。"""

    def __init__(self, objs, names, rotorcraft):
        self.names, self.rotorcraft = names, rotorcraft
        self.vehicles = {}
        for o in objs:
            if o["obj"] == "vehicle":
                if o["name"] in self.vehicles:
                    raise ListError(f"{o['name']}: 同じ名前の車両が 2 つある")
                self.vehicles[o["name"]] = o
        self.goods = {o["name"]: o for o in objs if o["obj"] == "good"}
        self.stops = {o["name"]: o for o in objs if o["obj"] == "building" and o["name"] in ("pak256_airfield_stop", "pak256_airport")}
        self.depots, self.wires = {}, {}
        for o in objs:
            if o["obj"] == "building" and o.get("type") == "depot":
                self.depots.setdefault(o["waytype"], []).append(o["name"])
            if o["obj"] == "way-object" and o.get("own_waytype") == "electrified_track":
                self.wires.setdefault(o["waytype"], []).append(o["name"])

    def ja(self, name):
        if name not in self.names:
            raise ListError(f"{name}: text/ja.tab に訳が無い")
        return self.names[name]

    def either(self, names):
        return " か ".join(self.ja(n) for n in sorted(names))

    def coupling(self, v, side):
        """side（prev・next）に要る相手の名前。無くてもよいときは空。"""
        found = [value for key, value in v.items() if key.startswith(f"constraint[{side}]")]
        if "none" in found:
            return []
        missing = [n for n in found if n not in self.vehicles]
        if missing:
            raise ListError(f"{v['name']}: つなぐ相手 {missing} の表が無い")
        return found

    def powered(self, name):
        return int(self.vehicles[name].get("power", 0)) > 0

    def airfield(self, v):
        """空港の乗り場より前に買える機は、草地の発着場と v65 の垂直の離着陸でも飛ばせる（#1716）。その書き出し（ほかの機は空）。"""
        grass, port = self.stops["pak256_airfield_stop"], self.stops["pak256_airport"]
        if int(v.get("intro_year", 0)) >= int(port["intro_year"]):
            return ""
        return f"{self.ja(grass['name'])}（{int(grass['retire_year']) - 1} 年まで。OTRP v65）か、"

    def needs(self, v):
        """走らせるのに要る物の文の並び。"""
        name, way = v["name"], v["waytype"]
        out, engines = [], [name] if self.powered(name) else []
        if way == "air":
            runway = f"{self.ja('pak256_runway')}と{self.ja('pak256_airport')}"
            if name in self.rotorcraft or (int(v.get("payload", 0)) and v.get("freight") not in ("Passagiere", "Post")):   # 空港の駅は貨物を扱わない
                out.append(self.ja('pak256_heliport_single'))
            else:
                out.append(self.airfield(v) + runway)
        else:
            out.append(WAYS[way])
        partners = []
        for side, label in (("prev", "前"), ("next", "後ろ")):
            others = self.coupling(v, side)
            if not self.powered(name):  # 動力の無い車両は、動力のある相手だけを挙げる（間に挟める物は頁の説明に書く）
                others = [n for n in others if self.powered(n)]
                engines += others
            if others:
                partners.append(f"{label}に {'・'.join(self.ja(n) for n in others)}" + (" のどれか" if len(others) > 1 else ""))
        if not engines:
            raise ListError(f"{name}: 動力が無いのに、動力のある相手につなぐ決まりが無い")
        if all(self.vehicles[n].get("engine_type") == "electric" for n in engines):
            if way not in self.wires:
                raise ListError(f"{name}: 電気で走るが、{way} の架線が無い")
            out.append(self.either(self.wires[way]))
        if int(v.get("payload", 0)) == 0 and not partners:
            partners.append("後ろに 客や貨物を載せる車両")
        return out + partners

    def cargo(self, v):
        """運ぶ物と量。分類（catg）が 0 でない貨物は、同じ分類の物をどれも積める（本体の決まり）。"""
        amount = int(v.get("payload", 0))
        if amount == 0:
            return "—"
        good = self.goods[v["freight"]]
        same = [g for g in self.goods.values() if g["name"] == good["name"] or (good["catg"] != "0" and g["catg"] == good["catg"])]
        units = {g.get("metric") for g in same}
        if len(units) != 1 or not units <= set(UNITS):
            raise ListError(f"{v['name']}: 貨物の単位 {units} の書き方が決まっていない（UNITS）")
        unit = UNITS[units.pop()]
        return f"{'・'.join(self.ja(g['name']) for g in same)} {amount} {unit}"

    def of_way(self, way):
        """道の種類 way の車両。頁に並べる順（運ぶ貨物の表の順、次に登場年）。"""
        order = ["None"] + [n for n in self.goods if n != "None"]  # 機関車など、貨物を積まない物が先
        return sorted((v for v in self.vehicles.values() if v["waytype"] == way),
                      key=lambda v: (order.index(v["freight"]), int(v["intro_year"]), v["name"]))

    def row(self, v):
        if v["waytype"] not in self.depots:
            raise ListError(f"{v['name']}: {v['waytype']} の車庫が無い")
        return (self.ja(v["name"]), self.either(self.depots[v["waytype"]]), "<br>".join(self.needs(v)), when(v, "intro"),
                when(v, "retire"), self.cargo(v), f"{int(v['speed'])}km/h")

    def blocks(self):
        """{頁の表の名前: 中身}。"""
        unknown = {v["waytype"] for v in self.vehicles.values()} - set(WAYS)
        if unknown:
            raise ListError(f"知らない道の種類 {sorted(unknown)}。WAYS と頁の節を足す")
        out = {COUNT: f"買える乗り物は、全部で {len(self.vehicles)} 種類です。"}
        for way, label in WAYS.items():
            rows = [HEADER, ("---",) * len(HEADER)] + [self.row(v) for v in self.of_way(way)]
            out[label] = "\n".join(f"| {' | '.join(r)} |" for r in rows)
        return out


def load_source():
    return Source(load_objects(), load_names(), load_rotorcraft())


def rewrite(page, blocks):
    """頁の文の、印の間を blocks の中身にした文。印の過不足は止める。"""
    if page.count("<!-- 表: ") != len(blocks) or page.count(END) != len(blocks):
        raise ListError(f"頁の表の印は、{'・'.join(blocks)} の {len(blocks)} 組が要る")
    for name, body in blocks.items():
        head, found, rest = page.partition(marker(name))
        old, closed, tail = rest.partition(END)
        if not found or not closed or "<!-- 表: " in old:
            raise ListError(f"頁に {marker(name)} から {END} までの組が無い")
        page = f"{head}{found}\n\n{body}\n\n{closed}{tail}"
    return page


def differences(page, blocks):
    """頁と元の違う行の文の一覧。無ければ空。"""
    want = rewrite(page, blocks)
    if want == page:
        return []
    have, new = page.splitlines(), want.splitlines()
    return [f"頁にだけある: {ln}" for ln in have if ln not in new] + [f"元から作ると: {ln}" for ln in new if ln not in have] or ["行の並びか空行が違う"]


def read_page():
    with open(PAGE, encoding="utf-8") as f:
        return f.read()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="書き直さずに、頁と元が合っているかを見る")
    args = ap.parse_args(argv)
    try:
        page, source = read_page(), load_source()
        diff = differences(page, source.blocks())
        if diff and not args.check:
            with open(PAGE, "w", encoding="utf-8", newline="\n") as f:
                f.write(rewrite(page, source.blocks()))
    except (ListError, datgen.DatError) as e:
        sys.exit(f"[vehicle_list] {e}")
    for line in diff:
        print(f"[vehicle_list] {line}")
    if diff and args.check:
        print(f"[vehicle_list] 頁と元が違う。{COMMAND} で書き直す")
        return 1
    print(f"[vehicle_list] {len(source.vehicles)} 種類。" + ("書き直した" if diff else "頁と元は同じ"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
