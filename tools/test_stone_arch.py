"""石のアーチの道路橋（pak256_road_bridge_stone。#1512）の確かめ。MIT License。

dat の値（引退年・速さ・値段）と、本体が街どうしの道の橋に選ぶときの並びの前提、絵の指定の並びが今の道路の橋と同じこと、アイコンがシートと合うことを見る。
"""
import os
import shutil
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "objects", "bridge", "stone_arch", "blender"))
import render_stone_arch  # noqa: E402
import way_icons  # noqa: E402

NAME = "pak256_road_bridge_stone"
CURRENT = "pak256_road_bridge"


def dat_values(name):
    with open(os.path.join(ROOT, "infra", "road", name, f"{name}.dat"), encoding="utf-8") as f:
        return dict(ln.split("=", 1) for ln in f.read().split("\n") if "=" in ln and not ln.startswith("#"))


def sheet(name):
    return os.path.join(ROOT, "infra", "road", name, f"{name}.png")


class StoneArchTest(unittest.TestCase):
    def test_is_never_the_cheapest_after_current_bridge(self):
        """引退せず（#1646）、今の橋が出た後は、維持費の安い今の橋が選ばれること。"""
        new, cur = dat_values(NAME), dat_values(CURRENT)
        self.assertEqual(new["retire_year"], "2999")
        self.assertEqual((new["intro_year"], new["topspeed"], new["cost"], new["maintenance"]), ("1900", "40", "56000", "2200"))
        self.assertGreater(int(new["maintenance"]), int(cur["maintenance"]))

    def test_cursor_badge_is_the_cobble_road_badge(self):
        """カーソルの札は、同じ速さの石畳の道の札と同じ絵（描くコードもコミット済みの絵も。#1687）。"""
        def cell(image, dat):
            r, c = way_icons.cell_of(way_icons.read_dat(dat)["cursor"])
            return image[r * 512:r * 512 + render_stone_arch.CURSOR_SIGN, c * 512:(c + 1) * 512]

        with Image.open(os.path.join(ROOT, render_stone_arch.COBBLE + ".png")) as im:
            cobble = np.array(im.convert("RGB"))
        with Image.open(sheet(NAME)) as im:
            committed = cell(np.array(im.convert("RGB")), sheet(NAME)[:-4] + ".dat")
        badge = cell(cobble, os.path.join(ROOT, render_stone_arch.COBBLE + ".dat"))
        np.testing.assert_array_equal(render_stone_arch.cursor_sign(cobble)[:render_stone_arch.CURSOR_SIGN], badge)
        np.testing.assert_array_equal(committed, badge)

    def test_keys_cover_current_bridge(self):
        new, cur = dat_values(NAME), dat_values(CURRENT)
        keys = {k for k in cur if "[" in k}
        self.assertEqual(sorted(keys - set(new)), [])

    def test_dat_is_what_the_script_writes(self):
        """橋脚の間隔・長さの上限・雪の橋脚の行が崩れないこと。今の橋の dat を変えたら組み直しが要る。"""
        with open(os.path.join(ROOT, "infra", "road", NAME, f"{NAME}.dat"), encoding="utf-8") as f:
            head, body = f.read().split("\n", 1)
        self.assertTrue(head.startswith("#"), head)
        self.assertEqual(body, render_stone_arch.dat_text(), "render_stone_arch.py --assemble を流す")

    def test_icon_is_drawn_from_the_sheet(self):
        """way.json が無く test_way_icons.py の対象外なので、アイコンがシートと合うことはここで見る。"""
        with tempfile.TemporaryDirectory() as work:
            copy = shutil.copy(sheet(NAME), work)
            way_icons.write(copy, NAME, {NAME: os.path.join(ROOT, "infra", "road", NAME, "way.json")})
            with Image.open(copy) as a, Image.open(sheet(NAME)) as b:
                box = (0, 0, 512, 512)
                self.assertEqual(a.convert("RGB").crop(box).tobytes(), b.convert("RGB").crop(box).tobytes(),
                                 "アイコンが古い。render_stone_arch.py --assemble を流す")


if __name__ == "__main__":
    unittest.main()
