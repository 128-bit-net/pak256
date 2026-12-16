"""shot_compare.py の検査（ゲームは起動しない）。python -X utf8 -m unittest discover -s tools -p "test_*.py" """
import contextlib
import io
import os
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shot_compare as sc  # noqa: E402

try:
    from PIL import Image
except ImportError:  # CI の道具の環境には入っている
    Image = None


def put(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def tree(folder):
    return sorted((os.path.relpath(os.path.join(d, n), folder), os.path.getsize(os.path.join(d, n)))
                  for d, _, names in os.walk(folder) for n in names)


class FakeGame:
    """起動の代わり。capture_at は入れた pak の名前で色を変えた絵を書く。"""
    calls = []
    months = {}
    log = []
    left = False
    fatal = False

    def __init__(self, env, save, port, **kw):
        self.kw, self.work, self.left_over = kw, kw["work"], FakeGame.left
        FakeGame.calls.append((env, save, port, kw))

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass

    def month(self):
        return FakeGame.months.get(os.path.basename(self.kw["pak_dir"]), 0)

    def capture_at(self, path, x, y, zoom=3):
        FakeGame.log.append(("shot", os.path.basename(path), x, y, zoom))
        red = os.path.exists(os.path.join(self.kw["pak_dir"], "red.pak"))
        Image.new("RGB", (400, 300), (255, 0, 0) if red else (0, 0, 255)).save(path)
        return (200, 150)

    def check_fatal(self):
        if FakeGame.fatal:
            raise RuntimeError("FATAL ERROR")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def scene(self, body="def setup(g):\n    pass\nSHOTS = [('a', 1, 2, 3)]\n", name="s.py"):
        path = os.path.join(self.t, name)
        put(path, body)
        return path


class SceneTest(Base):
    def test_load(self):
        setup, shots = sc.load_scene(self.scene(
            "def setup(g):\n    pass\nSHOTS = [('a', 1, 2, 3), ('b', 1, 2, 0, (100, 50))]\n"))
        self.assertTrue(callable(setup))
        self.assertEqual(shots, [("a", 1, 2, 3, None), ("b", 1, 2, 0, (100, 50))])

    def test_bad(self):
        for body in ("SHOTS = [('a', 1, 2, 3)]\n", "def setup(g):\n    pass\n",
                     "def setup(g):\n    pass\nSHOTS = []\n",
                     "def setup(g):\n    pass\nSHOTS = [('a', 1, 2)]\n",
                     "def setup(g):\n    pass\nSHOTS = [('a/b', 1, 2, 3)]\n",
                     "def setup(g):\n    pass\nSHOTS = [('a', 1, 2, 3), ('A', 1, 2, 3)]\n",
                     "def setup(g):\n    pass\nSHOTS = [('a', -1, 2, 3)]\n",
                     "def setup(g):\n    pass\nSHOTS = [('a', 1, 2, 10)]\n",
                     "def setup(g):\n    pass\nSHOTS = [('a', 1, 2, 3, (0, 5))]\n"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                sc.load_scene(self.scene(body))
        with self.assertRaises(ValueError):
            sc.load_scene(os.path.join(self.t, "none.py"))


class CropTest(unittest.TestCase):
    def test_box(self):
        self.assertEqual(sc.crop_box((800, 450), None, (1600, 900)), (0, 0, 1600, 900))
        self.assertEqual(sc.crop_box((896, 576), (400, 200), (1600, 900)), (696, 476, 1096, 676))
        self.assertEqual(sc.crop_box((10, 890), (400, 200), (1600, 900)), (0, 700, 400, 900))
        self.assertEqual(sc.crop_box((800, 450), (3000, 3000), (1600, 900)), (0, 0, 1600, 900))


@unittest.skipIf(Image is None, "Pillow が無い")
class ComposeTest(Base):
    def shot(self, name, color, size=(400, 300)):
        path = os.path.join(self.t, name)
        Image.new("RGB", size, color).save(path)
        return path

    def test_side_by_side_with_labels(self):
        out = os.path.join(self.t, "out.png")
        sc.compose(self.shot("a.png", (255, 0, 0)), self.shot("b.png", (0, 0, 255)), out, "a", (200, 150), (100, 80))
        with Image.open(out) as im:
            self.assertEqual(im.size, (100 * 2 + sc.GAP, 80 + sc.BAND))
            self.assertEqual(im.getpixel((50, sc.BAND + 40)), (255, 0, 0))  # 左が前
            self.assertEqual(im.getpixel((100 + sc.GAP + 50, sc.BAND + 40)), (0, 0, 255))  # 右が後
            for left in (0, 100 + sc.GAP):  # 両方の帯に字がある
                band = im.crop((left, 0, left + 100, sc.BAND))
                self.assertLess(min(sum(band.getpixel((x, y))) for x in range(100) for y in range(sc.BAND)), 200)

    def test_size_mismatch(self):
        with self.assertRaises(RuntimeError):
            sc.compose(self.shot("a.png", 0), self.shot("b.png", 0, (10, 10)), os.path.join(self.t, "o.png"),
                       "a", (1, 1))


@unittest.skipIf(Image is None, "Pillow が無い")
class MainTest(Base):
    def setUp(self):
        super().setUp()
        FakeGame.calls, FakeGame.months, FakeGame.log = [], {}, []
        FakeGame.left = FakeGame.fatal = False
        self.before, self.after = (os.path.join(self.t, n) for n in ("old", "new"))
        put(os.path.join(self.before, "red.pak"))
        put(os.path.join(self.after, "blue.pak"))
        self.out = os.path.join(self.t, "out")

    def run_main(self, *extra, before=None, after=None, scene=None):
        err = io.StringIO()
        argv = ["ENV", "47840", "--before", before or self.before, "--after", after or self.after,
                "--scene", scene or self.scene(), "--out", self.out] + list(extra)
        with mock.patch.object(sc, "Game", FakeGame), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(err):
            sc.main(argv)
        return err.getvalue()

    def colors(self):
        with Image.open(os.path.join(self.out, "a.png")) as im:
            return im.getpixel((10, sc.BAND + 10)), im.getpixel((400 + sc.GAP + 10, sc.BAND + 10))

    def test_runs_both_and_keeps_paks(self):
        snapshot = (tree(self.before), tree(self.after))
        scene = self.scene("def setup(g):\n    g.log.append(('setup',))\n"
                           "SHOTS = [('a', 1, 2, 3), ('b', 4, 5, 0, (100, 80))]\n")
        err = self.run_main("--drive", "right", "--simuconf", "show_names = 0", "--port-range", "1-2", scene=scene)
        self.assertEqual(err, "")
        self.assertEqual(self.colors(), ((255, 0, 0), (0, 0, 255)))
        self.assertEqual([c[3]["pak_dir"] for c in FakeGame.calls], [self.before, self.after])
        one = [("setup",), ("shot", "a.png", 1, 2, 3), ("shot", "b.png", 4, 5, 0)]
        self.assertEqual(FakeGame.log, one + one)
        with Image.open(os.path.join(self.out, "b.png")) as im:
            self.assertEqual(im.size, (100 * 2 + sc.GAP, 80 + sc.BAND))
        for env, save, port, kw in FakeGame.calls:
            self.assertEqual((env, save, port, kw["drive"], kw["simuconf_extra"], kw["port_range"]),
                             ("ENV", "flat_1024_left_3", 47840, "right", ["show_names = 0"], "1-2"))
        self.assertEqual((tree(self.before), tree(self.after)), snapshot)

    def test_zip(self):
        path = os.path.join(self.t, "old.zip")
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("pak256/red.pak", "x")
            z.writestr("pak256/config/simuconf.tab", "x")
        self.run_main(before=path)
        self.assertEqual(self.colors(), ((255, 0, 0), (0, 0, 255)))
        self.assertEqual([n for n in os.listdir(self.out) if n.startswith(sc.EXTRACTED)], [])

    def test_month_warning(self):
        FakeGame.months = {"new": 3}
        self.assertIn("月が違う", self.run_main())

    def test_bad_pak_stops_before_launch(self):
        with self.assertRaises(SystemExit):
            self.run_main(after=os.path.join(self.t, "none"))
        self.assertEqual(FakeGame.calls, [])

    def test_failure_leaves_no_old_output(self):
        self.run_main()

        def setup_fails(*a, **kw):
            raise RuntimeError("起動できない")

        with mock.patch.object(FakeGame, "__enter__", setup_fails), self.assertRaises(SystemExit):
            self.run_main()
        self.assert_no_output()

    def assert_no_output(self):
        for rel in ("a.png", "before/a.png", "after/a.png"):
            self.assertFalse(os.path.exists(os.path.join(self.out, rel)), rel)

    def test_keeps_user_files_in_out(self):
        mine = os.path.join(self.out, "_pak", "mine.pak")
        put(mine)
        with self.assertRaises(SystemExit):
            self.run_main(scene=os.path.join(self.t, "none.py"))
        self.run_main()
        self.assertTrue(os.path.isfile(mine))

    def test_left_over_and_fatal_fail(self):
        for name in ("left", "fatal"):
            FakeGame.left, FakeGame.fatal = name == "left", name == "fatal"
            with self.subTest(name=name), self.assertRaises(SystemExit):
                self.run_main()
            self.assertFalse(os.path.exists(os.path.join(self.out, "a.png")))


if __name__ == "__main__":
    unittest.main()
