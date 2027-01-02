"""車両（編成）ごとの損益分岐の乗車率 L* を年ごとに出す（#745。指標と上限は docs/balance.md の 5 章）。MIT License。

    python -X utf8 tools/lstar.py                        # 全部の編成の一覧（Markdown の表）
    python -X utf8 tools/lstar.py --over                 # 現役の間の最大が 100% を超える物だけ
    python -X utf8 tools/lstar.py --years 1960 2000 2040 # その年の L* も出す

読むのは objects/vehicle/ と objects/goods/goods.yaml と config/speedbonus.tab だけ。

式（docs/revenue.md の 2・7 章。丸め方は本体と同じ整数の切り捨て）:
  L* = κ × C ÷ (R × cap)
  C  = 編成の runningcost の和 ÷ 100
  R  = value × max(125, 1000 + (⌊100v / v_ref⌋ − 100) × speed_bonus) ÷ 3000 ÷ 100
  v  = 編成の speed の最小と、出力と重さで出せる速さの低い方（道の制限は入れない。飛行機は speed の最小だけ）
       出せる速さは本体の convoi_t::calc_speedbonus_kmh と同じ整数の計算（平らな直線。本体は坂を運賃の速さに数えない）。
       重さは、旅客・郵便（catg 0）はいつも満員、ほかの貨物は乗車率 L*（100% まで）の分。電化の機関車は架線がある前提
  v_ref = speedbonus.tab のその waytype の行を月で直線に補う（飛行機は air_wt。OTRP は air を読まない）

編成・κ・見る期間の決めは、下の定数の所だけに書く。
"""
import argparse
import glob
import os
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREFIX = "pak256_"

# 機関車に付ける客車・貨車の両数（docs/balance.md の 5.1。pak128 との比べと同じ 4 両）
N_CARS = 4
# 機関車に付ける車両。連結の指定（constraint）で付けられても、気動車・電車の付随車は入れない（気動車・電車の側で数える）。
# その月に買える物が 2 つ以上あれば、L* が小さい方で数える（客車の世代 1 は 1961 年に引退し、2 形が 1951 年から買える）
PASSENGER_CARS = {
    "track": ("pak256_passenger_coach", "pak256_passenger_coach_2"),
    "maglev_track": ("pak256_wide_wooden_coach", "pak256_wide_passenger_coach", "pak256_wide_double_deck_coach"),
    "narrowgauge_track": ("pak256_narrow_passenger_coach",),
}
MAIL_CARS = {"track": ("pak256_mail_van",)}
FREIGHT_CARS = {
    "track": ("pak256_coal_wagon", "pak256_oil_wagon", "pak256_log_wagon", "pak256_steel_wagon", "pak256_mixed_wagon",
              "pak256_rail_container_wagon", "pak256_rail_hopper_wagon", "pak256_rail_oil_wagon_1980"),
    "maglev_track": ("pak256_wide_mixed_wagon", "pak256_wide_coal_wagon", "pak256_wide_log_wagon", "pak256_wide_oil_wagon", "pak256_wide_steel_wagon", "pak256_wide_hopper_wagon", "pak256_wide_double_stack_wagon"),
    "narrowgauge_track": ("pak256_narrow_mixed_wagon", "pak256_narrow_coal_wagon", "pak256_narrow_log_wagon"),
    "monorail_track": ("pak256_monorail_container_wagon", "pak256_monorail_coal_wagon", "pak256_monorail_oil_wagon"),
    "water": ("pak256_barge_bulk", "pak256_barge_oil", "pak256_barge_log", "pak256_barge_furniture", "pak256_barge_steel"),   # 押し船が押すはしけ（#1277）
}
BARGES = 3   # 押し船 1 隻のはしけの数（この数を満載で押せる出力にしてある）
# 気動車・電車の組。気動車は単車でも走る（docs/records/2026-12-19_railcar-single-range.md）ので、単車と付随車 1 両の両方を数える。
# 電車は電動車 1 両 + 付随車 1 両の組で数える（docs/records/2026-12-20_emu-gen2.md）
RAILCAR_TRAILERS = {
    "pak256_railcar": "pak256_railcar_trailer",
    "pak256_railcar_2": "pak256_railcar_trailer_2",
    "pak256_emu": "pak256_emu_trailer",
    "pak256_emu_2": "pak256_emu_trailer_2",
    "pak256_rail_emu_2005": "pak256_rail_emu_trailer_2005",
}
PAIR_ONLY = ("pak256_emu", "pak256_emu_2", "pak256_rail_emu_2005")
# 並びの決まった編成（#1089。高速の電車は中間車の数が自由で、この形は代表の 4 両。最小の 3 両は test_lstar が見る。中間車 8 両以上は重くなって上限を超える）。部品の 1 両ずつは数えない。先頭 → (続く車両, 両数)
FORMATIONS = {
    "pak256_express_emu_lead": ("express_emu 4 両", (("pak256_express_emu_middle", 2), ("pak256_express_emu_tail", 1))),
    "pak256_super_express_emu_lead": ("super_express_emu 4 両", (("pak256_super_express_emu_middle", 2), ("pak256_super_express_emu_tail", 1))),
    "pak256_lowfloor_tram_front": ("lowfloor_tram 3 車体", (("pak256_lowfloor_tram_middle", 1), ("pak256_lowfloor_tram_rear", 1))),
    "pak256_tram_car_1982_front": ("tram_car_1982 2 車体", (("pak256_tram_car_1982_rear", 1),)),
    "pak256_tram_battery_front": ("tram_battery 3 車体", (("pak256_tram_battery_middle", 1), ("pak256_tram_battery_rear", 1))),
}
FORMATION_PARTS = {n for _, cars in FORMATIONS.values() for n, _ in cars}

# κ = 走った升 ÷ 運賃の升。飛行機のほかは 1（docs/balance.md の 5.1。測ったのは鉄道だけで、ほかは仮定）。
# 飛行機は停留所の間 AIR_DISTANCE 升の実測を、最高速さの級で当てる（docs/records/2026-12-19_air-kappa.md・2026-12-19_air-generations.md）
AIR_DISTANCE = 90
AIR_KAPPA = ((400, 1.74), (700, 1.87), (None, 2.05))
# 引退年の無い車両を見る最後の年（docs/balance.md の 5.3。その年の 12 月まで）。引退年のある車両は、買える月まで:
# 本体は引退の月（指定が無ければ引退年の 1 月）から買えなくする（descriptor/obj_base_desc.h の is_available）
LAST_YEAR = 2050
# 現役の間の L* の上限（%。docs/balance.md の 5.3。飛行機は引退年を整数の年に丸めたので、109 まで。#732）と、できれば超えない値
LIMIT = 100
AIR_LIMIT = 109
PREFERRED_LIMIT = 80
# 飛行機の登場年の L*（90 升。%）の目安。帯は持たない（site/spec/balance.md の「飛行機」）
AIR_TARGET = 80

# 登場年の L* の帯（%。docs/balance.md の 5.2。目安）。キーは (waytype, 旅客か)。
# 郵便・狭軌・広軌は pak128 に比べる区分が無い。飛行機の帯は上限と両立しないので見ない（5.3）
BANDS = {("road", True): (22, 24), ("road", False): (18, 38), ("track", True): (23, 67), ("track", False): (15, 44),
         ("tram_track", True): (9, 22), ("water", True): (31, 53), ("water", False): (31, 53),
         ("monorail_track", True): (4, 6)}


# 機関車 + 客車 4 両の、pak128 の多くが入る帯（%。合否には使わない。docs/balance.md の 5.2、site/spec/balance.md の表）
LOCO_BAND = (21, 43)


def band(vehicles, consist, first):
    """登場の月の L* が帯の「内」「下」「上」のどれか。比べる帯が無ければ None。"""
    h = vehicles[consist.head]
    freight = vehicles[consist.cars[0] if consist.cars else consist.head]["freight"]
    limits = None if freight == "Post" else BANDS.get((h["waytype"], freight == "Passagiere"))
    if limits is None:
        return None
    pct = round(first * 100)
    return "下" if pct < limits[0] else "上" if pct > limits[1] else "内"


def load_vehicles(root=ROOT):
    out = {}
    # 並びは OS によらない順（"/" にそろえて比べる。"electric_loco_2/" と "electric_loco_2000/" の前後が "\\" では逆になる。#1791）
    for path in sorted(glob.glob(os.path.join(root, "objects", "vehicle", "*", "*", "*.yaml")), key=lambda p: p.replace(os.sep, "/")):
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        for obj in data if isinstance(data, list) else [data]:
            if obj.get("obj") == "vehicle":
                out[obj["name"]] = obj
    return out


def load_goods(root=ROOT):
    with open(os.path.join(root, "objects", "goods", "goods.yaml"), encoding="utf-8") as f:
        return {g["name"]: g for g in yaml.safe_load(f)}


def load_speedbonus(root=ROOT):
    """waytype → [(年 × 12, 速さ), …]。"""
    rows = {}
    with open(os.path.join(root, "config", "speedbonus.tab"), encoding="utf-8") as f:
        for line in f:
            line = line.split("#")[0].strip()
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            nums = [int(x) for x in value.split(",") if x.strip()]
            rows[key.strip()] = [(nums[i] * 12, nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
    return rows


def v_ref(points, ym):
    """基準の速さ。ym = 年 × 12 + 月（0 始まり）。最初より前は最初、最後より後は最後の値。"""
    if ym < points[0][0]:
        return points[0][1]
    for (m0, s0), (m1, s1) in zip(points, points[1:]):
        if ym < m1:
            return s0 + int((s1 - s0) * (ym - m0) / (m1 - m0))  # C の整数の割り算（0 の側へ切り捨て）
    return points[-1][1]


def res_power(speed, power, weight):
    """本体の res_power（simconvoi.cc）。平らな直線で、摩擦の重さは全重量と同じ。speed は本体の内部の単位。"""
    return power - (speed * (weight * speed // 3125 + 1) // 2048 + weight * 64 // 1000)


def max_speed(power, weight, limit):
    """本体の convoi_t::calc_max_speed（二分法。内部の単位）。"""
    if res_power(limit, power, weight) >= 0:
        return limit
    low, high = 1, limit
    p_low = res_power(low, power, weight)
    if p_low <= 0:
        return 1
    while high - low > (64 // 5) // 2:  # kmh_to_speed(1) / 2
        mid = (low + high) // 2
        if mid == low:
            break
        p_mid = res_power(mid, power, weight)
        if p_low * p_mid <= 0:
            high = mid
        else:
            p_low, low = p_mid, mid
    return low


def speed_kmh(goods, members, load):
    """members = [(車両, 両数), …] の、運賃に使う速さ（km/h）。load は乗車率（catg 0 でない貨物の重さだけに使う）。"""
    top = min(v["speed"] for v, _ in members)
    power = sum(v.get("power", 0) * (v.get("gear", 100) * 64 // 100) * n for v, n in members)  # makeobj の gear は 64 で 100%
    weight = 0
    for v, n in members:
        unit = int(v.get("weight", 0) * 1000 + 0.5)  # kg
        if v.get("payload", 0):
            good = goods[v["freight"]]
            cargo = v["payload"] * good["weight_per_unit"]
            unit += cargo if good.get("catg", 0) == 0 else int(cargo * load)
        weight += unit * n
    return (max_speed(power, weight, top * 64 // 5) * 5 + 31) >> 6  # kmh_to_speed と speed_to_kmh


def kappa(waytype, speed):
    if waytype != "air":
        return 1.0
    return next(k for limit, k in AIR_KAPPA if limit is None or speed < limit)


def months(vehicle):
    """買える月の範囲（最初の月, 最後の月）。"""
    retire = month_of(vehicle, "retire")
    return month_of(vehicle, "intro"), LAST_YEAR * 12 + 11 if retire is None else retire - 1


def month_of(vehicle, key, default=None):
    """intro / retire を年 × 12 + 月（0 始まり）にする。月の指定が無ければ 1 月。年の指定が無ければ default。"""
    year = vehicle.get(key + "_year")
    if year is None:
        return default
    return year * 12 + vehicle.get(key + "_month", 1) - 1


class Consist:
    """編成の 1 つの形。head が先頭、cars は付ける車両の候補（月ごとに L* の小さい方）。"""

    def __init__(self, label, head, cars=(), count=0, extra=()):
        self.extra = tuple(extra)   # 並びの決まった編成の、続く車両 (名前, 両数)
        self.label = label
        self.head = head
        self.cars = tuple(cars)
        self.count = count


def short(name):
    return name[len(PREFIX):] if name.startswith(PREFIX) else name


def consists(vehicles):
    """車両の表から、数える編成の一覧を作る。"""
    out = []
    for name, v in vehicles.items():
        way = v["waytype"]
        if name in FORMATIONS:
            label, extra = FORMATIONS[name]
            out.append(Consist(label, name, extra=extra))
        elif name in FORMATION_PARTS:
            continue
        elif v.get("power", 0) > 0 and v.get("payload", 0) == 0:  # 機関車
            for table, kind, split in ((PASSENGER_CARS, "客車", False), (MAIL_CARS, "郵便車", False),
                                       (FREIGHT_CARS, "貨車", True)):
                # 機関車と同じ時期に買える物だけ（引退した車両と、まだ無い車両は組めない）
                cars = [c for c in table.get(way, ()) if c in vehicles and max(months(vehicles[c])[0], months(v)[0]) <= min(months(vehicles[c])[1], months(v)[1])]
                groups = [[c] for c in cars] if split else ([cars] if cars else [])
                for group in groups:
                    what = short(group[0]) if split else kind
                    n = BARGES if way == "water" else N_CARS
                    out.append(Consist(f"{short(name)} + {what}×{n}", name, group, n))
        elif v.get("power", 0) > 0:
            if name not in PAIR_ONLY:
                out.append(Consist(short(name), name))
            trailer = RAILCAR_TRAILERS.get(name)
            if trailer in vehicles:
                out.append(Consist(f"{short(name)} + {short(trailer)}", name, (trailer,), 1))
    return out


def lstar(vehicles, goods, speedbonus, head, car, count, ym, extra=()):
    """1 つの月の L*。car が None なら head の 1 両だけ。"""
    h = vehicles[head]
    members = [(h, 1)] + ([(vehicles[car], count)] if car else []) + [(vehicles[n], k) for n, k in extra]
    carrier = vehicles[car] if car else h
    good = goods[carrier["freight"]]
    cap = sum(m.get("payload", 0) * n for m, n in members)
    cost = sum(m.get("runningcost", 0) * n for m, n in members) / 100
    way = h["waytype"]
    base = v_ref(speedbonus["air_wt" if way == "air" else way], ym)

    def at(speed):
        factor = max(125, 1000 + (100 * speed // base - 100) * good.get("speed_bonus", 0))
        return kappa(way, speed) * cost / (good["value"] * factor / 3000 / 100 * cap)

    if way == "air":  # 本体は飛行機の速さを出力と重さで下げない
        return at(min(m["speed"] for m, _ in members))
    # 貨物の重さは L* の分なので、L* が落ち着くまで繰り返す（空の重さから始める。重いほど L* は上がる一方）
    load = 0.0
    while True:
        x = at(speed_kmh(goods, members, load))
        if min(x, 1.0) <= load:
            return x
        load = min(x, 1.0)


def series(vehicles, goods, speedbonus, consist):
    """先頭の車両が買える月ごとの [(ym, L*)]。付けられる車両が買えない月は飛ばす。"""
    start, end = months(vehicles[consist.head])
    out = []
    for ym in range(start, end + 1):
        if consist.cars:
            now = [c for c in consist.cars if months(vehicles[c])[0] <= ym <= months(vehicles[c])[1]]
            values = [lstar(vehicles, goods, speedbonus, consist.head, c, consist.count, ym) for c in now]
        else:
            values = [lstar(vehicles, goods, speedbonus, consist.head, None, 0, ym, consist.extra)]
        if values:
            out.append((ym, min(values)))
    return out


def summarize(points):
    """最初の月の L*、最大（と年）、80%・100% を超え始める年。"""
    peak_ym, peak = max(points, key=lambda p: p[1])
    over = lambda limit: next((ym // 12 for ym, x in points if x > limit), None)  # noqa: E731
    return {"first": points[0][1], "peak": peak, "peak_year": peak_ym // 12, "over80": over(0.8), "over100": over(1.0)}


def rows(root=ROOT):
    vehicles, goods, speedbonus = load_vehicles(root), load_goods(root), load_speedbonus(root)
    for consist in consists(vehicles):
        points = series(vehicles, goods, speedbonus, consist)
        if points:
            head = vehicles[consist.head]
            summary = summarize(points)
            yield dict(summary, consist=consist, points=points, band=band(vehicles, consist, summary["first"]),
                       intro=points[0][0] // 12, retire=head.get("retire_year"))  # 付ける車両が後で出る編成は、その年


def main(argv=None):
    ap = argparse.ArgumentParser(description="損益分岐の乗車率 L* の表")
    ap.add_argument("--over", action="store_true", help="現役の間の最大が 100%% を超える編成だけ")
    ap.add_argument("--years", type=int, nargs="*", default=[], help="その年の 1 月の L* の列を足す")
    args = ap.parse_args(argv)
    head = ["編成", "登場", "引退", "登場の L*", "帯", "最大（年）", "80% 超", "100% 超"] + [str(y) for y in args.years]
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    for r in rows():
        if args.over and r["over100"] is None:
            continue
        at = dict(r["points"])
        cells = [r["consist"].label, str(r["intro"]), str(r["retire"] or "なし"), f"{r['first']:.0%}",
                 r["band"] or "—", f"{r['peak']:.0%}（{r['peak_year']}）", str(r["over80"] or "—"), str(r["over100"] or "—")]
        cells += [f"{at[y * 12]:.0%}" if y * 12 in at else "—" for y in args.years]
        print("| " + " | ".join(cells) + " |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
