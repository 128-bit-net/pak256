"""release_check.py の検査（ゲームは起動しない）。python -X utf8 -m unittest discover -s tools -p "test_*.py" """
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile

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


class StepTest(unittest.TestCase):
    def test_select_takes_names_and_prefixes(self):
        self.assertEqual(rc.select(None), rc.steps())
        self.assertEqual(rc.select("demo,new-ship"), ["new-ship", "demo-prev", "demo-new"])
        self.assertEqual(rc.select("load-prev"), ["load-prev-land", "load-prev-ship", "load-prev-freight"])
        with self.assertRaises(ValueError):
            rc.select("loa")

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

    def test_unpack_takes_each_zip(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.work.unpack()
        for side in rc.SIDES:
            self.assertTrue(os.path.isfile(os.path.join(self.work.pak(side), "demo.sve")), side)
        self.assertNotEqual(self.work.pak("prev"), self.work.pak("new"))

    def test_env_copy_has_save_folder_and_no_settings(self):
        put(os.path.join(os.path.dirname(self.exe), "settings.xml"))
        dest = self.work.env_copy(os.path.dirname(self.exe))
        self.assertTrue(os.path.isfile(os.path.join(dest, rc.game.EXE)))
        self.assertTrue(os.path.isdir(os.path.join(dest, "save")))
        self.assertFalse(os.path.exists(os.path.join(dest, "settings.xml")))


class RunTest(Base):
    def args(self, redo=False):
        return rc.parser().parse_args(["--env", os.path.dirname(self.exe), "--new", self.zips["new"],
                                       "--prev", self.zips["prev"], "--work", self.work.root] + (["--redo"] if redo else []))

    def run_all(self, chosen, code=0, redo=False):
        ran = []

        def run(cmd, **_):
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


class SummaryTest(Base):
    DATA = {"drive_left": "false", "maintenance": "1 2", "signals": "4", "end_maintenance": "1 2", "halts": ["a"],
            "vehicles": ["0=x"], "positions": {"0": 5, "1": 1}, "goods": {"(0) x": 3}}

    def test_compare_load_shows_differences(self):
        text = "\n".join(rc.compare_load(self.DATA, dict(self.DATA, signals="3", halts=["b"])))
        self.assertIn("signals: 違い（前 4 / 今 3）", text)
        self.assertIn("前だけ ['a'] 今だけ ['b']", text)
        self.assertIn("vehicles: 同じ（1 件）", text)
        self.assertIn("動かなかった編成 ['1']", text)

    def test_added_lines_hides_step_names_and_numbers(self):
        put(self.work.path("logs", "a.simu.log"), "Warning: load-prev-land/x id 12\nMessage: ok\n")
        put(self.work.path("logs", "b.simu.log"), "Warning: load-new-land/x id 99\nERROR: new thing\n")
        add = rc.added_lines(self.work, "a", "b", "load-prev-land", "load-new-land")
        self.assertEqual(dict(add), {"ERROR: new thing": 1})

    def test_summary_lists_missing_steps(self):
        text, missing = rc.summary_text(self.work)
        self.assertIn("new-land", missing)
        self.assertIn("済んでいない段", text)


class ScriptTest(unittest.TestCase):
    def test_signal_head_is_replaced_once(self):
        code = rc.signal_code()
        self.assertEqual(code.count(rc.SIGNAL_HEAD), 1)
        self.assertNotIn("OY <- 60;", code.split("local pl")[0].replace("// ", ""))

    def test_land_script_uses_own_names(self):
        with open(os.path.join(VC, "release_land.nut"), encoding="utf-8") as f:
            code = f.read()
        self.assertNotIn("ami_", code)


if __name__ == "__main__":
    unittest.main()
