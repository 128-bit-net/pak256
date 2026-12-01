"""船（旅客船・貨物船）の検査（docs/vehicles.md の「船」。#154）。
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
    TOL, V, VEHICLE_DIR, assert_clean, assert_docs_values, assert_translated, doc_of, docs_names, load_module,
)

WATER_DIR = os.path.join(VEHICLE_DIR, "water")


class TestShips(unittest.TestCase):
    """船（旅客船・貨物船。#154）。表・実物比例の length・512 のセル・水路の中心の位置・特別な色・docs の表と訳。"""

    @classmethod
    def setUpClass(cls):
        cls.mod = load_module("draw_ships", "vehicle", "water", "draw_ships.py")

    def each(self):
        for spec in self.mod.VEHICLES:
            d = os.path.join(WATER_DIR, spec["dir"])
            with open(os.path.join(d, spec["stem"] + ".yaml"), encoding="utf-8", newline="") as f:
                raw = f.read().replace("\r\n", "\n")
            img = Image.open(os.path.join(d, spec["stem"] + ".png")).convert("RGBA")
            yield spec, raw, yaml.safe_load(raw), img

    def test_tables(self):
        self.assertEqual({s["name"] for s in self.mod.VEHICLES}, docs_names("船"))
        for spec, raw, table, img in self.each():
            self.assertEqual(raw, self.mod.yaml_lines(spec), spec["name"])
            self.assertEqual(table["waytype"], "water")
            self.assertEqual(table["length"], V.length_units(spec["real_length_m"]))
            self.assertEqual(table["cell_size"], 512)
            rows = 2 if spec.get("freight_image") else 1
            self.assertEqual(img.size, (512 * len(V.DIRECTIONS), 512 * rows))
            for i, d in enumerate(V.DIRECTIONS):
                self.assertEqual(table["emptyimage"][d], f"{spec['stem']}.0.{i},-128,-128")

    def test_cells_at_rule_position(self):
        # 船体（水面の高さの輪郭）の外接枠が、水路の中心の決まりの位置（船首の先が基準点、後ろへ length）と合う
        for spec, _, _, img in self.each():
            length = V.length_units(spec["real_length_m"])
            for i, d in enumerate(V.DIRECTIONS):
                fr = self.mod.Frame(d)
                half = spec["width_m"] / 2
                total = length * V.M_PER_UNIT
                hull = self.mod.outline(0.0, total, half, bow=total * 0.2)
                xs = [fr.P(p, z)[0] / self.mod.SS for p in hull for z in (0.0, spec["hull_z"])]
                box = img.crop((i * 512, 0, (i + 1) * 512, 512)).getchannel("A").getbbox()
                self.assertIsNotNone(box, d)
                self.assertLessEqual(abs(box[0] - min(xs)), TOL, f"{spec['name']} {d} 左: {box} {min(xs)}")
                self.assertLessEqual(abs(box[2] - max(xs)), TOL, f"{spec['name']} {d} 右: {box} {max(xs)}")
                self.assertTrue(box[0] > 0 and box[1] > 0 and box[2] < 512 and box[3] < 512, f"{d}: セルからはみ出す {box}")

    def test_freight(self):
        for spec, _, table, _ in self.each():
            self.assertEqual(table["freight"], doc_of(spec["name"])["freight"].strip("`"), spec["name"])
            # 積んだ絵（freightimage）は、描くスクリプトの表の freight_image の船だけが持つ
            self.assertEqual("freightimage" in table, bool(spec.get("freight_image")), spec["name"])
            # 描くスクリプトの表と一緒に消しても落ちるように、今の貨物船と旅客の船は決めておく
            if spec["name"] == "pak256_cargo_ship":
                self.assertIn("freightimage", table, spec["name"])
            if table["freight"] == "Passagiere":
                self.assertNotIn("freightimage", table, spec["name"])

    def test_no_special_colors_and_binary_alpha(self):
        for spec, _, _, img in self.each():
            assert_clean(self, img, spec["name"])

    def test_values_match_docs_table_and_translations(self):
        for spec in self.mod.VEHICLES:
            assert_docs_values(self, spec["name"], spec, V.length_units(spec["real_length_m"]))
        assert_translated(self, [spec["name"] for spec in self.mod.VEHICLES])


if __name__ == "__main__":
    unittest.main()
