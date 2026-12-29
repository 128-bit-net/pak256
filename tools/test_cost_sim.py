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
        vehicles = lstar.load_vehicles()
        heads = {t["groups"][0][0] for t in cost_sim.build_data()["templates"]}
        self.assertEqual(heads, {c.head for c in lstar.consists(vehicles)})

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
        picked.update(y * 12 for y in (1900, 1920, 1930, 1947, 1955, 1960, 1980, 2000, 2021, 2040) if start <= y * 12 <= end)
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
