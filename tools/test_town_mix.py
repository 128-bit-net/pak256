"""town_mix.py の検査（組を読んで dat に当てる所と、結果を表にする所）。ゲームは起動しない。MIT License。

    python -X utf8 tools/test_town_mix.py
"""
import glob
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import town_mix  # noqa: E402

BUILDINGS = os.path.join(os.path.dirname(HERE), "objects", "city", "town_buildings")
SETS = os.path.join(HERE, "town_mix_sets.yaml")


def dat(name, intro=1900, retire=None, kind="res", level=1):
    return (f"obj=building\nname=pak256_{name}\ntype={kind}\nlevel={level}\nintro_year={intro}\n"
            + (f"retire_year={retire}\n" if retire else "") + "needs_ground=1\n")


def years(text):
    d = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
    return d["intro_year"], d.get("retire_year"), d.get("preservation_year")


DATS = {"a": dat("a", 1900, 1950), "b": dat("b", 1950), "c": dat("c", kind="com", level=2)}


def sets_from(text):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "s.yaml")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return town_mix.load_sets(path)


class SetTest(unittest.TestCase):
    def test_now_is_unchanged(self):
        sets = town_mix.load_sets(None)
        self.assertEqual(list(sets), ["now"])
        self.assertEqual(town_mix.apply_set(DATS, sets["now"]), DATS)

    def test_only_drop_and_copies(self):
        out = town_mix.apply_set(DATS, {"only": ["a"], "copies": {"a_b": "a"}})
        self.assertEqual(sorted(out), ["a", "a_b"])
        self.assertIn("name=pak256_a_b\n", out["a_b"])
        self.assertEqual(sorted(town_mix.apply_set(DATS, {"drop": ["c"]})), ["a", "b"])

    def test_years(self):
        out = town_mix.apply_set(DATS, {"years": {"a": [1900, 1980], "b": [1980, None]}})
        self.assertEqual(years(out["a"]), ("1900", "1980", None))
        self.assertEqual(years(out["b"]), ("1980", None, None))
        self.assertEqual(out["c"], DATS["c"])

    def test_reset_years_and_preserve(self):
        out = town_mix.apply_set(DATS, {"reset_years": True, "preserve": ["b"]})
        self.assertEqual(years(out["a"]), ("1900", None, None))
        self.assertEqual(years(out["b"]), ("1900", None, "1"))

    def test_copy_takes_the_years_of_the_source(self):
        out = town_mix.apply_set(DATS, {"reset_years": True, "years": {"a": [1900, 1980]}, "copies": {"a_b": "a"}})
        self.assertEqual(years(out["a_b"]), ("1900", "1980", None))
        # 年の指定が無ければ、写しは元の dat の年のまま
        self.assertEqual(years(town_mix.apply_set(DATS, {"copies": {"a_b": "a"}})["a_b"]), ("1900", "1950", None))

    def test_wrong_names_are_rejected(self):
        for spec in ({"only": ["x"]}, {"drop": ["x"]}, {"years": {"x": [1900, None]}}, {"preserve": ["x"]},
                     {"copies": {"a": "b"}}, {"copies": {"d": "x"}}):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                town_mix.apply_set(DATS, spec)

    def test_wrong_file_is_rejected(self):
        for text in ("now: {}\n", "a__b: {}\n", "x: {yeras: {}}\n", "- a\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                sets_from(text)

    def test_examples_apply_to_the_buildings(self):
        names = [os.path.basename(p)[:-5] for p in glob.glob(os.path.join(BUILDINGS, "*.yaml"))]
        self.assertIn("house_small", names)
        dats = {n: dat(n) for n in names}
        sets = town_mix.load_sets(SETS)
        applied = {name: town_mix.apply_set(dats, spec) for name, spec in sets.items()}
        self.assertEqual(len(applied["P0"]), 11)
        self.assertEqual(years(applied["P4"]["apartment"]), ("1900", "1980", None))
        self.assertEqual(sorted(set(applied["E2"]) - set(dats)), ["house_small_b", "house_wide_b", "shop_b", "workshop_b"])

    def test_types_of(self):
        self.assertEqual(town_mix.types_of(DATS.values()),
                         {"pak256_a": ("res", 1), "pak256_b": ("res", 1), "pak256_c": ("com", 2)})


def result(res1, res3, same=1, stage="large"):
    return {stage: {"pop": 100, "buildings": {"res1": res1, "res3": res3}, "centre": {"res1": 1, "res3": 3},
                    "level_sum": res1 + 3 * res3, "pairs": 10, "same": same}}


class TableTest(unittest.TestCase):
    def test_mean_and_spread(self):
        tables = town_mix.summarize({("now", "on"): [result(40, 60, 1), result(50, 50, 3)]})
        self.assertEqual(list(tables), ["large"])
        row = dict(zip(town_mix.HEADER, tables["large"][0]))
        self.assertEqual((row["組"], row["条件"], row["回数"]), ("now", "on", "2"))
        self.assertEqual((row["棟数"], row["段の合計"]), ("100", "210"))
        self.assertEqual((row["家と長屋"], row["幅"], row["隣が同じ絵"], row["中心の低い建物"]), ("45.0", "10.0", "20.0", "25.0"))
        self.assertEqual((row["住1"], row["住3"], row["商1"]), ("45.0", "55.0", "0.0"))

    def test_read_results_splits_names_with_underscore(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("my_set__shift2__1.json", "my_set__shift2__2.json"):
                with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                    json.dump(result(1, 1, stage="mid1960"), f)
            results = town_mix.read_results(d)
            self.assertEqual({k: len(v) for k, v in results.items()}, {("my_set", "shift2"): 2})
            self.assertEqual(list(town_mix.summarize(results)), ["mid1960"])

    def test_jobs_and_ports(self):
        self.assertEqual(town_mix.parse_job("now:on1990"), ("now", "on1990", 1))
        self.assertEqual(town_mix.parse_job("E2:off:3"), ("E2", "off", 3))
        for bad in ("now", "now:1990", "now:on:1:2"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                town_mix.parse_job(bad)
        self.assertEqual(town_mix.parse_ports("47860-47862"), [47860, 47861, 47862])
        self.assertEqual(town_mix.parse_ports("47860"), [47860])


if __name__ == "__main__":
    unittest.main()
