"""convoy_stats.py（編成の位置と運んだ数・収支の読み）と、貨物・木材の場面の組み立ての検査。ゲームは起動しない。"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "vehicle_check"))
import convoy_stats  # noqa: E402
import freight_run  # noqa: E402
import wood_run  # noqa: E402


class ParseTest(unittest.TestCase):
    def test_reads_position_load_goods_and_money(self):
        text = "(2) pak256_log_truck|101,130|8|50|12,34|1200,-300|-40,-90|1160,-390;(1) pak256_diesel_loco|99,100|0|0|0,5|0,0|0,0|0,0;"
        rows = convoy_stats.parse(text)
        self.assertEqual([c.number for c in rows], [1, 2])
        c = rows[1]
        self.assertEqual((c.x, c.y, c.speed, c.load, c.goods, c.revenue), (101, 130, 8, 50, (12, 34), (1200, -300)))
        self.assertEqual((c.cost, c.profit), ((-40, -90), (1160, -390)))

    def test_goods_keep_this_month_and_last_month(self):
        c = convoy_stats.parse("(1) a|1,2|0|0|7,9|0,0|0,0|0,0;")[0]
        self.assertEqual(c.goods, (7, 9))
        self.assertIn("goods=7/9", convoy_stats.describe(c))

    def test_missing_value_is_none(self):
        c = convoy_stats.parse("(1) a|1,2|0|0|ERR|ERR|ERR|ERR;")[0]
        self.assertEqual((c.goods, c.revenue, c.cost, c.profit), (None, None, None, None))
        self.assertIn("goods=ERR revenue=ERR cost=ERR profit=ERR", convoy_stats.describe(c))

    def test_name_without_number_is_zero_and_empty_answer_is_empty(self):
        self.assertEqual(convoy_stats.parse("a|1,2|0|0|0,0|0,0|0,0|0,0;")[0].number, 0)
        self.assertEqual(convoy_stats.parse(""), [])


class FreightTest(unittest.TestCase):
    def test_consist_adds_wagons_and_schedule(self):
        code = freight_run.build_consist("depot_x(1, 2, 0)", ["loco", "wagon", "wagon"], [(5, 6, 0), (7, 6, 100)])
        self.assertEqual(code.count("append_vehicle"), 3)
        self.assertIn("schedule_entry_x(coord3d(5,6,0), 0, 0)", code)
        self.assertIn("schedule_entry_x(coord3d(7,6,0), 100, 0)", code)
        self.assertIn("depot_x(1, 2, 0)", code)


class WoodTest(unittest.TestCase):
    def test_layouts_have_stops_for_every_leg(self):
        for name in wood_run.LAYOUTS:
            fact, roads, stops = wood_run.layout(name)
            with self.subTest(name):
                self.assertEqual(len(fact), 4)
                self.assertTrue(roads)
                for leg in (0, 1, 2):  # 積む荷役所（a）と降ろす荷役所（b）が要る
                    self.assertIsNotNone(fact[leg][5])
                    self.assertIsNotNone(fact[leg + 1][4])
                    self.assertIn(fact[leg][5], stops)
                    self.assertIn(fact[leg + 1][4], stops)
                self.assertEqual(len(stops), len(set(stops)))

    def test_spur_has_four_branches_and_through_none(self):
        self.assertEqual(len(wood_run.layout("spur")[1]) - len(wood_run.layout("through")[1]), 4)

    def test_unknown_layout_is_refused(self):
        with self.assertRaises(ValueError):
            wood_run.layout("loop")

    def test_place_of(self):
        self.assertEqual(wood_run.place_of(8, 6, 8), "hill")
        self.assertEqual(wood_run.place_of(8, 3, 8), "corner")
        self.assertEqual(wood_run.place_of(20, 11, 8), "straight")
        self.assertEqual(wood_run.place_of(20, 11, 0), "stop")


if __name__ == "__main__":
    unittest.main()
