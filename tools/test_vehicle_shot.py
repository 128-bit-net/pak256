"""vehicle_shot.py の検査（ゲームは起動しない）。python -X utf8 -m unittest discover -s tools -p "test_*.py" """
import contextlib
import io
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game  # noqa: E402
import vehicle_shot as vs  # noqa: E402

try:
    from PIL import Image
except ImportError:  # CI の道具の環境には入っている
    Image = None

TABLE = '''VEHICLES = [
    {"name": "steam", "kind": "rail", "vehicle": "pak256_steam_loco", "tail": ["pak256_passenger_coach"]},
    {"name": "dc3", "kind": "air", "vehicle": "pak256_airliner_dc3"},
]
'''


def put(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += max(seconds, 1)


class FakeGame:
    """車両の位置の問い合わせに、順に答える。track は {編成の id: [(x, y, 速さ), …]}（最後の値を繰り返す）。"""
    track = {}
    calls = []

    def __init__(self, *args, **kwargs):
        self.kw, self.work, self.left_over = kwargs, kwargs.get("work", ""), False
        self.next_id = 0
        self.log = []
        FakeGame.calls.append(self)
        self.track = {k: list(v) for k, v in FakeGame.track.items()}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass

    def sq(self, code, timeout=30, player_nr=0):
        game.check_squirrel(code)
        self.log.append(code)
        m = re.search(r"convoy_x\((\d+)\); local p", code)
        if m:
            seq = self.track[int(m[1])]
            x, y, speed = seq.pop(0) if len(seq) > 1 else seq[0]
            return f"{x},{y},{speed}"
        if "start_convoy(player_x(0), c)" in code or "depot.start_convoy(pl, cnv); return" in code:
            self.next_id += 1
            return f"ok {self.next_id}"
        if "tool_add_city" in code:
            return "ok 20"
        return "ok"

    def settle(self, seconds=15, speed=64):
        pass

    def check_fatal(self):
        pass

    def capture_at(self, path, x, y, zoom=3):
        red = os.path.exists(os.path.join(self.kw["pak_dir"], "red.pak"))
        Image.new("RGB", (400, 300), (255, 0, 0) if red else (0, 0, 255)).save(path)
        return (200, 150)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = self.tmp.name
        FakeGame.track, FakeGame.calls = {}, []

    def tearDown(self):
        self.tmp.cleanup()

    def table(self, text=TABLE):
        path = os.path.join(self.t, "table.py")
        put(path, text)
        return path


class TableTest(Base):
    def test_fills_defaults_by_kind(self):
        steam, dc3 = vs.load_table(self.table())
        self.assertEqual((steam["way"], steam["station"], steam["depot"]),
                         ("pak256_rail", "pak256_train_station", "pak256_rail_depot"))
        self.assertEqual((dc3["depot"], dc3["tail"], dc3["way"]), ("pak256_hangar", [], None))

    def test_catenary_true_is_the_rail_catenary(self):
        row, = vs.load_table(self.table('VEHICLES = [{"name": "e", "kind": "rail", "vehicle": "v", "catenary": True}]'))
        self.assertIn('wayobj_desc_x("pak256_rail_catenary")', vs.build_script(row, 100))

    def test_wrong_tables_are_refused(self):
        row = '"name": "a", "kind": "rail", "vehicle": "v"'
        for text in ("VEHICLES = []", "X = 1", f"VEHICLES = [{{{row}}}, {{{row}}}]",
                     'VEHICLES = [{"name": "a", "kind": "ship", "vehicle": "v"}]',
                     'VEHICLES = [{"name": "a", "kind": "rail"}]',
                     f'VEHICLES = [{{{row}, "speed": 1}}]',
                     f'VEHICLES = [{{{row}, "tail": "coach"}}]',
                     'VEHICLES = [{"name": "a", "kind": "rail", "vehicle": "v\\"); x"}]',
                     'VEHICLES = [{"name": "a", "kind": "air", "vehicle": "v", "tail": ["w"]}]'):
            with self.subTest(text), self.assertRaises(ValueError):
                vs.load_table(self.table(text))


class ScriptTest(Base):
    def test_scripts_compile_checks_and_carry_names(self):
        steam, dc3 = vs.load_table(self.table())
        build, start = vs.build_script(steam, 100), vs.start_script(steam, 100)
        for code in (build, start, vs.town_script([steam, dc3])):
            game.check_squirrel(code)
        self.assertIn('"pak256_steam_loco", "pak256_passenger_coach"', start)
        self.assertIn('typeof e == "string"', start)  # change_schedule の成功は true

    def test_air_head_holds_the_plane_at_its_row(self):
        _, dc3 = vs.load_table(self.table())
        head = vs.air_head(dc3, 112, wait_full=True)
        self.assertIn("AY <- 112;", head)
        self.assertIn("BY <- 112;", head)
        self.assertIn("HOLD <- true; WAIT_A <- 100;", head)
        with open(os.path.join(vs.HERE, "vehicle_check", "air.nut"), encoding="utf-8") as f:
            nut = f.read()
        self.assertIn("WAIT_A, 0)", nut)
        self.assertIn("if (!HOLD) depot.start_convoy", nut)


class WaitTest(Base):
    def wait(self, track, done, **kw):
        FakeGame.track = {1: track}
        clock = Clock()
        return vs.wait_for(FakeGame(), 1, "steam (pak256_steam_loco)", done, clock=clock, sleep=clock.sleep, **kw)

    def test_stops_when_the_vehicle_passes_the_spot(self):
        track = [(x, 100, 40) for x in range(100, 115)]
        self.assertEqual(self.wait(track, vs.passing(100, 1))[0], 110)

    def test_other_direction_does_not_count(self):
        track = [(112, 100, 40), (111, 100, 40), (110, 100, 40)]
        self.assertEqual(self.wait(track, vs.passing(100, -1))[0], 110)
        with self.assertRaises(RuntimeError):
            self.wait(track, vs.passing(100, 1), stall=10)

    def test_stalled_vehicle_fails_with_name_and_position(self):
        with self.assertRaisesRegex(RuntimeError, r"steam \(pak256_steam_loco\): 60 秒動かない（位置 100,100）"):
            self.wait([(100, 100, 0)], vs.passing(100, 1))

    def test_moving_but_never_there_fails_at_the_limit(self):
        track = [(x % 3 + 100, 100, 40) for x in range(500)]
        with self.assertRaisesRegex(RuntimeError, "撮る位置に来ない"):
            self.wait(track, vs.passing(100, 1), limit=30)

    def test_parked_needs_the_station_and_a_full_stop(self):
        track = [(71, 105, 0), (71, 105, 0), (66, 105, 30), (66, 105, 0), (66, 105, 0)]
        self.assertEqual(self.wait(track, vs.parked(100)), (66, 105, 0))


@unittest.skipIf(Image is None, "Pillow が無い")
class MainTest(Base):
    def run_main(self, *extra):
        for side, name in (("before", "red.pak"), ("after", "blue.pak")):
            put(os.path.join(self.t, side, name))
        args = [self.t, "47800", "--after", os.path.join(self.t, "after"), "--table", self.table(),
                "--out", os.path.join(self.t, "out"), *extra]
        with mock.patch.object(vs, "Game", FakeGame), contextlib.redirect_stdout(io.StringIO()):
            vs.main(args)
        return os.path.join(self.t, "out")

    def test_one_command_makes_the_pairs(self):
        steam = [(x, 100, 40) for x in [*range(100, 120), *range(118, 100, -1)]]
        FakeGame.track = {1: steam, 2: [(66, 117, 0)]}
        out = self.run_main("--before", os.path.join(self.t, "before"))
        names = sorted(n for n in os.listdir(out) if n.endswith(".png"))
        self.assertEqual(names, sorted(f"{n}.png" for n in (
            "steam_e_x1", "steam_e_x2", "steam_w_x1", "steam_w_x2", "dc3_park_x1", "dc3_park_x2")))
        with Image.open(os.path.join(out, "steam_e_x1.png")) as im:
            self.assertEqual(im.getpixel((100, 100)), (255, 0, 0))  # 左が前
            self.assertEqual(im.getpixel((im.width - 100, 100)), (0, 0, 255))
        self.assertEqual([n for n in os.listdir(out) if n.startswith(vs.sc.EXTRACTED)], [])

    def test_stalled_scene_exits_with_the_reason(self):
        FakeGame.track = {1: [(100, 100, 0)]}
        with self.assertRaisesRegex(SystemExit, "動かない（位置 100,100）"):
            self.run_main("--before", os.path.join(self.t, "before"), "--stall", "0.2")

    def test_measure_fails_on_nothing_carried_and_takes_no_shots(self):
        FakeGame.track = {1: [(x, 100, 40) for x in range(100, 200)], 2: [(x, 117, 40) for x in range(60, 160)]}
        rows = [vs.convoy_stats.Convoy(0, "ok", 0, 0, 0, 0, (0, 0), (0, 0), (0, 0), (0, 0))]
        with mock.patch.object(vs.convoy_stats, "convoys", lambda g: rows), \
                self.assertRaisesRegex(SystemExit, "0 のまま: 後の steam, 後の dc3"):
            self.run_main("--measure", "--seconds", "0")
        self.assertFalse([n for n in os.listdir(os.path.join(self.t, "out")) if n.endswith(".png")])

    def test_shooting_needs_before(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            self.run_main()


if __name__ == "__main__":
    unittest.main()
