"""run_tests.py の検査（検査の数の合計と、失敗・0 件のファイルで終了コード 1 になること）。MIT License。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_tests  # noqa: E402

PASS = "import unittest\nclass T(unittest.TestCase):\n    def test_a(self): pass\n    @unittest.skip('x')\n    def test_b(self): pass\n"
FAIL = "import unittest\nclass T(unittest.TestCase):\n    def test_a(self): self.fail('NG')\n"
ONE = "import unittest\nclass T(unittest.TestCase):\n    def test_a(self): pass\n"
# 終了コード 0 のまま 1 件も流れない形（モジュールごと飛ばす）
SKIPPED_MODULE = "import unittest\ndef setUpModule(): raise unittest.SkipTest('x')\nclass T(unittest.TestCase):\n    def test_a(self): pass\n"


class RunTestsTest(unittest.TestCase):
    def run_on(self, files):
        with tempfile.TemporaryDirectory() as folder:
            for name, body in files.items():
                with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                    f.write(body)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = run_tests.main(["--jobs", "2"], folder=folder)
        return code, out.getvalue()

    def test_counts_are_summed(self):
        code, out = self.run_on({"test_one.py": PASS, "test_two.py": ONE})
        self.assertEqual(code, 0, out)
        self.assertIn("2 ファイル、3 件（飛ばした 1）", out)

    def test_failure_and_no_tests_fail(self):
        for files in ({"test_one.py": PASS, "test_bad.py": FAIL}, {"test_empty.py": ""},
                      {"test_one.py": PASS, "test_skipped.py": SKIPPED_MODULE}, {}):
            code, out = self.run_on(files)
            self.assertEqual(code, 1, out)

    def test_every_test_file_is_listed(self):
        here = os.path.dirname(os.path.abspath(__file__))
        expected = {n for n in os.listdir(here) if n.startswith("test_") and n.endswith(".py")}
        self.assertEqual(set(run_tests.modules()), expected)


if __name__ == "__main__":
    unittest.main()
