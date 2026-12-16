"""車両を描くスクリプトの共通の部品（tools/vehicle_art.py）の検査。MIT License。"""
import argparse
import os
import sys
import tempfile
import unittest

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vehicle_art  # noqa: E402
import vehicles as V  # noqa: E402
from specialcolors import SPECIAL  # noqa: E402
from vehicle_testlib import load_module  # noqa: E402


def flat(color, size=4):
    s = size * vehicle_art.SS
    return Image.new("RGBA", (s, s), color)


class FinishTest(unittest.TestCase):
    def test_nudges_special_color_and_cuts_alpha(self):
        special = (0x60, 0x84, 0xA7)
        self.assertEqual(vehicle_art.finish(flat(special + (255,)), 4).getpixel((1, 1)), (0x61, 0x84, 0xA7, 255))
        self.assertEqual(vehicle_art.finish(flat(special + (255,)), 4, channel=2).getpixel((1, 1)), (0x60, 0x84, 0xA8, 255))
        self.assertEqual(vehicle_art.finish(flat((10, 20, 30, 100)), 4).getpixel((1, 1)), (0, 0, 0, 0))
        self.assertIn(0x6084A7, SPECIAL)


class DatLinesTest(unittest.TestCase):
    def test_drive_lines_follow_the_dict(self):
        self.assertEqual(vehicle_art.drive_lines({}), [])
        lines = vehicle_art.drive_lines({"engine_type": "diesel", "sound": "a.wav", "smoke": "s"})
        self.assertEqual([ln.split("  #")[0] for ln in lines], ["engine_type: diesel", "sound: a.wav", "smoke: s"])

    def test_freight_lines(self):
        ref = lambda row, i: f"x.{row}.{i}"  # noqa: E731
        self.assertEqual(vehicle_art.freight_lines(ref), [])
        one = vehicle_art.freight_lines(ref, has_image=True)
        self.assertEqual(len(one), 1 + len(V.DIRECTIONS))
        self.assertEqual(one[1], f"  {V.DIRECTIONS[0]}: x.1.0")
        many = vehicle_art.freight_lines(ref, types=("A", "B"), has_image=True)
        self.assertIn("  1:", many)
        self.assertIn(f"    {V.DIRECTIONS[1]}: x.2.1", many)
        self.assertEqual(many[-2:], ["  0: A", "  1: B"])


class TrialArgsTest(unittest.TestCase):
    def test_select(self):
        specs = [{"name": "a"}, {"name": "b"}]
        self.assertEqual(vehicle_art.select(specs, []), specs)
        self.assertEqual(vehicle_art.select(specs, ["b"]), [specs[1]])
        with self.assertRaises(SystemExit):
            vehicle_art.select(specs, ["c"])

    def test_every_vehicle_script_takes_the_trial_args(self):
        """どの車両のスクリプトも --marker・--out・--only を受けて、印の入った絵を指した場所に書く。"""
        scripts = {"road": "draw_vehicles.py", "rail": "draw_trains.py", "tram": "draw_tram.py",
                   "monorail": "draw_monorail.py", "water": "draw_ships.py", "air": "draw_aircraft.py"}
        ap = argparse.ArgumentParser()
        vehicle_art.add_trial_args(ap)
        for folder, name in scripts.items():
            mod = load_module(f"trial_{folder}", "vehicle", folder, name)
            specs = getattr(mod, "VEHICLES", None) or [mod.SPEC] + ([mod.LARGE] if folder == "air" else [])
            with tempfile.TemporaryDirectory() as out:
                argv, sys.argv = sys.argv, [name, "--marker", "--out", out, "--only", specs[0]["name"]]
                try:
                    mod.main()
                finally:
                    sys.argv = argv
                pngs = [f for f in os.listdir(out) if f.endswith(".png")]
                self.assertEqual(len(pngs), 1, folder)
                with Image.open(os.path.join(out, pngs[0])) as img:
                    colors = {c for _, c in img.convert("RGBA").getcolors(img.width * img.height)}
                # 縮小でにじむので、印の色に近い画素があるかで見る
                for mark in (vehicle_art.MARK, vehicle_art.MARK2):
                    near = any(max(abs(c[i] - mark[i]) for i in range(3)) <= 40 and c[3] == 255 for c in colors)
                    self.assertTrue(near, f"{folder}: 試験の印 {mark} が無い")


if __name__ == "__main__":
    unittest.main()
