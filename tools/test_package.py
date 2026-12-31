"""package.py と、build.py の Warning 検出・組み立ての鍵の検査。python -X utf8 -m unittest discover -s tools -p "test_*.py" """
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import package  # noqa: E402


def put(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class PackageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "root")
        self.build = os.path.join(self.root, "build")
        put(os.path.join(self.root, "LICENSE.md"), "CC BY-SA 4.0")
        put(os.path.join(self.root, "CREDITS.md"), "表")
        put(os.path.join(self.root, "LICENSES", "A.txt"))
        put(os.path.join(self.root, "config", ".gitkeep"), "")
        put(os.path.join(self.root, "config", "simuconf.tab"))
        put(os.path.join(self.root, "text", ".gitkeep"), "")
        put(os.path.join(self.root, "sound", "a.wav"))
        put(os.path.join(self.root, "tool", "t", "tool.nut"))
        put(os.path.join(self.build, "pak", "own.one.pak"))
        put(os.path.join(self.root, "demo", "demo.sve"))
        put(os.path.join(self.root, "compat.tab"))

    def tearDown(self):
        self.tmp.cleanup()

    def names(self):
        return sorted(a for a, _ in package.collect(self.root, self.build))

    def test_basic(self):
        self.assertEqual(self.names(), [
            "pak256/CREDITS.md", "pak256/LICENSE.md", "pak256/LICENSES/A.txt",
            "pak256/compat.tab", "pak256/config/simuconf.tab", "pak256/demo.sve", "pak256/own.one.pak",
            "pak256/sound/a.wav", "pak256/tool/t/tool.nut"])

    def test_no_demo_stops_package_but_not_runtime(self):
        os.remove(os.path.join(self.root, "demo", "demo.sve"))
        with self.assertRaises(SystemExit):
            self.names()
        self.assertNotIn("pak256/demo.sve", [a for a, _ in package.collect_runtime(self.root, self.build)])

    def test_no_pak_stops(self):
        os.remove(os.path.join(self.build, "pak", "own.one.pak"))
        with self.assertRaises(SystemExit):
            self.names()


class WarningTest(unittest.TestCase):
    def test_bad_lines(self):
        out = "Makeobj version\nWarning: unknown key foo\n   Reading\nERROR: x\n"
        self.assertEqual(build.bad_lines(out), ["Warning: unknown key foo", "ERROR: x"])
        self.assertEqual(build.bad_lines("Makeobj\n  packing tree\n"), [])

    def test_shown_lines_drops_only_banner(self):
        out = ("Makeobj version 60.12 for Simutrans 125.0 and higher\n"
               "(c) 2002-2012 V. Meyer, Hj. Malthaner, M. Pristovsek & Simutrans development team\n"
               "\n"
               "Writing file build/pak/a.pak\n"
               "   packing vehicle.pak256_bus\n"
               "Warning: unknown key foo\n"
               "ERROR: x\n")
        self.assertEqual(build.shown_lines(out), ["Writing file build/pak/a.pak", "   packing vehicle.pak256_bus",
                                                  "Warning: unknown key foo", "ERROR: x"])

    def test_makeobj_prints_without_banner(self):
        shown = io.StringIO()
        self.run_makeobj("Makeobj version 60.12\n(c) 2002-2012 x\n\n   packing vehicle.pak256_bus\n", "", shown)
        self.assertIn("packing vehicle.pak256_bus", shown.getvalue())
        self.assertNotIn("Makeobj version", shown.getvalue())
        self.assertNotIn("(c) 2002", shown.getvalue())

    def run_makeobj(self, stdout, stderr, shown=None):
        done = subprocess.CompletedProcess([], 0, stdout, stderr)  # makeobj は警告だけなら終了コード 0
        with mock.patch.object(build.subprocess, "run", return_value=done), \
                mock.patch.object(build, "dat_files", return_value=["a.dat"]), \
                contextlib.redirect_stdout(shown or io.StringIO()):
            build.makeobj("a", os.path.join(build.DAT_OUT, "a"))

    def test_warning_stops_build_with_exit_code_0(self):
        warning = 'Warning: pak256_bus:\tEntry "sped=60" ignored (check spelling)\n'
        for stdout in ("   packing vehicle.pak256_bus\n", "   packing vehicle.pak256_bus", ""):
            with self.assertRaises(SystemExit) as cm:
                self.run_makeobj(stdout, warning)
            self.assertTrue(cm.exception.code)  # 文言を渡した sys.exit は終了コード 1

    def test_clean_output_passes(self):
        self.run_makeobj("   packing vehicle.pak256_bus\n", "")


class DatOrderTest(unittest.TestCase):
    """makeobj は、フォルダを渡すと Linux で readdir の順に読む。.dat を名前の順に渡して pak の中の並びを固定する。"""

    def setUp(self):
        os.makedirs(build.BUILD, exist_ok=True)
        self.dir = tempfile.mkdtemp(dir=build.BUILD)  # makeobj() が ROOT からの相対にするので、別のドライブに置かない
        self.addCleanup(shutil.rmtree, self.dir)
        # 作る順をわざと名前の順から外す（フォルダの読み出し順に頼らないことを確かめる）
        for name in ("c.dat", "a.dat", "b.DAT", "z.png", "notes.txt"):
            put(os.path.join(self.dir, name))
        os.mkdir(os.path.join(self.dir, "sub.dat"))  # .dat で終わるフォルダは入れない

    # listdir の順は NTFS では名前順になるので、読み出し順をわざと崩して、sorted が効いていることを確かめる
    SCRAMBLED = ["c.dat", "a.dat", "b.DAT", "z.png", "notes.txt", "sub.dat"]

    def test_dat_files_sorted_and_only_dat(self):
        with mock.patch.object(build.os, "listdir", return_value=self.SCRAMBLED):
            self.assertEqual(build.dat_files(self.dir), ["a.dat", "b.DAT", "c.dat"])

    def test_makeobj_gets_files_in_name_order(self):
        done = subprocess.CompletedProcess([], 0, "   packing x\n", "")
        with mock.patch.object(build.os, "listdir", return_value=self.SCRAMBLED), \
                mock.patch.object(build.subprocess, "run", return_value=done) as run, \
                contextlib.redirect_stdout(io.StringIO()):
            build.makeobj("a", self.dir)
        args = run.call_args[0][0]
        self.assertEqual([os.path.basename(a) for a in args[3:]], ["a.dat", "b.DAT", "c.dat"])
        self.assertFalse(any(a.endswith("/") for a in args[3:]))  # フォルダでなくファイルを渡す


class ParallelTest(unittest.TestCase):
    """並べて組んでも、失敗で止まり、残りを流さず、ログが物ごとに分かれる。"""

    def test_results_keep_order_and_run_side_by_side(self):
        both = threading.Barrier(2)  # 2 つが同時に流れていなければ、時間切れで失敗する

        def func(n):
            both.wait(timeout=30)
            return n * 10

        self.assertEqual(build.run_all(func, [(1,), (2,), (3,), (4,)], 2), [10, 20, 30, 40])

    def test_failure_stops_the_rest(self):
        for error in (SystemExit("警告"), build.datgen.DatError("表")):
            ran = []

            def func(n):
                ran.append(n)
                if n == 1:
                    raise error
                time.sleep(0.02)  # 取り消す前に全部が流れ切らないようにする

            with self.assertRaises(type(error)) as cm:
                build.run_all(func, [(n,) for n in range(200)], 1)
            self.assertIs(cm.exception, error)
            self.assertLess(len(ran), 200)

    def test_failure_waits_for_running_ones(self):
        """流している makeobj が書き終わる前に戻ると、鍵が先に外れる（#1619）。"""
        started, finished = threading.Event(), threading.Event()

        def func(n):
            if n == 0:
                started.wait(30)
                raise SystemExit("警告")
            started.set()
            time.sleep(0.3)
            finished.set()

        with self.assertRaises(SystemExit):
            build.run_all(func, [(0,), (1,)], 2)
        self.assertTrue(finished.is_set())

    def build_all(self, run, jobs, rels=("a", "b", "c")):
        """rels の物だけを、makeobj の代わりに run で組む。表示を返す。"""
        shown = io.StringIO()
        with mock.patch.multiple(build, object_dirs=mock.Mock(side_effect=[list(rels), []]),
                                 stage=mock.Mock(side_effect=lambda d: (d, os.path.join(build.DAT_OUT, d))),
                                 dat_files=mock.Mock(return_value=["a.dat"])), \
                mock.patch.object(build.subprocess, "run", side_effect=run), contextlib.redirect_stdout(shown):
            build.build_all(jobs)
        return shown.getvalue()

    def test_warning_of_one_object_stops_the_build(self):
        def run(args, **_):
            bad = "Warning: x\n" if args[2].endswith("b.pak") else ""
            return subprocess.CompletedProcess(args, 0, "   packing x\n", bad)

        for jobs in (1, 3):
            with self.assertRaises(SystemExit) as cm:
                self.build_all(run, jobs)
            self.assertIn("警告か誤りを出した: b", cm.exception.code)

    def test_log_of_each_object_is_written_at_once(self):
        """物ごとのログを 1 回で書く（行ごとに書くと、並べたときにほかの物の行が挟まる）。"""
        done = subprocess.CompletedProcess([], 0, "   packing 1\n   packing 2\n", "")
        shown = mock.Mock()
        with mock.patch.object(build.subprocess, "run", return_value=done), \
                mock.patch.object(build, "dat_files", return_value=["a.dat"]), contextlib.redirect_stdout(shown):
            build.makeobj("a", os.path.join(build.DAT_OUT, "a"))
        texts = [call.args[0] for call in shown.write.call_args_list if call.args[0]]
        self.assertEqual(len(texts), 1)
        self.assertEqual(texts[0].count("\n"), 3)

    def test_objects_are_built_side_by_side(self):
        both = threading.Barrier(2)  # makeobj が 2 つ同時に流れていなければ、時間切れで失敗する

        def run(args, **_):
            both.wait(timeout=30)
            return subprocess.CompletedProcess(args, 0, "", "")

        self.build_all(run, 2, rels=("a", "b"))

    def test_same_pak_name_stops(self):
        with self.assertRaises(SystemExit) as cm:
            self.build_all(mock.Mock(), 2, rels=("road/x", "road.x"))
        self.assertIn("road.x.pak", cm.exception.code)


# 鍵を持ったまま眠る別のプロセス。引数は tools のフォルダと鍵のパス
HOLD = """
import os, sys, time
sys.path.insert(0, sys.argv[1])
import build
with build.build_lock(sys.argv[2], 10):
    print(os.getpid(), flush=True)
    time.sleep(60)
"""


class BuildLockTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        self.lock = os.path.join(self.tmp, "build.lock")

    def hold(self):
        """別のプロセスに鍵を持たせ、(Popen, その PID) を返す。"""
        here = os.path.dirname(os.path.abspath(__file__))
        holder = subprocess.Popen([sys.executable, "-X", "utf8", "-c", HOLD, here, self.lock], stdout=subprocess.PIPE)
        self.addCleanup(holder.stdout.close)
        self.addCleanup(holder.wait)
        self.addCleanup(holder.kill)  # cleanup は後に足した物から流れる
        return holder, int(holder.stdout.readline())

    def patched_main(self, makeobj, timeout):
        """出力先を一時フォルダにした build.main()。本物の build/ と makeobj には触れない。"""
        out = {name: os.path.join(self.tmp, name) for name in ("DAT_OUT", "PAK_OUT", "INFRA_DAT_OUT")}
        with mock.patch.multiple(build, LOCK_TIMEOUT=timeout, makeobj=makeobj,
                                 object_dirs=mock.Mock(return_value=["d"]),
                                 stage=mock.Mock(side_effect=lambda d, *a: (f"r{len(a)}", d)), **out), \
                mock.patch.object(sys, "argv", ["build.py"]):
            build.main()

    def test_waits_and_gets_lock_after_holder_is_killed(self):
        holder, pid = self.hold()
        killed = threading.Event()

        def kill():
            killed.set()
            holder.kill()

        err = io.StringIO()
        timer = threading.Timer(0.5, kill)
        timer.start()
        with contextlib.redirect_stderr(err), build.build_lock(self.lock, 30, poll=0.05):
            self.assertTrue(killed.is_set())  # 持ち主が切れるまでは入れない
        timer.join()
        self.assertEqual(err.getvalue().count("\n"), 1)
        self.assertIn(f"PID {pid}、", err.getvalue())

    def test_main_stops_at_timeout_without_touching_output(self):
        self.hold()
        keep = os.path.join(self.tmp, "PAK_OUT", "keep.pak")
        put(keep)
        makeobj = mock.Mock()
        with self.assertRaises(SystemExit) as cm:
            self.patched_main(makeobj, 0)
        self.assertIn("0 秒たっても終わらない", cm.exception.code)
        self.assertTrue(os.path.exists(keep))
        makeobj.assert_not_called()

    def test_main_holds_lock_while_building_and_can_run_again(self):
        def makeobj(*args):
            with self.assertRaises(SystemExit), build.build_lock(self.lock, 0):
                pass

        makeobj = mock.Mock(side_effect=makeobj)
        with contextlib.redirect_stdout(io.StringIO()):
            self.patched_main(makeobj, 5)
            first = makeobj.call_count
            self.patched_main(makeobj, 5)
        self.assertGreater(first, 0)
        self.assertEqual(makeobj.call_count, first * 2)


if __name__ == "__main__":
    unittest.main()
