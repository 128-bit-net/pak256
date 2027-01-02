"""サイトの「収支を試す」（site/spec/cost.md）が読む値を、車両・貨物の表と speedbonus.tab と lstar.py から書き出す（#1563）。MIT License。

    python -X utf8 tools/cost_sim.py           # site/.vitepress/theme/cost-sim/data.json を書き直す
    python -X utf8 tools/cost_sim.py --check   # 書き直さずに、合っているかだけを見る（違えば終了コード 1）

- 手本の車両・基準の速さ・目標の帯・κ・上限は、ここで元の表と lstar.py から取る。頁と JavaScript には値を書かない。
- 頁の計算（site/.vitepress/theme/cost-sim/calc.mjs）が lstar.py と同じ結果になることは、test_cost_sim.py が見る。
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import lstar  # noqa: E402
import vehicle_list  # noqa: E402

OUT = os.path.join(ROOT, "site", ".vitepress", "theme", "cost-sim", "data.json")
COMMAND = "python -X utf8 tools/cost_sim.py"


def templates(vehicles, names):
    """lstar.py の数える編成を、手本の一覧にする。付ける車両の候補が 2 つあれば、1 つずつ別の手本にする。

    intro は編成の全部の車両がそろう年（lstar.py の最初の月と同じになる）、retire は編成の車両の引退年の一番早い年（どれも引退年が無ければ None。#1794）。
    一度も一緒に走れない組は出さない。
    """
    out = []
    for c in lstar.consists(vehicles):
        head = vehicles[c.head]
        for car in c.cars or (None,):
            groups = [[c.head, 1]]
            label = names[c.head]
            if car:
                groups.append([car, c.count])
                label += f" + {names[car]} ×{c.count}"
            if c.extra:
                groups += [[n, k] for n, k in c.extra]
                label += f"（{1 + sum(k for _, k in c.extra)} 両の編成）"
            intro = max(vehicles[n]["intro_year"] for n, _ in groups)
            retire = min((vehicles[n]["retire_year"] for n, _ in groups if vehicles[n].get("retire_year") is not None), default=None)
            if retire is not None and retire <= intro:
                continue
            out.append({"id": "+".join(n for n, _ in groups), "label": label, "way": head["waytype"], "groups": groups,
                        "intro": intro, "retire": retire})
    return out


def build_data():
    vehicles = lstar.load_vehicles()
    goods = lstar.load_goods()
    names = vehicle_list.load_names()
    bonus = lstar.load_speedbonus()
    return {
        "ways": vehicle_list.WAYS,
        "goods": [{"id": g["name"], "label": names[g["name"]], "unit": vehicle_list.UNITS[g.get("metric")],
                   "value": g["value"], "speedBonus": g.get("speed_bonus", 0), "catg": g.get("catg", 0),
                   "weightPerUnit": g["weight_per_unit"]}
                  for g in goods.values() if g["name"] != "None"],
        "speedbonus": {w: [list(p) for p in points] for w, points in bonus.items() if w != "air"},
        "bands": {f"{way}|{'passenger' if passenger else 'freight'}": list(b) for (way, passenger), b in lstar.BANDS.items()},
        "locoBand": list(lstar.LOCO_BAND),
        "airKappa": [list(k) for k in lstar.AIR_KAPPA],
        "airDistance": lstar.AIR_DISTANCE,
        "lastYear": lstar.LAST_YEAR,
        "limit": lstar.LIMIT,
        "airLimit": lstar.AIR_LIMIT,
        "preferredLimit": lstar.PREFERRED_LIMIT,
        "airTarget": lstar.AIR_TARGET,
        "vehicles": {name: {"label": names[name], "way": v["waytype"], "good": v["freight"], "payload": v.get("payload", 0),
                            "speed": v["speed"], "power": v.get("power", 0), "gear": v.get("gear", 100),
                            "weight": v.get("weight", 0), "runningcost": v.get("runningcost", 0), "cost": v.get("cost", 0),
                            "intro": v["intro_year"], "retire": v.get("retire_year")}
                     for name, v in vehicles.items()},
        "templates": templates(vehicles, names),
    }


def render(data):
    """1 件 1 行の JSON（差分を読めるようにする）。"""
    def line(x):
        return json.dumps(x, ensure_ascii=False, separators=(",", ":"))

    parts = []
    for key, value in data.items():
        if key == "vehicles":
            body = "{\n" + ",\n".join(f"  {line(k)}:{line(v)}" for k, v in value.items()) + "\n }"
        elif key in ("goods", "templates"):
            body = "[\n" + ",\n".join(f"  {line(v)}" for v in value) + "\n ]"
        else:
            body = line(value)
        parts.append(f" {line(key)}:{body}")
    return "{\n" + ",\n".join(parts) + "\n}\n"


def read_out(path=OUT):
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="書き直さずに、書き出した値が元と合っているかを見る")
    args = ap.parse_args(argv)
    want = render(build_data())
    if read_out() == want:
        print("[cost_sim] data.json は元と同じ")
        return 0
    if args.check:
        print(f"[cost_sim] data.json が元と違う。{COMMAND} で書き直す")
        return 1
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(want)
    print("[cost_sim] data.json を書き直した")
    return 0


if __name__ == "__main__":
    sys.exit(main())
