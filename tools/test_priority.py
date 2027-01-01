"""tools/blender/priority.py（描画の優先度。#783・省電力の扱い。#1743）の検査。Blender 無し。MIT License。"""
import contextlib
import ctypes
import io
import os
import subprocess
import sys
import tempfile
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


def throttling(handle):
    """プロセスの省電力の扱いの指定 (ControlMask, StateMask) を読む。(0, 0) は指定なし、(1, 0) は断っている。"""
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetProcessInformation.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
    state = priority.PowerThrottling(1, 0, 0)
    if not kernel32.GetProcessInformation(handle, priority.POWER_THROTTLING, ctypes.byref(state), ctypes.sizeof(state)):
        raise ctypes.WinError(ctypes.get_last_error())
    return state.ControlMask, state.StateMask


class FullSpeedTest(unittest.TestCase):
    """省電力の扱いを断る指定（#1743）。"""

    def full_speed(self, environ, name, proc=None, **kw):
        refuse = mock.Mock(**kw)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            priority.full_speed(proc, environ, name, refuse)
        return refuse, out.getvalue()

    def test_windows_sets_itself_or_the_child(self):
        self.full_speed({}, "nt")[0].assert_called_once_with(None)
        self.full_speed({"SHEET_FULL_SPEED": "1"}, "nt", mock.Mock(_handle=7))[0].assert_called_once_with(7)

    def test_switched_off_and_other_os_do_nothing(self):
        self.full_speed({"SHEET_FULL_SPEED": "0"}, "nt")[0].assert_not_called()
        self.full_speed({}, "posix")[0].assert_not_called()

    def test_unknown_value_stops(self):
        for name in ("nt", "posix"):
            with self.assertRaises(SystemExit) as c:
                self.full_speed({"SHEET_FULL_SPEED": "off"}, name)
            self.assertIn("off", str(c.exception))

    def test_failure_is_reported_and_drawing_goes_on(self):
        for error in (OSError("denied"), AttributeError("denied")):
            _, out = self.full_speed({}, "nt", side_effect=error)
            self.assertEqual(len(out.strip().splitlines()), 1)
            self.assertIn("denied", out)

    def test_finished_child_is_not_reported(self):
        for code, lines in ((None, 1), (0, 0)):
            proc = mock.Mock(_handle=7, **{"poll.return_value": code})
            _, out = self.full_speed({}, "nt", proc, side_effect=OSError("denied"))
            self.assertEqual(len(out.splitlines()), lines)

    @unittest.skipUnless(os.name == "nt", "Windows の省電力の扱い")
    def test_real_child(self):
        """起こした子に付けて、その子の指定と優先度を読む。切ると、指定なしのまま。"""
        for value, want in (("1", (1, 0)), ("0", (0, 0))):
            with subprocess.Popen([sys.executable, "-c", "input()"], stdin=subprocess.PIPE, **priority.popen_opts({})) as p:
                try:
                    priority.full_speed(p, {"SHEET_FULL_SPEED": value})
                    self.assertEqual(throttling(int(p._handle)), want)
                    self.assertEqual(ctypes.WinDLL("kernel32").GetPriorityClass(ctypes.c_void_p(int(p._handle))), 0x40)
                finally:
                    p.kill()

    @unittest.skipUnless(os.name == "nt", "Windows の省電力の扱い")
    def test_real_self(self):
        """今のプロセスに付ける形。別のプロセスで付けて、そのプロセスの指定を読む（試験のプロセスには付けない）。"""
        code = ("import ctypes, sys\nsys.path.append('blender')\nimport priority, test_priority\n"
                "k = ctypes.WinDLL('kernel32')\nk.GetCurrentProcess.restype = ctypes.c_void_p\n"
                "priority.full_speed(environ={})\nprint(test_priority.throttling(k.GetCurrentProcess()))\n")
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", code], capture_output=True, cwd=HERE, timeout=60)
        self.assertEqual(r.stdout.decode().strip(), "(1, 0)", r.stderr.decode(errors="replace"))

    @unittest.skipUnless(os.name == "nt", "Windows の省電力の扱い")
    def test_real_failure_is_an_error(self):
        with self.assertRaises(OSError):
            priority._refuse_throttling(0)


class CallerTest(unittest.TestCase):
    """描画の入口が優先度を使っていること（Blender の中の物は構文の外から読むだけ）。"""

    def test_entries_use_priority(self):
        for path, call in (("blender/run.py", "priority.lower()"), ("blender/run.py", "priority.full_speed()"),
                           ("blender/render.py", "priority.level()"),
                           ("ami_way.py", "priority.popen_opts()"), ("blender/render.py", "priority.full_speed()"),
                           ("ami_way.py", "priority.full_speed()")):
            with open(os.path.join(HERE, path), encoding="utf-8") as f:
                self.assertIn(call, f.read(), path)


class AmiWayRunTest(unittest.TestCase):
    """run.py を通らない起動（tools/ami_way.py の run_blender）が、Blender に優先度と省電力の扱いを渡すこと。"""

    def run_blender(self, **kw):
        """(Popen の代わりの物, full_speed の代わりの物, 起こしたプロセスの代わりの物, 枠) を返す。kw は起こしたプロセスの振る舞い。"""
        sys.path.insert(0, HERE)
        try:
            import ami_way
        finally:
            sys.path.remove(HERE)
        slots, settings = mock.Mock(), mock.Mock(SLOT_DIR="x", SLOTS=1)
        proc = mock.MagicMock(returncode=0, **kw)
        proc.__enter__.return_value = proc
        self.made = proc, slots.SlotPool.return_value.try_acquire.return_value
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.dict(sys.modules, {"render_slots": slots, "sheet_settings": settings}), \
                mock.patch.dict(os.environ, {"SHEET_PRIORITY": "below_normal"}), \
                mock.patch.object(ami_way.priority, "full_speed") as full_speed, \
                mock.patch.object(ami_way.subprocess, "Popen", return_value=proc) as popen:
            ami_way.run_blender(["blender"], tmp, {}, os.path.join(tmp, "a.log"))
        return popen, full_speed

    def test_run_blender_passes_priority(self):
        popen, full_speed = self.run_blender()
        proc, slot = self.made
        self.assertEqual(popen.call_args.args[0], ["blender", "--threads", "1"])  # 枠 1 つ分のスレッド（#798）
        expected = 0x4000 if os.name == "nt" else None
        self.assertEqual(popen.call_args.kwargs.get("creationflags"), expected)
        full_speed.assert_called_once_with(proc)
        proc.kill.assert_not_called()
        slot.release.assert_called_once_with()

    def test_timeout_and_ctrl_c_stop_blender_and_free_the_slot(self):
        for error, want in ((subprocess.TimeoutExpired("blender", 1), SystemExit), (KeyboardInterrupt(), KeyboardInterrupt)):
            with self.subTest(want), self.assertRaises(want):
                self.run_blender(**{"wait.side_effect": error})
            proc, slot = self.made
            proc.kill.assert_called_once_with()
            slot.release.assert_called_once_with()


class RenderRunTest(unittest.TestCase):
    """tools/blender/render.py の run_process が、起こした Blender の省電力の扱いを断ること。"""

    def test_run_process_sets_the_child(self):
        sys.path.insert(0, HERE)
        try:
            import render
        finally:
            sys.path.remove(HERE)
        with tempfile.TemporaryFile() as out, mock.patch.object(render.priority, "full_speed") as full_speed:
            code = render.run_process([sys.executable, "-c", ""], out, dict(os.environ), 60, "")
        self.assertEqual(code, 0)
        full_speed.assert_called_once()
        self.assertEqual(full_speed.call_args.args[0].returncode, 0)   # 起こした子（Popen）


if __name__ == "__main__":
    unittest.main()
