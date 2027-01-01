"""naming.py の検査（docs/naming.md）。MIT License。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import naming  # noqa: E402


def obj(kind, name, **values):
    return {"obj": kind, "name": name, **values}


class NewName(unittest.TestCase):
    def test_system_is_put_first(self):
        self.assertEqual(naming.new_name(obj("vehicle", "pak256_coal_wagon", waytype="track")), "pak256_rail_coal_wagon")
        self.assertEqual(naming.new_name(obj("building", "pak256_pier", type="habour")), "pak256_port_pier")
        self.assertEqual(naming.new_name(obj("way", "pak256_rail", waytype="track")), "pak256_rail")

    def test_overrides(self):
        self.assertEqual(naming.new_name(obj("way", "pak256_runway_large", waytype="air")), "pak256_airport_large_runway")
        self.assertEqual(naming.new_name(obj("vehicle", "pak256_city_tram", waytype="tram_track")), "pak256_tram_car_1955")

    def test_kept_kinds(self):
        self.assertEqual(naming.new_name(obj("citycar", "pak256_citycar_sedan_1960")), "pak256_citycar_sedan_1960")
        self.assertEqual(naming.new_name(obj("good", "grain")), "grain")


class Violations(unittest.TestCase):
    def check(self, *objects):
        return naming.violations(list(objects), set())

    def test_good_names_pass(self):
        self.assertEqual(self.check(
            obj("vehicle", "pak256_road_bus_2040", waytype="road", intro_year="2040"),
            obj("way", "pak256_airport_large_runway", waytype="air"),
            obj("building", "pak256_house_new", type="res"),
            obj("crossing", "pak256_crossing_rail_road_new")), [])

    def test_missing_system(self):
        self.assertEqual(len(self.check(obj("vehicle", "pak256_bus_new", waytype="road"))), 1)

    def test_generation(self):
        self.assertEqual(len(self.check(obj("vehicle", "pak256_road_bus_2", waytype="road"))), 1)
        self.assertEqual(len(self.check(obj("vehicle", "pak256_road_bus_2000", waytype="road", intro_year="2001"))), 1)

    def test_prefix(self):
        self.assertEqual(len(self.check(obj("tree", "oak"), obj("citycar", "pak256_van"))), 2)

    def test_known_names_are_not_checked(self):
        self.assertEqual(naming.violations([obj("vehicle", "pak256_bus", waytype="road")], {("vehicle", "pak256_bus")}), [])


class Repository(unittest.TestCase):
    """このリポジトリの物。"""

    @classmethod
    def setUpClass(cls):
        cls.objects = naming.read_objects()

    def test_new_objects_follow_the_rule(self):
        self.assertEqual(naming.violations(self.objects, naming.known_names()), [])

    def test_table_matches_the_rule(self):
        table = {(kind, old): new for kind, old, new in naming.read_table()}
        for kind, old, new in naming.renames(self.objects):
            if (kind, old) in table:
                self.assertEqual(table[(kind, old)], new, old)

    def test_no_collisions(self):
        self.assertEqual(naming.collisions(self.objects), [])


if __name__ == "__main__":
    unittest.main()
