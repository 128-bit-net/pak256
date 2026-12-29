"""source_zip.py（makeobj だけで pak を組む zip）の検査。小さい物を 2 つ組み、zip を広げて中のスクリプトで組み直す。"""
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import source_zip  # noqa: E402

MAKEOBJ = shutil.which(os.environ.get("MAKEOBJ", "makeobj"))
MANY = "ground/temperate"  # dat が複数あるフォルダ


class ScriptTest(unittest.TestCase):
    """makeobj も OS も要らない、スクリプトの文の検査（CI の Linux では build.bat を流せないため）。"""

    ITEMS = [("a.pak", ["objects/a/1.dat", "objects/a/2.dat"])]

    def test_bat_passes_every_dat_and_stops_on_errors(self):
        text = source_zip.bat_script(self.ITEMS)
        self.assertIn('"%MAKEOBJ%" pak256 pak/a.pak objects/a/1.dat objects/a/2.dat >makeobj.out 2>makeobj.err || goto :failed\r\n', text)
        self.assertIn('findstr /b "Warning ERROR" makeobj.out makeobj.err >nul && goto :failed\r\n', text)
        self.assertIn("exit /b 1", text)

    def test_sh_passes_every_dat_and_stops_on_errors(self):
        text = source_zip.sh_script(self.ITEMS)
        self.assertIn("one a.pak objects/a/1.dat objects/a/2.dat\n", text)
        self.assertIn('"$MAKEOBJ" pak256 "pak/$name" "$@"', text)
        self.assertIn('if [ "$rc" -ne 0 ] || grep -qE', text)
        self.assertIn("exit 1", text)


@unittest.skipIf(MAKEOBJ is None, "makeobj が無い")
class SourceZipTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        self.dat_out = os.path.join(self.tmp, "dat")
        self.infra_out = os.path.join(self.tmp, "dat_infra")
        self.pak_out = os.path.join(self.tmp, "pak")
        os.makedirs(self.pak_out)
        real_root = build.ROOT
        # build.makeobj は ROOT からの相対パスで渡すので、一時の置き場を ROOT にする（別のドライブだと相対にできない）
        with mock.patch.object(build, "ROOT", self.tmp), mock.patch.object(build, "PAK_OUT", self.pak_out), \
                mock.patch("builtins.print"):
            for src, base, out in (("ground/Outside", "objects", self.dat_out), ("goods", "objects", self.infra_out),
                                   (MANY, "objects", self.dat_out)):
                rel, dst = build.stage(os.path.join(real_root, base, src), os.path.join(real_root, base), out)
                build.makeobj(rel, dst)

    def make(self):
        out = os.path.join(self.tmp, "s.zip")
        source_zip.write_zip(out, source_zip.entries("v1.2.3", dat_out=self.dat_out, infra_out=self.infra_out))
        return out

    def test_zip_builds_same_paks_with_makeobj_only(self):
        out = self.make()
        with zipfile.ZipFile(out) as z:
            names = z.namelist()
            readme = z.read("pak256-source/readme.txt").decode("utf-8-sig")
            mode = z.getinfo("pak256-source/build.sh").external_attr >> 16
        for need in ("LICENSE.md", "CREDITS.md", "build.bat", "build.sh", "objects/ground/Outside/outside.dat"):
            self.assertIn(f"pak256-source/{need}", names)
        self.assertTrue([n for n in names if n.startswith("pak256-source/LICENSES/")])
        self.assertTrue([n for n in names if n.startswith("pak256-source/infra/goods/")])
        self.assertIn("v1.2.3", readme)
        self.assertEqual(mode, 0o755)
        with mock.patch("builtins.print"):
            source_zip.check(out, self.pak_out)

    def test_check_stops_on_different_pak(self):
        out = self.make()
        with open(os.path.join(self.pak_out, "goods.pak"), "ab") as f:
            f.write(b"x")
        with self.assertRaises(SystemExit) as e:
            source_zip.check(out, self.pak_out)
        self.assertIn("goods.pak", str(e.exception))

    def test_script_stops_on_makeobj_warning(self):
        path = os.path.join(self.infra_out, "goods", "goods.dat")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        # 綴りを誤ったキーは、makeobj が Warning を出して終了コード 0 で終わる
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text.replace("\n-\n", "\nmetric_typo=1\n-\n", 1))
        out = self.make()
        with mock.patch("sys.stdout"), self.assertRaises(SystemExit) as e:
            source_zip.check(out, self.pak_out)
        self.assertIn("失敗した", str(e.exception))


if __name__ == "__main__":
    unittest.main()
