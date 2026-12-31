"""左側通行の差し替え pak（tools/left_traffic.py。#1553）の検査。

左用の絵（left_traffic/<物のフォルダ>/）が、今の腕木式の信号の絵と柱の位置は同じで、腕だけが反対へ出ていること、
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
import build  # noqa: E402
import datgen  # noqa: E402
import draw_signal  # noqa: E402
import package  # noqa: E402
import signal_layout as L  # noqa: E402
import specialcolors  # noqa: E402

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
        found = sorted(f[:-4] for _, _, files in os.walk(left_traffic.ART) for f in files if f.endswith(".png"))
        self.assertEqual(found, sorted(s["key"] for s in left_traffic.SPECS))
        self.assertEqual(len(left_traffic.SPECS), 15)

    def test_only_the_arm_side_changes(self):
        """置く絵の全部で、柱の足元は同じで、腕は柱の反対の側へ出る（背中の向きは白い板なので、色でなく、片方にだけある画素の位置で見る）。"""
        for spec in left_traffic.SPECS:
            right = load(os.path.join(L.HERE, spec["folder"]), spec["key"])
            left = load(os.path.join(left_traffic.ART, spec["folder"]), spec["key"])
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
            for i in range(len(L.DIRS)):   # 左用でも、青と黄は腕が上がる（止まれと進めの取り違えを拾う）
                stop = drawn(cell(left, 0, i)).nonzero()[0].mean()
                for state in range(1, L.states(spec)):
                    up = drawn(cell(left, 0, state * len(L.DIRS) + i)).nonzero()[0].mean()
                    self.assertLess(up, stop - 0.5, f"{spec['key']}: 向き {i} の状態 {state} で腕が上がっていない")
            for col in (0, 1):   # 道具の絵とカーソル
                self.assertFalse(np.array_equal(cell(right, 1, col), cell(left, 1, col)), f"{spec['key']}.1.{col}")


    def test_same_special_colors_as_right(self):
        """特別な色（夜に光る色など）は、今の絵と同じ色だけを使う。"""
        def used(folder, key):
            im = load(folder, key)
            codes = set(np.unique((im[..., 0] << 16) | (im[..., 1] << 8) | im[..., 2]).tolist())
            return codes & set(specialcolors.SPECIAL_COLORS)

        for spec in left_traffic.SPECS:
            self.assertEqual(used(os.path.join(left_traffic.ART, spec["folder"]), spec["key"]), used(os.path.join(L.HERE, spec["folder"]), spec["key"]), spec["key"])


class StageTest(unittest.TestCase):
    def test_stage_takes_left_art(self):
        """組む前の置き場は、左用の PNG と、左用の絵から測ったカーソルの dat。"""
        with tempfile.TemporaryDirectory() as tmp:
            dst = left_traffic.stage(tmp)
            for spec in left_traffic.SPECS:
                key = spec["key"]
                art = left_traffic.art_path(spec)
                with open(os.path.join(dst, f"{key}.png"), "rb") as a, open(art, "rb") as b:
                    self.assertEqual(a.read(), b.read(), key)
                with open(os.path.join(dst, f"{key}.dat"), encoding="utf-8") as f:
                    text = f.read()
                self.assertIn(f"cursor={draw_signal.cursor_value(spec, art)}\n", text, key)

    def test_redraw_check_looks_at_left_art(self):
        import redraw_check
        import redraw_select

        self.assertIn("left_traffic", redraw_check.BLENDER_OUTPUT_DIRS)
        self.assertIn("left_traffic", redraw_select.OUTPUTS["objects/signal/blender/render_signals.py"])


class TableTest(unittest.TestCase):
    def test_tables_differ_only_in_the_cursor(self):
        for spec in left_traffic.SPECS:
            with open(os.path.join(L.HERE, spec["folder"], f"{spec['key']}.yaml"), encoding="utf-8") as f:
                right = yaml.safe_load(f)
            left = yaml.safe_load(draw_signal.table(spec, left_traffic.art_path(spec)))
            right.pop("cursor")
            left.pop("cursor")
            self.assertEqual(left, right, spec["key"])


class CiTest(unittest.TestCase):
    def test_release_attaches_the_zip(self):
        """zip を作る段か Release の添付が消えても、気づくのはタグを打った後になる。"""
        with open(os.path.join(left_traffic.ROOT, ".github", "workflows", "ci.yml"), encoding="utf-8") as f:
            jobs = yaml.safe_load(f)["jobs"]
        for job, action in (("build", "upload-artifact"), ("release", "download-artifact")):
            names = [s["with"]["name"] for s in jobs[job]["steps"] if action in s.get("uses", "")]
            self.assertEqual(sorted(names), ["pak256-left-traffic-zip", "pak256-source-zip", "pak256-zip"], job)
        self.assertIn("dist/left_traffic/*.zip", jobs["release"]["steps"][-1]["run"])


class ZipTest(unittest.TestCase):
    def test_distribution_zip_does_not_take_left_art(self):
        """配布の zip は build/pak/ の pak だけ、makeobj だけで組む zip は build/dat/・dat_infra/ だけを集める。差し替えの置き場はその外にある。"""
        for path in (left_traffic.WORK, left_traffic.DIST, left_traffic.ART):
            for taken in (os.path.join(package.BUILD, "pak"), build.DAT_OUT, build.INFRA_DAT_OUT):
                self.assertNotEqual(os.path.commonpath([path, taken]), taken, path)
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
