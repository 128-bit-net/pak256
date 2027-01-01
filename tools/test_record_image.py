"""tools/record_image.py の検査（#1147）。
    python -X utf8 tools/test_record_image.py
"""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import record_image


def noise(width, height, mode="RGB"):
    """色の多い、縮みにくい絵。"""
    bands = len(mode)
    return Image.frombytes(mode, (width, height), os.urandom(width * height * bands))


class ShrinkTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def save(self, name, im):
        path = os.path.join(self.dir.name, name)
        im.save(path)
        return path

    def test_wide_png_is_narrowed_and_made_jpeg(self):
        path = self.save("a.png", noise(2000, 100))
        target = record_image.shrink(path)[0]
        self.assertEqual(target, os.path.join(self.dir.name, "a.jpg"))
        self.assertFalse(os.path.exists(path))
        with Image.open(target) as im:
            self.assertEqual((im.format, im.size), ("JPEG", (1600, 80)))

    def test_width_at_the_limit_is_kept(self):
        path = self.save("a.png", noise(1600, 20))
        with Image.open(record_image.shrink(path)[0]) as im:
            self.assertEqual(im.size, (1600, 20))

    def test_wide_jpeg_is_narrowed(self):
        path = os.path.join(self.dir.name, "a.jpg")
        noise(2000, 100).save(path, quality=100, subsampling=0)  # 画質の低い JPEG は、縮めて 90 で書くと大きくなる
        self.assertEqual(record_image.shrink(path)[0], path)
        with Image.open(path) as im:
            self.assertEqual(im.size, (1600, 80))

    def untouched(self, name, im, **kw):
        path = os.path.join(self.dir.name, name)
        im.save(path, **kw)
        with open(path, "rb") as f:
            data = f.read()
        self.assertEqual(record_image.shrink(path)[0], path)
        with open(path, "rb") as f:
            self.assertEqual(f.read(), data)

    def test_not_rewritten_when_it_would_grow(self):
        stripes = Image.new("1", (2000, 400))
        stripes.putdata([x % 2 for _ in range(400) for x in range(2000)])
        self.untouched("a.png", stripes, optimize=True)

    def test_16bit_and_animation_are_left_alone(self):
        self.untouched("a.png", Image.new("I;16", (2000, 100), 20000))
        frames = [noise(2000, 50), noise(2000, 50)]
        self.untouched("b.png", frames[0], save_all=True, append_images=frames[1:])

    def test_game_sheets_are_refused(self):
        with self.assertRaises(ValueError):
            record_image.shrink(os.path.join(record_image.ROOT, "objects", "x.png"))

    def test_flat_png_stays_png(self):
        path = self.save("a.png", Image.new("RGB", (2000, 100), (200, 40, 40)))
        self.assertEqual(record_image.shrink(path)[0], path)

    def test_existing_jpeg_is_not_overwritten(self):
        path = self.save("a.png", noise(200, 100))
        other = self.save("a.jpg", noise(10, 10))
        size = os.path.getsize(other)
        with self.assertRaises(FileExistsError):
            record_image.shrink(path)
        self.assertEqual((os.path.exists(path), os.path.getsize(other)), (True, size))

    def test_transparency_is_kept(self):
        path = self.save("a.png", noise(64, 64, "RGBA"))
        with Image.open(path) as im:
            alpha = im.getchannel("A").tobytes()
        record_image.shrink(path)
        with Image.open(path) as im:
            self.assertEqual(im.convert("RGBA").getchannel("A").tobytes(), alpha)

    def test_small_jpeg_is_not_saved_again(self):
        path = self.save("a.jpg", noise(100, 100))
        with open(path, "rb") as f:
            data = f.read()
        record_image.shrink(path)
        with open(path, "rb") as f:
            self.assertEqual(f.read(), data)


class CheckTest(unittest.TestCase):
    """検査は、基点の後に足した画像だけを見る。"""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.git("init", "-q")

    def git(self, *args):
        subprocess.run(["git", "-C", self.dir.name, "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                        "-c", "core.autocrlf=false", *args], check=True, capture_output=True)

    def commit(self, name, size):
        path = os.path.join(self.dir.name, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(os.urandom(size))
        self.git("add", name)
        self.git("commit", "-qm", name)

    def test_only_added_images_over_the_limit(self):
        big = record_image.MAX_BYTES + 1
        self.commit("docs/records/old.png", big)
        self.commit("docs/records/keep.png", big)
        self.git("tag", "base")
        self.commit("docs/records/old.png", big + 1)  # 前からある物を変えても見ない
        self.commit("docs/records/small.png", record_image.MAX_BYTES)
        self.commit("docs/images/other.png", big)  # 記録の外は見ない
        self.assertEqual(record_image.too_large("base", self.dir.name), [])
        self.git("mv", "docs/records/keep.png", "docs/records/moved.png")  # 名前を変えた物は足した物でない
        self.git("commit", "-qm", "mv")
        self.assertEqual(record_image.too_large("base", self.dir.name), [])
        self.commit("docs/records/new.png", big)
        self.commit("docs/records/anim.gif", big)
        self.assertEqual(record_image.too_large("base", self.dir.name), [("docs/records/anim.gif", big), ("docs/records/new.png", big)])

    def test_uncommitted_images(self):
        """コミットしていない画像（新しい物・ステージした物・変えた物）も、作業ツリーの大きさで見る（#1697）"""
        big = record_image.MAX_BYTES + 1
        self.commit("docs/records/old.png", 10)
        self.git("tag", "base")
        for name in ("docs/records/old.png", "docs/records/new.png", "docs/records/staged.png", "docs/images/other.png"):
            path = os.path.join(self.dir.name, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(os.urandom(big))
        self.git("add", "docs/records/staged.png")
        self.assertEqual(record_image.too_large("base", self.dir.name),
                         [("docs/records/new.png", big), ("docs/records/old.png", big), ("docs/records/staged.png", big)])

    def test_removed_from_the_worktree(self):
        """枝で足した大きい画像を、コミットの前に消した（縮めて名前が変わった）ら、もう見ない（#1697）"""
        self.commit("docs/records/old.png", 10)
        self.git("tag", "base")
        self.commit("docs/records/new.png", record_image.MAX_BYTES + 1)
        os.remove(os.path.join(self.dir.name, "docs/records/new.png"))
        self.assertEqual(record_image.too_large("base", self.dir.name), [])

    def test_exit_code(self):
        for found, code in (([], 0), ([("docs/records/a.png", record_image.MAX_BYTES + 1)], 1)):
            with mock.patch.object(record_image, "too_large", return_value=found), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(record_image.main(["--check", "base"]), code)


if __name__ == "__main__":
    unittest.main()
