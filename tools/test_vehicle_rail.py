"""線路の車両の検査（気動車・付随車。docs/vehicles.md の「線路の車両」。#46）。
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
    screen_size, standards_rows,
)

RAIL_DIR = os.path.join(VEHICLE_DIR, "rail")


class TestRailVehicles(unittest.TestCase):
    """線路の車両（気動車・付随車。#46）。表・512 のセル・線路の中心に描く位置・特別な色・docs の表。"""

    @classmethod
    def setUpClass(cls):
        cls.mod = load_module("draw_trains", "vehicle", "rail", "draw_trains.py")

    def each(self):
        for spec in self.mod.VEHICLES:
            d = os.path.join(RAIL_DIR, spec["dir"])
            with open(os.path.join(d, spec["stem"] + ".yaml"), encoding="utf-8", newline="") as f:
                raw = f.read()
            img = Image.open(os.path.join(d, spec["stem"] + ".png")).convert("RGBA")
            yield spec, raw, yaml.safe_load(raw), img

    def test_centered_footprint_has_no_lane_offset(self):
        # 線路の車両は車線のずれを付けない（本体は左側通行のずれを道路の車両にしか足さない）
        for d in V.DIRECTIONS:
            pts = V.footprint(d, 12, 2.8, 0, centered=True)
            mx = sum(p[0] for p in pts) / 4
            my = sum(p[1] for p in pts) / 4
            hx, hy = V.HEADING[d]
            # 中心は基準点から後ろへ length / 2 の所（横のずれが無い）
            self.assertAlmostEqual(mx, -hx * 6 / V.UNITS_PER_TILE, 6, d)
            self.assertAlmostEqual(my, -hy * 6 / V.UNITS_PER_TILE, 6, d)

    def test_tables(self):
        self.assertEqual({s["name"] for s in self.mod.VEHICLES}, docs_names("線路の車両"))
        for spec, raw, table, _ in self.each():
            self.assertEqual(raw, self.mod.yaml_lines(spec), spec["name"])  # yaml は道具が書く物と同じ
            self.assertEqual(table["length"], V.length_units(spec["real_length_m"]))
            self.assertEqual(table["length"], 12)  # 20m
            self.assertEqual(table["waytype"], "track")
            self.assertEqual(table["freight"], "Passagiere")
            self.assertEqual(table["cell_size"], 512)
            self.assertEqual(list(table["emptyimage"]), list(V.DIRECTIONS))
            for i, d in enumerate(V.DIRECTIONS):
                self.assertEqual(table["emptyimage"][d], f"{spec['stem']}.0.{i},-128,-128")
            self.assertEqual(table.get("engine_type") == "diesel", spec["powered"])
            self.assertEqual(table["power"] > 0, spec["powered"])

    def test_cells_at_rule_position(self):
        for spec, _, _, img in self.each():
            self.assertEqual(img.size, (512 * len(V.DIRECTIONS), 512))
            length = V.length_units(spec["real_length_m"])
            for i, d in enumerate(V.DIRECTIONS):
                kw, kh = V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE
                whole = V.footprint(d, length, self.mod.WIDTH_M * kw, V.FRONT_UNITS, centered=True)
                bogie = V.footprint(d, length - 3, self.mod.BOGIE_WIDTH_M * kw, V.FRONT_UNITS - 1.5, centered=True)
                pts = []
                # 車体（床 〜 屋根）と、その下の台車（地面 〜 床。車体より狭い）
                for corners, zs in ((whole, (self.mod.FLOOR_M, self.mod.HEIGHT_M)), (bogie, (0.0,))):
                    for (x, y) in corners:
                        for z in zs:
                            sx, sy = V.to_screen(x, y, z * kh)
                            pts.append((sx + self.mod.PAD, sy + self.mod.PAD + V.RAIL_WHEEL_DROP_PX))
                ex = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
                box = img.crop((i * 512, 0, (i + 1) * 512, 512)).getchannel("A").getbbox()
                self.assertIsNotNone(box, d)
                for g, e, name in zip(box, ex, ("left", "top", "right", "bottom")):
                    self.assertLessEqual(abs(g - e), TOL, f"{spec['name']} {d} {name}: 絵 {box} 決まり {tuple(round(v, 1) for v in ex)}")

    def test_no_special_colors_and_binary_alpha(self):
        for spec, _, _, img in self.each():
            assert_clean(self, img, spec["name"])

    def test_screen_size_is_twice_the_reference(self):
        # pak128.Japan の手本の 2 倍（長さは実物の換算のままで ±5px、幅・高さは ±2px）
        # 目標 px と length は docs/standards.md の 4 章「大きさ」の表と同じ
        self.assertEqual(standards_rows()["気動車・付随車"], (self.mod.TARGET_PX, 12))
        for spec, _, _, img in self.each():
            for got, want, tol, key in zip(screen_size(img, 512), self.mod.TARGET_PX, (5, TOL, TOL), ("長さ", "幅", "高さ")):
                self.assertLessEqual(abs(got - want), tol, f"{spec['name']} {key}: {got} 目標 {want}")

    def test_values_match_docs_table_and_translations(self):
        for spec in self.mod.VEHICLES:
            assert_docs_values(self, spec["name"], spec, V.length_units(spec["real_length_m"]))
        assert_translated(self, [spec["name"] for spec in self.mod.VEHICLES])


if __name__ == "__main__":
    unittest.main()
