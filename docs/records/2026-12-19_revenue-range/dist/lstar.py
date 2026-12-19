"""損益分岐の乗車率 L* を pak64・pak128・pak256 の車両ごとに出す（#708。式は docs/revenue.md の 2・3・7 章）。

    python -I lstar.py            # この置き場の input/ を読み、lstar.csv・lstar_tables.txt・lstar_lines.csv を書く

標準ライブラリだけで動く。入力（input/ の写し）:
  values.csv・goods.csv（#707 の docs/records/2026-12-19_pak-value-compare/ の写し）
  speedbonus_pak64.tab  : simupak64-125-0 を展開した写し（E:/dev/simu_map_editor/.validation/otrp-source/build/no-font-runtime/pak/config/。
                          車両 297 台の名前が values.csv の pak64 と全部一致、日付 2026-10-23）
  speedbonus_pak128.tab : simutrans/pak128 3e0530b2 の pak128.prototype/config/speedbonus.tab（gh api の値と同じ）
  speedbonus_pak256.tab : pak256 の config/speedbonus.tab

式:
  v_ref(ym) = 行の点 (年*12, 速さ) の間を月で直線に補い、整数に切り捨て（最初より前は最初、最後より後は最後）
  kmh_base  = floor(100*v / v_ref) - 100
  係数      = max(125, 1000 + kmh_base * speed_bonus)       （bonus_basefactor は 3 つとも 125）
  R         = value * 係数 / 3000 / 100                     （クレジット/人・升）
  C         = Σ runningcost / 100                           （クレジット/升）
  L*        = κ * C / (R * cap)                             （κ: 飛行機 1.8、ほか 1.0）
飛行機の v_ref:
  avg = その月に買える同じ pak の飛行機（power > 0、登場 <= 月 < 引退）の speed の整数平均（OTRP の動き。行名が air_wt のため air= は読まれない）
  row = speedbonus.tab の air= の行（本家 Simutrans の動き）
"""
import csv
import math
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
INP = os.path.join(HERE, "input")

KAPPA = {"air": 1.8}
N_CARS = 4
N_CARS_ALT = 8
WINDOW = 10  # 客車・貨車を拾う登場年の幅（±年）

TAB_KEY = {"road": "road", "track": "track", "water": "water", "air": "air", "tram": "tram_track",
           "monorail": "monorail_track", "narrow": "narrowgauge_track", "maglev": "maglev_track"}

ERAS = [("〜1929", -9999, 1930), ("1930〜59", 1930, 1960), ("1960〜89", 1960, 1990), ("1990〜", 1990, 99999)]
CLASSES = ["道路旅客", "道路貨物", "線路旅客", "線路貨物", "路面電車", "船", "飛行機", "モノレール"]
PAKS = ["pak64", "pak128", "pak256"]


def fnum(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def load_tab(path):
    rows = {}
    for line in open(path, encoding="utf-8", errors="replace"):
        line = line.split("#")[0].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        nums = [int(x) for x in v.replace(" ", "").split(",") if x]
        rows[k.strip()] = [(nums[i] * 12, nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
    return rows


def interp(points, ym):
    if ym <= points[0][0]:
        return points[0][1]
    if ym >= points[-1][0]:
        return points[-1][1]
    for (y0, s0), (y1, s1) in zip(points, points[1:]):
        if y0 <= ym < y1:
            return s0 + (s1 - s0) * (ym - y0) // (y1 - y0)
    return points[-1][1]


def ym_of(year):
    return int(round(year * 12))


def factor(v, vref, sb):
    kmh_base = (100 * int(v)) // int(vref) - 100
    return max(125, 1000 + kmh_base * sb)


def fare(value, f):
    return value * f / 3000 / 100


class Pak:
    def __init__(self, name, vehicles, goods, tab):
        self.name = name
        self.veh = vehicles
        self.goods = goods
        self.tab = tab
        self.air = [v for v in vehicles if v["waytype"] == "air" and v["power"] > 0 and v["speed"] > 0]

    def vref(self, waytype, ym, air_mode):
        if waytype == "air" and air_mode == "avg":
            sp = [a["speed"] for a in self.air
                  if ym_of(a["intro"]) <= ym and (a["retire"] is None or ym < ym_of(a["retire"]))]
            if sp:
                return int(sum(sp)) // len(sp), len(sp)
            return None, 0
        pts = self.tab.get(TAB_KEY[waytype])
        if not pts:
            return None, 0
        return interp(pts, ym), 0


def load():
    goods = {}
    for g in csv.DictReader(open(os.path.join(INP, "goods.csv"), encoding="utf-8")):
        goods.setdefault(g["pak"], {})[g["name"]] = {"value": float(g["value"]), "sb": int(float(g["speed_bonus"])),
                                                      "catg": int(float(g["catg"]))}
    veh = {p: [] for p in PAKS}
    for r in csv.DictReader(open(os.path.join(INP, "values.csv"), encoding="utf-8")):
        d = dict(r)
        for k in ("payload", "speed", "power", "runningcost", "intro", "retire", "length"):
            d[k] = fnum(r[k])
        d["payload"] = d["payload"] or 0
        d["power"] = d["power"] or 0
        d["runningcost"] = d["runningcost"] or 0
        veh[r["pak"]].append(d)
    paks = {}
    for p in PAKS:
        paks[p] = Pak(p, veh[p], goods[p], load_tab(os.path.join(INP, f"speedbonus_{p}.tab")))
    return paks


def cargo_kind(freight):
    if freight == "Passagiere":
        return "旅客"
    if freight == "Post":
        return "郵便"
    if freight in ("None", "", None):
        return None
    return "貨物"


def klass(waytype, kind):
    if kind == "郵便":
        return "郵便（8 区分の外）"
    if waytype == "road":
        return "道路旅客" if kind == "旅客" else "道路貨物"
    if waytype == "track":
        return "線路旅客" if kind == "旅客" else "線路貨物"
    if waytype == "tram":
        return "路面電車" if kind == "旅客" else "路面電車（貨物・8 区分の外）"
    if waytype == "water":
        return "船"
    if waytype == "air":
        return "飛行機" if kind == "旅客" else "飛行機（貨物・8 区分の外）"
    if waytype == "monorail":
        return "モノレール" if kind == "旅客" else "モノレール（貨物・8 区分の外）"
    if waytype == "narrow":
        return "狭軌（pak256 だけ）"
    if waytype == "maglev":
        return "広軌（pak256 だけ）"
    return waytype


def era_of(year):
    for name, a, b in ERAS:
        if a <= year < b:
            return name
    return None


def goods_for(pak, kind, own):
    if kind == "旅客":
        return "Passagiere"
    if kind == "郵便":
        return "Post"
    return "Kohle"


def calc(pak, waytype, ym, v, cap, rc_sum, goods_name, air_mode):
    g = pak.goods[goods_name]
    vref, nav = pak.vref(waytype, ym, air_mode)
    if vref is None:
        return None
    f = factor(v, vref, g["sb"])
    r = fare(g["value"], f)
    c = rc_sum / 100
    kappa = KAPPA.get(waytype, 1.0)
    ls = kappa * c / (r * cap) if cap > 0 and r > 0 else None
    return {"vref": vref, "n_air_avg": nav, "factor": f, "fare": r, "cost": c, "kappa": kappa, "lstar": ls}


def med(xs):
    return statistics.median(xs) if xs else None


def wagons_for(pak, loco, kind):
    """機関車の登場年 ±WINDOW 年の、同じ pak・同じ waytype の客車（旅客）または貨車（旅客・郵便以外）。"""
    out = []
    for w in pak.veh:
        if w["waytype"] != loco["waytype"] or w["power"] > 0 or w["payload"] <= 0 or w["speed"] is None:
            continue
        k = cargo_kind(w["freight"])
        if k != kind:
            continue
        out.append(w)
    near = [w for w in out if abs(w["intro"] - loco["intro"]) <= WINDOW]
    rule = f"±{WINDOW}年"
    if pak.name == "pak256":
        # pak256 は客車・貨車が 1930 年の物だけ。代表の客車・貨車を名指しで使う（旅客 = 客車、貨物 = 石炭車。狭軌・広軌は混載車）。
        names = {"旅客": ["pak256_passenger_coach"],
                 "貨物": ["pak256_coal_wagon", "pak256_narrow_mixed_wagon", "pak256_wide_mixed_wagon"]}[kind]
        near = [w for w in out if w["name"] in names]
        rule = "pak256 の代表車（" + "・".join(w["name"].replace("pak256_", "") for w in near) + "）"
    return near, rule


def main():
    paks = load()
    rows = []
    skipped = {p: {} for p in PAKS}
    dropped = []

    def skip(p, why):
        skipped[p][why] = skipped[p].get(why, 0) + 1

    for p in PAKS:
        pak = paks[p]
        for v in pak.veh:
            if v["intro"] is None:
                skip(p, "登場年なし")
                continue
            if not v["speed"]:
                skip(p, "速さ 0")
                continue
            if v["power"] > 0 and v["runningcost"] < 1:
                skip(p, "運行費 0 の動力車（#707 と同じく除く）")
                dropped.append(f"{p}:{v['name']}")
                continue
            ym = ym_of(v["intro"])
            wt = v["waytype"]
            modes = ["avg", "row"] if wt == "air" else ["row"]
            if v["power"] > 0 and v["payload"] > 0:
                kind = cargo_kind(v["freight"])
                if kind is None:
                    skip(p, "動力・定員ありで貨物なし")
                    continue
                gname = goods_for(pak, kind, v["freight"])
                base = {"pak": p, "name": v["name"], "kind": "自走", "waytype": wt, "cargo": kind,
                        "class": klass(wt, kind), "intro": v["intro"], "retire": v["retire"],
                        "goods_used": gname, "own_goods": v["freight"], "speed_v": v["speed"],
                        "cap": v["payload"], "runningcost_sum": v["runningcost"], "consist": v["name"],
                        "n_wagons_pool": "", "wagon_rule": ""}
                for m in modes:
                    res = calc(pak, wt, ym, v["speed"], v["payload"], v["runningcost"], gname, m)
                    if res is None:
                        skip(p, f"基準の速さなし（{wt}）")
                        continue
                    row = dict(base, air_mode=m if wt == "air" else "", **res)
                    # 自分の貨物で出した L*（貨物だけ。親が石炭の代表から切り替えられるように）
                    if kind == "貨物" and v["freight"] in pak.goods:
                        o = calc(pak, wt, ym, v["speed"], v["payload"], v["runningcost"], v["freight"], m)
                        row["lstar_own_goods"] = o["lstar"] if o else None
                    else:
                        row["lstar_own_goods"] = row["lstar"]
                    rows.append(row)
            elif v["power"] > 0 and v["payload"] <= 0:
                if wt not in ("track", "narrow", "maglev"):
                    skip(p, f"定員 0 の動力車（{wt}。編成を作らない）")
                    continue
                for kind in ("旅客", "貨物"):
                    pool, rule = wagons_for(pak, v, kind)
                    if not pool:
                        skip(p, f"機関車 + {kind}: 近い年の車両なし")
                        continue
                    wp = med([w["payload"] for w in pool])
                    wr = med([w["runningcost"] for w in pool])
                    ws = med([w["speed"] for w in pool])
                    vv = min(v["speed"], ws)
                    gname = goods_for(pak, kind, None)
                    for n, tag in ((N_CARS, ""), (N_CARS_ALT, "_8")):
                        res = calc(pak, wt, ym, vv, n * wp, v["runningcost"] + n * wr, gname, "row")
                        if res is None:
                            break
                        if tag == "":
                            row = {"pak": p, "name": v["name"], "kind": f"機関車+{N_CARS}両", "waytype": wt,
                                   "cargo": kind, "class": klass(wt, kind), "intro": v["intro"],
                                   "retire": v["retire"], "goods_used": gname, "own_goods": "",
                                   "speed_v": vv, "cap": n * wp, "runningcost_sum": v["runningcost"] + n * wr,
                                   "consist": f"{v['name']} + 中央値の車両×{n}（定員 {wp:g}・運行費 {wr:g}・速さ {ws:g}）",
                                   "n_wagons_pool": len(pool), "wagon_rule": rule, "air_mode": "", **res}
                            row["lstar_own_goods"] = ""
                        else:
                            row["lstar_8cars"] = res["lstar"]
                    else:
                        rows.append(row)
            else:
                skip(p, "動力 0（客車・貨車・付随車）" if v["payload"] > 0 else "動力 0・定員 0")

    # 自分の消した 8 両の列を 4 両の行へ（自走は空）
    cols = ["pak", "name", "kind", "class", "waytype", "cargo", "intro", "retire", "air_mode", "vref", "n_air_avg",
            "speed_v", "factor", "goods_used", "fare", "cost", "cap", "runningcost_sum", "kappa", "lstar",
            "lstar_8cars", "lstar_own_goods", "own_goods", "consist", "n_wagons_pool", "wagon_rule"]
    with open(os.path.join(HERE, "lstar.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            out = dict(r)
            for k in ("vref", "fare", "cost", "lstar", "lstar_8cars", "lstar_own_goods", "cap"):
                if isinstance(out.get(k), float):
                    out[k] = round(out[k], 6)
            w.writerow(out)

    # 図・表に使う行: 飛行機は pak256 = avg（OTRP の今）、pak64・pak128 = row（本家で設計された値）
    def primary(r):
        if r["waytype"] != "air":
            return True
        return r["air_mode"] == ("avg" if r["pak"] == "pak256" else "row")

    prim = [r for r in rows if primary(r) and r["lstar"] is not None]

    lines = []
    P = lines.append
    P("== 検算（docs/revenue.md 5・7 章の例）==")
    check(paks, P)
    P("")
    P("== 除いた車両（件数）==")
    for p in PAKS:
        P(f"{p}: " + "、".join(f"{k} {n}" for k, n in sorted(skipped[p].items())))
    P("運行費 0 で除いた動力車: " + "、".join(dropped))
    P("")
    P("== L* の分布（pak64・pak128 の四分位。% 。飛行機は本家の air= の行。pak256 の飛行機は OTRP の買える機の平均）==")
    P("| 区分 | 年代 | 件数 64 / 128 | 64: 25・50・75% | 128: 25・50・75% | 中央値の比 128÷64 | 100%超 64 / 128 | pak256 の車両（L*・pak128 の区画での位置） |")
    P("|---|---|---|---|---|---|---|---|")
    summary = []
    for c in CLASSES:
        for e, a, b in ERAS:
            cell = {p: sorted(r["lstar"] * 100 for r in prim if r["class"] == c and a <= r["intro"] < b and r["pak"] == p)
                    for p in PAKS}
            if not any(cell.values()):
                continue
            q = {p: quart(cell[p]) for p in ("pak64", "pak128")}
            ratio = (q["pak128"][1] / q["pak64"][1]) if (q["pak64"] and q["pak128"]) else None
            s256 = []
            for r in sorted((r for r in prim if r["class"] == c and a <= r["intro"] < b and r["pak"] == "pak256"),
                            key=lambda r: r["lstar"]):
                pos = position(r["lstar"] * 100, cell["pak128"])
                s256.append(f"{short(r)} {r['lstar'] * 100:.0f}%（{pos}）")
            over = {p: (sum(1 for x in cell[p] if x > 100), len(cell[p])) for p in ("pak64", "pak128")}
            P(f"| {c} | {e} | {len(cell['pak64'])} / {len(cell['pak128'])} | {fq(q['pak64'])} | {fq(q['pak128'])} | "
              f"{'' if ratio is None else f'{ratio:.2f}'} | {over['pak64'][0]} / {over['pak128'][0]} | {'、'.join(s256)} |")
            summary.append({"class": c, "era": e, "n64": len(cell["pak64"]), "n128": len(cell["pak128"]),
                            "n256": len(cell["pak256"]),
                            "med64": q["pak64"][1] if q["pak64"] else None,
                            "med128": q["pak128"][1] if q["pak128"] else None,
                            "med256": statistics.median(cell["pak256"]) if cell["pak256"] else None})
    P("")
    P("== 100% を超える（満員でも赤字）車両の割合（8 区分の全部、図・表と同じ行）==")
    for p in PAKS:
        xs = [r for r in prim if r["pak"] == p and r["class"] in CLASSES]
        n = sum(1 for r in xs if r["lstar"] > 1)
        P(f"{p}: {n} / {len(xs)} = {100 * n / len(xs):.1f}%")
        for c in CLASSES:
            ys = [r for r in xs if r["class"] == c]
            if ys:
                m = sum(1 for r in ys if r["lstar"] > 1)
                P(f"    {c}: {m} / {len(ys)}")
    P("")
    P("== 飛行機の基準の速さ: air= の行と、買える機の平均（OTRP）の L* の中央値 ==")
    for p in PAKS:
        for mode in ("row", "avg"):
            xs = [r["lstar"] * 100 for r in rows if r["pak"] == p and r["class"] == "飛行機" and r["air_mode"] == mode]
            for e, a, b in ERAS:
                ys = [r["lstar"] * 100 for r in rows if r["pak"] == p and r["class"] == "飛行機" and r["air_mode"] == mode and a <= r["intro"] < b]
                if ys:
                    P(f"{p} {mode:3} {e}: 件数 {len(ys)} 中央値 {statistics.median(ys):.0f}% （100% 超 {sum(1 for y in ys if y > 100)}）")
            if xs:
                P(f"{p} {mode:3} 全部: 件数 {len(xs)} 中央値 {statistics.median(xs):.0f}%（κ=1 なら {statistics.median(xs) / 1.8:.0f}%）"
                  f" 100% 超: κ1.8 {sum(1 for x in xs if x > 100)}・κ1.0 {sum(1 for x in xs if x > 180)}・κ1.9 {sum(1 for x in xs if x * 1.9 / 1.8 > 100)} / {len(xs)}")
    P("")
    P("== 機関車の編成: 4 両と 8 両の中央値（線路）==")
    for c in ("線路旅客", "線路貨物"):
        for e, a, b in ERAS:
            s = []
            for p in ("pak64", "pak128"):
                xs = [r for r in rows if r["pak"] == p and r["class"] == c and r["kind"].startswith("機関車") and a <= r["intro"] < b]
                if xs:
                    s.append(f"{p} 件数 {len(xs)} 4 両 {statistics.median(r['lstar'] for r in xs) * 100:.0f}% / 8 両 {statistics.median(r['lstar_8cars'] for r in xs) * 100:.0f}%")
            if s:
                P(f"{c} {e}: " + "、".join(s))
    P("")
    P("== 自走の車両と機関車の編成を分けた中央値（線路旅客）==")
    for e, a, b in ERAS:
        s = []
        for p in ("pak64", "pak128"):
            for kd in ("自走", "機関車"):
                xs = [r["lstar"] * 100 for r in prim if r["pak"] == p and r["class"] == "線路旅客" and r["kind"].startswith(kd) and a <= r["intro"] < b]
                if xs:
                    s.append(f"{p} {kd} {len(xs)} 台 {statistics.median(xs):.0f}%")
        if s:
            P(f"{e}: " + "、".join(s))
    P("")
    P("== 貨物を石炭でなく自分の貨物で出したときの中央値（自走の貨物）==")
    for c in ("道路貨物", "船"):
        for p in PAKS:
            xs = [r for r in prim if r["pak"] == p and r["class"] == c and r["cargo"] == "貨物"]
            if xs:
                own = [r["lstar_own_goods"] for r in xs if isinstance(r["lstar_own_goods"], float)]
                P(f"{c} {p}: 件数 {len(xs)} 石炭 {statistics.median(r['lstar'] for r in xs) * 100:.0f}% / 自分の貨物 {statistics.median(own) * 100:.0f}%")
    P("")
    P("== pak256 の全車両（図・表の行）==")
    for r in sorted((r for r in rows if r["pak"] == "pak256"), key=lambda r: (r["class"], r["name"], r["air_mode"])):
        P(f"{r['class']} {r['kind']} {r['name']} {r['cargo']} 登場 {r['intro']:.0f} v={r['speed_v']:g} v_ref={r['vref']} "
          f"係数 {r['factor']} 運賃 {r['fare']:.4f} 費用 {r['cost']:.2f} 定員 {r['cap']:g} κ {r['kappa']} "
          f"L* {r['lstar'] * 100:.0f}%" + (f"（8 両 {r['lstar_8cars'] * 100:.0f}%）" if r.get("lstar_8cars") else "")
          + (f" [air={r['air_mode']}]" if r["air_mode"] else ""))

    open(os.path.join(HERE, "lstar_tables.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    with open(os.path.join(HERE, "lstar_summary.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)

    # 図 2 の線: pak256 の数台の L*(y)、1930〜2040 年の 1 月
    sel = [("気動車", "pak256_railcar", None, None),
           ("バス", "pak256_bus", None, None),
           ("小型旅客機", "pak256_airliner", None, None),
           ("ディーゼル機関車 2 形 + 客車 2 両", "pak256_diesel_loco_2", "pak256_passenger_coach", 2)]
    pak = paks["pak256"]
    by = {v["name"]: v for v in pak.veh}
    with open(os.path.join(HERE, "lstar_lines.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["label", "year", "vref", "factor", "fare", "cost", "cap", "lstar", "buyable"])
        for label, head, wagon, n in sel:
            h = by[head]
            for y in range(1930, 2041):
                ym = y * 12
                if wagon:
                    wg = by[wagon]
                    vv = min(h["speed"], wg["speed"])
                    cap = n * wg["payload"]
                    rc = h["runningcost"] + n * wg["runningcost"]
                else:
                    vv, cap, rc = h["speed"], h["payload"], h["runningcost"]
                res = calc(pak, h["waytype"], ym, vv, cap, rc, "Passagiere", "avg")
                buy = ym_of(h["intro"]) <= ym and (h["retire"] is None or ym < ym_of(h["retire"]))
                w.writerow([label, y, res["vref"], res["factor"], round(res["fare"], 6), res["cost"], cap,
                            round(res["lstar"], 6), int(buy)])
    print("\n".join(lines))


def check(paks, P):
    pak = paks["pak256"]
    by = {v["name"]: v for v in pak.veh}
    cases = [("気動車 + 付随車 1930", "pak256_railcar", ["pak256_railcar_trailer"], 1930, 748, 0.0349, 0.49),
             ("ディーゼル機関車 2 形 + 客車 2 両 1960", "pak256_diesel_loco_2", ["pak256_passenger_coach"] * 2, 1960, 1306, 0.0609, 0.37),
             ("旧ディーゼル機関車 + 客車 2 両 1960", "pak256_diesel_loco", ["pak256_passenger_coach"] * 2, 1960, 838, 0.0391, None)]
    for label, h, ws, y, want_f, want_r, want_l in cases:
        vs = [by[h]] + [by[x] for x in ws]
        v = min(x["speed"] for x in vs)
        cap = sum(x["payload"] for x in vs)
        rc = sum(x["runningcost"] for x in vs)
        res = calc(pak, "track", y * 12, v, cap, rc, "Passagiere", "row")
        P(f"{label}: v_ref {res['vref']} 係数 {res['factor']}（文書 {want_f}）運賃 {res['fare']:.4f}（文書 {want_r}）"
          f" L* {res['lstar'] * 100:.0f}%" + (f"（文書 {want_l * 100:.0f}%）" if want_l else ""))
    for name, want in (("pak256_airliner", 0.0467), ("pak256_airliner_prop", 0.0811),
                       ("pak256_airliner_jet", 0.0685), ("pak256_airliner_large", 0.0475)):
        a = by[name]
        res = calc(pak, "air", ym_of(a["intro"]), a["speed"], a["payload"], a["runningcost"], "Passagiere", "avg")
        P(f"{name} {a['intro']:.0f}: 買える機の平均 {res['vref']}（{res['n_air_avg']} 機）係数 {res['factor']} 運賃 {res['fare']:.4f}（文書 {want}）"
          f" L*(κ1.8) {res['lstar'] * 100:.0f}%")


def quart(xs):
    if not xs:
        return None
    if len(xs) == 1:
        return (xs[0], xs[0], xs[0])
    q = statistics.quantiles(xs, n=4, method="inclusive")
    return (q[0], q[1], q[2])


def fq(q):
    return "" if q is None else f"{q[0]:.0f}・{q[1]:.0f}・{q[2]:.0f}"


def position(x, xs):
    if len(xs) < 3:
        return f"pak128 が {len(xs)} 台で位置は出さない"
    below = sum(1 for y in xs if y < x) + 0.5 * sum(1 for y in xs if y == x)
    pct = 100 * below / len(xs)
    qn = 1 + min(3, int(pct // 25))
    return f"下から {pct:.0f}%・第 {qn} 四分位"


SHORT = {"pak256_airliner": "小型旅客機", "pak256_airliner_jet": "ジェット", "pak256_airliner_large": "大型機",
         "pak256_airliner_prop": "プロペラ機", "pak256_monorail": "モノレール", "pak256_narrow_diesel_loco": "狭軌DL",
         "pak256_narrow_railcar": "狭軌気動車", "pak256_diesel_loco": "DL", "pak256_diesel_loco_2": "DL2形",
         "pak256_electric_loco": "EL", "pak256_railcar": "気動車", "pak256_steam_loco": "SL", "pak256_bus": "バス",
         "pak256_city_bus": "市バス", "pak256_coal_truck": "石炭トラック", "pak256_furniture_truck": "家具トラック",
         "pak256_log_truck": "丸太トラック", "pak256_mail_truck": "郵便車", "pak256_post_truck": "郵便車2",
         "pak256_sample_bus": "見本バス", "pak256_city_tram": "市電", "pak256_tram": "路面電車",
         "pak256_cargo_ship": "貨物船", "pak256_ferry": "フェリー", "pak256_large_ferry": "大型フェリー",
         "pak256_liner": "客船", "pak256_wide_diesel_loco": "広軌DL", "pak256_wide_railcar": "広軌気動車"}


def short(r):
    s = SHORT.get(r["name"], r["name"])
    if r["kind"].startswith("機関車"):
        s += "+客車" if r["cargo"] == "旅客" else "+貨車"
    return s


if __name__ == "__main__":
    main()
