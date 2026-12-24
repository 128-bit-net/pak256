"""town_mix.py の検査（組を読んで dat に当てる所と、結果を表にする所）。ゲームは起動しない。MIT License。

    python -X utf8 tools/test_town_mix.py
"""
import glob
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import datgen  # noqa: E402
import town_mix  # noqa: E402

CITY = os.path.join(os.path.dirname(HERE), "objects", "city")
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

    def test_copy_with_its_own_years(self):
        out = town_mix.apply_set(DATS, {"copies": {"a_b": "a"}, "years": {"a": [1900, 1980], "a_b": [1980, None]}})
        self.assertEqual(years(out["a_b"]), ("1980", None, None))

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
        dats = {n: dat(n, 1950, 1990) for n in names}   # 1900 年でなく引退もする年にして、reset_years の抜けを見る
        sets = town_mix.load_sets(SETS)
        applied = {name: town_mix.apply_set(dats, spec) for name, spec in sets.items()}
        self.assertEqual(len(applied["P0"]), 11)
        self.assertEqual({n: years(applied["P4"][n])[:2] for n in ("apartment", "apartment_gable", "office_brick", "store_round", "shop")},
                         {"apartment": ("1900", "1980"), "apartment_gable": ("1950", None), "office_brick": ("1900", "1980"),
                          "store_round": ("1960", None), "shop": ("1900", None)})
        self.assertEqual(len(applied["P2"]), 15)
        for name in ("P0", "P1", "P2"):
            self.assertEqual({years(t) for t in applied[name].values()}, {("1900", None, None)}, name)
        for name, kept in (("P3a", ["house_wide"]), ("P3b", ["house_wide", "row_house"]),
                           ("P3c", ["house_small", "house_wide", "row_house"])):
            self.assertEqual(sorted(n for n, t in applied[name].items() if years(t)[2]), kept, name)
        self.assertEqual(sorted(set(applied["E2"]) - set(dats)), ["house_small_b", "house_wide_b", "shop_b", "workshop_b"])

    def test_big_writes_build_time_for_attractions(self):
        big = {"type": "cur", "level": 4, "dims": [2, 2], "chance": 100, "intro_year": 1900, "build_time": 6000}
        self.assertIn("\nbuild_time=6000\n", town_mix.big_dat("x", big))
        del big["build_time"]
        self.assertNotIn("build_time", town_mix.big_dat("x", big))

    def test_big_adds_a_multi_tile_building(self):
        big = {"type": "com", "level": 4, "dims": [2, 2], "chance": 30, "intro_year": 1930}
        out = town_mix.apply_set(DATS, {"big": {"mall": big}})
        self.assertIn("dims=2,2,4\n", out["mall"])
        self.assertIn("backimage[3][1][1][0][0][3]=mall.0.15\n", out["mall"])
        self.assertEqual(town_mix.sizes_of(out.values()),
                         {"pak256_a": 1, "pak256_b": 1, "pak256_c": 1, "pak256_mall": 4})
        with self.assertRaises(ValueError):
            town_mix.apply_set(DATS, {"big": {"a": big}})
        with self.assertRaises(ValueError):
            town_mix.apply_set(DATS, {"big": {"mall": {"type": "com"}}})

    def test_use_table_shows_every_use_and_the_difference(self):
        def run(res, com, ind, city_ind):
            return {"large": {"buildings": {"res1": res, "com3": com, "ind3": ind},
                              "cities": [{"buildings": {"ind3": n}, "names": {}} for n in city_ind]}}

        text = town_mix.use_table({("now", "on1990"): [run(50, 25, 25, [10, 15])], ("x", "on1990"): [run(50, 50, 0, [0, 0])]})
        now, x = text.splitlines()[2:]
        self.assertIn("| 25（25.0%） | 10 |", now)
        self.assertIn("| 0（0.0%・-25.0pt） | 0 |", x)
        self.assertIn("0（-25）", x)

    def test_types_of(self):
        self.assertEqual(town_mix.types_of(DATS.values()),
                         {"pak256_a": ("res", 1), "pak256_b": ("res", 1), "pak256_c": ("com", 2)})


class CityDirTest(unittest.TestCase):
    """make_paks は、town_buildings と large_buildings の両方の dat を組に入れる（#1052）。makeobj は呼ばない。"""

    def make(self, spec=None, extra=()):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for kind in town_mix.CITY_DIRS:
            folder = os.path.join(tmp.name, "build", "dat", "city", kind)
            os.makedirs(folder)
            for path in glob.glob(os.path.join(CITY, kind, "*.yaml")):
                with open(os.path.join(folder, os.path.basename(path)[:-5] + ".dat"), "w", encoding="utf-8") as f:
                    f.write(datgen.yaml_to_dat(path))
        os.makedirs(os.path.join(tmp.name, "build", "pak"))
        for kind in town_mix.CITY_DIRS:
            open(os.path.join(tmp.name, "build", "pak", f"city.{kind}.pak"), "wb").close()
        for kind in extra:
            os.makedirs(os.path.join(tmp.name, "build", "dat", "city", kind))
            open(os.path.join(tmp.name, "build", "pak", f"city.{kind}.pak"), "wb").close()
        out, made = os.path.join(tmp.name, "out"), {}

        def makeobj(cmd, **kwargs):
            made[os.path.basename(cmd[2])] = {os.path.basename(p)[:-4] for p in cmd[3:]}

        with mock.patch.object(town_mix, "ROOT", tmp.name), mock.patch.object(town_mix.subprocess, "run", makeobj), \
                mock.patch("builtins.print"):
            town_mix.make_paks(out, {"now": spec or {}})
        return os.path.join(out, "now"), made

    def test_large_buildings_and_tall_offices_are_counted(self):
        folder, made = self.make()
        texts = town_mix.read_dats(os.path.join(folder, "dat")).values()
        types, sizes = town_mix.types_of(texts), town_mix.sizes_of(texts)
        for name in ("pak256_office_campanile", "pak256_office_slant"):
            self.assertEqual((types[name], sizes[name]), (("com", 4), 1), name)
        self.assertEqual((types["pak256_office_tower_white"], sizes["pak256_office_tower_white"]), (("com", 4), 4))
        self.assertIn("office_campanile", made["city.town_buildings.pak"])
        self.assertIn("office_tower_white", made["city.large_buildings.pak"])
        self.assertLessEqual({"row_shops", "corner_l_s"}, made["city.town_blocks.pak"])
        self.assertLessEqual({"slab_flats", "twin_towers"}, made["city.town_towers.pak"])
        self.assertFalse(made["city.town_buildings.pak"] & made["city.large_buildings.pak"])

        # 数え: 2×2 の 1 棟（4 升）と 1×1 の事務所 2 棟が、棟・升・段の合計に入る
        items = "".join(f"{x} {y} pak256_office_tower_white;" for x in (10, 11) for y in (10, 11))
        items += "20 20 pak256_office_campanile;21 20 pak256_office_slant;"

        class Fake:
            def sq(self, code, **kwargs):
                if "get_citizens" in code:
                    return "100"
                return items if "local y = 10;" in code else ""

        got = town_mix.count(Fake(), [(70, 80, 0)], types, sizes)
        self.assertEqual((got["big"], got["big_tiles"], got["level_sum"]), (1, 4, 24))
        self.assertEqual(got["buildings"], {"com4": 6})

    def test_uncounted_city_pak_stops(self):
        """数えない建物の pak が残っていたら止まる（本社は残してよい。#1094）。"""
        self.make(extra=["headquarters"])
        with self.assertRaisesRegex(RuntimeError, "elsewhere"):
            self.make(extra=["elsewhere"])

    def test_only_leaves_out_the_other_pak(self):
        folder, made = self.make({"only": ["office_slant"]})
        self.assertEqual(made, {"city.town_buildings.pak": {"office_slant"}})
        self.assertFalse(os.path.exists(os.path.join(folder, "pak", "city.large_buildings.pak")))


def result(res1, res3, same=1, stage="large", res2=0, com1=0, ind3=0):
    return {stage: {"pop": 100, "buildings": {"res1": res1, "res2": res2, "res3": res3, "com1": com1, "ind3": ind3},
                    "centre": {"res1": 1, "res2": 2, "res3": 5}, "level_sum": res1 + 3 * res3, "pairs": 10, "same": same}}


class TableTest(unittest.TestCase):
    def test_mean_and_spread(self):
        tables = town_mix.summarize({("now", "on"): [result(30, 50, 1, res2=10, com1=6, ind3=4),
                                                     result(40, 50, 3, res2=10, com1=8, ind3=12)]})
        self.assertEqual(list(tables), ["large"])
        row = dict(zip(town_mix.HEADER, tables["large"][0]))
        self.assertEqual((row["組"], row["条件"], row["回数"]), ("now", "on", "2"))
        self.assertEqual((row["棟数"], row["棟数の幅"], row["段の合計"]), ("110", "20", "185"))
        self.assertEqual((row["家と長屋"], row["家と長屋の幅"], row["隣が同じ絵"], row["中心の低い建物"]), ("40.8", "1.7", "20.0", "37.5"))
        self.assertEqual((row["住1"], row["住2"], row["住3"], row["商1"], row["工3"], row["商2"]),
                         ("31.7", "9.2", "45.8", "6.3", "7.0", "0.0"))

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
