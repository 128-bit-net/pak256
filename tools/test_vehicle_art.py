"""車両を描くスクリプトの共通の部品（tools/vehicle_art.py）の検査。MIT License。"""
import contextlib
import io
import os
import re
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw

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
        self.assertEqual(vehicle_art.finish(flat((10, 20, 30, 200)), 4).getpixel((1, 1)), (10, 20, 30, 255))  # 半透明は残さない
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
        """どの車両のスクリプトも --marker・--out・--only を受けて、書く絵の全部の行に印を入れる。
        書き出した表の動力のある車両には、動力の種類と音の行がある。"""
        scripts = [("road", "draw_vehicles.py"), ("road/sample_bus", "draw_bus.py"), ("rail", "draw_trains.py"),
                   ("tram", "draw_tram.py"), ("monorail", "draw_monorail.py"), ("narrow", "draw_narrow.py"), ("wide", "draw_wide.py"), ("water", "draw_ships.py"),
                   ("air", "draw_aircraft.py")]
        for folder, name in scripts:
            mod = load_module("trial_" + folder.replace("/", "_"), "vehicle", *folder.split("/"), name)
            if folder == "air":
                names = [mod.LARGE["name"], mod.DC10["name"]]  # BLENDER_DRAWN の機は絵を書かない（#766・#767）
            elif folder == "water":
                names = []  # 船は全部 Blender で描くので、表だけを書く（#765）
            elif folder == "road/sample_bus":
                names = [mod.NAME]
            else:
                names = [s["name"] for s in getattr(mod, "VEHICLES", None) or [mod.SPEC]]
            with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(io.StringIO()):
                argv, sys.argv = sys.argv, [name, "--marker", "--out", out] + [a for n in names for a in ("--only", n)]
                try:
                    mod.main()
                finally:
                    sys.argv = argv
                files = sorted(os.listdir(out))
                pngs = [f for f in files if f.endswith(".png")]
                self.assertEqual(len(pngs), len(names), folder)
                for f in pngs:
                    self.assert_marked(os.path.join(out, f), folder)
                for f in files:
                    if f.endswith(".yaml"):
                        with open(os.path.join(out, f), encoding="utf-8") as fp:
                            text = fp.read()
                        power = re.search(r"^power: (\d+)", text, re.M)
                        if power and int(power[1]) > 0:
                            self.assertRegex(text, r"(?m)^engine_type: ", f"{folder}/{f}")
                            self.assertRegex(text, r"(?m)^sound: ", f"{folder}/{f}")

    def assert_marked(self, path, folder):
        """絵の描いてある行のどれにも印がある（向きは横に 8 つ）。"""
        with Image.open(path) as img:
            img = img.convert("RGBA")
        cell = img.width // len(V.DIRECTIONS)
        for y in range(0, img.height, cell):
            row = img.crop((0, y, img.width, y + cell))
            if row.getbbox() is None:
                continue
            colors = [c for _, c in row.getcolors(row.width * row.height) if c[3] == 255]
            # 縮小でにじむので、印の色に近い画素があるかで見る
            for mark in (vehicle_art.MARK, vehicle_art.MARK2):
                near = any(max(abs(c[i] - mark[i]) for i in range(3)) <= 40 for c in colors)
                self.assertTrue(near, f"{folder}/{os.path.basename(path)} の行 {y // cell}: 試験の印 {mark} が無い")


class MarkerTest(unittest.TestCase):
    def test_draw_marker(self):
        ss = vehicle_art.SS
        img = Image.new("RGBA", (300, 300))
        corners = [(50, 50), (150, 50), (150, 200), (50, 200)]
        vehicle_art.draw_marker(ImageDraw.Draw(img), corners, (100, 120), lane=(230, 120))
        mark, mark2 = vehicle_art.MARK + (255,), vehicle_art.MARK2 + (255,)
        self.assertEqual(img.getpixel((100, 50)), mark2)  # 前の端
        self.assertEqual(img.getpixel((100, 200)), mark)  # 後の端（地面の枠）
        self.assertEqual(img.getpixel((100 + 3 * ss, 120)), mark)  # 基準点の横の線
        self.assertEqual(img.getpixel((100, 120 + ss)), mark)  # 基準点の縦の線
        self.assertEqual(img.getpixel((230, 120)), mark2)  # 車線の点


if __name__ == "__main__":
    unittest.main()
