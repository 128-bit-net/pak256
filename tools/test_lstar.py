"""損益分岐の乗車率 L* の道具（lstar.py）の検査と、現役の間の上限（docs/balance.md の 5.3）の検査。MIT License。"""
import copy
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lstar  # noqa: E402

# 上限（docs/balance.md の 5.3）。飛行機は表の値（%、四捨五入）で AIR_LIMIT まで
LIMIT = lstar.LIMIT
AIR_LIMIT = lstar.AIR_LIMIT

# 上限を超えている編成: ラベル → (今の現役の間の最大 %, 理由)。値は直していない（理由の欄の扱い。docs/balance.md の 5.3。#705）。
# 最大がこの数と違ったら落ちる（悪くなっても、良くなっても書き直す）。上限に収まったら、この一覧から外さないと落ちる
EXCEPTIONS = {
    "railcar": (147, "気動車の単車。1961 年に引退し、気動車 2 形が後継（#722）"),
    "wide_railcar": (123, "広軌の気動車の単車（定員 1.2 倍。#811）。1961 年に引退し、広軌の気動車 2 形が後継（#722・#726）"),
    "electric_loco_2 + 客車×4": (124, "引退年が無く、世代 3 が無い（#734・#705）"),
    "electric_loco_2 + 郵便車×4": (120, "引退年が無く、世代 3 が無い（#734・#705）"),
    "emu_2 + emu_trailer_2": (106, "2040 年だけ超える。引退年が無く、世代 3 が無い（#735・#705）"),
    "diesel_loco_2 + 客車×4": (179, "出力と重さで 92km/h に下がり、2005 年から超える。引退年が無く、世代 3 が無い（#752・#705）"),
    "diesel_loco_2 + 郵便車×4": (111, "出力と重さで 106km/h に下がる。引退年が無く、世代 3 が無い（#752・#705）"),
    "wide_diesel_loco_2 + 客車×4": (149, "広軌。客車の定員を 1.2 倍にして重くなり、出力と重さで 90km/h に下がる。2006 年から超える（#811・#752・#705）"),
}


def problems(vehicles, goods, speedbonus, exceptions=EXCEPTIONS):
    """上限の検査。直すべきことの一覧（空なら合格）。"""
    out, seen = [], set()
    for consist in lstar.consists(vehicles):
        points = lstar.series(vehicles, goods, speedbonus, consist)
        if not points:
            out.append(f"{consist.label}: 数える月が無い")
            continue
        peak_ym, peak = max(points, key=lambda p: p[1])
        pct, year = round(peak * 100), peak_ym // 12
        air = vehicles[consist.head]["waytype"] == "air"
        limit = AIR_LIMIT if air else LIMIT
        over = pct > limit if air else peak * 100 > limit
        seen.add(consist.label)
        known = exceptions.get(consist.label)
        if known is None:
            if over:
                out.append(f"{consist.label}: 現役の間の最大の L* が {pct}%（{year} 年）。上限 {limit}%。"
                           "引退年・後継・運行費を見直すか、tools/test_lstar.py の例外に理由つきで書く")
        elif not over:
            out.append(f"{consist.label}: 上限に収まった（{pct}%）。例外の一覧から外す")
        elif pct != known[0]:
            out.append(f"{consist.label}: 例外の最大が {known[0]}% でなく {pct}%（{year} 年）。例外の一覧と docs/balance.md の表を直す")
    out += [f"{label}: 例外の一覧にあるが、編成が無い" for label in exceptions if label not in seen]
    return out


class TestFormula(unittest.TestCase):
    def setUp(self):
        self.goods = {"Passagiere": {"value": 14, "speed_bonus": 18, "weight_per_unit": 85, "catg": 0}}
        self.bonus = {"track": [(1900 * 12, 50), (2000 * 12, 150)], "road": [(1900 * 12, 50)],
                      "air_wt": [(1900 * 12, 200)]}
        self.vehicles = {"head": dict(waytype="track", power=100000, payload=100, speed=100, runningcost=200,
                                      freight="Passagiere", intro_year=1950)}

    def test_v_ref_is_interpolated_by_month_and_truncated(self):
        points = self.bonus["track"]
        self.assertEqual(lstar.v_ref(points, 1800 * 12), 50)
        self.assertEqual(lstar.v_ref(points, 1950 * 12), 100)
        self.assertEqual(lstar.v_ref(points, 1950 * 12 + 11), 100)  # 100.9 は切り捨て
        self.assertEqual(lstar.v_ref(points, 2100 * 12), 150)

    def test_value(self):
        # v_ref 100 なので係数 1000。運賃 = 14 × 1000 / 3000 / 100、費用 2.00/升、定員 100
        x = lstar.lstar(self.vehicles, self.goods, self.bonus, "head", None, 0, 1950 * 12)
        self.assertAlmostEqual(x, 2.0 / (14 * 1000 / 3000 / 100 * 100))

    def test_factor_has_a_floor_of_125(self):
        self.vehicles["head"]["speed"] = 10
        x = lstar.lstar(self.vehicles, self.goods, self.bonus, "head", None, 0, 2000 * 12)
        self.assertAlmostEqual(x, 2.0 / (14 * 125 / 3000 / 100 * 100))

    def test_consist_uses_the_slowest_speed_and_sums_cost_and_capacity(self):
        self.vehicles["car"] = dict(waytype="track", payload=60, speed=60, runningcost=30, freight="Passagiere",
                                    intro_year=1950)
        x = lstar.lstar(self.vehicles, self.goods, self.bonus, "head", "car", 4, 1950 * 12)
        fare = 14 * (1000 + (60 - 100) * 18) / 3000 / 100
        self.assertAlmostEqual(x, 3.2 / (fare * 340))

    def test_weight_slows_the_train(self):
        self.vehicles["head"].update(power=1000, weight=100, payload=0)
        self.vehicles["car"] = dict(waytype="track", payload=100, weight=50, speed=100, freight="Passagiere")
        members = [(self.vehicles["head"], 1), (self.vehicles["car"], 4)]
        heavy = lstar.speed_kmh(self.goods, members, 0)
        self.assertLess(heavy, 100)
        self.assertEqual(heavy, lstar.speed_kmh(self.goods, members, 1))  # 旅客はいつも満員の重さ
        self.vehicles["head"]["gear"] = 150
        self.assertGreater(lstar.speed_kmh(self.goods, members, 0), heavy)

    def test_freight_weight_follows_the_load(self):
        goods = {"Kohle": {"value": 32, "speed_bonus": 0, "weight_per_unit": 1000, "catg": 2}}
        head = dict(power=500, weight=50, speed=100, freight="None")
        car = dict(payload=60, weight=10, speed=100, freight="Kohle")
        members = [(head, 1), (car, 4)]
        self.assertGreater(lstar.speed_kmh(goods, members, 0), lstar.speed_kmh(goods, members, 1))

    def test_lstar_counts_the_freight_weight_at_break_even(self):
        goods = {"Kohle": {"value": 32, "speed_bonus": 12, "weight_per_unit": 1000, "catg": 2}}
        vehicles = {"head": dict(waytype="track", power=1000, weight=50, speed=100, runningcost=1280, freight="None"),
                    "car": dict(waytype="track", payload=60, weight=10, speed=100, freight="Kohle")}
        x = lstar.lstar(vehicles, goods, self.bonus, "head", "car", 4, 1950 * 12)
        fare = lambda speed: 32 * (1000 + (speed - 100) * 12) / 3000 / 100 * 240  # noqa: E731
        speeds = [lstar.speed_kmh(goods, [(vehicles["head"], 1), (vehicles["car"], 4)], load) for load in (0, x, 1)]
        self.assertGreater(speeds[0], speeds[1])
        self.assertGreater(speeds[1], speeds[2])
        self.assertAlmostEqual(x, 12.8 / fare(speeds[1]))

    def test_series_uses_only_cars_that_can_be_bought_that_month(self):
        car = dict(waytype="track", payload=100, speed=100, runningcost=0, freight="Passagiere", intro_year=1950)
        self.vehicles["old"] = dict(car, retire_year=1951)
        self.vehicles["new"] = dict(car, intro_year=1952, payload=50)
        self.vehicles["head"]["retire_year"] = 1953
        consist = lstar.Consist("x", "head", ("old", "new"), 1)
        points = dict(lstar.series(self.vehicles, self.goods, self.bonus, consist))
        self.assertEqual(sorted({ym // 12 for ym in points}), [1950, 1952])  # 1951 年は買える車両が無い
        self.assertEqual(min(points), 1950 * 12)
        self.assertEqual(max(points), 1953 * 12 - 1)

    def test_summarize(self):
        s = lstar.summarize([(1950 * 12, 0.5), (1960 * 12, 0.81), (1970 * 12, 1.2), (1980 * 12, 1.1)])
        self.assertEqual(s, {"first": 0.5, "peak": 1.2, "peak_year": 1970, "over80": 1960, "over100": 1970})
        self.assertIsNone(lstar.summarize([(1950 * 12, 0.8)])["over80"])

    def test_band(self):
        consist = lstar.Consist("x", "head")
        self.assertEqual([lstar.band(self.vehicles, consist, x) for x in (0.22, 0.23, 0.67, 0.68)],
                         ["下", "内", "内", "上"])
        self.vehicles["head"]["freight"] = "Post"
        self.assertIsNone(lstar.band(self.vehicles, consist, 0.5))

    def test_air_kappa_depends_on_speed(self):
        self.assertEqual([lstar.kappa("air", s) for s in (399, 400, 699, 700)], [1.74, 1.87, 1.87, 2.05])
        self.assertEqual(lstar.kappa("road", 900), 1.0)

    def test_window_ends_before_the_retire_month(self):
        self.assertEqual(lstar.months(dict(intro_year=1950, retire_year=1960)), (1950 * 12, 1960 * 12 - 1))
        self.assertEqual(lstar.months(dict(intro_year=1950, intro_month=3, retire_year=1960, retire_month=7)),
                         (1950 * 12 + 2, 1960 * 12 + 5))
        self.assertEqual(lstar.months(dict(intro_year=1950)), (1950 * 12, lstar.LAST_YEAR * 12 + 11))


class TestSpeedbonusFrom1930(unittest.TestCase):
    """1930 年から後の道路と路面電車の基準の速さは pak128 の表と同じ（#1406 で足したのは、前の行だけ）。"""

    def test_same_as_pak128(self):
        table = lstar.load_speedbonus()
        pak128 = {"road": [(1920, 30), (1950, 50), (1970, 70), (2020, 100)],
                  "tram_track": [(1940, 50), (1970, 70), (1986, 76), (2025, 108)]}
        for way, points in pak128.items():
            want = [(y * 12, v) for y, v in points]
            for ym in range(1930 * 12, 2051 * 12):
                self.assertEqual(lstar.v_ref(table[way], ym), lstar.v_ref(want, ym), (way, ym // 12, ym % 12))


class TestRoadSpeedStep1920(unittest.TestCase):
    """道路の基準の速さは 1920 年 1 月に段で上がる（自動車の運賃を 1929 年とそろえる。#1446）。"""

    def test_step(self):
        road = lstar.load_speedbonus()["road"]
        self.assertEqual((lstar.v_ref(road, 1919 * 12 + 11), lstar.v_ref(road, 1920 * 12)), (14, 36))


class TestSpeed(unittest.TestCase):
    """本体の式の速さが、記録の実測（収入から逆算した速さ）と合うこと。車両の値を変えたら数を直す。"""

    @classmethod
    def setUpClass(cls):
        cls.vehicles, cls.goods = lstar.load_vehicles(), lstar.load_goods()

    def speed(self, head, car, count):
        v = self.vehicles
        return lstar.speed_kmh(self.goods, [(v["pak256_" + head], 1), (v["pak256_" + car], count)], 0)

    def test_matches_the_measured_speeds(self):
        self.assertEqual(self.speed("diesel_loco_2", "passenger_coach_2", 3), 103)  # 記録 2026-12-19_passenger-coach-gen2
        self.assertEqual(self.speed("diesel_loco_2", "passenger_coach", 3), 115)    # 同上（今の客車）
        self.assertEqual(self.speed("wide_diesel_loco_2", "wide_passenger_coach", 4), 90)  # 記録 2026-12-19_wide-coach は 92（逆算 91）。#811 で客車が重くなり 90
        self.assertEqual(self.speed("wide_diesel_loco", "wide_passenger_coach", 4), 83)    # 同上（逆算 83。#811 で客車が重くなり 83）


class TestLimit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vehicles, cls.goods, cls.bonus = lstar.load_vehicles(), lstar.load_goods(), lstar.load_speedbonus()

    def test_no_vehicle_exceeds_the_limit_while_in_service(self):
        self.assertEqual(problems(self.vehicles, self.goods, self.bonus), [])

    def test_every_vehicle_is_in_a_consist(self):
        used = set()
        for c in lstar.consists(self.vehicles):
            used.add(c.head)
            used.update(c.cars)
            used.update(n for n, _ in c.extra)  # 並びの決まった編成の続く車両（#1089）
        self.assertEqual(sorted(set(self.vehicles) - used), [], "lstar.py の編成の表に足す")

    def test_shortest_express_emu_stays_within_the_limit(self):
        # FORMATIONS は代表の 4 両だけなので、組める最小の 3 両（中間車 1 両）もここで見る（#1089）
        c = lstar.Consist("express_emu 3 両", "pak256_express_emu_lead",
                          extra=(("pak256_express_emu_middle", 1), ("pak256_express_emu_tail", 1)))
        peak = max(x for _, x in lstar.series(self.vehicles, self.goods, self.bonus, c))
        self.assertLessEqual(peak * 100, LIMIT)

    def test_shortest_super_express_emu_stays_within_the_limit(self):
        c = lstar.Consist("super_express_emu 3 両", "pak256_super_express_emu_lead",
                          extra=(("pak256_super_express_emu_middle", 1), ("pak256_super_express_emu_tail", 1)))
        peak = max(x for _, x in lstar.series(self.vehicles, self.goods, self.bonus, c))
        self.assertLessEqual(peak * 100, LIMIT)

    def test_super_express_emu_keeps_its_speed(self):
        # 4 両と 8 両は満員でも 240km/h で、高速の線路の制限を超えない（#1522）
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "infra", "rail", "pak256_rail_fast", "way.json"), encoding="utf-8") as f:
            limit = json.load(f)["dat"]["topspeed"]
        for n in (4, 8):
            cars = [(self.vehicles[f"pak256_super_express_emu_{p}"], k) for p, k in (("lead", 1), ("middle", n - 2), ("tail", 1))]
            self.assertEqual(lstar.speed_kmh(self.goods, cars, 1.0), limit, f"{n} 両")

    def broken(self, name, change):
        vehicles = copy.deepcopy(self.vehicles)
        change(vehicles[name])
        return problems(vehicles, self.goods, self.bonus)

    def test_fails_when_running_cost_is_raised(self):
        found = self.broken("pak256_bus", lambda v: v.update(runningcost=v["runningcost"] * 2))
        self.assertTrue(any(p.startswith("bus:") for p in found), found)

    def test_fails_when_a_retire_year_is_removed(self):
        found = self.broken("pak256_bus", lambda v: v.pop("retire_year"))
        self.assertTrue(any(p.startswith("bus:") for p in found), found)

    def test_fails_when_an_air_retire_year_is_removed(self):
        found = self.broken("pak256_airliner_prop", lambda v: v.pop("retire_year"))
        self.assertTrue(any(p.startswith("airliner_prop:") for p in found), found)

    def test_fails_when_an_excepted_vehicle_gets_worse(self):
        found = self.broken("pak256_electric_loco_2", lambda v: v.update(runningcost=v["runningcost"] + 20))
        self.assertTrue(any(p.startswith("electric_loco_2 ") for p in found), found)

    def test_fails_when_an_exception_is_no_longer_needed(self):
        found = self.broken("pak256_emu_2", lambda v: v.update(runningcost=v["runningcost"] // 2))
        self.assertTrue(any("例外の一覧から外す" in p for p in found), found)


if __name__ == "__main__":
    unittest.main()
