"""サイトの「収支を試す」の検査（#1563）。MIT License。

- data.json が、車両の表・speedbonus.tab・lstar.py から書き出した物と同じ。
- 頁の計算（calc.mjs。Node で流す）が、全部の手本といくつかの年、でたらめに変えた値で、lstar.py と同じ結果を出す。
- 頁の「目安に入る運行費」の両端が、lstar.py の帯の判定と合う。

Node は CI（ubuntu-latest）に入っている版を使う。手元に無ければ、計算の照らし合わせは飛ばす。
"""
import copy
import json
import os
import random
import shutil
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import cost_sim  # noqa: E402
import lstar  # noqa: E402

NODE = shutil.which("node")
RUNNER = os.path.join(HERE, "cost_sim_run.mjs")


def run_page(questions):
    done = subprocess.run([NODE, RUNNER], input=json.dumps(questions).encode("utf-8"), capture_output=True, cwd=ROOT)
    if done.returncode:
        raise AssertionError(done.stderr.decode("utf-8", "replace"))
    return json.loads(done.stdout)


class TestData(unittest.TestCase):
    def test_data_is_up_to_date(self):
        self.assertEqual(cost_sim.read_out(), cost_sim.render(cost_sim.build_data()),
                         f"data.json が元と違う。{cost_sim.COMMAND} で書き直す")

    def test_templates_cover_every_consist(self):
        """編成と付ける車両の組が、一度も一緒に走れない組を除いて、全部手本にある。"""
        vehicles = lstar.load_vehicles()
        want = set()
        for c in lstar.consists(vehicles):
            for car in c.cars or (None,):
                names = [c.head] + ([car] if car else []) + [n for n, _ in c.extra]
                retire = min(vehicles[n].get("retire_year", 9999) for n in names)
                if retire > max(vehicles[n]["intro_year"] for n in names):
                    want.add("+".join(names))
        self.assertEqual({t["id"] for t in cost_sim.build_data()["templates"]}, want)

    def test_retire_of_a_later_car_counts(self):
        """後ろの車両が先頭より先に引退する編成は、その年が引退年（#1794）。"""
        vehicles, names = lstar.load_vehicles(), cost_sim.vehicle_list.load_names()
        vehicles["pak256_diesel_loco"]["retire_year"] = 2030
        vehicles["pak256_coal_wagon"]["retire_year"] = 1975
        (t,) = [t for t in cost_sim.templates(vehicles, names) if t["id"] == "pak256_diesel_loco+pak256_coal_wagon"]
        self.assertEqual(t["retire"], 1975)
        del vehicles["pak256_diesel_loco"]["retire_year"]
        (t,) = [t for t in cost_sim.templates(vehicles, names) if t["id"] == "pak256_diesel_loco+pak256_coal_wagon"]
        self.assertEqual(t["retire"], 1975)

    def test_a_later_car_can_drop_a_consist(self):
        """後ろの車両が、編成がそろう年までに引退する組は、手本に出さない（#1794）。"""
        vehicles, names = lstar.load_vehicles(), cost_sim.vehicle_list.load_names()
        vehicles["pak256_emu_trailer"]["retire_year"] = vehicles["pak256_emu"]["intro_year"]
        self.assertNotIn("pak256_emu+pak256_emu_trailer", {t["id"] for t in cost_sim.templates(vehicles, names)})

    def test_air_target_is_written_on_the_balance_page(self):
        with open(os.path.join(ROOT, "site", "spec", "balance.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn(f"約 {lstar.AIR_TARGET}%", text)
        self.assertIn(f"機関車 + 4 両は {lstar.LOCO_BAND[0]}〜{lstar.LOCO_BAND[1]}%", text)


@unittest.skipIf(NODE is None and not os.environ.get("CI"), "Node が無い")
class TestSameAsLstar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # node が読む 2 つは、pick_tests --record の表に入るように、ここでも開く
        for path in (RUNNER, os.path.join(os.path.dirname(cost_sim.OUT), "calc.mjs")):
            with open(path, "rb") as f:
                f.read()
        cls.vehicles, cls.goods, cls.bonus = lstar.load_vehicles(), lstar.load_goods(), lstar.load_speedbonus()
        with open(cost_sim.OUT, encoding="utf-8") as f:
            cls.data = json.load(f)

    def python(self, template, vehicles, ym):
        """手本の L*。lstar.lstar の呼び方に直す。"""
        groups = template["groups"]
        head, rest = groups[0][0], groups[1:]
        if len(rest) == 1 and head not in lstar.FORMATIONS:
            return lstar.lstar(vehicles, self.goods, self.bonus, head, rest[0][0], rest[0][1], ym)
        return lstar.lstar(vehicles, self.goods, self.bonus, head, None, 0, ym, tuple(map(tuple, rest)))

    def model_of(self, t, vehicles):
        """頁の model（calc.mjs の形）を、車両の表から作る。"""
        return {"way": t["way"], "good": next(vehicles[n]["freight"] for n, _ in t["groups"] if vehicles[n].get("payload")),
                "groups": [{"count": k, **{key: vehicles[n].get(key, 100 if key == "gear" else 0)
                                           for key in ("payload", "speed", "power", "gear", "weight", "runningcost", "cost")}}
                           for n, k in t["groups"]]}

    def months_of(self, template):
        start, end = lstar.months(self.vehicles[template["groups"][0][0]])
        picked = {start, start + 7, (start + end) // 2, end}
        picked.update(y * 12 for y in (1900, 1920, 1930, 1947, 1955, 1960, 1980, 2000, 2021, 2040, 2050) if start <= y * 12 <= end)
        return sorted(picked)

    def test_every_template_and_year(self):
        questions = [{"ask": "lstar", "template": t["id"], "months": self.months_of(t)} for t in self.data["templates"]]
        compared = 0
        for t, q, answers in zip(self.data["templates"], questions, run_page(questions)):
            for ym, a in zip(q["months"], answers):
                self.assertEqual(a["lstar"], self.python(t, self.vehicles, ym), f"{t['id']} {ym // 12} 年 {ym % 12 + 1} 月")
                compared += 1
        self.assertGreater(compared, 500)

    def test_consist_peak_matches_the_tool(self):
        """付ける車両が 1 つに決まる手本は、現役の間の最大も lstar.series と同じ。"""
        vehicles = self.vehicles
        picked, want = [], []
        for c in lstar.consists(vehicles):
            if len(c.cars) > 1 or (c.cars and lstar.months(vehicles[c.cars[0]])[0] > lstar.months(vehicles[c.head])[0]):
                continue
            points = lstar.series(vehicles, self.goods, self.bonus, c)
            if len(points) != lstar.months(vehicles[c.head])[1] - lstar.months(vehicles[c.head])[0] + 1:
                continue  # 付ける車両が先に引退して、途中の月が抜ける編成
            template = next(t for t in self.data["templates"]
                            if t["groups"][0][0] == c.head and [g[0] for g in t["groups"][1:]][:1] == list(c.cars or [n for n, _ in c.extra])[:1])
            head = vehicles[c.head]
            picked.append({"ask": "summary", "template": template["id"], "intro": head["intro_year"], "retire": head.get("retire_year")})
            want.append(lstar.summarize(points))
        self.assertGreater(len(picked), 50)
        for q, got, w in zip(picked, run_page(picked), want):
            self.assertEqual((got["peak"], got["peakYear"], got["over80"], got["over100"]),
                             (w["peak"], w["peak_year"], w["over80"], w["over100"]), q["template"])

    def test_changed_values(self):
        """頁で値を変えた場合。出力が足りない・重い貨物・速い飛行機などを、決まった種で選ぶ。"""
        rng = random.Random(1563)
        questions, want = [], []
        for _ in range(600):
            t = rng.choice(self.data["templates"])
            vehicles = copy.deepcopy(self.vehicles)
            name = t["groups"][0][0]
            v = vehicles[name]
            v.update(speed=rng.randint(10, 950), runningcost=rng.choice((0, rng.randint(1, 3000), 10 ** 6)),
                     power=rng.choice((0, rng.randint(1, 30), rng.randint(30, 4000))),
                     weight=rng.choice((0, rng.randint(1, 500), 12.3456)), gear=rng.randint(10, 200),
                     payload=v.get("payload", 0) and rng.randint(1, 900))
            start, end = lstar.months(self.vehicles[name])
            ym = rng.randint(start, end)
            model = self.model_of(t, vehicles)
            questions.append({"ask": "lstar", "model": model, "months": [ym]})
            want.append((t["id"], self.python(t, vehicles, ym)))
        for (template, w), (got,) in zip(want, run_page(questions)):
            self.assertEqual(got["lstar"], w, template)

    def test_band_and_verdict_match_lstar(self):
        """帯の選び方と、言葉が、lstar.band の「内・下・上」と合う。"""
        templates = {t["id"]: t for t in self.data["templates"]}
        picked, want = [], []
        for c in lstar.consists(self.vehicles):
            for car in c.cars[:1] or (None,):
                ids = [c.head] + ([car] if car else []) + [n for n, _ in c.extra]
                t = templates.get("+".join(ids))
                if t is None:
                    continue
                one = lstar.Consist(c.label, c.head, (car,) if car else (), c.count, c.extra)
                first = lstar.series(self.vehicles, self.goods, self.bonus, one)
                if not first or first[0][0] != t["intro"] * 12:
                    continue
                picked.append({"ask": "band", "template": t["id"]})
                want.append((t, first[0][0], lstar.band(self.vehicles, one, first[0][1])))
        self.assertGreater(len(picked), 90)
        bands = run_page(picked)
        marks = run_page([{"ask": "marks", "template": t["id"], "ym": ym, "band": b or [0, 0]} for (t, ym, _), b in zip(want, bands)])
        words = {"cheap": "下", "good": "内", "expensive": "上"}
        for (t, _, w), band, mark in zip(want, bands, marks):
            self.assertEqual(None if band is None else words[mark["state"]], w, t["id"])

    def test_costs_up_to_a_percent(self):
        """飛行機と帯の無い種類の答え（L* が何 % 以下になる運行費の最大）。"""
        picked = []
        for t in self.data["templates"]:
            ym = lstar.months(self.vehicles[t["groups"][0][0]])[0]
            picked.extend({"ask": "upto", "template": t["id"], "ym": ym, "pct": p} for p in (lstar.PREFERRED_LIMIT, lstar.LIMIT))
        templates = {t["id"]: t for t in self.data["templates"]}
        for q, got in zip(picked, run_page(picked)):
            t = templates[q["template"]]
            name = t["groups"][0][0]

            def pct(cost):
                vehicles = dict(self.vehicles)
                vehicles[name] = dict(vehicles[name], runningcost=cost)
                return round(self.python(t, vehicles, q["ym"]) * 100)

            if got is None:
                self.assertGreater(pct(0), q["pct"], t["id"])
            else:
                self.assertLessEqual(pct(got), q["pct"], t["id"])
                self.assertGreater(pct(got + 1), q["pct"], t["id"])

    def test_100_tiles(self):
        """乗車率が L* なら利益は 0。満員の収入は費用 ÷ L*。"""
        questions = [{"ask": "per100", "template": t["id"], "ym": t["intro"] * 12} for t in self.data["templates"]]
        for t, got in zip(self.data["templates"], run_page(questions)):
            if got["lstar"] > 1:
                continue
            even, full = got["even"], got["full"]
            self.assertAlmostEqual(even["profit"], 0, delta=even["cost"] * 1e-9 + 1e-9, msg=t["id"])
            if not any(self.vehicles[n].get("freight") not in (None, "None", "Passagiere", "Post") for n, _ in t["groups"]):
                self.assertAlmostEqual(full["revenue"], full["cost"] / got["lstar"], delta=full["cost"] * 1e-6, msg=t["id"])

    def test_yearly_and_overlap(self):
        t = self.data["templates"][0]
        head = self.vehicles[t["groups"][0][0]]
        (got,) = run_page([{"ask": "yearly", "template": t["id"], "intro": head["intro_year"], "retire": head.get("retire_year")}])
        self.assertEqual(got[0][0], head["intro_year"])
        self.assertEqual(got[-1][0], head["retire_year"] - 1 if head.get("retire_year") else lstar.LAST_YEAR)
        for year, x in got:
            self.assertEqual(x, self.python(t, self.vehicles, year * 12), year)
        got = run_page([{"ask": "overlap", "template": t["id"], "a": [10, 20], "b": b} for b in ([15, 30], [21, 30], None)])
        self.assertEqual(got, [[15, 20], None, None])

    def test_problems(self):
        """おかしい値には文が出て、手本のままなら出ない。"""
        templates = {t["id"]: t for t in self.data["templates"]}
        good = [{"ask": "problems", "template": t["id"], "intro": t["intro"], "retire": t["retire"]} for t in templates.values()]
        self.assertEqual([p for p in run_page(good) if p], [])
        base = self.model_of(templates["pak256_bus"], self.vehicles)
        bad = []
        for key, value in (("runningcost", -5), ("runningcost", ""), ("payload", 0), ("payload", 10 ** 8), ("power", 0),
                           ("speed", 0), ("count", 0), ("runningcost", 1.5)):
            model = dict(base, groups=[dict(base["groups"][0], **{key: value})])
            bad.append({"ask": "problems", "model": model, "intro": 1947, "retire": None})
        bad.append({"ask": "problems", "model": base, "intro": 1963, "retire": 1947})
        for q, got in zip(bad, run_page(bad)):
            self.assertTrue(got, q)

    def test_cost_range_matches_the_band(self):
        """目安に入る運行費の両端は帯の内で、1 つ外は帯の外（lstar.py で数える）。"""
        picked = []
        for t in self.data["templates"]:
            head = self.vehicles[t["groups"][0][0]]
            good = next(self.vehicles[n]["freight"] for n, _ in t["groups"] if self.vehicles[n].get("payload"))
            band = None if good == "Post" else lstar.BANDS.get((head["waytype"], good == "Passagiere"))
            if band:
                picked.append((t, {"ask": "range", "template": t["id"], "ym": lstar.months(head)[0], "band": list(band)}))
        self.assertGreater(len(picked), 40)

        def pct(t, ym, cost):
            vehicles = dict(self.vehicles)
            name = t["groups"][0][0]
            vehicles[name] = dict(vehicles[name], runningcost=cost)
            return round(self.python(t, vehicles, ym) * 100)

        found = 0
        for (t, q), got in zip(picked, run_page([q for _, q in picked])):
            low, high = q["band"]
            if got is None:
                continue
            found += 1
            first, last = got
            for cost in (first, last):
                self.assertTrue(low <= pct(t, q["ym"], cost) <= high, f"{t['id']}: {cost} が帯の外")
            if first > 0:
                self.assertLess(pct(t, q["ym"], first - 1), low, t["id"])
            self.assertGreater(pct(t, q["ym"], last + 1), high, t["id"])
            self.check_marks(t, q, first, last)
        self.assertGreater(found, 40)

    def check_marks(self, t, q, first, last):
        """範囲の両端と 1 つ外で、言葉と、帯の絵の中か外かが合う。"""
        costs = [c for c in (first - 1, first, last, last + 1) if c >= 0]
        model = self.model_of(t, self.vehicles)
        questions = [{"ask": "marks", "model": dict(model, groups=[dict(model["groups"][0], runningcost=c)] + model["groups"][1:]),
                      "ym": q["ym"], "band": q["band"]} for c in costs]
        for cost, got in zip(costs, run_page(questions)):
            inside = first <= cost <= last
            self.assertEqual(got["state"] == "good", inside, f"{t['id']} 運行費 {cost}: {got}")
            self.assertEqual(got["state"], "good" if inside else "cheap" if cost < first else "expensive", t["id"])
            for mark in (got["pct"], got["raw"]):
                self.assertEqual(got["edges"][0] <= mark <= got["edges"][1], inside, f"{t['id']} 運行費 {cost}: {got}")


if __name__ == "__main__":
    unittest.main()
