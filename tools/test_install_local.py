"""install_local.py と game.install_pak の検査（ゲームは起動しない）。python -X utf8 -m unittest discover -s tools -p "test_*.py" """
import contextlib
import io
import os
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game  # noqa: E402
import install_local  # noqa: E402
import package  # noqa: E402


def put(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


class InstallLocalTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        # LICENSE.md・CREDITS.md・LICENSES/ が無い root でも入れられる（配布用の検査から切り離してある）
        self.root = os.path.join(t, "root")
        self.build = os.path.join(self.root, "build")
        put(os.path.join(self.root, "config", "simuconf.tab"), "a = 1\n")
        put(os.path.join(self.root, "config", ".gitkeep"), "")
        put(os.path.join(self.root, "text", "ja.tab"))
        put(os.path.join(self.root, "sound", "a.wav"))
        put(os.path.join(self.root, "demo", "demo.sve"), "demo")
        put(os.path.join(self.build, "pak", "own.one.pak"), "new")
        self.dest = os.path.join(t, "play")
        put(os.path.join(self.dest, game.EXE), "exe")
        put(os.path.join(self.dest, "settings.xml"), "設定")
        put(os.path.join(self.dest, "save", "a.sve"), "save")

    def tearDown(self):
        self.tmp.cleanup()

    def install(self, **kw):
        return install_local.install_local(self.dest, root=self.root, build=self.build, **kw)

    def exists(self, *p):
        return os.path.exists(os.path.join(self.dest, *p))

    def read(self, *p):
        with open(os.path.join(self.dest, *p), encoding="utf-8", newline="") as f:
            return f.read()

    def make_zip(self, names, path=None):
        path = path or os.path.join(self.tmp.name, "r.zip")
        with zipfile.ZipFile(path, "w") as z:
            for n in names:
                z.writestr(n, "z:" + n)
        return path

    def test_installs_into_pak256_and_leaves_user_files(self):
        placed = self.install()
        self.assertEqual(sorted(placed), ["VERSION", "config/simuconf.tab", "demo.sve", "own.one.pak", "sound/a.wav", "text/ja.tab"])
        for rel in ("own.one.pak", "demo.sve", "config/simuconf.tab", "text/ja.tab", "sound/a.wav"):
            self.assertTrue(self.exists("pak256", *rel.split("/")), rel)
        self.assertFalse(self.exists("pak256", "config", ".gitkeep"))
        self.assertEqual(self.read("settings.xml"), "設定")
        self.assertEqual(self.read("save", "a.sve"), "save")

    def test_play_bat_created_once_and_not_overwritten(self):
        self.install()
        text = self.read("play.bat")
        self.assertIn("-singleuser -objects pak256/ -sound", text)
        self.assertNotIn("-midi", text)
        self.assertIn(game.EXE, text)
        self.assertIn("\r\n", text)
        put(os.path.join(self.dest, "play.bat"), "mine")
        self.install()
        self.assertEqual(self.read("play.bat"), "mine")

    def install_output(self, bat):
        put(os.path.join(self.dest, "play.bat"), bat)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.install()
        self.assertEqual(self.read("play.bat"), bat)  # 既存の play.bat は書き換えない
        return out.getvalue()

    def test_existing_play_bat_warnings(self):
        out = self.install_output('start "" "x.exe" -singleuser -objects pak256/\r\n')
        self.assertIn("-sound が無く", out)
        self.assertNotIn("-objects pak256/ が無い", out)
        out = self.install_output('start "" "x.exe" -sound\r\n')
        self.assertIn("-objects pak256/ が無い", out)
        self.assertNotIn("-sound が無く", out)
        self.assertNotIn("注意", self.install_output('start "" "x.exe" -objects pak256/ -sound\r\n'))

    def test_no_play_bat(self):
        self.install(make_bat=False)
        self.assertFalse(self.exists("play.bat"))

    def test_reinstall_replaces_old_files_only(self):
        put(os.path.join(self.dest, "pak256", "old.pak"))
        put(os.path.join(self.dest, "pak256", "text", "old.tab"))
        put(os.path.join(self.dest, "pak256", "sound", "old.wav"))
        put(os.path.join(self.dest, "pak256", "memo.txt"), "残す")
        self.install()
        self.assertFalse(self.exists("pak256", "old.pak"))
        self.assertFalse(self.exists("pak256", "text", "old.tab"))
        self.assertFalse(self.exists("pak256", "sound", "old.wav"))
        self.assertEqual(self.read("pak256", "memo.txt"), "残す")
        self.assertEqual(self.read("pak256", "own.one.pak"), "new")

    def test_reinstall_twice_leaves_no_old_pak_and_keeps_save(self):
        put(os.path.join(self.build, "pak", "only_first.pak"), "1")
        self.install()
        self.assertTrue(self.exists("pak256", "only_first.pak"))
        os.remove(os.path.join(self.build, "pak", "only_first.pak"))
        put(os.path.join(self.build, "pak", "own.one.pak"), "new2")
        self.install()
        self.assertFalse(self.exists("pak256", "only_first.pak"))
        self.assertEqual(self.read("pak256", "own.one.pak"), "new2")
        self.assertEqual(self.read("save", "a.sve"), "save")
        self.assertEqual(self.read("settings.xml"), "設定")

    def test_demo_save_replaced_or_removed(self):
        put(os.path.join(self.dest, "pak256", "demo.sve"), "old")
        self.install()
        self.assertEqual(self.read("pak256", "demo.sve"), "demo")
        # 初期マップの無い古い版の zip を入れると、前の版の demo.sve は残さない（pak と合わなくなるため）
        self.install(zip_path=self.make_zip(["pak256/a.pak"]))
        self.assertFalse(self.exists("pak256", "demo.sve"))
        self.install(zip_path=self.make_zip(["pak256/a.pak", "pak256/demo.sve", "pak256/sub/demo.sve"]))
        self.assertEqual(self.read("pak256", "demo.sve"), "z:pak256/demo.sve")
        self.assertFalse(self.exists("pak256", "sub"))
        self.assertEqual(self.read("save", "a.sve"), "save")

    def test_version_file(self):
        self.install()
        self.assertTrue(self.read("pak256", "VERSION").startswith("local"))
        z = self.make_zip(["pak256/a.pak"], os.path.join(self.tmp.name, "pak256-v0.1.0.zip"))
        self.install(zip_path=z)
        self.assertEqual(self.read("pak256", "VERSION"), "zip-pak256-v0.1.0\n")

    def test_version_name_from_git(self):
        # このリポジトリ自身（git 管理下）なら local-<短いコミット>、git が無い場所なら local
        self.assertRegex(install_local.version_name(), r"^local(-[0-9a-f]+(-dirty)?)?$")
        self.assertEqual(install_local.version_name(root=self.tmp.name), "local")

    def test_failure_keeps_existing_install(self):
        put(os.path.join(self.dest, "pak256", "old.pak"))
        os.remove(os.path.join(self.build, "pak", "own.one.pak"))
        with self.assertRaises(SystemExit):
            self.install()
        self.assertTrue(self.exists("pak256", "old.pak"))

    def test_dest_must_be_game_folder(self):
        with self.assertRaises(RuntimeError):
            install_local.install_local(os.path.join(self.tmp.name, "none"), root=self.root, build=self.build)
        os.remove(os.path.join(self.dest, game.EXE))
        with self.assertRaises(RuntimeError):
            self.install()

    def test_dest_inside_repo_is_rejected(self):
        inside = os.path.join(self.root, "inside")
        put(os.path.join(inside, game.EXE))
        with self.assertRaises(RuntimeError):
            install_local.install_local(inside, root=self.root, build=self.build)

    def test_zip_with_top_folder(self):
        z = self.make_zip(["pak256/a.pak", "pak256/config/simuconf.tab", "pak256/text/ja.tab",
                           "pak256/LICENSE.md", "pak256/LICENSES/A.txt", "pak256/ami_license.txt", "pak256/sub/b.pak"])
        placed = self.install(zip_path=z)
        self.assertEqual(sorted(placed), ["LICENSE.md", "LICENSES/A.txt", "VERSION", "a.pak", "ami_license.txt",
                                          "config/simuconf.tab", "text/ja.tab"])
        self.assertEqual(self.read("pak256", "a.pak"), "z:pak256/a.pak")
        self.assertEqual(self.read("pak256", "LICENSE.md"), "z:pak256/LICENSE.md")  # 許諾の文も zip の物を入れる
        self.assertEqual(self.read("pak256", "LICENSES", "A.txt"), "z:pak256/LICENSES/A.txt")
        self.assertEqual(self.read("pak256", "ami_license.txt"), "z:pak256/ami_license.txt")
        self.assertFalse(self.exists("pak256", "sub"))
        self.assertFalse(self.exists("pak256", "own.one.pak"))  # 手元の build の物は入れない

    def test_zip_replaces_license_and_drops_stale(self):
        for rel, text in (("LICENSE.md", "old"), ("CREDITS.md", "old"), ("ami_license.txt", "old"),
                          ("LICENSES/OLD.txt", "old"), ("memo.txt", "残す"), ("mine/LICENSE.md", "残す")):
            put(os.path.join(self.dest, "pak256", *rel.split("/")), text)
        # 許諾の文の無い古い zip: 古い物は残さない
        self.install(zip_path=self.make_zip(["pak256/a.pak"]))
        for rel in (("LICENSE.md",), ("CREDITS.md",), ("ami_license.txt",), ("LICENSES",)):
            self.assertFalse(self.exists("pak256", *rel), rel)
        self.assertEqual(self.read("pak256", "memo.txt"), "残す")
        self.assertEqual(self.read("pak256", "mine", "LICENSE.md"), "残す")
        # 新しい zip: 入れ替わる
        self.install(zip_path=self.make_zip(["pak256/a.pak", "pak256/LICENSE.md", "pak256/CREDITS.md", "pak256/LICENSES/B.txt"]))
        self.assertEqual(self.read("pak256", "CREDITS.md"), "z:pak256/CREDITS.md")
        self.assertTrue(self.exists("pak256", "LICENSES", "B.txt"))
        self.assertFalse(self.exists("pak256", "LICENSES", "OLD.txt"))
        self.assertEqual(self.read("save", "a.sve"), "save")

    def test_build_installs_license_files_that_exist(self):
        put(os.path.join(self.root, "LICENSE.md"), "ライセンス")
        put(os.path.join(self.root, "CREDITS.md"), "表")
        put(os.path.join(self.root, "LICENSES", "A.txt"), "本文")
        put(os.path.join(self.build, "ami_license.txt"), "AMI")
        put(os.path.join(self.dest, "pak256", "LICENSE.md"), "old")
        put(os.path.join(self.dest, "pak256", "LICENSES", "OLD.txt"), "old")
        placed = self.install()
        self.assertEqual(sorted(placed), ["CREDITS.md", "LICENSE.md", "LICENSES/A.txt", "VERSION", "ami_license.txt",
                                          "config/simuconf.tab", "demo.sve", "own.one.pak", "sound/a.wav", "text/ja.tab"])
        self.assertEqual(self.read("pak256", "LICENSE.md"), "ライセンス")
        self.assertEqual(self.read("pak256", "ami_license.txt"), "AMI")
        self.assertFalse(self.exists("pak256", "LICENSES", "OLD.txt"))
        # AMI を組み込まない build に替えると、古い ami_license.txt は残らない
        os.remove(os.path.join(self.build, "ami_license.txt"))
        self.install()
        self.assertFalse(self.exists("pak256", "ami_license.txt"))
        self.assertEqual(self.read("pak256", "CREDITS.md"), "表")

    def test_zip_without_top_folder(self):
        z = self.make_zip(["VERSION", "a.pak", "config/simuconf.tab"])
        self.assertEqual(sorted(self.install(zip_path=z)), ["VERSION", "a.pak", "config/simuconf.tab"])

    def test_zip_without_pak_stops_and_keeps_install(self):
        put(os.path.join(self.dest, "pak256", "old.pak"))
        z = self.make_zip(["pak256/config/simuconf.tab"])
        with self.assertRaises(RuntimeError):
            self.install(zip_path=z)
        self.assertTrue(self.exists("pak256", "old.pak"))

    def test_zip_unsafe_names_stop(self):
        for bad in ("pak256/../evil.pak", "/abs.pak", "C:/x.pak", "pak256/a*.pak", "pak256/a|b.pak"):
            z = self.make_zip(["pak256/a.pak", bad])
            with self.assertRaises(RuntimeError, msg=bad):
                self.install(zip_path=z)
        self.assertFalse(self.exists("evil.pak"))

    def test_broken_zip_stops_before_cleaning(self):
        put(os.path.join(self.dest, "pak256", "old.pak"))
        z = os.path.join(self.tmp.name, "broken.zip")
        put(z, "not a zip")
        with self.assertRaises(zipfile.BadZipFile):
            self.install(zip_path=z)
        self.assertTrue(self.exists("pak256", "old.pak"))

    def test_crc_broken_member_stops_before_cleaning(self):
        put(os.path.join(self.dest, "pak256", "old.pak"))
        z = os.path.join(self.tmp.name, "crc.zip")
        with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as zf:
            zf.writestr("pak256/a.pak", "AAAAAAAA")
        data = bytearray(open(z, "rb").read())
        data[data.index(b"AAAAAAAA")] = ord("B")  # 中身を 1 バイト変える（CRC が合わなくなる）
        open(z, "wb").write(data)
        with self.assertRaises(RuntimeError):
            self.install(zip_path=z)
        self.assertTrue(self.exists("pak256", "old.pak"))

    def test_non_ascii_zip_name_in_version(self):
        z = self.make_zip(["pak256/a.pak"], os.path.join(self.tmp.name, "テスト版.zip"))
        self.install(zip_path=z)
        self.assertEqual(self.read("pak256", "VERSION"), "zip-テスト版" + chr(10))

    def test_package_zip_roundtrip(self):
        # package.py が作る zip の形（pak256/ 始まり）をそのまま入れられる
        put(os.path.join(self.root, "LICENSE.md"), "CC BY-SA 4.0")
        put(os.path.join(self.root, "CREDITS.md"), "表")
        put(os.path.join(self.root, "LICENSES", "A.txt"))
        names = [a for a, _ in package.collect(self.root, self.build)]
        self.assertIn("pak256/LICENSE.md", names)
        z = self.make_zip(names)
        self.assertEqual(sorted(self.install(zip_path=z)),
                         ["CREDITS.md", "LICENSE.md", "LICENSES/A.txt", "VERSION", "config/simuconf.tab", "demo.sve",
                          "own.one.pak", "sound/a.wav", "text/ja.tab"])

    def test_install_pak_extra_still_works(self):
        src = os.path.join(self.tmp.name, "b", "road.pak")
        put(src)
        out = os.path.join(self.tmp.name, "out")
        placed = game.install_pak(out, root=self.root, build=self.build, extra=[src])
        self.assertIn("road.pak", placed)

    def test_install_pak_default_has_no_license(self):
        # ゲームの作業フォルダ（Game）は、許諾の文を入れない
        put(os.path.join(self.root, "LICENSE.md"), "x")
        out = os.path.join(self.tmp.name, "out")
        placed = game.install_pak(out, root=self.root, build=self.build)
        self.assertNotIn("LICENSE.md", placed)


if __name__ == "__main__":
    unittest.main()
