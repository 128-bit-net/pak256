"""ami_env.py の検査（AMI のリポジトリ・Blender は使わない）。MIT License。"""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ami_env as E  # noqa: E402

MISSING_LOG = (
    "[icon] ok\n"
    "[icon] 読むシートが無いので 2 物を飛ばした（アイコン・カーソルを書いていない）。要るなら描いてから流し直す\n"
    "[icon] 無いシート（2 枚）: sheet_a sheet_b\n"
    "[icon] 飛ばした物: obj_x obj_y\n"
    "Blender quit\n")


class AmiEnvTest(unittest.TestCase):
    def test_child_env_scrubs(self):
        names = ("BUILD_SKIP_MISSING", "CHECK_SKIP_MISSING", "CHECK_256_FULL", "SHEET_LAYOUT", "SHEET_ONLY",
                 "AMI_ROUND", "AMI_FAMILY", "AMI_SURFACE", "SHEET_DIMS")
        with mock.patch.dict(os.environ, {**{n: "1" for n in names}, "SHEET_PAK_SIZE": "128", "KEEP_ME": "x"}):
            env = E.child_env("blender.exe")
        for n in names:
            self.assertNotIn(n, env)
        self.assertEqual(env["KEEP_ME"], "x")
        self.assertEqual(env["SHEET_PAK_SIZE"], "256")
        self.assertEqual(env["SHEET_BLENDER"], "blender.exe")
        self.assertEqual(env["SHEET_BOOL_CACHE"], "0")  # 控えを使うとトンネルの雪に明るい線が出る（pak256 #558）

    def test_read_env(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.env")
            with open(p, "w", encoding="utf-8") as f:
                f.write("# c\nA=1\n\nB=http://x/y=z\n")
            self.assertEqual(E.read_env(p), {"A": "1", "B": "http://x/y=z"})

    def test_infra_ami_commit(self):
        self.assertRegex(E.read_env(os.path.join(E.ROOT, "infra", "ami.env"))["AMI_COMMIT"], E.SHA_RE)

    def test_run_stops_on_failure(self):
        with self.assertRaises(SystemExit):
            E.run([sys.executable, "-c", "raise SystemExit(1)"], capture=True)
        self.assertEqual(E.run([sys.executable, "-c", "print('a')"], capture=True).strip(), "a")

    def test_parse_icons_missing(self):
        self.assertEqual(E.parse_icons_missing(MISSING_LOG), (["sheet_a", "sheet_b"], ["obj_x", "obj_y"]))
        self.assertIsNone(E.parse_icons_missing("[icon] ok\n[icon] removed a.png\n"))
        # 言い回しが変わっても「シートが無い」の行があれば止める（名前は読めなくてよい）
        self.assertEqual(E.parse_icons_missing("[icon] シートが無いので飛ばした\n"), ([], []))
        # [icon] の行でない文では反応しない
        self.assertIsNone(E.parse_icons_missing("note: シートが無い\n"))


if __name__ == "__main__":
    unittest.main()
