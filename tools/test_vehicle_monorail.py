"""跨座式モノレールの車両の検査（docs/vehicles.md の「モノレールの車両」。#156）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
Pillow と PyYAML が要る（tools/requirements.txt）。
"""
import os
import sys
import unittest

import yaml
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vehicle_testlib import (  # noqa: E402
    TOL, V, VEHICLE_DIR, assert_clean, assert_docs_values, assert_translated, docs_names, load_module,
)

MONORAIL_DIR = os.path.join(VEHICLE_DIR, "monorail")


class TestMonorail(unittest.TestCase):
    """跨座式モノレールの車両（#156）。表・256 のセル・桁の中心に描く位置・特別な色・docs の表と訳。"""

    @classmethod
    def setUpClass(cls):
        cls.mod = load_module("draw_monorail", "vehicle", "monorail", "draw_monorail.py")

    def each(self):
        for spec in self.mod.VEHICLES:
            d = os.path.join(MONORAIL_DIR, spec["dir"])
            with open(os.path.join(d, spec["stem"] + ".yaml"), encoding="utf-8", newline="") as f:
                raw = f.read()
            img = Image.open(os.path.join(d, spec["stem"] + ".png")).convert("RGBA")
            yield spec, raw, yaml.safe_load(raw), img

    def test_tables(self):
        self.assertEqual({s["name"] for s in self.mod.VEHICLES}, docs_names("モノレールの車両"))
        for spec, raw, table, img in self.each():
            self.assertEqual(raw.replace("\r\n", "\n"), self.mod.yaml_lines(spec), spec["name"])
            self.assertEqual(table["waytype"], "monorail_track")
            self.assertEqual(table["freight"], "Passagiere")
            self.assertEqual(table["length"], V.length_units(spec["real_length_m"]))
            self.assertNotEqual(table["engine_type"], "electric")  # 電化しなくても走る
            self.assertEqual(list(table["emptyimage"]), list(V.DIRECTIONS))
            self.assertEqual(img.size, (V.CELL * len(V.DIRECTIONS), V.CELL))

    def test_sheet_is_what_the_script_draws(self):
        for spec, _, _, img in self.each():
            self.assertEqual(img.tobytes(), self.mod.draw_sheet(spec).tobytes(), spec["name"])

    def test_cells_at_rule_position(self):
        for spec, _, _, img in self.each():
            for i, d in enumerate(V.DIRECTIONS):
                whole = V.footprint(d, V.length_units(spec["real_length_m"]), self.mod.WIDTH_M * V.RAIL_WIDTH_SCALE,
                                    V.FRONT_UNITS, centered=True)
                pts = [V.to_screen(x, y, z * V.RAIL_HEIGHT_SCALE) for x, y in whole for z in (0.0, self.mod.HEIGHT_M)]
                ex = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
                self.assertTrue(0 <= ex[0] and ex[2] <= V.CELL and 0 <= ex[1] and ex[3] <= V.CELL, f"{d}: セルに収まらない {ex}")
                box = img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL)).getchannel("A").getbbox()
                self.assertIsNotNone(box, d)
                for g, e, name in zip(box, ex, ("left", "top", "right", "bottom")):
                    self.assertLessEqual(abs(g - e), TOL, f"{spec['name']} {d} {name}: 絵 {box} 決まり {ex}")

    def test_covers_the_beam(self):
        # 車体は AMI の桁より広く、床の下面は桁の上面より高い（裾が桁の側面を隠す）
        self.assertGreater(self.mod.WIDTH_M * V.RAIL_WIDTH_SCALE, self.mod.BEAM_WIDTH_M)
        self.assertGreaterEqual(self.mod.FLOOR_M * V.RAIL_HEIGHT_SCALE, self.mod.BEAM_TOP_M)

    def test_floor_matches_station_platform(self):
        stops = load_module("monorail_draw_stops", "station", "monorail_stops", "draw_stops.py")
        self.assertAlmostEqual(stops.PLATFORM_Z, self.mod.FLOOR_M * V.RAIL_HEIGHT_SCALE)

    def test_no_special_colors_and_binary_alpha(self):
        for spec, _, _, img in self.each():
            assert_clean(self, img, spec["name"])

    def test_values_match_docs_table_and_translations(self):
        for spec in self.mod.VEHICLES:
            assert_docs_values(self, spec["name"], spec, V.length_units(spec["real_length_m"]))
        assert_translated(self, [spec["name"] for spec in self.mod.VEHICLES])


if __name__ == "__main__":
    unittest.main()
