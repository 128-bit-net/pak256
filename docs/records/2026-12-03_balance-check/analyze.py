"""balance_run.py の JSON から、記録の表を作る（#350）。MIT License。

    python -X utf8 docs/records/2026-12-03_balance-check/analyze.py <JSON のフォルダ> <車両の yaml を持つ根（変種ごとに 名前=パス）…>
    例: … work/balance v070=work/v070 now=. hand=work/hand

金額の単位はクレジット。数えるのは走り始めから 13〜36 か月目の 24 か月。
- 利益/年・収入/年・費用/年: 24 か月の合計の半分。費用は走る費用と固定費（道・駅の維持費は入らない）。
- 元が取れる年: 編成の購入費 ÷ 利益/年。利益が 0 以下なら「赤字」。
- 乗車率 50% の見込み: 測った「運んだ 1 つ・1 タイルあたりの収入」× 定員 × 0.5 × 測った 1 年の走行タイル − 測った 1 年の費用。
  区間のタイル数（LEG）を、積んで走った 1 区間の縦と横の和とする。
"""
import glob
import json
import os
import re
import sys

# 場面と編成の番号 → 積んで走る 1 区間のタイル数（停留所の縦と横の差の和）。無い物は見込みを出さない
# 3 タイルの駅では、編成は駅の先の端で止まるので、ダイヤの升の差より 2 タイル長い
LEG = {("rail", 1): 48, ("rail1", 1): 48, ("mail", 1): 48, ("lines", 1): 32, ("lines", 2): 32,
       ("wood", 1): 18, ("wood", 2): 9, ("wood", 3): 15, ("tram", 1): 41,
       ("monorail", 1): 48, ("monorail", 2): 17, ("monorail", 3): 22,
       ("ship", 1): 12, ("ship", 2): 12, ("ship", 3): 23}


def payloads(root):
    out = {}
    for path in glob.glob(os.path.join(root, "objects", "vehicle", "*", "*", "*.yaml")):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        name = re.search(r"(?m)^name:\s*(\S+)", text)
        value = re.search(r"(?m)^payload:\s*(\d+)", text)
        if name:
            out[name[1]] = int(value[1]) if value else 0
    return out


def number(name):
    m = re.match(r"\((\d+)\)", name)
    return int(m[1]) if m else 0


def rows(data, payload):
    out = []
    for name in sorted(data["months"], key=number):
        months = data["months"][name]
        total = {k: sum(m[k] for m in months.values()) for k in ("revenue", "cost", "profit", "transported", "distance")}
        years = len(months) / 12
        consist = data["consists"][name]
        buy = sum(c for _, c in consist) / 100
        cap = sum(payload[v] for v, _ in consist)
        r = {"scene": data["scene"], "no": number(name), "vehicles": "+".join(v.replace("pak256_", "") for v, _ in consist),
             "months": len(months), "buy": buy, "cap": cap,
             "revenue": total["revenue"] / years, "cost": total["cost"] / years, "profit": total["profit"] / years,
             "transported": total["transported"] / years, "tiles": total["distance"] / years,
             "red": sum(1 for m in months.values() if m["profit"] < 0), "load": data["load"].get(name, 0)}
        r["payback"] = buy / r["profit"] if r["profit"] > 0 else None
        leg = LEG.get((data["scene"], r["no"]))
        r["half_profit"] = r["half_payback"] = None
        if leg and total["transported"] and cap:
            per_unit_tile = total["revenue"] / (total["transported"] * leg)
            r["half_profit"] = per_unit_tile * cap * 0.5 * r["tiles"] + r["cost"]
            if r["half_profit"] > 0:
                r["half_payback"] = buy / r["half_profit"]
        out.append(r)
    return out


def years(value, profit):
    if profit is None:
        return "—"
    return "赤字" if value is None else f"{value:.1f}"


def main():
    folder, roots = sys.argv[1], dict(a.split("=", 1) for a in sys.argv[2:])
    loads = {v: payloads(root) for v, root in roots.items()}
    table = {}
    infra = {}
    for path in sorted(glob.glob(os.path.join(folder, "*.json"))):
        m = re.match(r"(v070|now|hand)_([a-z0-9]+)_(\d{4})(_\d+)?\.json$", os.path.basename(path))
        if not m:
            continue
        variant, scene, year, tag = m.groups()
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for r in rows(data, loads[variant]):
            table[(int(year), scene, r["no"], variant + (tag or ""))] = r
        p = data["player"].values()
        infra[(int(year), scene, variant + (tag or ""))] = tuple(sum(x[k] for x in p) / (len(p) / 12) for k in ("income", "vehicle_maint", "maintenance"))
    print("| 年 | 場面 | 編成 | 版 | 定員 | 購入費 | 収入/年 | 費用/年 | 利益/年 | 元が取れる年 | 赤字の月 | 運んだ数/年 | 走行タイル/年 | 積載率 % | 50% の利益/年 | 50% の元が取れる年 |")
    print("|" + "---|" * 16)
    order = ["v070", "now", "hand", "now_2"]
    for key in sorted(table, key=lambda k: (k[0], k[1], k[2], order.index(k[3]))):
        year, scene, no, variant = key
        r = table[key]
        half = "—" if r["half_profit"] is None else f"{r['half_profit']:,.0f}"
        print(f"| {year} | {scene} | {no} {r['vehicles']} | {variant} | {r['cap']} | {r['buy']:,.0f} | {r['revenue']:,.0f} | {r['cost']:,.0f} | "
              f"{r['profit']:,.0f} | {years(r['payback'], r['profit'])} | {r['red']}/{r['months']} | {r['transported']:,.0f} | {r['tiles']:,.0f} | "
              f"{r['load']:.0f} | {half} | {years(r['half_payback'], r['half_profit'])} |")
    print()
    print("| 年 | 場面 | 版 | 会社の収入/年 | 走行費/年 | 道・駅などの維持費/年 |")
    print("|" + "---|" * 6)
    for key in sorted(infra, key=lambda k: (k[0], k[1], order.index(k[2]))):
        a, b, c = infra[key]
        print(f"| {key[0]} | {key[1]} | {key[2]} | {a:,.0f} | {b:,.0f} | {c:,.0f} |")
    print()
    print("| 年 | 場面 | 編成 | 今/手本（元が取れる年の比） | 50% の比 |")
    print("|" + "---|" * 5)
    for (year, scene, no, variant), r in sorted(table.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2])):
        if variant != "now" or (year, scene, no, "hand") not in table:
            continue
        h = table[(year, scene, no, "hand")]

        def ratio(k, pk):
            if r[k] and h[k]:
                return f"{r[k] / h[k]:.2f}"
            return f"{years(r[k], r[pk])} / {years(h[k], h[pk])}"
        print(f"| {year} | {scene} | {no} {r['vehicles']} | {ratio('payback', 'profit')} | {ratio('half_payback', 'half_profit')} |")


if __name__ == "__main__":
    main()
