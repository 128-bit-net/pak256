"""tools/ci/bpy_blender.py（bpy を `blender` のふりで動かす入口。#781）の引数の読み方の検査。bpy は使わない。"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "ci"))
import bpy_blender as B  # noqa: E402

# tools/blender/render.py が呼ぶ形（先頭の --threads は、枠を取れたときだけ）
RENDER = ["-b", "--factory-startup", "--python-exit-code", "1", "--python", "/x/run.py", "--", "/m.py", "/out", "v"]


class ParseTest(unittest.TestCase):
    def test_render_command(self):
        got = B.parse(RENDER)
        self.assertEqual(got, {"script": "/x/run.py", "threads": None, "rest": ["/m.py", "/out", "v"], "version": False})

    def test_threads_before_the_flags(self):
        # render.py は先頭（実行ファイルの直後）に --threads を足す
        got = B.parse(["--threads", "6", *RENDER])
        self.assertEqual(got["threads"], 6)
        self.assertEqual(got["script"], "/x/run.py")
        self.assertEqual(got["rest"], ["/m.py", "/out", "v"])

    def test_arguments_after_the_separator_are_kept_as_they_are(self):
        # `--` より後ろは、Blender の引数に似ていても読まない
        got = B.parse(["--python", "s.py", "--", "-b", "--threads", "9", "--bogus"])
        self.assertEqual(got["rest"], ["-b", "--threads", "9", "--bogus"])
        self.assertIsNone(got["threads"])

    def test_short_and_long_forms(self):
        got = B.parse(["--background", "-t", "2", "-P", "s.py"])
        self.assertEqual((got["script"], got["threads"], got["rest"]), ("s.py", 2, []))

    def test_version_needs_no_script(self):
        self.assertTrue(B.parse(["--version"])["version"])
        self.assertTrue(B.parse(["-v"])["version"])

    def test_unknown_argument_stops(self):
        with self.assertRaises(SystemExit) as c:
            B.parse(["-b", "--engine", "CYCLES", "--python", "s.py"])
        self.assertIn("--engine", str(c.exception))

    def test_missing_value_stops(self):
        for argv in (["--python"], ["--python", "s.py", "--threads"], ["--python-exit-code"]):
            with self.subTest(argv), self.assertRaises(SystemExit):
                B.parse(argv)

    def test_bad_threads_stops(self):
        for value in ("0", "-1", "two", ""):
            with self.subTest(value), self.assertRaises(SystemExit):
                B.parse(["--python", "s.py", "--threads", value])

    def test_bad_exit_code_stops(self):
        with self.assertRaises(SystemExit):
            B.parse(["--python-exit-code", "x", "--python", "s.py"])

    def test_no_script_stops(self):
        for argv in ([], ["-b", "--factory-startup"], ["--", "a"]):
            with self.subTest(argv), self.assertRaises(SystemExit) as c:
                B.parse(argv)
            self.assertIn("--python", str(c.exception))


class InstalledLayoutTest(unittest.TestCase):
    def test_setup_scripts_exist_and_use_the_shim(self):
        with open(os.path.join(HERE, "ci", "setup_cloud.sh"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("bpy_blender.py", text)
        self.assertIn("BPY_VERSION", text)
        with open(os.path.join(HERE, "..", "ci.env"), encoding="utf-8") as f:
            env = f.read()
        self.assertRegex(env, r"(?m)^BPY_VERSION=\d+\.\d+\.\d+$")
        self.assertRegex(env, r"(?m)^MAKEOBJ_FALLBACK_URL=https://.+/makeobj_linux-x64-.+")


if __name__ == "__main__":
    unittest.main()
