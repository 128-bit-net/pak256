"""list_check.py の検査（ゲームは起動しない）。年ごとの空白の表は、このリポジトリの dat から作り直して照らす。MIT License。"""
import unittest

import list_check as lc

SIGNAL = """obj=roadsign
name=s
waytype=track
is_signal=1
cost=1000
maintenance=10
intro_year=1900
"""


def item(cost=100000, intro="1900-01", retire="2999-01", maintenance=20):
    return {"cost": cost, "maintenance": maintenance, "intro": intro, "retire": retire, "waytype": "track"}


class DatTest(unittest.TestCase):
    def test_parse_splits_objects_and_skips_comments(self):
        got = lc.parse_dat("# x\nobj=way\nname=a\n---\n# y\nOBJ=way\nName=b\n")
        self.assertEqual([o["name"] for o in got], ["a", "b"])

    def test_kinds(self):
        self.assertEqual(lc.kind_of({"obj": "building", "type": "habour"}), "station")
        self.assertEqual(lc.kind_of({"obj": "building", "type": "depot"}), "depot")
        self.assertIsNone(lc.kind_of({"obj": "building", "type": "res"}))
        self.assertIsNone(lc.kind_of({"obj": "crossing"}))

    def test_sign_cost_is_100_times_and_maintenance_follows_month_length(self):
        values = lc.expected("sign", lc.parse_dat(SIGNAL)[0], 1 << 19)
        self.assertEqual((values["cost"], values["maintenance"], values["retire"]), (100000, 20, lc.NEVER))


    def test_dates_keep_the_month(self):
        obj = {"intro_year": "1950", "intro_month": "7"}
        self.assertEqual(lc.date(obj, "intro", lc.FIRST_INTRO), (1950, 7))
        self.assertEqual(lc.year_month("1950-07"), (1950, 7))
        self.assertFalse(lc.available(obj, 1950, 6))
        self.assertTrue(lc.available(obj, 1950, 7))

    def test_level_and_waytype(self):
        dock = lc.expected("station", {"type": "dock", "level": "6"}, 1 << 18)
        stop = lc.expected("station", {"type": "stop", "level": "2", "waytype": "tram_track"}, 1 << 18)
        self.assertEqual((dock["level"], stop["level"], stop["waytype"]), (5, 2, "tram"))
        self.assertEqual(lc.expected("vehicle", {}, 1 << 18)["maintenance"], 0)
        for kind, obj, listed in (("wayobj", {"waytype": "tram_track"}, "track"), ("sign", {"waytype": "tram_track"}, "track"),
                                  ("way", {"waytype": "track", "system_type": "7"}, "tram"),
                                  ("way", {"waytype": "tram_track"}, "tram")):
            self.assertEqual(lc.listed_waytype(kind, obj), listed)


class GameTest(unittest.TestCase):
    def test_check_all_refuses_a_timeline_map(self):
        class Fake:
            def sq(self, code):
                return str(1 << 19)

            def call_tool(self, name, args):
                return {"use_timeline": True, "count": 0, "addons": []}

        with self.assertRaises(RuntimeError):
            lc.check_all(Fake(), {})


class CompareTest(unittest.TestCase):
    def setUp(self):
        self.objects = lc.listed_objects(lc.parse_dat(SIGNAL))

    def compare(self, lists):
        return lc.compare("sign", lists, self.objects, 1 << 19)

    def test_same(self):
        self.assertEqual(self.compare({"s": item()}), [])

    def test_changed_value(self):
        for key, value in (("cost", 1), ("maintenance", 1), ("intro", "1901-01"), ("retire", "1950-01")):
            found = self.compare({"s": dict(item(), **{key: value})})
            self.assertEqual(len(found), 1, key)
            self.assertIn(f"{key} が違う", found[0])

    def test_not_listed_and_unknown(self):
        found = self.compare({"t": item()})
        self.assertIn("s: 一覧に載らない", found[0])
        self.assertIn("t: dat に無い", found[1])

    def test_excluded_item_must_stay_out(self):
        name = next(iter(lc.NOT_LISTED))
        way = {"obj": "way", "name": name}
        objects = lc.listed_objects([way])
        self.assertEqual(lc.compare("way", {}, objects, 1 << 18), [])
        self.assertTrue(any("除く一覧" in p for p in lc.compare("way", {name: item()}, objects, 1 << 18)))


class YearTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.objects = lc.listed_objects(lc.source_objects())

    def test_gaps_in_the_middle_and_at_the_start(self):
        def way(name, intro, retire=2999):
            return {"obj": "way", "name": name, "waytype": "road", "intro_year": str(intro), "retire_year": str(retire)}

        objects = lc.listed_objects([way("a", 1910, 1940), way("b", 1950)])
        self.assertEqual(lc.year_gaps(objects), {("way", "road"): [((1900, 1), (1910, 1)), ((1940, 1), (1950, 1))]})

    def test_repository(self):
        """買える物が無い期間は、表（YEAR_GAPS）の 1900 年からの物だけ。信号は種類ごと（#1674）。"""
        gaps = lc.year_gaps(self.objects)
        for way in ("track", "narrowgauge_track", "maglev_track", "monorail_track"):
            for flags in ("is_signal", "is_signal+free_route", "is_presignal", "is_prioritysignal", "is_longblocksignal"):
                self.assertIn((f"signal:{flags}", way), gaps)
        for kind in ("way", "bridge", "tunnel", "depot", "stop", "vehicle"):
            for way in ("road", "track", "narrowgauge_track", "maglev_track", "monorail_track", "water"):
                if (kind, way) != ("stop", "water"):  # 港は dock と habour
                    self.assertIn((kind, way), gaps)
        want = {key: [(lc.FIRST_INTRO, (year, 1))] for key, (year, _why) in lc.YEAR_GAPS.items()}
        self.assertEqual({key: found for key, found in gaps.items() if found}, want)

    def test_every_group_is_there(self):
        """物が 1 つも無くなった組は、空白の表にも出ないので、組があることを見る。"""
        gaps = lc.year_gaps(self.objects)
        for key in (("way", "tram_track"), ("way", "air"), ("way", "power"), ("stop", "tram_track"), ("stop", "air"),
                    ("dock", "water"), ("habour", "water"), ("depot", "tram_track"), ("depot", "air"), ("vehicle", "air"),
                    ("vehicle", "tram_track"), ("wayobj", "tram_track"), ("signal:is_signal", "tram_track"),
                    ("signal:free_route", "road"), ("bridge", "power"), ("tunnel", "power")):
            self.assertIn(key, gaps)

    def test_compared_keys_are_written_in_the_repository(self):
        """比べる dat のキーの打ち間違いは、比べが黙って抜けるので見る（停留所は値段を書かず level で決まる）。"""
        for kind, keys in lc.NUMBERS.items():
            if kind == "station":
                continue
            for key in keys.values():
                self.assertTrue(any(key in obj for (k, _n), obj in self.objects.items() if k == kind), (kind, key))

    def test_names_are_unique(self):
        found = [(lc.kind_of(o), o["name"]) for o in lc.source_objects() if lc.kind_of(o)]
        self.assertEqual(len(found), len(set(found)))

    def test_excluded_names_exist(self):
        names = {name for _kind, name in self.objects}
        self.assertLessEqual(set(lc.NOT_LISTED), names)


if __name__ == "__main__":
    unittest.main()
