"""redraw_check.py の検査。仮のリポジトリと小さいスクリプトで確かめる（本物の絵は描かない）。"""
import ast
import contextlib
import glob
import io
import time
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ami_way  # noqa: E402
import redraw_check as R  # noqa: E402

# 引数なしで流すと、隣の a.yaml に TEXT を書くスクリプト
WRITER = """import os
TEXT = {text!r}
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), {name!r}), "w", newline="\\n") as f:
    f.write(TEXT)
"""
SCRIPT = "objects/a/draw_a.py"
SECOND = "objects/b/draw_b.py"


class RealListTest(unittest.TestCase):
    def test_every_script_is_listed(self):
        # 描くスクリプトを足して一覧に足し忘れると、ここで落ちる
        self.assertEqual(R.unlisted(R.ROOT), ([], []))

    def test_sound_script_is_listed(self):
        self.assertIn("tools/make_sounds.py", R.SCRIPTS)


class TempRepo(unittest.TestCase):
    """2 本のスクリプトと、その出力をコミットした仮のリポジトリ。"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.git("init", "-q")
        self.put(SCRIPT, WRITER.format(text="one\n", name="a.yaml"))
        self.put("objects/a/a.yaml", "one\n")
        self.put(SECOND, WRITER.format(text="two\n", name="b.yaml"))
        self.put("objects/b/b.yaml", "two\n")
        self.commit()

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false",
                        "-c", "commit.gpgsign=false", *args], cwd=self.root, check=True, capture_output=True)

    def commit(self, allow_empty=False):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x", *(["--allow-empty"] if allow_empty else []))

    def put(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)


class CheckTest(TempRepo):
    def check(self, scripts=(SCRIPT, SECOND), libraries=()):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = R.check(self.root, scripts, libraries)
        return code, out.getvalue()

    def test_same_output_passes(self):
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("差は無い", out)

    def test_all_differences_are_listed(self):
        # 変わった（コミットしていない .py の直しでも流せる）・増えた
        self.put(SCRIPT, WRITER.format(text="changed\n", name="a.yaml"))
        self.put(SECOND, WRITER.format(text="new\n", name="new.yaml"))
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("変わった: objects/a/a.yaml", out)
        self.assertIn("増えた: objects/b/new.yaml", out)

    def test_deleted_output_is_listed(self):
        self.put(SCRIPT, "import os\nos.remove(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'a.yaml'))\n")
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("消えた: objects/a/a.yaml", out)

    def test_dirty_before_stops_without_running(self):
        self.put("objects/a/a.yaml", "edited by hand\n")
        with mock.patch.object(R, "run_script") as run:
            code, out = self.check()
        self.assertEqual(code, 2, out)
        self.assertIn("流す前から変更のあるファイル", out)
        self.assertIn("objects/a/a.yaml", out)
        run.assert_not_called()

    def test_untracked_before_stops(self):
        self.put("sound/new.wav", "x")
        code, out = self.check()
        self.assertEqual(code, 2, out)
        self.assertIn("sound/new.wav", out)

    def test_unlisted_script_stops(self):
        self.put("objects/c/anything.py", "")
        code, out = self.check()
        self.assertEqual(code, 2, out)
        self.assertIn("一覧に無いスクリプト: objects/c/anything.py", out)

    def test_library_is_not_run(self):
        self.put("objects/c/lib.py", "raise SystemExit(1)\n")
        self.commit()
        code, out = self.check(libraries=("objects/c/lib.py",))
        self.assertEqual(code, 0, out)

    def test_listed_but_missing_stops(self):
        code, out = self.check(scripts=(SCRIPT, SECOND, "objects/gone/draw_gone.py"))
        self.assertEqual(code, 2, out)
        self.assertIn("一覧にあるのに無い: objects/gone/draw_gone.py", out)

    def test_failing_script_fails_and_the_rest_runs(self):
        self.put(SCRIPT, "raise SystemExit('boom')\n")
        self.put(SECOND, WRITER.format(text="changed\n", name="b.yaml"))
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("boom", out)
        self.assertIn(f"失敗したスクリプトがある: {SCRIPT}", out)
        self.assertIn("変わった: objects/b/b.yaml", out)


class JobsTest(TempRepo):
    """順に流しても並べて流しても、同じ結果になる。"""

    def run_check(self, jobs):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = R.check(self.root, (SCRIPT, SECOND), (), jobs=jobs)
        return code, out.getvalue()

    def test_failure_and_difference_are_the_same_with_any_jobs(self):
        # 1 本目が落ちても、残りは流れて差が出る。行は一覧の順
        self.put(SCRIPT, "raise SystemExit('boom')\n")
        self.put(SECOND, WRITER.format(text="changed\n", name="b.yaml"))
        for jobs in (1, 2):
            with self.subTest(jobs=jobs):
                code, out = self.run_check(jobs)
                self.assertEqual(code, 1, out)
                self.assertIn(f"同時に {jobs} 本", out)
                self.assertIn(f"失敗したスクリプトがある: {SCRIPT}", out)
                self.assertIn("変わった: objects/b/b.yaml", out)
                self.assertLess(out.index(f"{SCRIPT}: 失敗"), out.index(f"{SECOND}: 成功"))
                self.git("checkout", "--", "objects/b/b.yaml")

    def test_late_scripts_run_after_the_others(self):
        # ほかのスクリプトが書く絵を読む物（LATE）は、並べて流す組が終わった後に流す（#1780）
        done, real = [], R.timed

        def record(root, script):
            if script == SECOND:
                time.sleep(0.5)
            result = real(root, script)
            done.append(script)
            return result

        self.put(SCRIPT, "pass\n")
        self.put(SECOND, "pass\n")
        with mock.patch.object(R, "timed", record), mock.patch.object(R, "LATE", (SCRIPT,)):
            self.run_check(2)
        self.assertEqual(done, [SECOND, SCRIPT])
        self.assertIn("objects/gui/draw_gui.py", R.LATE)
        self.assertTrue(set(R.LATE) <= set(R.SCRIPTS))

    def test_scripts_run_at_the_same_time(self):
        # 2 本が同時に待ち合わせられる。順に流すと、待ち合わせが時間切れになる
        barrier = threading.Barrier(2, timeout=10)

        def wait(root, script):
            barrier.wait()

        with mock.patch.object(R, "run_script", wait):
            code, out = self.run_check(2)
        self.assertEqual(code, 0, out)

    def test_arguments(self):
        self.assertEqual(R.parse_args([]), {"content_only": False, "jobs": None, "changed": False, "base": None, "list_only": False})
        self.assertEqual(R.parse_args(["--content", "--jobs", "1"]),
                         {"content_only": True, "jobs": 1, "changed": False, "base": None, "list_only": False})
        self.assertEqual(R.parse_args(["--changed", "--base", "abc", "--list"]),
                         {"content_only": False, "jobs": None, "changed": True, "base": "abc", "list_only": True})
        for bad in (["--jobs"], ["--jobs", "0"], ["--jobs", "x"], ["--other"], ["--help"]):
            self.assertIsNone(R.parse_args(bad), bad)


class ChangedTest(TempRepo):
    """--changed（#1376）の流し方。"""
    NOW = {"Python": "3.14.6", "Pillow": "13.0.0", "numpy": "2.5.5", "PyYAML": "6.0.3"}

    def setUp(self):
        super().setUp()
        self.put("tools/requirements.txt", "numpy==1\n")
        self.put("config/x.tab", "a=1\n")
        # 出力の名前を組み立てて、名前のつながりでは選ばれないようにする（書く物の表だけが b.yaml と結ぶ）
        self.put(SECOND, WRITER.format(text="two\n", name="b.yaml").replace("'b.yaml'", "'b.' + 'yaml'"))
        self.commit()
        self.versions = dict(self.NOW)
        patch = mock.patch.object(R, "installed_versions", lambda: dict(self.versions))
        patch.start()
        self.addCleanup(patch.stop)

    def check(self, **kw):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = R.check(self.root, (SCRIPT, SECOND), (), jobs=1, **kw)
        return code, out.getvalue()

    def changed(self, **kw):
        return self.check(changed=True, base="HEAD", **kw)

    def record(self):
        code, out = self.check()
        self.assertEqual(code, 0, out)

    def ran(self, out):
        return [s for s in (SCRIPT, SECOND) if f"{s}: 成功" in out]

    def test_without_a_record_everything_runs_and_the_record_is_saved(self):
        code, out = self.changed()
        self.assertEqual((code, self.ran(out)), (0, [SCRIPT, SECOND]), out)
        self.assertIn("記録が無い", out)
        self.assertTrue(os.path.isfile(R.versions_path(self.root)))
        code, out = self.changed()
        self.assertEqual((code, self.ran(out)), (0, []), out)
        self.assertIn("0 本を流す・2 本は飛ばす", out)

    def test_only_the_changed_script_runs(self):
        self.record()
        self.put(SCRIPT, WRITER.format(text="one\n", name="a.yaml") + "x = 1\n")
        code, out = self.changed()
        self.assertEqual((code, self.ran(out)), (0, [SCRIPT]), out)
        self.assertIn("1 本を流す・1 本は飛ばす", out)
        self.assertIn(f"選んだ: {SCRIPT}", out)

    def test_a_committed_output_alone_runs_its_script(self):
        self.record()
        self.put("objects/b/b.yaml", "hand edit\n")
        self.commit()
        code, out = self.check(changed=True, base="HEAD~1")
        self.assertEqual((code, self.ran(out)), (1, [SECOND]), out)
        self.assertIn("変わった: objects/b/b.yaml", out)

    def test_a_new_version_runs_everything(self):
        self.record()
        for name in ("Python", "Pillow", "numpy"):
            with self.subTest(name):
                self.versions = dict(self.NOW, **{name: "9.9"})
                code, out = self.changed(list_only=True)
                self.assertIn(f"{name} {self.NOW[name]} → 9.9", out)
                self.assertIn("2 本を流す・0 本は飛ばす", out)

    def test_an_untraced_change_runs_everything(self):
        self.record()
        self.put("tools/requirements.txt", "numpy==2\n")
        code, out = self.changed(list_only=True)
        self.assertIn("2 本を流す・0 本は飛ばす", out)
        self.assertIn("tools/requirements.txt: 読むスクリプトを追えない", out)

    def test_a_config_change_runs_everything(self):
        # Blender の側の IGNORED は config/ を数えないが、Pillow の側では全部を流す
        self.record()
        self.put("config/x.tab", "a=2\n")
        code, out = self.changed(list_only=True)
        self.assertIn("2 本を流す・0 本は飛ばす", out)
        self.assertIn("config/x.tab: 読むスクリプトを追えない", out)

    def test_list_runs_nothing(self):
        self.record()
        self.put(SCRIPT, WRITER.format(text="changed\n", name="a.yaml"))
        code, out = self.changed(list_only=True)
        self.assertEqual((code, self.ran(out)), (0, []), out)

    def test_a_failed_run_keeps_no_new_record(self):
        self.put(SCRIPT, WRITER.format(text="changed\n", name="a.yaml"))
        self.assertEqual(self.check()[0], 1)
        self.assertFalse(os.path.isfile(R.versions_path(self.root)))


class VersionsTest(unittest.TestCase):
    def test_the_drawing_parts_are_recorded(self):
        found = R.installed_versions()
        for name in ("Python", "Pillow", "numpy", "PyYAML"):
            self.assertTrue(found.get(name), name)


class PictureTest(TempRepo):
    """絵は、バイトだけの違いと画素の違いを分けて出す。"""

    def png(self, color, level):
        from PIL import Image
        path = os.path.join(self.root, "objects/a/a.png")
        Image.new("RGB", (8, 8), color).save(path, compress_level=level)

    def describe(self, color, level):
        self.png((1, 2, 3), 9)
        self.commit()
        self.png(color, level)
        found = R.changes(self.root)
        self.assertEqual([p for _, p in found], ["objects/a/a.png"])
        return R.describe(self.root, *found[0])

    def test_bytes_only(self):
        self.assertIn("バイトだけが違う", self.describe((1, 2, 3), 0))

    def test_pixels(self):
        self.assertIn("中身が違う", self.describe((9, 2, 3), 9))


PNG_WRITER = """import os
from PIL import Image
Image.new({mode!r}, {size!r}, {color!r}).save(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "a.png"), compress_level={level})
"""


class ContentModeTest(TempRepo):
    """--content（content_only）: PNG のバイトだけの違いだけを通す。"""

    def setUp(self):
        super().setUp()
        self.draw(level=9)
        self.commit()

    def draw(self, mode="RGB", size=(8, 8), color=(1, 2, 3), level=9):
        self.put(SCRIPT, PNG_WRITER.format(mode=mode, size=size, color=color, level=level))

    def run_check(self, **kw):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = R.check(self.root, (SCRIPT,), (SECOND,), **kw)
        return code, out.getvalue()

    def committed(self):
        # 描いたものをコミットしておく（流す前の変更を無くす）
        self.run_check()
        self.commit(allow_empty=True)

    def test_bytes_only_fails_without_content_and_passes_with_it(self):
        self.committed()
        self.draw(level=0)  # 圧縮だけが違う
        code, out = self.run_check()
        self.assertEqual(code, 1, out)
        self.assertIn("バイトだけが違う", out)
        self.commit(allow_empty=True)
        self.draw(level=9)
        code, out = self.run_check(content_only=True)
        self.assertEqual(code, 0, out)
        self.assertIn("差は無い", out)
        self.assertIn("コミットの中身に戻した", out)
        self.assertEqual(R.changes(self.root), [])   # バイトだけ違う PNG は作業ツリーに残さない

    def test_pixel_size_and_mode_differences_fail_with_content(self):
        for kw in ({"color": (9, 2, 3)}, {"size": (9, 8)}, {"mode": "RGBA", "color": (1, 2, 3, 255)}):
            with self.subTest(kw):
                self.draw(level=9)
                self.committed()
                self.draw(level=0, **kw)
                code, out = self.run_check(content_only=True)
                self.assertEqual(code, 1, out)
                self.assertIn("変わった: objects/a/a.png", out)
                self.assertIn("中身が違う", out)
                self.git("checkout", "--", "objects")

    def test_other_files_still_fail_with_content(self):
        self.committed()
        self.put(SECOND, WRITER.format(text="changed\n", name="b.yaml"))
        code, out = self.check_both()
        self.assertEqual(code, 1, out)
        self.assertIn("変わった: objects/b/b.yaml", out)

    def test_bytes_only_png_does_not_hide_other_differences(self):
        self.committed()
        self.draw(level=0)  # PNG はバイトだけが違う
        self.put(SECOND, WRITER.format(text="changed\n", name="b.yaml"))
        code, out = self.check_both()
        self.assertEqual(code, 1, out)
        self.assertIn("変わった: objects/b/b.yaml", out)
        self.assertNotIn("変わった: objects/a/a.png", out)

    def test_wav_and_tab_differences_fail_with_content(self):
        # PNG 以外は、音のバイトだけの違いも表の違いも通さない
        wav = ("import os, wave\n"
               "d = os.path.dirname(os.path.abspath(__file__))\n"
               "w = wave.open(os.path.join(d, 'a.wav'), 'wb')\n"
               "w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)\n"
               "w.writeframes(bytes({n}))\nw.close()\n")
        self.put(SCRIPT, wav.format(n=4))
        self.put(SECOND, WRITER.format(text="a\tb\n", name="b.tab"))
        self.commit()
        self.check_both()
        self.commit(allow_empty=True)
        self.put(SCRIPT, wav.format(n=6))
        self.put(SECOND, WRITER.format(text="a\tc\n", name="b.tab"))
        code, out = self.check_both()
        self.assertEqual(code, 1, out)
        self.assertIn("変わった: objects/a/a.wav", out)
        self.assertIn("変わった: objects/b/b.tab", out)

    def check_both(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = R.check(self.root, (SCRIPT, SECOND), (), content_only=True)
        return code, out.getvalue()


class InfraTest(TempRepo):
    """--infra: ami_way.py の代わりの関数で確かめる（AMI・Blender は使わない）。"""

    A, B = "infra/road/pak256_a", "infra/rail/pak256_b"

    def setUp(self):
        super().setUp()
        for folder, kind, extra in ((self.A, "road", '"profile": {}'), (self.B, "track", '"drop": 1')):
            name = folder.rsplit("/", 1)[1]
            self.put(f"{folder}/way.json", '{"kind": "%s", %s, "base": "x", "dat": '
                     '{"intro_year": 1, "topspeed": 1, "cost": 1, "maintenance": 1}}' % (kind, extra))
            self.put(f"{folder}/{name}.dat", "old\n")
        self.put("infra/ami.env", "AMI_COMMIT=" + "0" * 40 + "\n")
        self.commit()
        self.drawn = []
        work = tempfile.TemporaryDirectory()  # 描き終えた印の置き場を、手元の build/ から離す
        self.addCleanup(work.cleanup)
        patch = mock.patch.object(ami_way, "WORK", work.name)
        patch.start()
        self.addCleanup(patch.stop)

    def mark(self, folder):
        name = folder.rsplit("/", 1)[1]
        path = os.path.join(self.root, folder, "way.json")
        self.put(f"{folder}/{name}.png", "sheet")
        self.commit()
        ami_way.mark_done(name, path, ami_way.done_state(name, {name: path}, "0" * 40))
        return name

    def run_infra(self, write=None, code=0, **kw):
        def render(root, names):
            self.drawn.append(names)
            for rel, text in (write or {}).items():
                if text is None:
                    os.remove(os.path.join(root, rel))
                else:
                    self.put(rel, text)
            return code

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            result = R.check_infra(self.root, render=render, **kw)
        return result, out.getvalue()

    def test_same_output_passes(self):
        code, out = self.run_infra()
        self.assertEqual(code, 0, out)
        self.assertIn("描く 2 個", out)
        self.assertIn("差は無い", out)

    def test_changed_added_and_deleted_are_listed(self):
        code, out = self.run_infra(write={f"{self.A}/pak256_a.dat": "new\n", f"{self.A}/extra.png": "x",
                                          f"{self.B}/pak256_b.dat": None})
        self.assertEqual(code, 1, out)
        self.assertIn(f"変わった: {self.A}/pak256_a.dat", out)
        self.assertIn(f"増えた: {self.A}/extra.png", out)
        self.assertIn(f"消えた: {self.B}/pak256_b.dat", out)

    def test_rerun_after_a_difference_still_reports_it(self):
        # 差のあるまま止まった後も、同じコマンドで続きを流せる
        self.put(f"{self.A}/pak256_a.dat", "new\n")
        code, out = self.run_infra()
        self.assertEqual(code, 1, out)
        self.assertEqual(len(self.drawn), 1)
        self.assertIn(f"変わった: {self.A}/pak256_a.dat", out)

    def test_kind_limits_what_is_drawn_and_compared(self):
        self.put(f"{self.B}/pak256_b.dat", "new\n")  # 対象の外の変更は数えない
        code, out = self.run_infra(kind="road", force=True)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.drawn, [["pak256_a"]])

    def test_conclusion_does_not_claim_no_diff_for_skipped_sheets(self):
        """飛ばしたシートがあれば、結論を「差は無い」にしないで、確かめていない数を入れる（#1033）。"""
        self.mark(self.A)
        code, out = self.run_infra()
        self.assertEqual(code, 0, out)
        self.assertIn("描き直した 1 個に差は無い（1 個は描き直していないので確かめていない", out)
        self.assertNotIn("[redraw] 差は無い", out)
        self.mark(self.B)
        out = self.run_infra()[1]
        self.assertIn("2 個すべて描き直していないので、差は確かめていない", out)
        self.assertNotIn("差は無い", out)

    def test_skipped_are_counted_and_force_removes_the_marks(self):
        name = self.mark(self.A)
        code, out = self.run_infra()
        self.assertEqual(code, 0, out)
        self.assertIn("描く 1 個・描き終えていて飛ばす 1 個", out)
        self.assertIn("1 個は描き直していないので確かめていない", out)
        code, out = self.run_infra(force=True, code=1)  # 描く前に失敗しても、印は残らない
        self.assertIn("描く 2 個", out)
        self.assertFalse(os.path.exists(ami_way.done_path(name)))

    def test_staged_new_file_is_listed_as_added(self):
        self.put(f"{self.A}/new.png", "x")
        self.git("add", "-A")
        code, out = self.run_infra()
        self.assertEqual(code, 1, out)
        self.assertIn(f"増えた: {self.A}/new.png", out)

    def test_content_passes_bytes_only_png(self):
        from PIL import Image
        path = os.path.join(self.root, self.A, "pak256_a.png")
        Image.new("RGB", (8, 8)).save(path, compress_level=9)
        self.commit()
        Image.new("RGB", (8, 8)).save(path, compress_level=0)
        self.assertEqual(self.run_infra()[0], 1)
        self.assertEqual(self.run_infra(content_only=True)[0], 0)

    def test_render_command_and_exit_code(self):
        with mock.patch.object(R.subprocess, "run", return_value=mock.Mock(returncode=7)) as run:
            self.assertEqual(R.render_infra(self.root, ["pak256_a"]), 7)
        self.assertEqual(run.call_args[0][0][-2:], ["render", "pak256_a"])

    @mock.patch.object(R, "infra_note", mock.Mock(return_value=None))  # 手元の木の変更に左右されないように
    def test_main_accepts_ami_repo(self):
        """--ami-repo は、ほかの道具と同じ引数。環境変数 AMI_REPO にして描く側へ渡す（#1033）。"""
        with mock.patch.dict(os.environ, {}), mock.patch.object(R, "check_infra", return_value=0) as infra:
            self.assertEqual(R.main(["--infra", "--ami-repo", "some/dir", "pak256_a"]), 0)
            self.assertEqual(os.environ["AMI_REPO"], os.path.abspath("some/dir"))
        self.assertEqual(infra.call_args.kwargs["names"], ["pak256_a"])
        with mock.patch.object(R, "check_infra") as infra, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(R.main(["--infra", "--ami-repo"]), 2)
        infra.assert_not_called()

    @mock.patch.object(R, "infra_note", mock.Mock(return_value=None))  # 手元の木の変更に左右されないように
    def test_main_dispatches_infra(self):
        with mock.patch.object(R, "check_infra", return_value=5) as infra:
            self.assertEqual(R.main(["--infra", "--force"]), 5)
        self.assertTrue(infra.call_args.kwargs["force"])

    def test_documented_commands_cover_every_kind(self):
        with open(os.path.join(R.ROOT, "docs", "layout.md"), encoding="utf-8") as f:
            lines = [ln for ln in f if "redraw_check.py --infra --kind " in ln]
        kinds = [k for ln in lines for k in ln.split("--kind ")[1].strip().split(",")]
        self.assertEqual(sorted(kinds), sorted(ami_way.KINDS))

    def test_documented_order_draws_sources_first(self):
        """docs/layout.md の --infra の行を上から流すと、ほかの物の絵を読む物（アイコンが読む物がある物と踏切）は、
        読まれる物の後に描かれる（#459）。1 行の中の順は ami_way.select が決める。"""
        with open(os.path.join(R.ROOT, "docs", "layout.md"), encoding="utf-8") as f:
            lines = [ln for ln in f if "redraw_check.py --infra --kind " in ln]
        found = ami_way.specs()
        order = [n for ln in lines for n in ami_way.select([], found, ln.split("--kind ")[1].strip())]
        self.assertEqual(sorted(order), sorted(found))
        checked = {"icons_from": 0, "ways": 0}
        for name in order:
            spec = ami_way.load_spec(found[name])
            ways = ami_way.way_files(found[name], spec) if spec.get("kind") in ami_way.CROSSING_KINDS else []
            for key, deps in (("icons_from", ami_way.icon_deps(name, found)), ("ways", [w for w, _, _ in ways])):
                for dep in deps:
                    self.assertLess(order.index(dep), order.index(name), (key, dep, name))
                    checked[key] += 1
        self.assertTrue(all(checked.values()), checked)

    def test_way_json_edit_is_not_a_difference(self):
        with open(os.path.join(self.root, self.A, "way.json"), "a", encoding="utf-8") as f:
            f.write("\n")
        code, out = self.run_infra()
        self.assertEqual(code, 0, out)

    def dependent(self):
        """描き終えていないトンネルの中の道 pak256_b と、描き終えている pak256_t・pak256_a。"""
        self.mark(self.A)
        tunnel = "infra/rail/pak256_t"
        self.put(f"{tunnel}/way.json", '{"kind": "tunnel", "drop": 1, "base": "x", "dat": '
                 '{"intro_year": 1, "topspeed": 1, "cost": 1, "maintenance": 1, "way": "pak256_b"}}')
        self.put(f"{self.B}/pak256_b.png", "sheet")
        self.put(f"{tunnel}/pak256_t.png", "sheet")
        self.commit()
        found = ami_way.specs(os.path.join(self.root, "infra"))
        ami_way.mark_done("pak256_t", found["pak256_t"], ami_way.done_state("pak256_t", found, "0" * 40))
        return found

    def run_real(self, found, fail=None):
        """ami_way.run で飛ばすかを決める。fail の物は、render() と同じく印を消した後に失敗する。"""

        def render(root, names):
            def draw(name):
                self.drawn.append(name)
                if name == fail:
                    if os.path.isfile(ami_way.done_path(name)):
                        os.remove(ami_way.done_path(name))
                    raise RuntimeError(name)
                self.put(os.path.relpath(os.path.dirname(found[name]), root) + f"/{name}.png", "new")

            try:
                ami_way.run("render", names, found, "0" * 40, lambda n: None, draw)
            except RuntimeError:
                return 1
            return 0

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            R.check_infra(self.root, kind="road,track,tunnel", render=render)
        return out.getvalue()

    def test_redrawn_because_a_source_changed_is_not_counted_as_skipped(self):
        """描き終えていた物も、読む物の絵が変われば ami_way.py が描き直すので、「描き直していない」に数えない（#469）。"""
        out = self.run_real(self.dependent())
        self.assertEqual(self.drawn, ["pak256_b", "pak256_t"], out)
        self.assertIn("描き終えていた 1 個は、読む物が変わったので描き直した", out)
        self.assertIn("1 個のシートは今回描き直していない", out)

    def test_failed_redraw_is_not_counted_as_redrawn(self):
        out = self.run_real(self.dependent(), fail="pak256_t")
        self.assertEqual(self.drawn, ["pak256_b", "pak256_t"], out)
        self.assertNotIn("読む物が変わったので描き直した", out)
        self.assertIn("2 個のシートは今回描き直していない", out)

    def test_render_failure_fails(self):
        code, out = self.run_infra(code=1)
        self.assertEqual(code, 1, out)
        self.assertIn("描画が失敗した", out)

    def test_nothing_to_draw_does_not_draw_everything(self):
        for kw in ({"kind": "canal"}, {"kind": "no_such"}, {"names": ["pak256_none"]},
                   {"names": ["pak256_a", "pak256_b"], "kind": "road"}):
            with self.subTest(kw):
                code, out = self.run_infra(**kw)
                self.assertEqual(code, 2, out)
        self.assertEqual(self.drawn, [])

    def test_arguments(self):
        self.assertEqual(R.parse_infra_args(["--kind", "road", "pak256_a", "--force", "--content"]),
                         {"names": ["pak256_a"], "kind": "road", "force": True, "content_only": True, "changed": False, "base": None,
                          "list_only": False})
        self.assertEqual(R.parse_infra_args(["--changed", "--base", "HEAD", "--list", "--kind", "road"]),
                         {"names": [], "kind": "road", "force": False, "content_only": False, "changed": True, "base": "HEAD",
                          "list_only": True})
        for bad in (["--kind"], ["--kind", "road", "--kind", "track"], ["--jobs", "1"], ["--limit", "1"], ["--base", "HEAD"],
                    ["--changed", "pak256_a"], ["--changed", "--base"]):
            self.assertIsNone(R.parse_infra_args(bad), bad)


    def test_changed_draws_only_affected(self):
        code, out = self.run_infra(changed=True, base="HEAD")
        self.assertEqual((code, self.drawn), (0, []), out)
        self.assertIn("描き直すインフラは無い", out)
        with open(os.path.join(self.root, self.A, "way.json"), encoding="utf-8") as f:
            text = f.read()
        self.put(f"{self.A}/way.json", text + "\n")
        code, out = self.run_infra(changed=True, base="HEAD")
        self.assertEqual(self.drawn, [["pak256_a"]], out)

    def test_changed_list_and_kind_draw_nothing_else(self):
        self.put("infra/ami.env", "AMI_COMMIT=" + "1" * 40 + "\n")
        code, out = self.run_infra(changed=True, base="HEAD", list_only=True)
        self.assertEqual((code, self.drawn), (0, []), out)
        self.assertIn("pak256_a\npak256_b\n", out)
        self.run_infra(changed=True, base="HEAD", kind="track")
        self.assertEqual(self.drawn, [["pak256_b"]])
        self.assertEqual(self.run_infra(changed=True, base="HEAD", kind="track")[1].splitlines()[-1],
                         "[redraw] --kind で外した 1 個は確かめていない: pak256_a")
        drawn = len(self.drawn)
        code, out = self.run_infra(changed=True, base="HEAD", kind="canal")
        self.assertEqual((code, len(self.drawn)), (0, drawn), out)
        self.assertIn("確かめていない: pak256_a pak256_b", out.splitlines()[-1])

    def test_note_names_the_unchecked_infra(self):
        self.assertIsNone(R.infra_note(self.root))   # origin/main が無い所（CI の浅い clone）では何も出さない
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.assertIsNone(R.infra_note(self.root))
        self.put("tools/ami_way_surface.py", "x = 1\n")
        note = R.infra_note(self.root)
        self.assertIn("インフラは確かめていない", note)
        self.assertIn("2 個: pak256_a pak256_b", note)

    def test_a_comment_in_a_tool_draws_no_infra(self):
        # コメントだけの変更では、インフラも選ばない（#1396）
        self.put("tools/ami_way_surface.py", "x = 1\n")
        self.commit()
        self.put("tools/ami_way_surface.py", "# コメント\nx = 1\n")
        self.assertIsNone(R.infra_note(self.root, "HEAD"))
        code, out = self.run_infra(changed=True, base="HEAD")
        self.assertEqual((code, self.drawn), (0, []), out)

    def test_note_drops_objects_already_drawn(self):
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.put("infra/ami.env", "AMI_COMMIT=" + "1" * 40 + "\n")
        for folder in (self.A, self.B):
            name = folder.rsplit("/", 1)[1]
            path = os.path.join(self.root, folder, "way.json")
            self.put(f"{folder}/{name}.png", "sheet")
            ami_way.mark_done(name, path, ami_way.done_state(name, {name: path}, "1" * 40))
            expected = "1 個: pak256_b" if folder == self.A else None
            note = R.infra_note(self.root)
            self.assertTrue(note is None if expected is None else expected in note, note)

    def test_note_uses_and_repeats_the_base(self):
        base = R.git(self.root, "rev-parse", "HEAD").decode().strip()
        self.put("infra/ami.env", "AMI_COMMIT=" + "1" * 40 + "\n")
        self.commit()
        self.assertIn(f"`--infra --changed --base {base}`", R.infra_note(self.root, base))
        self.assertIsNone(R.infra_note(self.root, "HEAD"))

    def test_note_says_so_when_it_cannot_tell(self):
        self.put(f"{self.A}/way.json", "{")
        self.assertIn("対象を調べられない", R.infra_note(self.root, "HEAD"))

    def test_main_notes_after_default_and_blender_runs(self):
        for args, target, code, base in ((["--content"], "check", 0, None), (["--blender"], "check_blender", 1, None),
                                         (["--blender", "--changed", "--base", "abc"], "check_blender", 0, "abc"),
                                         (["--blender"], "check_blender", 2, False)):
            with self.subTest(args=args, code=code), mock.patch.object(R, target, return_value=code), \
                    mock.patch.object(R, "infra_note", return_value="note") as note, contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(R.main(args), code)
                if base is False:
                    note.assert_not_called()
                else:
                    note.assert_called_once_with(R.ROOT, base)
                    self.assertEqual(out.getvalue(), "note\n")

    def test_note_is_the_last_line(self):
        out = io.StringIO()
        with mock.patch.object(R, "check_blender", lambda **kw: print("done") or 0), \
                mock.patch.object(R, "infra_note", lambda root, base=None: "note"), contextlib.redirect_stdout(out):
            self.assertEqual(R.main(["--blender"]), 0)
        self.assertEqual(out.getvalue(), "done\nnote\n")


class RealInfraAffectedTest(unittest.TestCase):
    """今の infra/ で、変えたファイルに対して選ぶ物（#1195）。"""

    def affected(self, path):
        return R.infra_affected(R.ROOT, [path])

    def test_shared_surface_part_selects_roads_bridges_and_crossings(self):
        got = self.affected("tools/ami_way_surface.py")
        self.assertEqual(got, sorted(ami_way.specs()))
        for name in ("pak256_road_city", "pak256_road_bridge", "pak256_road_elev", "pak256_crossing_rail_road_city"):
            self.assertIn(name, got)

    def test_one_way_selects_it_and_its_readers(self):
        got = self.affected("infra/road/pak256_road_city/way.json")
        self.assertIn("pak256_road_city", got)
        self.assertIn("pak256_crossing_rail_road_city", got)
        self.assertNotIn("pak256_rail", got)

    def test_dims_file_selects_the_objects_that_read_it(self):
        self.assertEqual(self.affected("infra/road/dims.json"), ["pak256_road_depot", "pak256_road_depot_brick", "pak256_road_tunnel"])

    def test_ground_way_selects_the_deck_tunnel_and_catenary(self):
        got = self.affected("infra/rail/pak256_rail/way.json")
        for name in ("pak256_rail_elev", "pak256_rail_bridge", "pak256_rail_tunnel", "pak256_rail_catenary"):
            self.assertIn(name, got)

    def test_monorail_track_selects_the_bridge_that_copies_it(self):
        self.assertIn("pak256_monorail_track_bridge", self.affected("infra/monorail/pak256_monorail_track/way.json"))

    def test_ground_texture_selects_the_mound_tunnels(self):
        """坑口の土の裾の草と雪の模様は、地面の絵から取る（#1353）。"""
        got = self.affected("objects/ground/temperate/texture-climate.png")
        self.assertEqual(got, sorted(n for n, p in ami_way.specs().items() if ami_way.load_spec(p)["kind"] in ami_way.TUNNEL_KINDS))

    def test_environment_and_other_infra_files_select_all(self):
        for path in ("tools/ami_env.py", "infra/ami.env", "infra/road/new.json", "tools/way_icon_shape.py"):
            self.assertEqual(self.affected(path), sorted(ami_way.specs()), path)

    def test_unrelated_files_select_nothing(self):
        for path in ("docs/layout.md", "tools/blender/post.py", "objects/vehicle/rail/draw_trains.py", "tools/redraw_check.py"):
            self.assertEqual(self.affected(path), [], path)

    def test_drawing_modules_are_listed(self):
        """ami_way の描く道具が読む tools/ の .py は、TOOL_FILES か、絵を変えない部品の一覧に載っている。"""
        tools = os.path.join(R.ROOT, "tools")
        harmless = {"ami_env.py", "priority.py", "slots.py", "render_slots.py", "sheet_settings.py"}
        for name in ami_way.TOOL_FILES:
            if not name.endswith(".py"):
                continue
            with open(os.path.join(tools, name), encoding="utf-8") as f:
                tree = ast.parse(f.read())
            read = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
            read |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
            for module in read:
                # objects/ の .py を読むと、そこを直しても選ばれないので、読まない
                self.assertFalse(glob.glob(os.path.join(R.ROOT, "objects", "**", f"{module}.py"), recursive=True), (name, module))
                if os.path.isfile(os.path.join(tools, f"{module}.py")):
                    self.assertIn(f"{module}.py", set(ami_way.TOOL_FILES) | harmless, name)


class SceneOnlyTest(TempRepo):
    """--scene-only: 描かずに場面を比べて名前を出す（#1215）。比べる部品は代わりの物。"""

    class Fake:
        def __init__(self, draw):
            self.draw, self.seen = draw, []

        def why_draw(self, unit):
            self.seen.append(unit)
            return self.draw.get(unit)

    def check(self, **kw):
        def render(root, script, device=None):
            raise AssertionError("描かない")

        fake = self.Fake(kw.pop("draw", {}))
        out = io.StringIO()
        with mock.patch.object(R, "pick_changed", lambda root, scripts, base=None: list(scripts)), contextlib.redirect_stdout(out):
            code = R.check_blender(self.root, (SCRIPT, SECOND), render=render, changed=True, scene_only=True, scene=fake, **kw)
        return code, out.getvalue(), fake.seen

    def test_lists_units_to_draw_without_drawing(self):
        code, out, seen = self.check(draw={SECOND: "場面が違う"})
        self.assertEqual((code, seen), (0, [SCRIPT, SECOND]), out)
        self.assertIn("描く 1 本・場面が同じで描かない 1 本", out)
        self.assertIn(f"--blender {SECOND}", out)

    def test_nothing_to_draw(self):
        _, out, _ = self.check()
        self.assertIn("描く 0 本", out)
        self.assertNotIn("手元で描くとき", out)

    def test_shards_cover_every_unit_once_and_summary_adds_them(self):
        folder = os.path.join(self.root, "build", "report")
        seen = []
        for k in (1, 2):
            seen += self.check(shard=(k, 2), out=os.path.join(folder, f"scene-{k}.json"), draw={SCRIPT: "場面が違う"})[2]
        self.assertEqual(sorted(seen), sorted((SCRIPT, SECOND)))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(R.summarize(folder, 2), 0, out.getvalue())
            self.assertEqual(R.summarize(folder, 3), 1)
        self.assertIn("描く 1 本", out.getvalue())
        self.assertIn("比べた数が合わない", out.getvalue())
        shutil.copy(os.path.join(folder, "scene-1.json"), os.path.join(folder, "scene-3.json"))   # 同じ組の重なり
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(R.summarize(folder, 2), 1)

    def test_arguments(self):
        got = R.parse_blender_args(["--changed", "--scene-only", "--base", "v1", "--shard", "2/8", "--out", "x.json"])
        self.assertEqual((got["scene_only"], got["shard"], got["out"], got["base"]), (True, (2, 8), "x.json", "v1"))
        for bad in (["--scene-only"], ["--changed", "--scene-only", "--no-scene"], ["--changed", "--scene-only", "--exact"],
                    ["--changed", "--shard", "1/2"], ["--changed", "--scene-only", "--shard", "3/2"],
                    ["--changed", "--scene-only", "--shard", "0/2"], ["--changed", "--out", "x"],
                    ["--changed", "--scene-only", "--content"], ["--changed", "--scene-only", "--jobs", "2"]):
            self.assertIsNone(R.parse_blender_args(bad), bad)

    def test_unit_name_of_a_split_script_selects_only_that_unit(self):
        units = ["objects/x/blender/render_b.py:office", "objects/x/blender/render_b.py:office_brick"]
        self.assertEqual(R.match_blender(self.root, units[0], units), ([units[0]], False))


class BlenderTest(TempRepo):
    """--blender: Blender の代わりの関数で確かめる（Blender は使わない）。"""

    def run_blender(self, write=None, code=0, scripts=(SCRIPT,), **kw):
        self.drawn = []
        self.devices = []

        def render(root, script, device=None):
            self.drawn.append(script)
            self.devices.append(device)
            for rel, text in (write or {}).items():
                self.put(rel, text)
            return code

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            result = R.check_blender(self.root, scripts, render=render, **kw)
        return result, out.getvalue()

    def test_same_output_passes(self):
        code, _ = self.run_blender()
        self.assertEqual((code, self.drawn), (0, [SCRIPT]))

    def test_scripts_run_one_at_a_time_in_order(self):
        self.run_blender(scripts=(SCRIPT, SECOND))
        self.assertEqual(self.drawn, [SCRIPT, SECOND])

    def test_pictures_without_difference_are_restored(self):
        """差に数えない絵は、流す前の中身に戻す。差のある絵は描いた物を残す。"""
        from PIL import Image

        def save(rel, color, level=6):
            path = os.path.join(self.root, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            Image.new("RGBA", (32, 32), color).save(path, compress_level=level)

        def read(rel):
            with open(os.path.join(self.root, rel), "rb") as f:
                return f.read()

        save("objects/a/near.png", (10, 20, 30, 255))
        save("objects/a/far.png", (10, 20, 30, 255))
        self.commit()
        near, far = read("objects/a/near.png"), read("objects/a/far.png")

        def render(root, script, device=None):
            save("objects/a/near.png", (10, 20, 30, 255), level=0)   # 画素は同じで、バイトだけが違う
            save("objects/a/far.png", (200, 20, 30, 255))
            return 0

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = R.check_blender(self.root, (SCRIPT,), render=render)
        self.assertEqual(code, 1, out.getvalue())
        self.assertEqual(read("objects/a/near.png"), near)
        self.assertNotEqual(read("objects/a/far.png"), far)
        self.assertIn("1 枚は、流す前の中身に戻した", out.getvalue())

    def test_difference_is_listed(self):
        code, out = self.run_blender(write={"objects/a/a.yaml": "new\n"})
        self.assertEqual(code, 1)
        self.assertIn("変わった: objects/a/a.yaml", out)

    def test_difference_in_infra_is_listed(self):
        """車庫の絵は infra/ に書く（#956）。--blender が infra/ を見なくなったら落ちる。"""
        code, out = self.run_blender(write={"infra/a/a.yaml": "new\n"})
        self.assertEqual(code, 1)
        self.assertIn("infra/a/a.yaml", out)

    def test_failure_fails_and_is_named(self):
        code, out = self.run_blender(code=3)
        self.assertEqual(code, 1)
        self.assertIn(SCRIPT, out.split("失敗したスクリプトがある")[-1])

    def test_dirty_before_stops_without_running(self):
        self.put("objects/a/a.yaml", "dirty\n")
        code, _ = self.run_blender()
        self.assertEqual((code, self.drawn), (2, []))

    def test_listed_but_missing_stops(self):
        code, out = self.run_blender(scripts=("objects/none.py",))
        self.assertEqual((code, self.drawn), (2, []))
        self.assertIn("objects/none.py", out)

    def test_blender_script_is_not_run_by_default(self):
        # 引数なしの流し直し（CI）は Blender を使わないので、BLENDER_SCRIPTS は一覧に入れて流さない
        self.assertFalse(set(R.BLENDER_SCRIPTS) & set(R.SCRIPTS))
        self.assertEqual(R.unlisted(R.ROOT), ([], []))
        for p in R.BLENDER_SCRIPTS:
            self.assertTrue(os.path.isfile(os.path.join(R.ROOT, p)), p)

    @mock.patch.object(R, "infra_note", mock.Mock(return_value=None))  # 手元の木の変更に左右されないように
    def test_main_dispatches_blender(self):
        with mock.patch.object(R, "check_blender", return_value=5) as blender:
            self.assertEqual(R.main(["--blender", "--content"]), 5)
        self.assertTrue(blender.call_args.kwargs["content_only"])

    @mock.patch.object(R, "infra_note", mock.Mock(return_value=None))  # 手元の木の変更に左右されないように
    def test_main_rejects_blender_with_infra_or_a_bad_jobs(self):
        with mock.patch.object(R, "check_blender") as blender, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(R.main(["--blender", "--infra"]), 2)
            self.assertEqual(R.main(["--blender", "--jobs", "0"]), 2)
        blender.assert_not_called()

    @mock.patch.object(R, "infra_note", mock.Mock(return_value=None))  # 手元の木の変更に左右されないように
    def test_main_passes_exact_only_with_blender(self):
        with mock.patch.object(R, "check_blender", return_value=0) as blender:
            R.main(["--blender", "--exact"])
            self.assertTrue(blender.call_args.kwargs["exact"])
            R.main(["--blender"])
            self.assertFalse(blender.call_args.kwargs["exact"])
        with mock.patch.object(R, "check") as check, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(R.main(["--exact"]), 2)
            self.assertEqual(R.main(["--blender", "--small-diff"]), 2)  # --small-diff は既定の幅に統合した（#794）
        check.assert_not_called()

    EMU = "objects/rail/emu/blender/render_emu.py"
    EMU2 = "objects/rail/emu_2/blender/render_emu_2.py"
    HQ = "objects/city/hq/blender/render_hq.py"
    THREE = (HQ, EMU, EMU2)

    def put_three(self):
        for rel in self.THREE:
            self.put(rel, "")

    def test_names_pick_only_the_matching_scripts_in_order(self):
        self.put_three()
        for names, expected in (
            (["hq"], [self.HQ]),
            (["emu"], [self.EMU]),  # ちょうど合うフォルダがあるので emu_2 は選ばない
            (["em"], [self.EMU, self.EMU2]),  # 部分一致
            (["render_emu"], [self.EMU]),  # ファイル名
            (["objects/rail/emu"], [self.EMU]),  # 実物のフォルダは、その中だけ
            (["objects\\rail\\emu\\"], [self.EMU]),
            (["./" + self.EMU2], [self.EMU2]),
            ([os.path.join(self.root, self.HQ)], [self.HQ]),
            (["em", "hq", "objects/rail/emu"], [self.HQ, self.EMU, self.EMU2]),  # 重なっても 1 回
            (["HQ"], [self.HQ]),
        ):
            with self.subTest(names):
                code, out = self.run_blender(scripts=self.THREE, names=names)
                self.assertEqual((code, self.drawn), (0, expected), out)
                self.assertIn(f"絞って流した {len(expected)} 本", out)
                self.assertIn(f"{3 - len(expected)} 本は流していない", out)

    def test_partial_match_is_said_first_and_the_picks_are_listed_before_drawing(self):
        self.put_three()
        self.commit()
        code, out = self.run_blender(scripts=self.THREE, names=["em"])
        lines = out.splitlines()
        self.assertEqual(code, 0, out)
        self.assertIn("'em' はちょうど合う名前が無いので、部分一致で 2 本", lines[0])
        self.assertIn("2 本を流し、1 本は流さない。選んだ一覧", lines[1])
        self.assertEqual(lines[2:4], [f"    {self.EMU}", f"    {self.EMU2}"])
        for name in ("emu", self.EMU):  # フォルダ名と、パスそのもの
            with self.subTest(name):
                code, out = self.run_blender(scripts=self.THREE, names=[name])
                self.assertNotIn("部分一致", out)

    def test_unmatched_name_runs_nothing_and_shows_the_choices(self):
        self.put_three()
        for names in (["tram"], ["hq", "tram"], [""], ["."], ["tools"]):
            with self.subTest(names):
                code, out = self.run_blender(scripts=self.THREE, names=names)
                self.assertEqual((code, self.drawn), (2, []), out)
                for script in self.THREE:
                    self.assertIn(script, out)

    def test_list_shows_the_scripts_without_running(self):
        self.put_three()
        self.put("objects/a/a.yaml", "dirty\n")  # 流さないので、変更があっても出せる
        code, out = self.run_blender(scripts=self.THREE, names=["em"], list_only=True)
        self.assertEqual((code, self.drawn), (0, []), out)
        self.assertIn("部分一致で 2 本", out.splitlines()[0])
        self.assertEqual(out.splitlines()[1:3], [self.EMU, self.EMU2])
        self.assertIn("2 本を流す・1 本は流さない", out)
        code, out = self.run_blender(scripts=self.THREE, list_only=True)
        self.assertEqual((code, out.splitlines()[:3]), (0, list(self.THREE)), out)

    def test_filtered_difference_is_still_listed(self):
        self.put_three()
        self.commit()
        code, out = self.run_blender(scripts=self.THREE, names=["hq"], write={"objects/a/a.yaml": "new\n"})
        self.assertEqual(code, 1, out)
        self.assertIn("変わった: objects/a/a.yaml", out)
        self.assertIn("2 本は流していない", out)

    def test_without_names_everything_runs_and_nothing_is_said_about_filtering(self):
        self.put_three()
        self.commit()
        code, out = self.run_blender(scripts=self.THREE)
        self.assertEqual((code, self.drawn), (0, list(self.THREE)), out)
        self.assertIn("3 本を流す。選んだ一覧", out)
        self.assertNotIn("絞", out)
        self.assertNotIn("流していない", out)

    @mock.patch.object(R, "infra_note", mock.Mock(return_value=None))  # 手元の木の変更に左右されないように
    def test_main_passes_names_and_list_only_with_blender(self):
        with mock.patch.object(R, "check_blender", return_value=0) as blender:
            R.main(["--blender", "hq", "--list", "emu"])
        self.assertEqual(blender.call_args.kwargs["names"], ["hq", "emu"])
        self.assertTrue(blender.call_args.kwargs["list_only"])
        with mock.patch.object(R, "check") as check, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(R.main(["--list"]), 2)
            self.assertEqual(R.main(["hq"]), 2)
        check.assert_not_called()

    def test_default_uses_the_default_device_and_exact_pins_the_cpu(self):
        self.run_blender()
        self.assertEqual(self.devices, [None])
        self.run_blender(exact=True)
        self.assertEqual(self.devices, ["cpu"])

    def test_render_blender_pins_the_cpu_through_the_environment(self):
        for device, expected in ((None, None), ("cpu", "cpu")):
            with mock.patch.object(R.subprocess, "run", return_value=mock.Mock(returncode=0)) as run, \
                    mock.patch.dict(os.environ, {"PAK256_BLENDER_DEVICE": "gpu"}):
                if device is None:
                    os.environ.pop("PAK256_BLENDER_DEVICE")
                R.render_blender(self.root, SCRIPT, device)
                self.assertEqual(run.call_args.kwargs["env"].get("PAK256_BLENDER_DEVICE"), expected)


def rgba_png(path, pixels, size=(4, 4), mode="RGBA", level=9):
    """size の絵を、全画素 base にして、pixels（{(x, y): 色}）だけ変えて書く。base は pixels の "base"。"""
    from PIL import Image
    im = Image.new(mode, size, pixels["base"])
    for xy, color in pixels.items():
        if xy != "base":
            im.putpixel(xy, color)
    im.save(path, compress_level=level)


class SplitTest(TempRepo):
    """物ごとに分けて流すスクリプト（#1096）: 名前の絞り込みと --resume。"""
    SPLIT_SCRIPT = "objects/city/town_buildings/blender/render_buildings.py"

    def setUp(self):
        super().setUp()
        self.put(self.SPLIT_SCRIPT, 'KEYS = ("house", "shop", "office")\n')
        for key in ("house", "shop", "office"):
            self.put(f"objects/city/town_buildings/{key}.tab", "old")
        self.put(".gitignore", "build/\n")
        R.git(self.root, "add", "-A")
        R.git(self.root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "split")

    def run_split(self, change=(), fail=(), **kw):
        self.drawn = []

        def render(root, unit, device=None):
            self.drawn.append(unit.rpartition(":")[2])
            key = self.drawn[-1]
            if key in change:
                self.put(f"objects/city/town_buildings/{key}.tab", "new")
            return 1 if key in fail else 0

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            result = R.check_blender(self.root, (self.SPLIT_SCRIPT,), render=render, **kw)
        return result, out.getvalue()

    def test_every_kind_is_run_and_named(self):
        result, out = self.run_split()
        self.assertEqual((result, self.drawn), (0, ["house", "shop", "office"]))
        self.assertIn("render_buildings.py:shop: 成功", out)

    def test_name_picks_one_kind(self):
        result, out = self.run_split(names=["shop"])
        self.assertEqual((result, self.drawn), (0, ["shop"]))
        self.assertIn("2 本は流していない", out)
        self.assertNotIn("部分一致", out)  # 種の名前はちょうど合う

    def test_file_name_picks_every_kind(self):
        result, out = self.run_split(names=["render_buildings"])
        self.assertEqual((result, self.drawn), (0, ["house", "shop", "office"]))
        self.assertNotIn("部分一致", out)

    def test_changed_picture_is_reported_for_its_kind(self):
        result, out = self.run_split(change=("shop",))
        self.assertEqual(result, 1)
        self.assertIn("shop: 成功", out.replace("render_buildings.py:", ""))
        self.assertIn("差がある: objects/city/town_buildings/shop.tab", out)

    def test_resume_skips_only_the_kinds_without_difference(self):
        self.run_split(names=["house"])
        result, out = self.run_split(resume=True)
        self.assertEqual((result, self.drawn), (0, ["shop", "office"]))
        self.assertIn("1 本を飛ばす", out)

    def test_resume_stops_on_a_kind_that_differed(self):
        self.run_split(change=("shop",))
        result, out = self.run_split(resume=True)
        self.assertEqual((result, self.drawn), (2, []))

    def test_resume_starts_over_when_a_source_changed(self):
        self.run_split()
        self.put(self.SPLIT_SCRIPT, 'KEYS = ("house", "shop", "office")  # changed\n')
        self.run_split(resume=True)
        self.assertEqual(self.drawn, ["house", "shop", "office"])

    def test_resume_runs_a_failed_kind_again(self):
        self.run_split(fail=("shop",))
        result, out = self.run_split(resume=True)
        self.assertEqual((result, self.drawn), (0, ["shop"]))
        self.assertIn("今回流した 1 本・前の記録で飛ばした 2 本", out)

    def test_resume_starts_over_with_exact_or_an_untracked_source(self):
        self.run_split()
        self.run_split(resume=True, exact=True)
        self.assertEqual(self.drawn, ["house", "shop", "office"])
        self.put("objects/city/town_buildings/blender/parts_new.py", "")
        self.run_split(resume=True, exact=True)
        self.assertEqual(self.drawn, ["house", "shop", "office"])

    def test_resume_argument_is_read(self):
        self.assertTrue(R.parse_blender_args(["--resume"])["resume"])

    def test_width_change_selects_every_kind(self):
        with mock.patch("redraw_select.changed_files", return_value=("0" * 40, [])), \
                mock.patch("redraw_select.widths_changed", return_value=True):
            result, out = self.run_split(changed=True, list_only=True)
        self.assertIn(f"{self.SPLIT_SCRIPT}:office", out)
        self.assertIn("3 本を流す・0 本は流さない", out)

    def test_changed_runs_only_the_kind_of_the_changed_model(self):
        self.put("objects/city/town_buildings/blender/shop.py", "# changed\n")
        with mock.patch("redraw_select.changed_files", return_value=("0" * 40, ["objects/city/town_buildings/blender/shop.py"])), \
                mock.patch("redraw_select.widths_changed", return_value=False):
            result, out = self.run_split(changed=True)
        self.assertEqual((result, self.drawn), (0, ["shop"]))

    def test_without_resume_everything_runs_again(self):
        self.run_split()
        self.run_split()
        self.assertEqual(self.drawn, ["house", "shop", "office"])

    def test_real_script_is_split_into_its_kinds(self):
        got = R.units(R.ROOT, (self.SPLIT_SCRIPT,))
        self.assertIn(f"{self.SPLIT_SCRIPT}:apartment_tile", got)
        self.assertGreaterEqual(len(got), 17)

    def test_render_passes_the_kind_as_an_argument(self):
        with mock.patch.object(R.subprocess, "run") as run:
            R.render_blender(self.root, f"{self.SPLIT_SCRIPT}:shop")
        self.assertEqual(run.call_args.args[0][-1], "shop")


class ParallelTest(TempRepo):
    """--blender を並べて流しても、差の振り分けと記録が 1 本ずつと同じ（#1143）。"""
    SCRIPTS = tuple(f"objects/{n}/blender/render_{n}.py" for n in ("a", "b", "c", "d"))

    def setUp(self):
        super().setUp()
        for script in self.SCRIPTS:
            self.put(script, "")
            self.put(f"{script.split('/blender/')[0]}/table.tab", "old")
        self.put(".gitignore", "build/\n")
        R.git(self.root, "add", "-A")
        R.git(self.root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "parallel")

    def run_with(self, jobs, write=("b",), stray=None):
        def render(root, script, device=None):
            name = script.split("/")[1]
            time.sleep(0.05)   # 重なるように
            if name in write:
                self.put(f"objects/{name}/table.tab", "new")
            if name == stray:
                self.put("objects/elsewhere.tab", "new")
            return 1 if name == "d" else 0

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = R.check_blender(self.root, self.SCRIPTS, render=render, jobs=jobs)
        with open(os.path.join(self.root, R.MARKS), encoding="utf-8") as f:
            units = sorted(json.load(f)["units"])
        results = sorted(line.partition("（")[0] + line.partition("）")[2] for line in out.getvalue().splitlines()
                         if "成功" in line or "失敗（" in line)
        R.git(self.root, "checkout", "-q", "--", "objects")
        R.git(self.root, "clean", "-qfd", "objects")
        return code, units, results

    def test_the_same_results_as_one_at_a_time(self):
        one, two = self.run_with(1), self.run_with(3)
        self.assertEqual(one, two)
        self.assertEqual(two[0], 1)
        self.assertEqual(two[1], sorted(self.SCRIPTS[i] for i in (0, 2)))

    def test_pictures_written_outside_the_folder_are_judged_and_restored(self):
        """駅は狭軌などの置き場にも、車庫は infra/ にも書く。並べても、差の振り分けと戻しと記録は 1 本ずつと同じ。"""
        from PIL import Image

        rail = "objects/station/rail_stops/blender/render_rail.py"
        depots = "objects/station/depots/blender/render_depots.py"
        pictures = {rail: "objects/station/narrow_stops/n.png", depots: "infra/rail/d/d.png"}

        def save(rel, level=6):
            path = os.path.join(self.root, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            Image.new("RGBA", (32, 32), (10, 20, 30, 255)).save(path, compress_level=level)

        for script, picture in pictures.items():
            self.put(script, "")
            save(picture)
        R.git(self.root, "add", "-A")
        R.git(self.root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "outside")

        def render(root, script, device=None):
            save(pictures[script], level=0)   # 画素は同じで、バイトだけが違う
            time.sleep(0.05)
            return 0

        for jobs in (1, 2):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = R.check_blender(self.root, (rail, depots), render=render, jobs=jobs)
            with open(os.path.join(self.root, R.MARKS), encoding="utf-8") as f:
                units = sorted(json.load(f)["units"])
            self.assertEqual((code, units, R.changes(self.root, R.BLENDER_OUTPUT_DIRS)), (0, [depots, rail], []), out.getvalue())

    def test_station_scripts_that_share_a_folder_are_one_group(self):
        units = ["objects/station/rail_stops/blender/render_rail.py",
                 "objects/station/monorail_stops/blender/render_monorail_freight.py"]
        self.assertEqual(R.parallel_groups(units), [units])

    def test_jobs_is_passed_through_and_defaults_to_one(self):
        self.assertEqual(R.parse_blender_args([])["jobs"], 1)
        self.assertEqual(R.parse_blender_args(["--jobs", "3"])["jobs"], 3)

    def test_output_is_handed_over_whole_when_asked(self):
        self.put("say.py", "print('one')\nprint('two')\n")
        shown = []
        self.assertEqual(R.render_blender(self.root, "say.py", show=shown.append), 0)
        self.assertEqual(shown, ["one\ntwo"])

    def test_nothing_new_starts_after_an_error(self):
        started = []

        def render(root, script, device=None):
            name = script.split("/")[1]
            started.append(name)
            if name == "a":
                raise RuntimeError("boom")
            time.sleep(0.3)
            return 0

        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
            R.check_blender(self.root, self.SCRIPTS, render=render, jobs=2)
        self.assertLessEqual(set(started), {"a", "b"})

    def test_a_change_nobody_owns_drops_the_marks(self):
        code, units, _ = self.run_with(3, stray="a")
        self.assertEqual((code, units), (1, []))

    def test_units_that_share_a_folder_are_one_group(self):
        units = ["objects/x/blender/render_a.py", "objects/x/blender/render_b.py",
                 "objects/t/blender/render_buildings.py:office", "objects/t/blender/render_buildings.py:office_brick",
                 "objects/y/blender/render_y.py", "objects/y/z/blender/render_z.py"]
        self.assertEqual(R.parallel_groups(units),
                         [units[:2], [units[2]], [units[3]], units[4:]])


class NearDiffTest(TempRepo):
    """--blender（既定）: GPU と CPU の描き方の差を許す（#794）。幅（NEAR_MAX・NEAR_GT8・NEAR_MEAN）の内は通り、
    透明の入れ替わり・大きな差・広く色が変わるもの・形の違いは通らない。--exact は 1 段の差でも差。"""

    BASE = (30, 40, 50, 255)   # どのチャンネルも、NEAR_MAX を超える差を足せる暗さ
    SIZE = (100, 100)   # 見える画素 9999（割合の検査に十分な数）

    def setUp(self):
        super().setUp()
        self.png_path = os.path.join(self.root, "objects/a/a.png")
        rgba_png(self.png_path, {"base": self.BASE, (0, 0): (0, 0, 0, 0)}, size=self.SIZE)
        self.commit()

    def run_near(self, pixels, exact=False, content_only=False, **kw):
        kw.setdefault("size", self.SIZE)

        def render(root, script, device=None):
            rgba_png(self.png_path, pixels, **kw)
            return 0

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = R.check_blender(self.root, (SCRIPT,), render=render, content_only=content_only, exact=exact)
        self.git("checkout", "--", ".")   # 流した結果を元に戻す（1 つの試験で何度も流せるように）
        return code, out.getvalue()

    def pixels(self, changes, base=None):
        return {"base": base or self.BASE, (0, 0): (0, 0, 0, 0), **changes}

    def spots(self, n, color, start=1):
        """n 個の画素を color にする（(0, 0) は透明のまま）。"""
        w = self.SIZE[0]
        return {((start + i) % w, (start + i) // w): color for i in range(n)}

    def test_one_part_changing_colour_fails_even_when_the_whole_picture_barely_changes(self):
        # 大きな絵の中の 16x16 の部品 1 つの色が変わる。全体の統計（8 超 0.3%・平均 0.5）は幅の内でも、区画の中では 256 画素が大きく違う
        size = (300, 300)
        base = {"base": self.BASE, (0, 0): (0, 0, 0, 0)}
        rgba_png(self.png_path, base, size=size)
        self.commit()
        part = {(x, y): (200, 200, 60, 255) for x in range(40, 56) for y in range(40, 56)}
        code, out = self.run_near({**base, **part}, size=size)
        self.assertEqual(code, 1, out)

    def test_seam_lines_of_the_gpu_pass_the_block_check(self):
        # 1 画素幅の線に沿った大きな差（GPU の継ぎ目の差）は、区画の中の数が上限（NEAR_BLOCK_MAX）の内なら通り、1 つ超えれば落ちる
        for length, expected in ((R.NEAR_BLOCK_MAX, 0), (R.NEAR_BLOCK_MAX + 1, 1)):
            with self.subTest(length):
                line = {(x, 50): (130, 140, 150, 255) for x in range(40, 40 + length)}
                code, out = self.run_near(self.pixels(line))
                self.assertEqual(code, expected, out)

    def test_flips_clustered_in_one_block_fail_even_when_few_overall(self):
        # 輪郭の入れ替わりが 16 四方の区画に固まる（全体では 0.05% 以下）。大きな絵の中で部品の縁が消えるのを通さない
        size = (300, 300)
        base = {"base": self.BASE, (0, 0): (0, 0, 0, 0)}
        rgba_png(self.png_path, base, size=size)
        self.commit()
        gone = {(40 + i, 40): (0, 0, 0, 0) for i in range(R.NEAR_BLOCK_FLIP + 1)}   # 全体の 0.006%
        code, out = self.run_near({**base, **gone}, size=size)
        self.assertEqual(code, 1, out)

    def test_flips_spread_over_the_picture_pass(self):
        size = (300, 300)
        base = {"base": self.BASE, (0, 0): (0, 0, 0, 0)}
        rgba_png(self.png_path, base, size=size)
        self.commit()
        spread = {(20 + 40 * i, 20 + 40 * i): (0, 0, 0, 0) for i in range(5)}   # 離れた 5 画素（全体の 0.006%）
        code, out = self.run_near({**base, **spread}, size=size)
        self.assertEqual(code, 0, out)

    def faint(self, alpha, n):
        """半透明の絵（煙）で、離れた n 画素が α alpha で現れる。(終了コード, 出力)。"""
        size = (300, 300)
        base = {"base": (70, 70, 70, 120), **{(x, y): (0, 0, 0, 0) for x in range(0, 300, 6) for y in range(0, 300, 6)}}
        rgba_png(self.png_path, base, size=size)
        self.commit()
        spots = [(x, y) for x in range(0, 300, 6) for y in range(0, 300, 6)][:n]
        return self.run_near({**base, **{p: (70, 70, 70, alpha) for p in spots}}, size=size)

    def test_faint_pixels_appearing_count_as_a_small_difference(self):
        # 煙の縁の、α が NEAR_FAINT 以下の画素が 100 個（0.1%。NEAR_FLIP の倍）現れても、入れ替わりには数えない
        code, out = self.faint(R.NEAR_FAINT, 100)
        self.assertEqual(code, 0, out)

    def test_faint_pixels_are_still_bounded(self):
        # 薄い画素も 8 を超える差には数えるので、NEAR_GT8 を超えて現れれば落ちる
        code, out = self.faint(R.NEAR_FAINT, int(300 * 300 * R.NEAR_GT8) + 20)
        self.assertEqual(code, 1, out)

    def test_pixels_above_the_faint_limit_are_flips(self):
        code, out = self.faint(R.NEAR_FAINT + 1, 100)
        self.assertEqual(code, 1, out)

    def test_exact_one_step_is_a_difference(self):
        code, out = self.run_near(self.pixels({(1, 1): (31, 40, 50, 255)}), exact=True)
        self.assertEqual(code, 1, out)
        self.assertIn("変わった: objects/a/a.png", out)

    def test_small_scattered_differences_pass_and_report(self):
        changes = self.spots(1500, (33, 41, 51, 255))   # 差 3 が散らばる。8 を超える画素は 0
        code, out = self.run_near(self.pixels(changes))
        self.assertEqual(code, 0, out)
        self.assertIn("幅の内", out)
        self.assertIn("違う画素 1500 個", out)
        self.assertIn("最大の差 3", out)
        self.assertIn("差は無い", out)

    def test_a_few_big_points_within_the_limit_pass(self):
        n = int(NearDiffTest.SIZE[0] * NearDiffTest.SIZE[1] * R.NEAR_MEAN / R.NEAR_MAX * 0.5)   # 平均の差が幅の半分に収まる数
        points = {(10 + 20 * (i % 5), 10 + 20 * (i // 5)): (30 + R.NEAR_MAX, 40, 50, 255) for i in range(n)}   # 16 四方の区画に 1 つずつ
        code, out = self.run_near(self.pixels(points))
        self.assertEqual(code, 0, out)

    def test_thin_colour_change_just_under_the_limit_passes_and_just_over_fails(self):
        # 差 9（8 を超える）の画素が、見える画素の NEAR_GT8 の 0.9 倍（通る）と 1.2 倍（落ちる）。色の薄い変化が通る限界
        total = self.SIZE[0] * self.SIZE[1]
        for factor, expected in ((0.9, 0), (1.2, 1)):
            with self.subTest(factor):
                n = int(total * R.NEAR_GT8 * factor)
                code, out = self.run_near(self.pixels(self.spots(n, (39, 40, 50, 255))))
                self.assertEqual(code, expected, out)

    def test_exception_widths_apply_only_to_the_listed_picture(self):
        # 物ごとの幅の表（NEAR_EXCEPTIONS。今は空）の幅は、表にある物だけに使う。表に無い物は既定の幅
        default = (R.NEAR_MAX, R.NEAR_GT8, R.NEAR_MEAN, R.NEAR_BLOCK_MAX)
        self.assertEqual(R.near_limits("objects/a/a.png"), default)
        louder = self.pixels({}, base=(31, 41, 51, 255))   # 全体が 1 段明るい（平均 1 > 既定の 0.7）
        code, out = self.run_near(louder)
        self.assertEqual(code, 1, out)   # 表に無い（既定の幅）
        with mock.patch.dict(R.NEAR_EXCEPTIONS, {"objects/a/a.png": (R.NEAR_MAX, R.NEAR_GT8, 1.5, R.NEAR_BLOCK_MAX)}):
            code, out = self.run_near(louder)
        self.assertEqual(code, 0, out)   # 表にある物は、その物の幅
        self.assertIn("物ごとの幅", out)

    def test_each_exception_limit_is_used_for_its_own_measure(self):
        # 4 つの項目を 1 つずつ広げる。その項目だけを超える絵は、広げた物だけが通る（項目の取り違えを検出する）
        total = self.SIZE[0] * self.SIZE[1]
        default = [R.NEAR_MAX, R.NEAR_GT8, R.NEAR_MEAN, R.NEAR_BLOCK_MAX]
        cases = (
            ("最大の差", 0, R.NEAR_MAX + 30, self.pixels({(1, 1): (30 + R.NEAR_MAX + 30, 40, 50, 255)})),
            ("8 超の割合", 1, R.NEAR_GT8 * 3, self.pixels(self.spots(int(total * R.NEAR_GT8 * 1.5), (39, 40, 50, 255)))),
            ("平均", 2, R.NEAR_MEAN * 2, self.pixels({}, base=(31, 41, 51, 255))),
            ("区画の大差", 3, R.NEAR_BLOCK_MAX * 3, self.pixels({(40 + i, 50): (130, 140, 150, 255) for i in range(R.NEAR_BLOCK_MAX + 1)})),
        )
        for name, index, wide, pixels in cases:
            with self.subTest(name):
                code, out = self.run_near(pixels)
                self.assertEqual(code, 1, out)   # 既定では落ちる
                for other in range(4):
                    limits = list(default)
                    limits[other] = wide if other == index else limits[other] * 3
                    with mock.patch.dict(R.NEAR_EXCEPTIONS, {"objects/a/a.png": tuple(limits)}):
                        code, out = self.run_near(pixels)
                    # 広げたのが、その絵を落とした項目のときだけ通る（ほかの項目を広げても落ちたまま）
                    self.assertEqual(code, 0 if other == index else 1, f"{name}: 広げた項目 {other}\n{out}")

    def test_exceptions_are_never_narrower_than_the_default_and_the_listed_pictures_exist(self):
        tracked = set(subprocess.run(["git", "ls-files", "objects"], cwd=R.ROOT, capture_output=True, text=True,
                                     encoding="utf-8").stdout.split())
        default = (R.NEAR_MAX, R.NEAR_GT8, R.NEAR_MEAN, R.NEAR_BLOCK_MAX)
        for path, limits in R.NEAR_EXCEPTIONS.items():
            with self.subTest(path):
                self.assertIn(path, tracked, "表のパスが git の管理下に無い（大文字小文字・書き間違い）")
                self.assertTrue(path.endswith(".png"))
                self.assertEqual(len(limits), 4)
                for got, base in zip(limits, default):
                    self.assertGreaterEqual(got, base)   # 表の値は、どの項目も既定以上（既定より狭い幅の例外は作らない）
        self.assertEqual(R.near_limits("objects/a/a.png"), default)

    def test_one_channel_beyond_the_maximum_fails(self):
        for color in ((30 + R.NEAR_MAX + 1, 40, 50, 255), (30, 40, 50 + R.NEAR_MAX + 1, 255)):
            with self.subTest(color):
                code, out = self.run_near(self.pixels({(1, 1): color}))
                self.assertEqual(code, 1, out)
                self.assertIn("変わった: objects/a/a.png", out)
                self.git("checkout", "--", "objects")

    def test_exception_table_is_empty_and_every_picture_uses_the_default_width(self):
        # 面の重なりは #799 でモデルを直した。物ごとの幅で通す物は無い（足すときは、物ごとの理由を表の上に書く）
        self.assertEqual(R.NEAR_EXCEPTIONS, {})

    def test_a_removed_one_pixel_line_fails_at_the_default_width(self):
        # 1 画素幅の暗い線が 24 画素ぶん消えた形（#799 の「線を 1 本消した絵は落ちる」）。1 つの区画の大差（差 32 超）が 16 画素になり、上限 8 を超える
        code, out = self.run_near(self.pixels({(40 + i, 50): (130, 140, 150, 255) for i in range(24)}))
        self.assertEqual(code, 1, out)

    def test_too_many_pixels_beyond_eight_fail(self):
        # 差 9 を、見える画素の NEAR_GT8 の 1.2 倍にまばらに散らす。平均・区画（差 32 超が 0）には掛からず、8 超の割合だけが上限を超える
        n = int(self.SIZE[0] * self.SIZE[1] * R.NEAR_GT8 * 1.2) + 1
        code, out = self.run_near(self.pixels(self.spots(n, (39, 40, 50, 255))))
        self.assertEqual(code, 1, out)

    def test_the_whole_picture_a_little_lighter_fails(self):
        # 色を少し変える（全部の画素を 3 段明るく）: 1 画素の差は小さいが、平均の差が幅を超える
        shift = int(R.NEAR_MEAN) + 1
        code, out = self.run_near(self.pixels({}, base=(30 + shift, 40 + shift, 50 + shift, 255)))
        self.assertEqual(code, 1, out)

    def test_removing_a_part_fails(self):
        # 部品を 1 つ外す: 画素の 1 割が背景の色（透明）になる
        code, out = self.run_near(self.pixels(self.spots(1000, (0, 0, 0, 0))))
        self.assertEqual(code, 1, out)

    def test_a_few_outline_pixels_may_cross_the_transparent_edge_but_not_many(self):
        # 輪郭の 1 画素が透明と不透明を入れ替わるのは通す（GPU と CPU で α の閾値をまたぐ。実測は 2 画素）。割合を超えたら通さない
        code, out = self.run_near(self.pixels({(1, 1): (30, 40, 50, 0)}))
        self.assertEqual(code, 0, out)
        self.assertIn("透明の入れ替わり 1 画素", out)
        self.git("checkout", "--", "objects")
        many = int(self.SIZE[0] * self.SIZE[1] * R.NEAR_FLIP) + 3
        code, out = self.run_near(self.pixels(self.spots(many, (30, 40, 50, 0))))
        self.assertEqual(code, 1, out)

    def test_rgb_of_invisible_pixels_is_not_compared(self):
        code, out = self.run_near(self.pixels({(0, 0): (90, 90, 90, 0)}))
        self.assertEqual(code, 0, out)

    def test_rgb_picture_uses_the_clear_color_as_transparent(self):
        clear = (0xE7, 0xFF, 0xFF)
        rgba_png(self.png_path, {"base": (100, 120, 140), (0, 0): clear}, size=self.SIZE, mode="RGB")
        self.commit()

        def run(pixels):
            def render(root, script, device=None):
                rgba_png(self.png_path, pixels, size=self.SIZE, mode="RGB")
                return 0

            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                return R.check_blender(self.root, (SCRIPT,), render=render), out.getvalue()

        code, out = run({"base": (100, 120, 140), (0, 0): clear, (1, 1): (103, 120, 140)})
        self.assertEqual(code, 0, out)
        self.git("checkout", "--", "objects")
        many = int(self.SIZE[0] * self.SIZE[1] * R.NEAR_FLIP) + 3
        code, out = run({"base": (100, 120, 140), (0, 0): clear, **{xy: clear for xy in self.spots(many, clear)}})   # 色のあった画素が透明色になる
        self.assertEqual(code, 1, out)

    def test_size_and_mode_differences_fail(self):
        code, out = self.run_near(self.pixels({}), size=(101, 100))
        self.assertEqual(code, 1, out)
        self.git("checkout", "--", "objects")
        code, out = self.run_near({"base": (100, 120, 140), (0, 0): (0, 0, 0)}, mode="RGB")
        self.assertEqual(code, 1, out)

    def test_other_files_still_fail(self):
        def render(root, script, device=None):
            self.put("objects/a/a.yaml", "new\n")
            rgba_png(self.png_path, self.pixels({(1, 1): (31, 40, 50, 255)}), size=self.SIZE)
            return 0

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = R.check_blender(self.root, (SCRIPT,), render=render)
        self.assertEqual(code, 1)
        self.assertIn("変わった: objects/a/a.yaml", out.getvalue())
        self.assertNotIn("変わった: objects/a/a.png", out.getvalue())

    def test_same_pixels_with_different_bytes_pass(self):
        code, out = self.run_near(self.pixels({}), level=0)
        self.assertEqual(code, 0, out)


class RedrawSinceTagWorkflowTest(unittest.TestCase):
    """.github/workflows/redraw-since-tag.yml: 崩れると、比べていないのに成功になる所。"""

    def setUp(self):
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            ".github", "workflows", "redraw-since-tag.yml")
        with open(path, encoding="utf-8") as f:
            self.text = f.read()

    def test_base_is_an_earlier_release_tag(self):
        tags = [line for line in self.text.splitlines() if "git tag --merged" in line]
        self.assertEqual(len(tags), 2)
        for line in tags:
            self.assertIn("--no-contains HEAD", line)
            self.assertIn(r"grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$'", line)

    def test_summary_fails_with_the_tool(self):
        self.assertIn("set -o pipefail", self.text)
        self.assertIn("|| status=$?", self.text)
        self.assertIn("exit $status", self.text)

    def test_shards_match_the_matrix(self):
        shards = int(re.search(r'SHARDS: "(\d+)"', self.text).group(1))
        matrix = re.search(r"shard: \[([\d, ]+)\]", self.text).group(1)
        self.assertEqual([int(n) for n in matrix.split(",")], list(range(1, shards + 1)))


if __name__ == "__main__":
    unittest.main()
