"""tools/blender/priority.py（描画の優先度。#783）の検査。Blender 無し。MIT License。"""
import contextlib
import io
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "blender"))
import priority  # noqa: E402


class LevelTest(unittest.TestCase):
    def test_default_is_low(self):
        self.assertEqual(priority.level({}), "low")
        self.assertEqual(priority.level({"SHEET_PRIORITY": ""}), "low")

    def test_unknown_value_stops(self):
        with self.assertRaises(SystemExit) as c:
            priority.level({"SHEET_PRIORITY": "idle"})
        self.assertIn("idle", str(c.exception))


class PopenOptsTest(unittest.TestCase):
    def test_windows(self):
        self.assertEqual(priority.popen_opts({}, "nt"), {"creationflags": 0x40})
        self.assertEqual(priority.popen_opts({"SHEET_PRIORITY": "below_normal"}, "nt"), {"creationflags": 0x4000})
        self.assertEqual(priority.popen_opts({"SHEET_PRIORITY": "normal"}, "nt"), {})

    def test_other_os_does_nothing(self):
        self.assertEqual(priority.popen_opts({}, "posix"), {})


class LowerTest(unittest.TestCase):
    def lower(self, environ, name, **kw):
        set_current = mock.Mock(**kw)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            priority.lower(environ, name, set_current)
        return set_current, out.getvalue()

    def test_windows_lowers(self):
        self.lower({}, "nt")[0].assert_called_once_with(0x40)

    def test_normal_and_other_os_do_nothing(self):
        self.lower({"SHEET_PRIORITY": "normal"}, "nt")[0].assert_not_called()
        self.lower({}, "posix")[0].assert_not_called()

    def test_failure_is_reported_and_drawing_goes_on(self):
        _, out = self.lower({}, "nt", side_effect=OSError("denied"))
        self.assertEqual(len(out.strip().splitlines()), 1)
        self.assertIn("denied", out)

    @unittest.skipUnless(os.name == "nt", "Windows の優先度クラス")
    def test_real_process(self):
        """別のプロセスで下げて、そのプロセスの優先度クラスを読む（試験のプロセスは下げない）。"""
        import subprocess

        code = ("import ctypes, priority\n"
                "from ctypes import wintypes\n"
                "priority.lower({})\n"
                "k = ctypes.WinDLL('kernel32')\n"
                "k.GetCurrentProcess.restype = wintypes.HANDLE\n"
                "k.GetPriorityClass.argtypes = (wintypes.HANDLE,)\n"
                "print(k.GetPriorityClass(k.GetCurrentProcess()))\n")
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", code], capture_output=True,
                           cwd=os.path.join(HERE, "blender"), timeout=60)
        self.assertEqual(r.stdout.decode().strip(), str(0x40), r.stderr.decode(errors="replace"))


class CallerTest(unittest.TestCase):
    """描画の入口が優先度を使っていること（Blender の中の物は構文の外から読むだけ）。"""

    def test_entries_use_priority(self):
        for path, call in (("blender/run.py", "priority.lower()"), ("blender/render.py", "priority.level()"),
                           ("ami_way.py", "priority.popen_opts()")):
            with open(os.path.join(HERE, path), encoding="utf-8") as f:
                self.assertIn(call, f.read(), path)


if __name__ == "__main__":
    unittest.main()
