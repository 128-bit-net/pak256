"""balance_run.py の読み取りと保存データの書き換えの検査。ゲームは起動しない。MIT License。"""
import gzip
import os
import sys
import tempfile
import types
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "vehicle_check"))
import balance_run  # noqa: E402
import convoy_stats  # noqa: E402
import launch  # noqa: E402


def history(now, revenue):
    """月の番号 now の答え。履歴の [k] は k か月前で、収入には月の番号そのものを入れる。"""
    def series(values):
        return "".join(f"{v}," for v in values)

    months = [now - k for k in range(12)]
    convoy = "|".join([series(revenue(m) for m in months), series(-m for m in months), series(2 * m for m in months),
                       series(3 * m for m in months), series(4 * m for m in months)])
    money = "|".join(series(sign * m for m in months) for sign in (5, -6, -7))
    return f"{now}#(1) a|50|{convoy}@{money}"


class ParseHistoryTest(unittest.TestCase):
    def test_columns_follow_the_query_order(self):
        order = ("get_revenue", "get_cost", "get_profit", "get_transported_goods", "get_traveled_distance")
        at = [balance_run.HISTORY.index(name) for name in order]
        self.assertEqual(at, sorted(at))
        now, convoys, money = balance_run.parse_history(history(100, lambda m: m))
        load, series = convoys["(1) a"]
        self.assertEqual((now, load), (100, 50))
        self.assertEqual([series[k][1] for k in balance_run.KEYS], [99, -99, 198, 297, 396])
        self.assertEqual([money[k][1] for k in balance_run.PLAYER_KEYS], [495, -594, -693])


class MeasureTest(unittest.TestCase):
    def test_collects_months_13_to_36_even_when_months_are_skipped(self):
        start = 1000
        answers = iter([history(n, lambda m: m) for n in [start] + list(range(start + 5, start + 50, 5))])

        class Fake:
            def sq(self, code, timeout=30):
                return next(answers) if code == balance_run.HISTORY else "1"

            def check_fatal(self):
                pass

        with mock.patch.object(balance_run.time, "sleep"):
            months, player, loads = balance_run.measure(Fake(), 64)
        rows = months["(1) a"]
        self.assertEqual(sorted(rows), list(range(13, 37)))
        self.assertEqual(rows[13]["revenue"], start + 13)
        self.assertEqual(rows[36]["cost"], -(start + 36))
        self.assertEqual(sorted(player), list(range(13, 37)))
        self.assertEqual(loads["(1) a"], [50] * len(loads["(1) a"]))


class TimelineTest(unittest.TestCase):
    DATA = b"head" + b"\x00\x02\x00\x00" + b"\x01\x00" + b"\x8a\x07" + b"tail"

    def test_sets_only_the_timeline_byte(self):
        self.assertEqual(balance_run.with_timeline(self.DATA), b"head\x00\x02\x00\x00\x01\x01\x8a\x07tail")

    def test_accepts_a_1024_map(self):
        data = self.DATA.replace(b"\x00\x02\x00\x00", b"\x00\x04\x00\x00")
        self.assertEqual(balance_run.with_timeline(data), b"head\x00\x04\x00\x00\x01\x01\x8a\x07tail")

    def test_rejects_an_unknown_map_size(self):
        data = self.DATA.replace(b"\x00\x02\x00\x00", b"\x00\x03\x00\x00")
        with self.assertRaises(ValueError):
            balance_run.with_timeline(data)

    def test_patched_prepare_rewrites_only_the_work_copy_gzip(self):
        with tempfile.TemporaryDirectory() as work:
            os.mkdir(os.path.join(work, "save"))
            path = os.path.join(work, "save", "map.sve")
            with open(path, "wb") as f:
                f.write(gzip.compress(self.DATA))
            with mock.patch.object(balance_run.game, "prepare_workdir", lambda env, work, save: "ok"):
                balance_run.patch_prepare()
                self.assertEqual(balance_run.game.prepare_workdir("env", work, "map"), "ok")
            with open(path, "rb") as f:
                self.assertEqual(gzip.decompress(f.read()), balance_run.with_timeline(self.DATA))

    def test_refuses_when_not_found_or_ambiguous(self):
        for data in (b"nothing", self.DATA + self.DATA):
            with self.assertRaises(ValueError):
                balance_run.with_timeline(data)


class AirSceneTest(unittest.TestCase):
    """飛行機の場面（#704）: 飛ばす機は air の結果だけを分け、ほかの場面の済みの結果は変えない。"""

    def args(self, scene, plane):
        return types.SimpleNamespace(save=balance_run.fr.SAVE, pak=None, drive="right", speed=64, productivity_root=balance_run.ROOT,
                                     scene=scene, plane=plane)

    def test_plane_is_part_of_the_air_options_only(self):
        small = balance_run.run_options(self.args("air", "pak256_airliner"))
        jet = balance_run.run_options(self.args("air", "pak256_airliner_jet"))
        self.assertNotEqual(small, jet)
        self.assertEqual(small["plane"], "pak256_airliner")
        # air 以外の場面には plane を入れない（前に書いた JSON の --skip-done が変わらない）
        self.assertNotIn("plane", balance_run.run_options(self.args("rail", "pak256_airliner_jet")))
        self.assertEqual(balance_run.run_options(self.args("rail", "a")), balance_run.run_options(self.args("rail", "b")))

    def test_air_is_a_passenger_scene(self):
        self.assertIn("air", balance_run.SCENES)
        self.assertIn("air", balance_run.PASSENGER_SCENES)  # 停留所の届く範囲を共同住宅で埋める
        self.assertTrue(callable(balance_run.air))


class ShipSceneTest(unittest.TestCase):
    """船の場面: 替えた旅客船は ship の結果だけを分け、省くと今までの結果と同じ（--skip-done が変わらない）。"""

    def args(self, scene, ship=None):
        return types.SimpleNamespace(save=balance_run.fr.SAVE, pak=None, drive="right", speed=64, productivity_root=balance_run.ROOT,
                                     scene=scene, ship=ship)

    def test_ship_is_part_of_the_ship_options_only(self):
        self.assertNotIn("ship", balance_run.run_options(self.args("ship")))
        liner = balance_run.run_options(self.args("ship", "pak256_liner"))
        self.assertEqual(liner["ship"], "pak256_liner")
        self.assertNotEqual(liner, balance_run.run_options(self.args("ship")))
        self.assertNotIn("ship", balance_run.run_options(self.args("rail", "pak256_liner")))

    def test_ship_nut_picks_the_ferry_once(self):
        with open(os.path.join(os.path.dirname(balance_run.__file__), "ship.nut"), encoding="utf-8") as f:
            self.assertEqual(f.read().count('pick("pak256_ferry")'), 1)

    def run_ship(self, name):
        sent = []

        class Game:
            def sq(self, code, timeout=0, player_nr=0):
                sent.append(code)
                return "ok"

        with mock.patch.dict(balance_run.SHIP_NAME, {"name": name}):
            balance_run.ship(Game(), {"pak256_coal_mine": 50, "pak256_coal_kraftwerk": 50})
        return sent[0]

    def test_ship_replaces_only_the_passenger_ship(self):
        default, liner = self.run_ship(None), self.run_ship("pak256_liner")
        self.assertIn('pick("pak256_ferry")', default)
        self.assertNotIn("pak256_liner", default)
        self.assertNotIn('pick("pak256_ferry")', liner)
        self.assertEqual(default.replace('pick("pak256_ferry")', 'pick("pak256_liner")'), liner)  # 差分はその 1 行だけ
        self.assertIn('pick("pak256_cargo_ship")', liner)  # 貨物船は替えない


class WideSceneTest(unittest.TestCase):
    """広軌の旅客車の単車の場面（#726）: 旅客の場面で、--head が wide の結果だけを分ける。"""

    def args(self, scene, head):
        return types.SimpleNamespace(save=balance_run.fr.SAVE, pak=None, drive="right", speed=64, productivity_root=balance_run.ROOT,
                                     scene=scene, plane="pak256_airliner", head=head, coach=None)

    def test_wide_is_a_passenger_scene(self):
        self.assertIn("wide", balance_run.SCENES)
        self.assertIn("wide", balance_run.PASSENGER_SCENES)
        self.assertTrue(callable(balance_run.wide))

    def test_head_is_part_of_the_wide_options(self):
        a = balance_run.run_options(self.args("wide", "pak256_wide_railcar_2"))
        b = balance_run.run_options(self.args("wide", "pak256_wide_railcar"))
        self.assertNotEqual(a, b)
        self.assertEqual(a["head"], "pak256_wide_railcar_2")
        self.assertNotIn("head", balance_run.run_options(self.args("wide", None)))  # 省くと入れない（既定の車両）


class CoachSceneTest(unittest.TestCase):
    """客車の場面（#699）: 編成は coach の結果だけを分け、ほかの場面の済みの結果は変えない。"""

    def args(self, scene, consist):
        return types.SimpleNamespace(save=balance_run.fr.SAVE, pak=None, drive="right", speed=64, productivity_root=balance_run.ROOT,
                                     scene=scene, plane="pak256_airliner", consist=consist)

    def test_consist_is_part_of_the_coach_options_only(self):
        a = balance_run.run_options(self.args("coach", "pak256_diesel_loco_2,pak256_passenger_coach"))
        b = balance_run.run_options(self.args("coach", "pak256_diesel_loco_2,pak256_passenger_coach_2"))
        self.assertNotEqual(a, b)
        self.assertNotIn("consist", balance_run.run_options(self.args("rail", "x")))
        self.assertNotIn("plane", a)

    def test_catenary_is_part_of_the_coach_options_only_when_set(self):
        # 0（既定）は入れない（#699 の済みの結果の --skip-done が変わらない）。1 なら分ける（#714）
        base = self.args("coach", "a,b")
        plain = balance_run.run_options(base)
        self.assertNotIn("catenary", plain)
        base.catenary = 1
        wired = balance_run.run_options(base)
        self.assertEqual(wired["catenary"], 1)
        self.assertNotEqual(plain, wired)
        base.scene = "rail"
        self.assertNotIn("catenary", balance_run.run_options(base))

    def test_wide_is_part_of_the_coach_options_only_when_set(self):
        # 0（既定）は入れない（済みの結果の --skip-done が変わらない）。1 なら分ける（#733。広軌の機関車 + 客車）
        base = self.args("coach", "a,b")
        plain = balance_run.run_options(base)
        self.assertNotIn("wide", plain)
        base.wide = 1
        wide = balance_run.run_options(base)
        self.assertEqual(wide["wide"], 1)
        self.assertNotEqual(plain, wide)
        base.scene = "rail"
        self.assertNotIn("wide", balance_run.run_options(base))

    def test_coach_code_is_standard_gauge_unless_wide(self):
        # 生成する Squirrel: 既定は標準軌（wt_rail・pak256_rail のまま）。--wide 1 は広軌の線路・駅・車庫と WT（wt_maglev）。置換が黙って外れたら落ちる（#733）
        class FakeGame:
            def __init__(self):
                self.code = ""

            def sq(self, code, **kw):
                self.code = code
                return "ok"

        saved = dict(balance_run.COACH_CONSIST)
        try:
            for wide in (0, 1):
                balance_run.COACH_CONSIST.update(names="a,b", catenary=0, wide=wide)
                g = FakeGame()
                balance_run.coach(g, {})
                if wide:
                    self.assertIn('WAY <- "pak256_wide_rail"', g.code)
                    self.assertNotIn('WAY <- "pak256_rail"', g.code)
                    self.assertIn("WT <- wt_maglev", g.code)
                    self.assertIn("get_available_vehicles(WT)", g.code)
                    self.assertIn("schedule_x(WT,", g.code)
                    self.assertNotIn("schedule_x(wt_rail", g.code)
                else:
                    self.assertIn('WAY <- "pak256_rail"', g.code)
                    self.assertNotIn("pak256_wide", g.code)
                    self.assertIn("schedule_x(wt_rail,", g.code)
        finally:
            balance_run.COACH_CONSIST.clear()
            balance_run.COACH_CONSIST.update(saved)

    def test_coach_is_a_passenger_scene(self):
        self.assertIn("coach", balance_run.SCENES)
        self.assertIn("coach", balance_run.PASSENGER_SCENES)
        self.assertTrue(callable(balance_run.coach))


class BusSceneTest(unittest.TestCase):
    """道路の旅客の場面（#721）: 走らせる 1 台（--head）は bus の結果だけを分け、ほかの場面の済みの結果は変えない。"""

    def args(self, scene, head):
        return types.SimpleNamespace(save=balance_run.fr.SAVE, pak=None, drive="right", speed=64, productivity_root=balance_run.ROOT,
                                     scene=scene, plane="pak256_airliner", head=head, coach=None)

    def test_head_is_part_of_the_bus_options_only(self):
        city = balance_run.run_options(self.args("bus", "pak256_city_bus"))
        old = balance_run.run_options(self.args("bus", "pak256_bus"))
        self.assertNotEqual(city, old)
        self.assertEqual(city["head"], "pak256_city_bus")
        self.assertNotIn("head", balance_run.run_options(self.args("tram", "pak256_city_bus")))

    def test_bus_is_a_passenger_scene(self):
        self.assertIn("bus", balance_run.SCENES)
        self.assertIn("bus", balance_run.PASSENGER_SCENES)
        self.assertTrue(callable(balance_run.bus))


class ResumeTest(unittest.TestCase):
    def test_skip_done_only_for_the_same_scene_and_year(self):
        with tempfile.TemporaryDirectory() as t:
            out = os.path.join(t, "sub", "a.json")
            options = balance_run.run_options(types.SimpleNamespace(
                save=balance_run.fr.SAVE, pak=None, drive="right", speed=64, productivity_root=balance_run.ROOT))
            self.assertNotIn(os.path.basename(balance_run.ROOT), str(options))  # 手元のパスを残さない
            done = lambda scene="rail", year=1930, **change: balance_run.is_done(out, scene, year, dict(options, **change))
            self.assertFalse(done())
            balance_run.write_result(out, {"options": options, "scene": "rail", "year": 1930, "months": {}})
            self.assertTrue(done())
            for change in ({"scene": "mail"}, {"year": 1950}, {"drive": "left"}, {"pak": "x"}, {"speed": 1}):
                self.assertFalse(done(**change), change)
            self.assertEqual(os.listdir(os.path.dirname(out)), ["a.json"])
            # 書く途中で止まっても、前の結果が残る
            with mock.patch.object(balance_run.json, "dump", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
                balance_run.write_result(out, {})
            self.assertTrue(done())
            # 済んでいれば、検証環境も起動も要らない
            with mock.patch.object(launch, "Game", side_effect=AssertionError), mock.patch("sys.stdout"):
                balance_run.main(["--port", "47900", "--scene", "rail", "--out", out, "--skip-done"])
            with open(out, "w", encoding="utf-8") as f:
                f.write('{"scene": "ra')
            self.assertFalse(done())


class ConvoyQueryTest(unittest.TestCase):
    def test_query_order_matches_convoy_fields(self):
        at = [convoy_stats.QUERY.index(f"c.{name}()") for name in convoy_stats.STATS]
        self.assertEqual(at, sorted(at))
        self.assertEqual(convoy_stats.STATS, ("get_transported_goods", "get_revenue", "get_cost", "get_profit"))
        self.assertEqual(convoy_stats.Convoy._fields[-4:], ("goods", "revenue", "cost", "profit"))


class WoodTrucksTest(unittest.TestCase):
    def test_trucks_on_sale_in_the_year(self):
        for year, form in ((1930, "_1930"), (1946, "_1930"), (1947, ""), (1959, ""), (1960, "_2")):
            self.assertEqual(balance_run.wood_trucks(year), (f"pak256_log_truck{form}", f"pak256_furniture_truck{form}"), year)


if __name__ == "__main__":
    unittest.main()
