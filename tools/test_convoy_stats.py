"""convoy_stats.py（編成の位置と運んだ数・収支の読み）と、貨物・木材の場面の組み立ての検査。ゲームは起動しない。"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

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


def rows_of(*items):
    """(番号, 運んだ数, 収入) から、convoy_stats の行を作る。運んだ数・収入は (今月, 先月)。None なら読めない。"""
    return [convoy_stats.Convoy(n, f"({n}) x", 0, 0, 0, 0, g, r, (0, 0), (0, 0)) for n, g, r in items]


class GaugeTest(unittest.TestCase):
    """広軌・狭軌・郵便の測りの組み立て（#796）。ゲームは起動しない。"""

    def test_consist_uses_the_waytype_of_the_gauge(self):
        for gauge, wt in (("std", "wt_rail"), ("wide", "wt_maglev"), ("narrow", "wt_narrowgauge")):
            with self.subTest(gauge):
                code = freight_run.build_consist("depot_x(1, 2, 0)", ["a", "b"], [(5, 6, 0)], freight_run.GAUGES[gauge]["wt"])
                self.assertIn(f"get_available_vehicles({wt})", code)
                self.assertIn(f"schedule_x({wt}, [", code)

    def test_consist_defaults_to_standard_gauge(self):
        code = freight_run.build_consist("depot_x(1, 2, 0)", ["a"], [(5, 6, 0)])
        self.assertIn("get_available_vehicles(wt_rail)", code)

    def test_every_gauge_names_the_pak_objects_it_needs(self):
        for gauge, g in freight_run.GAUGES.items():
            with self.subTest(gauge):
                self.assertEqual(set(g), {"way", "depot", "station", "wt", "loco", "mixed"})
                self.assertTrue(all(g.values()))
        self.assertEqual(freight_run.GAUGES["wide"]["mixed"], "pak256_wide_mixed_wagon")
        self.assertEqual(freight_run.GAUGES["narrow"]["mixed"], "pak256_narrow_mixed_wagon")

    def test_furniture_last_line_follows_the_gauge_and_the_others_stay_standard(self):
        for gauge in freight_run.GAUGES:
            specs = freight_run.furniture_specs(gauge)
            with self.subTest(gauge):
                self.assertEqual([s[0] for s in specs], ["holz", "bretter", "moebel"])
                self.assertEqual(specs[0][5][0], freight_run.LOCO)
                self.assertEqual(specs[1][5][0], freight_run.LOCO)
                self.assertEqual(specs[2][5], [freight_run.GAUGES[gauge]["loco"]] + [freight_run.GAUGES[gauge]["mixed"]] * 2)
                self.assertEqual(specs[2][-1], gauge)
                self.assertEqual(len(specs[0]), 7)  # 軌間の名前は付けない（std）
        self.assertEqual(freight_run.FURNITURE, freight_run.furniture_specs("std"))

    def test_furniture_factories_do_not_depend_on_the_gauge(self):
        a = freight_run.furniture_items(freight_run.furniture_specs("std"))
        for gauge in ("wide", "narrow"):
            self.assertEqual(freight_run.furniture_items(freight_run.furniture_specs(gauge)), a)

    def test_place_line_lays_each_gauge_with_its_own_objects(self):
        class Fake:
            def __init__(self):
                self.codes = []

            def sq(self, code, timeout=0):
                self.codes.append(code)
                return "ok"

        for gauge, g in freight_run.GAUGES.items():
            fake = Fake()
            freight_run.place_line(fake, "t", 100, 150, gauge)
            code = fake.codes[0]
            with self.subTest(gauge):
                self.assertIn(f'"{g["way"]}"', code)
                self.assertIn(f'"{g["station"]}"', code)
                self.assertIn(f'x.get_waytype() == {g["wt"]} && x.get_name() == "{g["depot"]}"', code)
                self.assertEqual(code.count("tool_build_station"), 6)
                self.assertEqual(("for (local x = 100;" in code), gauge != "std")  # 広軌・狭軌は 1 タイルずつ敷く

    def test_place_line_keeps_the_old_call_for_standard_gauge(self):
        class Fake:
            def sq(self, code, timeout=0):
                self.code = code
                return "ok"

        fake = Fake()
        self.assertEqual(freight_run.place_line(fake, "t", 100, 150), (104, 134, 120))
        self.assertIn('"pak256_rail"', fake.code)


class VerdictTest(unittest.TestCase):
    def test_carried_goods_and_revenue_pass(self):
        ok, text = freight_run.verdict(rows_of((3, (36, 0), (220, 0))), 3, "家具", 25)
        self.assertTrue(ok)
        self.assertIn("運んだ数 36/0", text)
        self.assertIn("収入 220/0", text)

    def test_last_month_counts_when_the_month_just_turned(self):
        ok, _ = freight_run.verdict(rows_of((3, (0, 48), (0, 293))), 3, "家具", 25)
        self.assertTrue(ok)

    def test_zero_goods_and_zero_revenue_fail_and_mention_the_time(self):
        ok, text = freight_run.verdict(rows_of((3, (0, 0), (0, 0))), 3, "家具", 25)
        self.assertFalse(ok)
        self.assertIn("時間が足りない", text)
        self.assertIn("25 分", text)

    def test_goods_without_revenue_fail_without_blaming_the_time(self):
        ok, text = freight_run.verdict(rows_of((3, (5, 0), (0, 0))), 3, "家具", 25)
        self.assertFalse(ok)
        self.assertIn("収入が 0 以下", text)
        self.assertNotIn("時間が足りない", text)

    def test_revenue_without_goods_fails(self):
        ok, text = freight_run.verdict(rows_of((3, (0, 0), (9, 0))), 3, "家具", 25)
        self.assertFalse(ok)
        self.assertIn("運んだ数が 0", text)

    def test_unreadable_and_missing_convoys_fail(self):
        self.assertFalse(freight_run.verdict(rows_of((3, None, None)), 3, "家具", 25)[0])
        ok, text = freight_run.verdict(rows_of((1, (1, 1), (1, 1))), 3, "家具", 25)
        self.assertFalse(ok)
        self.assertIn("見つからない", text)

    def test_report_is_the_exit_code(self):
        good = rows_of((1, (4, 0), (10, 0)), (2, (9, 0), (30, 0)))
        bad = rows_of((1, (4, 0), (10, 0)), (2, (0, 0), (0, 0)))
        checks = {1: "石炭", 2: "木材"}
        self.assertEqual(freight_run.report(good, checks, 8), 0)
        self.assertEqual(freight_run.report(bad, checks, 8), 1)  # 1 つでも 0 なら 1
        self.assertEqual(freight_run.report([], checks, 8), 1)

    def test_remember_keeps_the_best_reading_so_two_empty_months_do_not_hide_a_delivery(self):
        best = {}
        freight_run.remember(best, rows_of((2, (40, 50), (211, 267))))
        freight_run.remember(best, rows_of((2, (0, 0), (0, 0))))  # 2 か月何も運ばず、今月・先月が 0 に戻った
        last = rows_of((2, (0, 0), (0, 0)), (5, (1, 0), (2, 0)))
        merged = freight_run.settled(best, last)
        self.assertEqual(merged[0].goods, (40, 50))
        self.assertEqual(merged[1].goods, (1, 0))  # best に無い編成は最後の読みのまま
        self.assertEqual(freight_run.report(merged, {2: "木材"}, 8), 0)
        self.assertEqual(freight_run.report(last, {2: "木材"}, 8), 1)  # 残さなければ 0 の失敗になる

    def test_remember_prefers_a_reading_with_both_goods_and_revenue(self):
        best = freight_run.remember({}, rows_of((1, (50, 0), (0, 0))))
        freight_run.remember(best, rows_of((1, (3, 0), (9, 0))))
        self.assertEqual(best[1].revenue, (9, 0))

    def test_negative_revenue_without_goods_is_a_failure_with_a_clear_text(self):
        ok, text = freight_run.verdict(rows_of((3, (0, 0), (-5, 0))), 3, "家具", 25)
        self.assertFalse(ok)
        self.assertIn("時間が足りない", text)

    def test_remember_ignores_unreadable_rows_and_never_goes_down(self):
        best = freight_run.remember({}, rows_of((1, None, None)))
        self.assertEqual(best, {})
        freight_run.remember(best, rows_of((1, (9, 0), (30, 0))))
        freight_run.remember(best, rows_of((1, (3, 0), (10, 0))))
        self.assertEqual(best[1].goods, (9, 0))

    def test_mail_consists_differ_only_by_the_trailer(self):
        self.assertEqual(freight_run.MAIL_CONSISTS["mail-only"], [freight_run.LOCO, freight_run.MAIL])
        self.assertEqual(freight_run.MAIL_CONSISTS["mixed"], [freight_run.LOCO, freight_run.MAIL, freight_run.TRAILER])
        self.assertEqual(set(freight_run.MAIL_LABELS), set(freight_run.MAIL_CONSISTS))

    def test_mail_is_done_when_the_convoy_carried_and_earned(self):
        self.assertTrue(freight_run.mail_done(rows_of((1, (3, 0), (8, 0)))))
        self.assertFalse(freight_run.mail_done(rows_of((1, (0, 0), (0, 0)))))
        self.assertFalse(freight_run.mail_done(rows_of((2, (3, 0), (8, 0)))))

    def test_minutes_default_per_scene_and_explicit_value_wins(self):
        for scene in freight_run.SCENES:
            self.assertEqual(freight_run.resolve_minutes(scene, None), freight_run.DEFAULT_MINUTES[scene])
        self.assertEqual(freight_run.resolve_minutes("furniture", 3), 3)
        self.assertEqual(freight_run.resolve_minutes("furniture", 0), 0)  # 0 を省略と取り違えない
        self.assertGreater(freight_run.DEFAULT_MINUTES["furniture"], freight_run.DEFAULT_MINUTES["lines"])


class SceneReturnTest(unittest.TestCase):
    """lines・furniture が、測りの判定（report）の戻りをそのまま返すこと（0 なら 1、あれば 0。#796）。"""

    def run_scene_with(self, scene, rows):
        import types
        from unittest import mock

        args = types.SimpleNamespace(minutes=8, gauge="wide", store=freight_run.STORES[0])
        with mock.patch.object(freight_run, "run_scene", return_value=rows), mock.patch("builtins.print"):
            return getattr(freight_run, scene)(None, "out", args)

    def test_lines_returns_one_when_a_line_carried_nothing(self):
        self.assertEqual(self.run_scene_with("lines", rows_of((1, (4, 0), (10, 0)), (2, (0, 0), (0, 0)))), 1)
        self.assertEqual(self.run_scene_with("lines", rows_of((1, (4, 0), (10, 0)), (2, (9, 0), (30, 0)))), 0)

    def test_furniture_returns_one_when_the_wagon_carried_nothing(self):
        self.assertEqual(self.run_scene_with("furniture", rows_of((3, (0, 0), (0, 0)))), 1)
        self.assertEqual(self.run_scene_with("furniture", rows_of((3, (6, 48), (11, 84)))), 0)


class ExitCodeTest(unittest.TestCase):
    """量か収入が 0 のとき main が 0 以外で終わること（ゲームの代わりに偽物を渡す。#796）。"""

    class FakeGame:
        left_over = False

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def run_main(self, scene, outcome, tmp):
        import contextlib
        import io
        from unittest import mock

        argv = ["--scene", scene, "--out", tmp, "--env", "x", "--port", "47840"]
        with mock.patch.object(freight_run.launch, "open_game", return_value=self.FakeGame()), \
                mock.patch.object(freight_run, scene, return_value=outcome), contextlib.redirect_stdout(io.StringIO()):
            try:
                freight_run.main(argv)
            except SystemExit as e:
                return e.code
        return 0

    def test_zero_outcome_exits_nonzero_for_every_measuring_scene(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            for scene in ("lines", "mail", "furniture"):
                with self.subTest(scene):
                    self.assertEqual(self.run_main(scene, 1, tmp), 1)
                    self.assertEqual(self.run_main(scene, 0, tmp), 0)

    def test_scene_without_measure_returns_nothing_and_exits_zero(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.run_main("side", None, tmp), 0)

    def test_minutes_are_resolved_before_the_scene_runs(self):
        import tempfile
        from unittest import mock

        seen = {}

        def scene(g, out, args):
            seen["minutes"] = args.minutes
            return 0

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(freight_run.launch, "open_game", return_value=self.FakeGame()), \
                    mock.patch.object(freight_run, "furniture", scene):
                freight_run.main(["--scene", "furniture", "--out", tmp, "--env", "x", "--port", "47840"])
        self.assertEqual(seen["minutes"], freight_run.DEFAULT_MINUTES["furniture"])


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

    def test_store_replaces_only_the_last_factory(self):
        old = wood_run.STORES[1]
        fact = wood_run.layout("spur", old)[0]
        self.assertEqual(fact[3][0], old)
        self.assertEqual([f[1:] for f in fact], [f[1:] for f in wood_run.layout("spur")[0]])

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

class ShootLoadedTest(unittest.TestCase):
    """荷を積んだ編成の撮影は、一時停止してから荷を読み直す（#1012・#1033）。"""

    def test_does_not_shoot_after_unloading(self):
        reads, shots = [], []

        def convoys(g):
            reads.append(1)
            load = 0 if len(reads) in (2, 3) else 10    # 初めの読みの後、撮る前には降ろしている
            return [SimpleNamespace(number=1, name="(1) x", x=5, y=6, speed=10, load=load)]

        codes = []
        g = SimpleNamespace(sq=lambda code: codes.append(code) or "1",
                            capture=lambda path: (shots.append(len(reads)), codes.append("capture")))
        with mock.patch.object(freight_run.convoy_stats, "convoys", convoys), mock.patch.object(freight_run.time, "sleep", lambda s: None):
            freight_run.shoot_loaded(g, ".", "p", want={1}, seconds=30)
        self.assertEqual(shots, [5])    # 降ろした読み（2・3 回目）の次の組で撮る
        shot = codes.index("capture")
        self.assertIn("debug.pause", codes[shot - 2])    # 一時停止 → 飛ぶ → 撮る → 再開
        self.assertIn("set_game_speed", codes[shot + 1])


if __name__ == "__main__":
    unittest.main()
