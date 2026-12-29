"""左側通行の差し替え pak（tools/left_traffic.py。#1553）の検査。

左用の絵（left_traffic/rail_semaphore/）が、今の腕木式の信号の絵と柱の位置は同じで、腕だけが反対へ出ていること、
表が今の表とカーソルの高さのほか同じこと、zip が addons/pak256/ の形になることを見る。pak を組む検査は makeobj が要る。
"""
import os
import shutil
import sys
import tempfile
import unittest
import zipfile

import numpy as np
import yaml
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import left_traffic  # noqa: E402  （objects/signal を sys.path に足す）
import draw_signal  # noqa: E402
import package  # noqa: E402
import signal_layout as L  # noqa: E402

MAKEOBJ = shutil.which(os.environ.get("MAKEOBJ", "makeobj"))
CLEAR = (231, 255, 255)


def load(folder, key):
    with Image.open(os.path.join(folder, f"{key}.png")) as im:
        return np.array(im.convert("RGB")).astype(int)


def cell(sheet, row, col):
    return sheet[row * 256:(row + 1) * 256, col * 256:(col + 1) * 256]


def drawn(c):
    return (c != CLEAR).any(axis=2)


def post(c):
    """土台の手前の角の画素（一番下の行と、その横の中ほど）。"""
    on = drawn(c)
    bottom = int(on.any(axis=1).nonzero()[0][-1])
    return float(on[bottom].nonzero()[0].mean()), bottom


class LeftArtTest(unittest.TestCase):
    def test_covers_every_semaphore(self):
        self.assertEqual(sorted(f[:-4] for f in os.listdir(left_traffic.ART) if f.endswith(".png")),
                         sorted(s["key"] for s in left_traffic.SPECS))
        self.assertEqual(len(left_traffic.SPECS), 5)

    def test_only_the_arm_side_changes(self):
        """置く絵の全部で、柱の足元は同じで、腕は柱の反対の側へ出る（背中の向きは白い板なので、色でなく、片方にだけある画素の位置で見る）。"""
        for spec in left_traffic.SPECS:
            right = load(os.path.join(L.HERE, spec["folder"]), spec["key"])
            left = load(left_traffic.ART, spec["key"])
            self.assertEqual(left.shape, right.shape, spec["key"])
            for row, col, *_ in L.cells(spec):
                a, b = cell(right, row, col), cell(left, row, col)
                msg = f"{spec['key']}.{row}.{col}"
                self.assertEqual(post(a), post(b), msg + " の柱の位置")
                x = post(a)[0]
                only_a, only_b = drawn(a) & ~drawn(b), drawn(b) & ~drawn(a)
                self.assertGreater(min(only_a.sum(), only_b.sum()), 20, msg + " の腕が出る所")
                side_a = only_a.nonzero()[1].mean() - x
                side_b = only_b.nonzero()[1].mean() - x
                self.assertLess(side_a * side_b, 0, msg + f" の腕の側（右用 {side_a:.1f}・左用 {side_b:.1f}）")
            for col in (0, 1):   # 道具の絵とカーソル
                self.assertFalse(np.array_equal(cell(right, 1, col), cell(left, 1, col)), f"{spec['key']}.1.{col}")


class TableTest(unittest.TestCase):
    def test_tables_differ_only_in_the_cursor(self):
        for spec in left_traffic.SPECS:
            with open(os.path.join(L.HERE, spec["folder"], f"{spec['key']}.yaml"), encoding="utf-8") as f:
                right = yaml.safe_load(f)
            left = yaml.safe_load(draw_signal.table(spec, os.path.join(left_traffic.ART, f"{spec['key']}.png")))
            right.pop("cursor")
            left.pop("cursor")
            self.assertEqual(left, right, spec["key"])


class ZipTest(unittest.TestCase):
    def test_distribution_zip_does_not_take_left_art(self):
        """配布の zip は build/pak/ の pak だけを集める。差し替えの pak と絵の置き場はその外にある。"""
        for path in (left_traffic.WORK, left_traffic.DIST, left_traffic.ART):
            self.assertNotEqual(os.path.commonpath([path, os.path.join(package.BUILD, "pak")]), os.path.join(package.BUILD, "pak"))
        self.assertNotEqual(left_traffic.DIST, package.DIST)
        objects = os.path.join(left_traffic.ROOT, "objects")
        self.assertNotEqual(os.path.commonpath([left_traffic.ART, objects]), objects)   # objects/ に置くと build.py が拾う

    @unittest.skipIf(MAKEOBJ is None, "makeobj が無い")
    def test_zip(self):
        os.makedirs(package.BUILD, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=package.BUILD) as tmp:   # build.makeobj は ROOT からの相対パスで渡す
            out = left_traffic.write("test", left_traffic.make_pak(tmp), tmp)
            with zipfile.ZipFile(out) as z:
                names = z.namelist()
                text = z.read(f"{left_traffic.DOCS}/readme.txt")
        self.assertIn(f"{left_traffic.TOP}/{left_traffic.NAME}.pak", names)
        self.assertEqual([n for n in names if n.endswith(".pak")], [f"{left_traffic.TOP}/{left_traffic.NAME}.pak"])
        for n in names:
            self.assertTrue(n.startswith(f"{left_traffic.TOP}/"), n)
        for need in package.LICENSE_FILES:
            self.assertIn(f"{left_traffic.DOCS}/{need}", names)
        self.assertTrue(text.startswith(b"\xef\xbb\xbf"))
        self.assertIn("test".encode(), text)


if __name__ == "__main__":
    unittest.main()
