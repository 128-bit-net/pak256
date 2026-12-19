"""pak64 と pak128 と pak256 の車両の値を集めて CSV にする（#707。記録の時点の道具で、後から直さない）。MIT License。

使い方（Python 3 と PyYAML が要る。読むだけで、元のファイルは変えない）:
    python -X utf8 collect.py --pak64 <simupak64 の pak フォルダ（コンパイル済みの *.pak）> \
        --pak128 <pak128 の dat のフォルダ（refs/pak128）> --pak256 <pak256 の objects/vehicle> --out <CSV の出力先>

- pak64: コンパイル済みの vehicle.*.pak を、本体の descriptor/reader/vehicle_reader.cc（125.0.1）の版 9〜13 の並びで読む。
  価格・運行費・維持費は makeobj が dat の値をそのまま持つ（単位は dat と同じ）。重さは版 10 以降は kg（dat は t）。
- pak128: dat（`vehicles/` の下）を読む。1 ファイルに複数の物があるときは `---` で区切る。
- pak256: `objects/vehicle/**/*.yaml`。
列: pak, name, waytype, freight, engine, payload, speed, power, gear, weight_t, cost, runningcost, fixed_cost, intro, retire, length
（intro・retire は年。dat の intro_year・retire_year、pak64 は月数 ÷ 12。retire が 2999 以上は空）
"""
import argparse
import csv
import glob
import os
import re
import struct

WAYTYPES = {1: "road", 2: "track", 3: "water", 4: "air", 5: "monorail", 6: "maglev", 7: "tram", 8: "narrow", 16: "air"}
NORMAL = {"tram_track": "tram", "narrowgauge_track": "narrow", "monorail_track": "monorail", "maglev_track": "maglev"}  # waytype の別名をそろえる
ENGINES = {0: "steam", 1: "diesel", 2: "electric", 3: "bio", 4: "sail", 5: "fuel_cell", 6: "hydrogene", 7: "battery", 255: "unknown"}  # 本体の engine_t
COLS = ["pak", "name", "waytype", "freight", "engine", "payload", "speed", "power", "gear", "weight_t", "cost", "runningcost",
        "fixed_cost", "intro", "retire", "length"]


def read_nodes(b, i):
    t = b[i:i + 4]
    ch, sz = struct.unpack_from("<HH", b, i + 4)
    i += 8
    if sz == 0xFFFF:
        sz = struct.unpack_from("<I", b, i)[0]
        i += 4
    data = b[i:i + sz]
    i += sz
    kids = []
    for _ in range(ch):
        k, i = read_nodes(b, i)
        kids.append(k)
    return (t, data, kids), i


FIELDS = {
    # 版: (price, cap, loading, speed, weight, axle, power, running, maint, intro, retire, gear, wtyp, sound, engine, len, leader, trailer, fimg) の型
    13: "q H I H I H I q q H H H B b B B B B B",
    12: "q H H H I H I q q H H H B b B B B B B",
    11: "I H H H I H I H I H H H B b B B B B B",
    10: "I H H H I H I H H H H H B b B B B B B",
    9: "I H H H H H I H H H H H B b B B B B B",
}


def parse_vhcl(data):
    ver = struct.unpack_from("<H", data, 0)[0]
    version = ver & 0x7FFF if ver & 0x8000 else 0
    fmt = FIELDS.get(version)
    if fmt is None:
        return None
    vals = struct.unpack_from("<" + fmt.replace(" ", ""), data, 2)
    (price, cap, loading, speed, weight, axle, power, running, maint, intro, retire, gear, wtyp, sound, engine, length,
     leader, trailer, fimg) = vals
    return dict(version=version, cost=price, payload=cap, speed=speed, weight_kg=weight if version >= 10 else weight * 1000,
                power=power, runningcost=running, fixed_cost=maint, intro=intro, retire=retire, gear=gear, wtyp=wtyp,
                engine=engine, length=length)


def pak64_rows(folder):
    rows, skipped = [], []
    for path in sorted(glob.glob(os.path.join(folder, "vehicle.*.pak"))):
        b = open(path, "rb").read()
        i = b.index(b"\x1a") + 1 + 4
        root, _ = read_nodes(b, i)
        for t, data, kids in root[2]:
            if t != b"VHCL":
                continue
            v = parse_vhcl(data)
            if v is None:
                skipped.append(os.path.basename(path))
                continue
            texts = [k[1] for k in kids if k[0] == b"TEXT"]
            name = texts[0].split(b"\0")[0].decode("latin-1") if texts else ""
            freight = ""
            for k in kids:
                if k[0] == b"XREF" and k[1][:4] == b"GOOD":
                    freight = k[1][5:].split(b"\0")[0].decode("latin-1")
            retire = v["retire"] / 12
            rows.append(dict(pak="pak64", name=name, waytype=WAYTYPES.get(v["wtyp"], str(v["wtyp"])), freight=freight or "None",
                             engine=ENGINES.get(v["engine"], str(v["engine"])), payload=v["payload"], speed=v["speed"], power=v["power"],
                             gear=v["gear"], weight_t=v["weight_kg"] / 1000, cost=v["cost"], runningcost=v["runningcost"],
                             fixed_cost=v["fixed_cost"], intro=round(v["intro"] / 12, 2), retire="" if retire >= 2999 else round(retire, 2),
                             length=v["length"]))
    return rows, skipped


def kv_blocks(text):
    for blk in re.split(r"\n-{3,}\s*\n", text):
        kv = {}
        for line in blk.splitlines():
            m = re.match(r"\s*([A-Za-z_]+)\s*=\s*([^#]*)", line)
            if m:
                kv[m.group(1).lower()] = m.group(2).strip()
        yield kv


def num(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def year(kv, key):
    y = kv.get(key + "_year")
    if y is None:
        return ""
    m = num(kv.get(key + "_month"), 1) or 1
    y = num(y)
    if key == "retire" and y >= 2999:
        return ""
    return round(y + (m - 1) / 12, 2)


def pak128_rows(folder):
    rows = []
    for path in sorted(glob.glob(os.path.join(folder, "vehicles", "**", "*.dat"), recursive=True)):
        text = open(path, encoding="utf-8", errors="replace").read()
        for kv in kv_blocks(text):
            if kv.get("obj", "").lower() != "vehicle":
                continue
            wt = kv.get("waytype", "").lower()
            wt = NORMAL.get(wt, wt)
            rows.append(dict(pak="pak128", name=kv.get("name", ""), waytype=wt, freight=kv.get("freight", "None"),
                             engine=kv.get("engine_type", "diesel"), payload=num(kv.get("payload")), speed=num(kv.get("speed")),
                             power=num(kv.get("power")), gear=num(kv.get("gear"), 100), weight_t=num(kv.get("weight")),
                             cost=num(kv.get("cost")), runningcost=num(kv.get("runningcost")), fixed_cost=num(kv.get("fixed_cost")),
                             intro=year(kv, "intro") if "intro_year" in kv else 1900, retire=year(kv, "retire"),
                             length=num(kv.get("length"), 8)))
    return rows


def pak256_rows(folder):
    import yaml
    rows = []
    for path in sorted(glob.glob(os.path.join(folder, "**", "*.yaml"), recursive=True)):
        t = yaml.safe_load(open(path, encoding="utf-8"))
        if not isinstance(t, dict) or t.get("obj") != "vehicle":
            continue
        rows.append(dict(pak="pak256", name=t["name"], waytype=NORMAL.get(str(t.get("waytype", "")), str(t.get("waytype", ""))), freight=str(t.get("freight", "None")),
                         engine=str(t.get("engine_type", "diesel")), payload=num(t.get("payload")), speed=num(t.get("speed")),
                         power=num(t.get("power")), gear=num(t.get("gear"), 100), weight_t=num(t.get("weight")),
                         cost=num(t.get("cost")), runningcost=num(t.get("runningcost")), fixed_cost=num(t.get("fixed_cost")),
                         intro=num(t.get("intro_year"), 1900), retire=num(t.get("retire_year")) or "", length=num(t.get("length"), 8)))
    return rows


GOODS_COLS = ["pak", "name", "value", "catg", "speed_bonus", "weight_per_unit"]


def goods_rows(pak64, pak128, pak256):
    """貨物の基準の値（収入の側。value・speed_bonus は dat の値。pak64 は good.*.pak の版 0〜4）。"""
    rows = []
    for path in sorted(glob.glob(os.path.join(pak64, "good.*.pak"))):
        b = open(path, "rb").read()
        i = b.index(b"\x1a") + 1 + 4
        root, _ = read_nodes(b, i)
        for t, data, kids in root[2]:
            if t != b"GOOD":
                continue
            v = struct.unpack_from("<H", data, 0)[0]
            ver = v & 0x7FFF if v & 0x8000 else 0
            if ver == 3:
                value, catg, bonus, wpu = struct.unpack_from("<HBHH", data, 2)
            elif ver == 2:
                value, catg, bonus, wpu = struct.unpack_from("<HHHH", data, 2)
            elif ver == 1:
                value, catg, bonus = struct.unpack_from("<HHH", data, 2)
                wpu = 100
            elif ver == 4:
                value, catg, bonus, wpu = struct.unpack_from("<qBHH", data, 2)
            else:
                continue
            name = [k[1] for k in kids if k[0] == b"TEXT"][0].split(b"\0")[0].decode("latin-1")
            rows.append(dict(pak="pak64", name=name, value=value, catg=catg, speed_bonus=bonus, weight_per_unit=wpu))
    for path in sorted(glob.glob(os.path.join(pak128, "**", "*.dat"), recursive=True)):
        for kv in kv_blocks(open(path, encoding="utf-8", errors="replace").read()):
            if kv.get("obj", "").lower() == "good":
                rows.append(dict(pak="pak128", name=kv.get("name", ""), value=num(kv.get("value")), catg=num(kv.get("catg")),
                                 speed_bonus=num(kv.get("speed_bonus")), weight_per_unit=num(kv.get("weight_per_unit"), 100)))
    import yaml
    for item in yaml.safe_load(open(pak256, encoding="utf-8")):
        if isinstance(item, dict) and item.get("obj") == "good":
            rows.append(dict(pak="pak256", name=item["name"], value=num(item.get("value")), catg=num(item.get("catg")),
                             speed_bonus=num(item.get("speed_bonus")), weight_per_unit=num(item.get("weight_per_unit"), 100)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pak64", required=True)
    ap.add_argument("--pak128", required=True)
    ap.add_argument("--pak256", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--goods-yaml", help="pak256 の objects/goods/goods.yaml（あれば goods.csv も --out の隣に書く）")
    a = ap.parse_args()
    r64, skipped = pak64_rows(a.pak64)
    r128 = pak128_rows(a.pak128)
    r256 = pak256_rows(a.pak256)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in r64 + r128 + r256:
            w.writerow(r)
    if a.goods_yaml:
        gpath = os.path.join(os.path.dirname(os.path.abspath(a.out)), "goods.csv")
        with open(gpath, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=GOODS_COLS)
            w.writeheader()
            for r in goods_rows(a.pak64, a.pak128, a.goods_yaml):
                w.writerow(r)
        print(f"貨物 → {gpath}")
    print(f"pak64 {len(r64)} 件（読めない版 {len(skipped)} ファイル: {skipped[:5]}）、pak128 {len(r128)} 件、pak256 {len(r256)} 件 → {a.out}")


if __name__ == "__main__":
    main()
