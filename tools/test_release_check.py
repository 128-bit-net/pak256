"""release_check.py の検査（ゲームは起動しない）。python -X utf8 -m unittest discover -s tools -p "test_*.py" """
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import zipfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import release_check as rc  # noqa: E402

VC = rc.VC


def put(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def make_zip(path, *names):
    with zipfile.ZipFile(path, "w") as z:
        for n in names:
            z.writestr("pak256/" + n, path + n)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        t = self.tmp.name
        self.zips = {side: os.path.join(t, side + ".zip") for side in rc.SIDES}
        for z in self.zips.values():
            make_zip(z, "a.pak", "demo.sve", "config/simuconf.tab")
        self.exe = os.path.join(t, "env", rc.game.EXE)
        put(self.exe, "exe")
        self.work = rc.Work(os.path.join(t, "work"), self.zips, self.exe)


class FreightTest(unittest.TestCase):
    def test_freight_uses_names_in_the_previous_release(self):
        # 前の版の pak にも同じ場面を置くので、後から足した車の名前を使わない（#1290）
        import freight_run
        import wood_run
        seen = []
        before = wood_run.LOG, wood_run.FURN
        lines = [(n, 0, 0, (src, 2), (dst, 2), [], 0) for n, src, dst in
                 (("coal", "pak256_coal_mine", "pak256_coal_kraftwerk"), ("wood", "pak256_forest_plantation", "pak256_sawmill"))]
        with mock.patch.object(freight_run, "LINES", lines), mock.patch.object(wood_run, "place"), \
                mock.patch.object(freight_run, "place_line", return_value=(0, 0, 0)), \
                mock.patch.object(freight_run, "build_consist", return_value=""), \
                mock.patch.object(wood_run, "layout", return_value=({}, [], [])), \
                mock.patch.object(wood_run, "trucks", lambda *a: seen.append((wood_run.LOG, wood_run.FURN))), \
                contextlib.redirect_stdout(io.StringIO()):
            rc.freight(mock.Mock())
        self.assertEqual(seen, [("pak256_log_truck", "pak256_furniture_truck")])
        self.assertEqual((wood_run.LOG, wood_run.FURN), before)


class ListStepTest(Base):
    def test_the_step_is_run_and_fails_on_differences(self):
        self.assertIn("list", rc.steps())
        args = mock.Mock(env="env", port=47800)
        with mock.patch.object(rc.list_check, "run", return_value=[]) as run, contextlib.redirect_stdout(io.StringIO()):
            rc.run_list(self.work, "list", args)
        self.assertEqual(run.call_args.kwargs["pak_dir"], self.work.pak("new"))
        with mock.patch.object(rc.list_check, "run", return_value=["違い"]), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(RuntimeError):
                rc.run_list(self.work, "list", args)

    def test_done_mark_follows_the_dats(self):
        with mock.patch.object(rc.list_check, "source_objects", return_value=[{"name": "a"}]):
            before = self.work.inputs("list")
        with mock.patch.object(rc.list_check, "source_objects", return_value=[{"name": "b"}]):
            self.assertNotEqual(self.work.inputs("list"), before)


class StepTest(unittest.TestCase):
    def test_select_takes_names_and_prefixes(self):
        self.assertEqual(rc.select(None), rc.steps())
        self.assertEqual(rc.select("demo,new-ship"), ["new-ship", "demo-prev", "demo-new"])
        self.assertEqual(rc.select("load-prev"), ["load-prev-land", "load-prev-ship", "load-prev-freight"])
        with self.assertRaises(ValueError):
            rc.select("loa")

    def test_gone_steps_are_added_only_with_gone(self):
        self.assertNotIn("prev-gone", rc.steps())
        names = rc.steps(gone=True)
        self.assertLess(names.index("prev-gone"), names.index("load-new-gone"))
        self.assertEqual(rc.select("prev-gone,load", gone=True)[0], "prev-gone")
        self.assertEqual(rc.waits_for("load-new-gone", names), ["prev-gone"])
        with self.assertRaises(ValueError):
            rc.select("prev-gone")

    def test_gauge_scenes_are_placed_with_the_new_version_only(self):
        for scene in rc.NEW_SCENES:
            self.assertIn(f"new-{scene}", rc.steps())
            self.assertNotIn(f"prev-{scene}", rc.steps())
        self.assertEqual(rc.select("new"), [f"new-{s}" for s in rc.SCENES + rc.NEW_SCENES])

    def test_every_scene_has_placing_count_and_views(self):
        scenes = set(rc.SCENES + rc.NEW_SCENES)
        self.assertEqual(set(rc.PLACE), scenes)
        self.assertEqual(set(rc.EXPECTED), scenes)
        self.assertEqual(set(rc.VIEWS), scenes)
        self.assertIn("extra", rc.NEW_SCENES)
        self.assertEqual(len(rc.EXTRA_CARS), rc.EXPECTED["extra"])

    def test_placing_comes_before_loading(self):
        names = rc.steps()
        for scene in rc.SCENES:
            self.assertLess(names.index(f"prev-{scene}"), names.index(f"load-new-{scene}"))


class WorkTest(Base):
    def test_done_mark_follows_the_inputs(self):
        save = self.work.save("prev", "land")
        put(save, "one")
        for step in ("new-land", "prev-land", "load-new-land"):
            self.work.mark(step, self.work.inputs(step))
            self.assertTrue(self.work.done(step), step)
        put(save, "two")  # 前の版の保存を作り直したら、読み直す
        self.assertFalse(self.work.done("load-new-land"))
        self.assertTrue(self.work.done("new-land"))
        make_zip(self.zips["new"], "b.pak")  # 確かめる版が変われば、置き直す
        work = rc.Work(self.work.root, self.zips, self.exe)
        self.assertFalse(work.done("new-land"))
        self.assertTrue(work.done("prev-land"))

    def test_done_mark_follows_the_exe_and_each_zip(self):
        put(self.work.save("prev", "land"))
        steps = ["load-prev-land", "load-new-land", "demo-prev", "demo-new", "title"]
        for step in steps:
            self.work.mark(step, self.work.inputs(step))
        make_zip(self.zips["new"], "b.pak")
        work = rc.Work(self.work.root, self.zips, self.exe)
        self.assertEqual([s for s in steps if work.done(s)], ["load-prev-land", "demo-prev"])
        put(self.exe, "another")
        work = rc.Work(self.work.root, self.zips, self.exe)
        self.assertEqual([s for s in steps if work.done(s)], [])

    def test_unpack_takes_each_zip_and_follows_a_new_one(self):
        def demo(work, side):
            with open(os.path.join(work.pak(side), "demo.sve"), encoding="utf-8") as f:
                return f.read()

        with contextlib.redirect_stdout(io.StringIO()):
            self.work.unpack()
        self.assertEqual([demo(self.work, s) for s in rc.SIDES], [self.zips[s] + "demo.sve" for s in rc.SIDES])
        with zipfile.ZipFile(self.zips["new"], "w") as z:
            z.writestr("pak256/a.pak", "x")
            z.writestr("pak256/demo.sve", "replaced")
        work = rc.Work(self.work.root, self.zips, self.exe)
        work.unpack()
        self.assertEqual(demo(work, "new"), "replaced")

    def test_env_copy_has_save_folder_and_no_settings(self):
        env = os.path.dirname(self.exe)
        put(os.path.join(env, "settings.xml"))
        put(os.path.join(env, "config", "simuconf.tab"), "one")
        dest = self.work.env_copy(env, "load-new-land")
        self.assertNotEqual(dest, self.work.env_dir("load-prev-land"))  # 段ごとに分ける
        self.assertTrue(os.path.isfile(os.path.join(dest, rc.game.EXE)))
        self.assertTrue(os.path.isdir(os.path.join(dest, "save")))
        self.assertFalse(os.path.exists(os.path.join(dest, "settings.xml")))
        put(os.path.join(env, "config", "simuconf.tab"), "two")  # 呼ぶたびに作り直す
        self.work.env_copy(env, "load-new-land")
        with open(os.path.join(dest, "config", "simuconf.tab"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "two")

    def test_env_copy_keeps_a_folder_it_did_not_make(self):
        mine = self.work.path("env", "demo-new", "mine.txt")
        put(mine)
        with self.assertRaises(RuntimeError):
            self.work.env_copy(os.path.dirname(self.exe), "demo-new")
        self.assertTrue(os.path.isfile(mine))

    def test_loading_steps_use_their_own_env(self):
        put(self.work.save("prev", "land"))
        with contextlib.redirect_stdout(io.StringIO()):
            self.work.unpack()
        envs = []

        def launch(_work, _step, env, *_args, **_kwargs):
            envs.append(env)
            raise InterruptedError  # 起動の手前で止める

        args = mock.Mock(env=os.path.dirname(self.exe), port=47840)
        steps = [("load-prev-land", rc.run_load), ("load-new-land", rc.run_load), ("demo-new", rc.run_demo)]
        with mock.patch.object(rc, "launch", launch):
            for step, runner in steps:
                with self.assertRaises(InterruptedError):
                    runner(self.work, step, args)
        self.assertEqual(envs, [self.work.env_dir(step) for step, _ in steps])

    def test_run_step_marks_only_a_finished_step(self):
        def fail(*_):
            raise RuntimeError("x")

        with mock.patch.object(rc, "run_place", fail), self.assertRaises(RuntimeError):
            rc.run_step(self.work, "new-land", None)
        self.assertFalse(self.work.done("new-land"))
        with mock.patch.object(rc, "run_place", lambda *_: None):
            rc.run_step(self.work, "new-land", None)
        self.assertTrue(self.work.done("new-land"))

    def test_rerun_removes_the_old_outputs(self):
        old = [self.work.result("prev_land"), self.work.save("prev", "land"), self.work.path("screens", "prev_land.png"),
               self.work.path("screens", "prev_land_1.png")]
        kept = self.work.path("screens", "load_prev_land_end.png")
        for path in old + [kept, self.work.path("summary.txt")]:
            put(path)
        self.work.mark("prev-land", self.work.inputs("prev-land"))
        self.work.clear_outputs("prev-land")
        self.assertEqual([p for p in old if os.path.exists(p)], [])
        self.assertFalse(self.work.done("prev-land"))
        self.assertTrue(os.path.isfile(kept))
        self.work.clear_outputs("summary")
        self.assertFalse(os.path.exists(self.work.path("summary.txt")))


class PrevSavesTest(Base):
    """--prev-saves（#1719）。前の版の保存データを引数で渡す。"""

    def setUp(self):
        super().setUp()
        self.given = os.path.join(self.tmp.name, "given")
        put(os.path.join(self.given, "prev_land.sve"), "given land")
        self.work = rc.Work(self.work.root, self.zips, self.exe, prev_saves=self.given)

    def test_load_reads_the_given_save_and_follows_it(self):
        self.assertEqual(self.work.load_save("land"), os.path.join(self.given, "prev_land.sve"))
        self.assertEqual(self.work.load_save("gone"), self.work.save("prev", "gone"))
        self.assertTrue(self.work.saved("land"))  # prev-land を流していなくても読める
        self.assertFalse(self.work.saved("ship"))
        self.work.mark("load-new-land", self.work.inputs("load-new-land"))
        self.assertTrue(self.work.done("load-new-land"))
        put(os.path.join(self.given, "prev_land.sve"), "another")
        self.assertFalse(self.work.done("load-new-land"))

    def test_load_step_puts_a_copy_of_the_given_save_into_the_env(self):
        put(self.work.save("prev", "land"), "own land")
        seen = {}

        def launch(_work, _step, env, save, *_args, **_kwargs):
            with open(os.path.join(env, "save", save + ".sve"), encoding="utf-8") as f:
                seen["save"] = f.read()
            raise RuntimeError("ここまで")

        args = rc.parser().parse_args(["--env", os.path.dirname(self.exe), "--new", self.zips["new"],
                                       "--prev", self.zips["prev"], "--port", "47800"])
        with mock.patch.object(rc, "launch", launch), self.assertRaisesRegex(RuntimeError, "ここまで"):
            rc.run_load(self.work, "load-new-land", args)
        self.assertEqual(seen["save"], "given land")

    def test_run_all_loads_without_the_placing_step_and_summary_names_the_save(self):
        ran = []

        def run(cmd, **_):
            ran.append(cmd[cmd.index("--step") + 1])
            return subprocess.CompletedProcess(cmd, 0)

        args = rc.parser().parse_args(["--env", os.path.dirname(self.exe), "--new", self.zips["new"], "--prev", self.zips["prev"],
                                       "--work", self.work.root, "--prev-saves", self.given])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(rc.run_all(self.work, args, ["load-new-land"], run=run), [])
        self.assertEqual(ran, ["load-new-land"])
        self.assertIn("--prev-saves）: prev_land.sve SHA-256 " + rc.sha(self.work.load_save("land"))[:12],
                      rc.summary_text(self.work)[0])

    def test_child_needs_only_the_save_of_its_own_step(self):
        """段を流す子は --only を受けない。渡した中に自分の場面の保存があれば流せる（#1719 のゲームの確かめで止まった）。"""
        argv = ["--env", os.path.dirname(self.exe), "--new", self.zips["new"], "--prev", self.zips["prev"],
                "--work", self.work.root, "--port", "47800", "--prev-saves", self.given, "--step", "load-new-land"]
        with mock.patch.object(rc, "run_step") as run_step:
            rc.main(argv)
        self.assertEqual(run_step.call_args.args[1], "load-new-land")

    def test_children_get_the_folder_and_bad_folders_stop(self):
        base = ["--env", os.path.dirname(self.exe), "--new", self.zips["new"], "--prev", self.zips["prev"],
                "--work", self.work.root, "--port", "47800"]
        args = rc.parser().parse_args(base + ["--prev-saves", self.given])
        command = rc.child_command(args, "load-new-land", 1)
        self.assertEqual(command[command.index("--prev-saves") + 1], self.given)
        for rest, word in ((["--prev-saves", self.work.path("saves"), "--only", "load"], "書き換える"),
                           (["--prev-saves", self.given, "--only", "load-new-ship"], "prev_ship.sve")):
            with self.subTest(word=word), mock.patch.object(rc, "run_all", side_effect=AssertionError("流している")), \
                    mock.patch.object(rc.game, "port_in_use", lambda p: False), self.assertRaisesRegex(SystemExit, word):
                rc.main(base + rest)


class CiReleaseTest(unittest.TestCase):
    def test_release_draft_is_always_a_prerelease(self):
        with open(os.path.join(rc.game.ROOT, ".github", "workflows", "ci.yml"), encoding="utf-8") as f:
            lines = [ln for ln in f.read().splitlines() if "gh release create" in ln]
        self.assertEqual(len(lines), 1)
        self.assertIn(" --draft --prerelease ", lines[0])


class RunTest(Base):
    def args(self, redo=False):
        return rc.parser().parse_args(["--env", os.path.dirname(self.exe), "--new", self.zips["new"],
                                       "--prev", self.zips["prev"], "--work", self.work.root] + (["--redo"] if redo else []))

    def run_all(self, chosen, code=0, redo=False, on_run=lambda cmd: None):
        ran = []

        def run(cmd, **_):
            on_run(cmd)
            ran.append(cmd[-1])
            return subprocess.CompletedProcess(cmd, code)

        with contextlib.redirect_stdout(io.StringIO()):
            failed = rc.run_all(self.work, self.args(redo), chosen, run=run)
        return ran, failed

    def test_done_steps_are_skipped_unless_redo(self):
        self.work.mark("new-land", self.work.inputs("new-land"))
        self.assertEqual(self.run_all(["new-land", "new-ship"])[0], ["new-ship"])
        self.assertEqual(self.run_all(["new-land"], redo=True)[0], ["new-land"])

    def test_load_waits_for_the_save_and_failures_are_returned(self):
        ran, failed = self.run_all(["load-new-land", "new-ship"], code=1)
        self.assertEqual(ran, ["new-ship"])
        self.assertEqual(failed, ["load-new-land", "new-ship"])

    def test_failed_save_step_fails_the_load_and_ends(self):
        for error in (None, subprocess.TimeoutExpired("x", 1)):
            def run(cmd, **_):
                if error:
                    raise error
                return subprocess.CompletedProcess(cmd, 1)

            result = []
            with contextlib.redirect_stdout(io.StringIO()):
                worker = threading.Thread(target=lambda: result.extend(
                    rc.run_all(self.work, self.args(), ["prev-land", "load-new-land"], run=run)), daemon=True)
                worker.start()
                worker.join(10)  # 失敗した段を待ち続けない
            self.assertFalse(worker.is_alive())
            self.assertEqual(result, ["prev-land", "load-new-land"])

    def test_load_and_summary_wait_for_their_steps(self):
        def save(cmd):
            if cmd[-1].startswith("prev-"):
                time.sleep(0.2)  # 待たないなら、この間に load が始まる
                scene = cmd[-1].split("-")[1]
                put(self.work.save("prev", scene))
                self.work.mark(cmd[-1], self.work.inputs(cmd[-1]))

        ran, failed = self.run_all(["load-new-land", "new-ship", "prev-land", "summary"], on_run=save)
        self.assertEqual(failed, [])
        self.assertLess(ran.index("prev-land"), ran.index("load-new-land"))
        self.assertEqual(ran[-1], "summary")

    def test_parallel_steps_take_different_ports(self):
        args = rc.parser().parse_args(["--env", "e", "--new", self.zips["new"], "--prev", self.zips["prev"],
                                       "--work", self.work.root, "--port", "47840", "--jobs", "3"])
        together = threading.Barrier(3, timeout=10)  # 3 段が同時に走らなければ失敗
        ports = []

        def run(cmd, **_):
            ports.append(int(cmd[cmd.index("--port") + 1]))
            together.wait()
            return subprocess.CompletedProcess(cmd, 0)

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(rc.run_all(self.work, args, ["new-land", "new-ship", "new-freight"], run=run), [])
        self.assertEqual(sorted(ports), [47840, 47841, 47842])


class SummaryTest(Base):
    DATA = {"drive_left": "false", "maintenance": "1 2", "signals": "4", "end_maintenance": "1 2", "halts": ["a"],
            "vehicles": ["0=x"], "positions": {"(1) a": 5, "(2) b": 1}, "goods": {"(1) a": 3}}

    def test_compare_load_shows_differences(self):
        text = "\n".join(rc.compare_load(self.DATA, dict(self.DATA, signals="3", halts=["b"])))
        self.assertIn("signals: 違い（前 4 / 今 3）", text)
        self.assertIn("前だけ ['a'] 今だけ ['b']", text)
        self.assertIn("vehicles: 同じ（1 件）", text)
        self.assertIn("動かなかった編成 ['(2) b']", text)

    def test_added_lines_hides_step_names_and_numbers(self):
        put(self.work.path("logs", "a.simu.log"), "Warning: load-prev-land/x id 12\nMessage: ok\n")
        put(self.work.path("logs", "b.simu.log"), "Warning: load-new-land/x id 99\nERROR: new thing\n")
        add = rc.added_lines(self.work, "a", "b", "load-prev-land", "load-new-land")
        self.assertEqual(dict(add), {"ERROR: new thing": 1})

    def test_summary_lists_missing_steps(self):
        text, missing = rc.summary_text(self.work)
        self.assertIn("new-land", missing)
        self.assertNotIn("summary", missing)
        self.assertIn("済んでいない段", text)

    def test_summary_reads_only_finished_steps(self):
        for side, goods in (("new", {"a": 1, "b": 0}), ("prev", {"a": 2})):
            rc.write_json(self.work.result(f"{side}_land"), {"goods": goods})
            self.work.mark(f"{side}-land", self.work.inputs(f"{side}-land"))
        text = rc.summary_text(self.work)[0]
        self.assertIn("[new で置く: land] 編成 2、運んだ数 0 の編成 ['b']", text)
        self.assertIn("置いた編成が版で違う: land。前だけ [] 今だけ ['b']", text)
        self.work.unmark("new-land")  # 印の外れた段の古い値は出さない
        text = rc.summary_text(self.work)[0]
        self.assertNotIn("[new で置く: land]", text)


class ReadTest(unittest.TestCase):
    def test_convoys_are_keyed_by_name_with_position_and_goods(self):
        row = "(10) x|3,4|5|0|1,2|5,6|0,0|0,0;(2) y|7,8|0|0|ERR|ERR|ERR|ERR;"
        g = mock.Mock()
        g.sq.return_value = row
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(rc.read_convoys(g), {"(2) y": ((7, 8), 0, 0), "(10) x": ((3, 4), 3, 11)})


class ScriptTest(unittest.TestCase):
    def test_signal_head_is_replaced_once(self):
        code = rc.signal_code()
        self.assertEqual(code.count(rc.SIGNAL_HEAD), 1)
        self.assertNotIn("OY <- 60;", code.split("local pl")[0].replace("// ", ""))

    def test_land_script_uses_own_names(self):
        with open(os.path.join(VC, "release_land.nut"), encoding="utf-8") as f:
            code = f.read()
        self.assertNotIn("ami_", code)


class GoneTest(unittest.TestCase):
    def test_names_and_kinds(self):
        self.assertEqual(rc.release_gone.names_of(" a, b ,,"), ["a", "b"])
        self.assertEqual(rc.release_gone.names_of(None), [])
        self.assertEqual(rc.release_gone.parse_kind("depot 16"), ("depot", 16))
        self.assertEqual(rc.release_gone.parse_kind("building"), ("building", None))

    def test_layout_puts_air_on_the_airport_and_one_row_each(self):
        items = rc.release_gone.layout([("h", "depot", 16), ("p", "vehicle", 16), ("d", "depot", 2), ("b", "building", None)])
        self.assertEqual(len({(i["x"], i["y"]) for i in items}), 4)
        self.assertEqual(items[1]["y"] - items[0]["y"], rc.release_gone.AIR_STEP)
        with self.assertRaises(ValueError):
            rc.release_gone.layout([("s", "vehicle", 3)])

    def test_compare_shows_each_item_and_the_convoy(self):
        item = {"name": "n", "kind": "depot", "convoy": 1, "tile": "placed"}
        prev = {"tile": "old", "convoy": "c1", "start": "ok", "moved": True}
        new = {"tile": "now", "convoy": "c2", "start": "ng", "moved": False}
        text = "\n".join(rc.release_gone.compare([item], [prev], [new]))
        for want in ("n（depot）", "置いた直後 [placed] / 前で読む [old] / 今で読む [now]",
                     "前 [c1] 出す=ok 動いた=True / 今 [c2] 出す=ng 動いた=False"):
            self.assertIn(want, text)

    def test_waytype_numbers_follow_the_game(self):
        # 本体の waytype_t（simtypes.h）の値
        names = {wt: v[0] for wt, v in rc.release_gone.LAND.items()}
        self.assertEqual(names, {1: "wt_road", 2: "wt_rail", 5: "wt_monorail", 6: "wt_maglev", 7: "wt_tram", 8: "wt_narrowgauge"})

    def test_consist_answer_is_read_and_a_bad_one_fails(self):
        self.assertEqual(rc.release_gone.parse_consist("1 a,b"), (True, ["a", "b"]))
        self.assertEqual(rc.release_gone.parse_consist("0 a"), (False, ["a"]))
        with self.assertRaises(RuntimeError):
            rc.release_gone.parse_consist("no vehicle")


class GoneGameTest(unittest.TestCase):
    """ゲームの代わりの g で、置く段の架線と、読んだ後の「動いたか」を見る。"""

    def test_each_convoy_is_judged_by_its_own_positions(self):
        reads = {1: iter(["1,0 a"] + ["1,0 a"] * 6), 2: iter(["2,0 b"] + ["3,0 b"] * 6)}

        def sq(code, **_kwargs):
            for cid, values in reads.items():
                if f"c.id=={cid})" in code and "start_convoy" not in code:
                    return next(values)
            return "ok"

        items = [{"name": n, "kind": "depot", "convoy": i, "x": 0, "y": 0} for i, n in ((1, "still"), (2, "moves"))]
        with mock.patch.object(rc.release_gone.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
            rows = rc.release_gone.check(mock.Mock(sq=sq), items, lambda i: "s")
        self.assertEqual([r["moved"] for r in rows], [False, True])

    def test_electric_vehicle_gets_the_catenary(self):
        for flag, wanted in (("1", True), ("0", False)):
            codes = []

            def sq(code, **_kwargs):
                codes.append(code)
                if "needs_electrification" in code:
                    return f"{flag} v"
                return "7" if "change_schedule" in code else "ok"

            item = {"name": "pak256_tram_depot", "kind": "depot", "wt": 7, "x": 60, "y": 60}
            self.assertEqual(rc.release_gone._place_land(mock.Mock(sq=sq), item), 7)
            self.assertEqual(any("pak256_tram_catenary" in c for c in codes), wanted)


class GoneWorkTest(Base):
    def test_done_mark_follows_the_names(self):
        put(self.work.save("prev", "gone"))
        work = rc.Work(self.work.root, self.zips, self.exe, gone=["a"])
        work.mark("prev-gone", work.inputs("prev-gone"))
        self.assertTrue(work.done("prev-gone"))
        self.assertFalse(rc.Work(self.work.root, self.zips, self.exe, gone=["b"]).done("prev-gone"))

    def test_child_gets_the_names(self):
        args = rc.parser().parse_args(["--env", "e", "--new", "n", "--prev", "p", "--gone", "a,b"])
        cmd = rc.child_command(args, "prev-gone", 1)
        self.assertEqual(cmd[cmd.index("--gone") + 1], "a,b")

    def test_summary_has_the_gone_section(self):
        work = rc.Work(self.work.root, self.zips, self.exe, gone=["a"])
        put(work.save("prev", "gone"))
        item = {"name": "a", "kind": "building", "convoy": None, "tile": "t"}
        rc.write_json(work.result("prev_gone"), {"items": [item]})
        for side, line in (("prev", "same"), ("new", "Warning: gone")):
            rc.write_json(work.result(f"load_{side}_gone"), {"rows": [{"tile": side}]})
            put(work.path("logs", f"load_{side}_gone.simu.log"), line + "\n")
        for step in ("prev-gone", "load-prev-gone", "load-new-gone"):
            work.mark(step, work.inputs(step))
        text, _missing = rc.summary_text(work)
        for want in ("[版で消える物: a]", "今で読む [new]", "Warning: gone"):
            self.assertIn(want, text)

    def test_zero_revenue_is_listed_under_its_scene(self):
        rc.write_json(self.work.result("new_narrow"), {"goods": {"a": 1}, "revenue": {"a": 0}})
        self.work.mark("new-narrow", self.work.inputs("new-narrow"))
        lines = rc.summary_text(self.work)[0].splitlines()
        head = next(i for i, line in enumerate(lines) if line.startswith("[new で置く: narrow]"))
        self.assertLess(head, lines.index("  収入 0 の編成 ['a']"))

    def test_load_gone_fails_when_the_previous_version_cannot_move(self):
        rows = [{"name": "a", "moved": False}]
        put(self.work.save("prev", "gone"))
        rc.write_json(self.work.result("prev_gone"), {"items": []})
        args = mock.Mock(env="e", port=1)
        with mock.patch.object(rc, "launch", return_value=contextlib.nullcontext(mock.Mock(left_over=False))), \
                mock.patch.object(rc.release_gone, "check", return_value=rows), mock.patch.object(rc, "keep_log"), \
                mock.patch.object(rc, "check_left"), mock.patch.object(rc.Work, "env_copy", return_value=self.tmp.name):
            os.makedirs(os.path.join(self.tmp.name, "save"), exist_ok=True)
            with self.assertRaises(RuntimeError):
                rc.run_load_gone(self.work, "load-prev-gone", args)
            rc.run_load_gone(self.work, "load-new-gone", args)  # 今の版で動かないのは、比べる結果として残す

    def test_houses_fail_when_the_script_does(self):
        with mock.patch.object(rc.narrow_run, "station_houses", return_value="1,2:0 no house at 1 halt(s)"), \
                contextlib.redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
            rc.houses(None, "signal")


if __name__ == "__main__":
    unittest.main()
