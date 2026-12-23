"""tools/blender/wagon_parts.py の、Blender（bpy）無しで流せる部品の検査（#796）。MIT License。

wagon_parts.py は `blender -b -P tools/blender/run.py` の中で読む前提で、common・road_vehicle_parts・vehicle_parts（どれも bpy が要る）を
import する。ここでは、その 3 つ（と gap）を置き換えの偽物にして読み込み、bpy が要らない parse・length_m・place の計算だけを確かめる。
Blender が要る部品（box・cyl を呼ぶ物。台車・荷・build_mixed・build_coal）は、ここでは試験にしない（絵は redraw_check.py --blender が守る）。
"""
import math
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

PIVOTS = []


class FakeParent:
    def __init__(self, name, loc, heading):
        self.name, self.loc, self.heading = name, loc, heading
        self.scale = (1.0, 1.0, 1.0)


def fake_pivot(name, loc_game, heading_game):
    p = FakeParent(name, loc_game, heading_game)
    PIVOTS.append(p)
    return p


def stub(name, **attrs):
    m = types.ModuleType(name)
    m.__dict__.update(attrs)
    sys.modules[name] = m


stub("common", FACE_STEPS={}, box=None, cyl=None, mat=None, pivot=fake_pivot, player_paint=None)
stub("gap")
stub("road_vehicle_parts", lin=None, log_pile=None, mound=None)
stub("vehicle_parts", hull=None, side_y=None)
import vehicles as V  # noqa: E402
import wagon_parts  # noqa: E402


class ParseTest(unittest.TestCase):
    def test_row_and_direction(self):
        self.assertEqual(wagon_parts.parse("Kohle_sw"), ("Kohle", "sw"))
        self.assertEqual(wagon_parts.parse("empty_n"), ("empty", "n"))

    def test_direction_only_has_empty_row(self):
        self.assertEqual(wagon_parts.parse("se"), ("", "se"))

    def test_row_name_with_underscore_splits_at_the_last_one(self):
        self.assertEqual(wagon_parts.parse("a_b_ne"), ("a_b", "ne"))


class LengthTest(unittest.TestCase):
    def test_length_is_units_times_metres_per_unit(self):
        for metres in (6.6, 13.2, 16.5):
            with self.subTest(metres):
                self.assertAlmostEqual(wagon_parts.length_m(metres), V.length_units(metres) * V.M_PER_UNIT)

    def test_a_short_wagon_is_never_shorter_than_one_unit(self):
        self.assertAlmostEqual(wagon_parts.length_m(0.1), V.M_PER_UNIT)


class PlaceTest(unittest.TestCase):
    def setUp(self):
        PIVOTS.clear()

    def test_every_direction_faces_its_heading_and_scales_like_the_locomotive(self):
        for d in V.DIRECTIONS:
            with self.subTest(d):
                P = wagon_parts.place("w_" + d, d)
                self.assertEqual(P.heading, V.HEADING[d])
                self.assertEqual(P.scale, (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE))
                self.assertEqual(P.name, "w_" + d)

    def test_front_end_sits_on_the_reference_point_along_the_heading(self):
        P = wagon_parts.place("w", "e")
        front = V.FRONT_UNITS * V.M_PER_UNIT
        hx, hy = V.HEADING["e"]
        self.assertAlmostEqual(P.loc[0], hx * front)
        self.assertAlmostEqual(P.loc[1], hy * front)
        self.assertAlmostEqual(P.loc[2], -V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z)

    def test_unknown_direction_is_refused(self):
        with self.assertRaises(KeyError):
            wagon_parts.place("w", "up")

    def test_bogie_box_starts_one_and_a_half_units_from_the_front(self):
        self.assertTrue(math.isclose(wagon_parts.BOGIE_FRONT, -1.5 * V.M_PER_UNIT))


if __name__ == "__main__":
    unittest.main()
