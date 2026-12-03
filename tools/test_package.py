"""package.py と build.py の Warning 検出の検査。python -X utf8 -m unittest discover -s tools -p "test_*.py" """
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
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
        put(os.path.join(self.build, "pak", "own.one.pak"))
        put(os.path.join(self.root, "demo", "demo.sve"))

    def tearDown(self):
        self.tmp.cleanup()

    def names(self):
        return sorted(a for a, _ in package.collect(self.root, self.build))

    def test_basic(self):
        self.assertEqual(self.names(), [
            "pak256/CREDITS.md", "pak256/LICENSE.md", "pak256/LICENSES/A.txt",
            "pak256/config/simuconf.tab", "pak256/demo.sve", "pak256/own.one.pak",
            "pak256/sound/a.wav"])

    def test_no_demo_stops_package_but_not_runtime(self):
        os.remove(os.path.join(self.root, "demo", "demo.sve"))
        with self.assertRaises(SystemExit):
            self.names()
        self.assertNotIn("pak256/demo.sve", [a for a, _ in package.collect_runtime(self.root, self.build)])

    def test_no_pak_stops(self):
        os.remove(os.path.join(self.build, "pak", "own.one.pak"))
        with self.assertRaises(SystemExit):
            self.names()

    def test_ami_license_included_when_texts_ready(self):
        put(os.path.join(self.build, "ami_license.txt"))
        put(os.path.join(self.root, "LICENSE.md"), "CC BY-SA 4.0 と CC BY 4.0")
        put(os.path.join(self.root, "CREDITS.md"), "AMI")
        self.assertIn("pak256/ami_license.txt", self.names())

    def test_ami_license_without_credits_stops(self):
        put(os.path.join(self.build, "ami_license.txt"))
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


if __name__ == "__main__":
    unittest.main()
