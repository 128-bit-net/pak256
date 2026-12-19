"""路面電車の検査（docs/vehicles.md の「路面電車」。#153）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
Pillow と PyYAML が要る（tools/requirements.txt）。
"""
import json
import os
import sys
import unittest

import yaml
from PIL import Image, ImageChops

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vehicle_testlib import (  # noqa: E402
    TOL, V, VEHICLE_DIR, assert_clean, assert_docs_values, assert_translated, docs_names, load_module,
    screen_size, standards_rows,
)

TRAM_DIR = os.path.join(VEHICLE_DIR, "tram")


class TestTram(unittest.TestCase):
    """路面電車（#153）。表・256 のセル・軌道の中心に描く位置・大きさ・特別な色・文書の表。"""

    @classmethod
    def setUpClass(cls):
        cls.mod = load_module("draw_tram", "vehicle", "tram", "draw_tram.py")
        d = os.path.join(TRAM_DIR, cls.mod.SPEC["dir"])
        with open(os.path.join(d, cls.mod.SPEC["stem"] + ".yaml"), encoding="utf-8", newline="") as f:
            cls.raw = f.read()
        cls.img = Image.open(os.path.join(d, cls.mod.SPEC["stem"] + ".png")).convert("RGBA")

    def test_table(self):
        self.assertEqual(self.raw, self.mod.yaml_lines())
        table = yaml.safe_load(self.raw)
        self.assertEqual((table["length"], table["waytype"], table["freight"]), (7, "tram_track", "Passagiere"))
        self.assertEqual(table["engine_type"], "electric")  # 路面軌道の架線の下を走る
        self.assertNotIn("cell_size", table)
        # 単独か、路面電車どうしの連結だけ
        for key in ("prev", "next"):
            self.assertEqual(table["constraint"][key], {0: "none", 1: "pak256_tram"})
        self.assertEqual(list(table["emptyimage"]), list(V.DIRECTIONS))

    def test_cells_at_rule_position(self):
        self.assertEqual(self.img.size, (256 * len(V.DIRECTIONS), 256))
        for i, d in enumerate(V.DIRECTIONS):
            whole, bogie = self.mod.boxes(d)
            pts = []
            for corners, zs in ((whole, (self.mod.FLOOR_M, self.mod.HEIGHT_M)), (bogie, (0.0,))):
                for (x, y) in corners:
                    for z in zs:
                        pts.append(V.to_screen(x, y, z * V.RAIL_HEIGHT_SCALE))
            ex = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
            box = self.mod.draw_cell(d, collector=False).getchannel("A").getbbox()  # 車体だけ（集電装置は別の検査）
            for g, e, name in zip(box, ex, ("left", "top", "right", "bottom")):
                self.assertLessEqual(abs(g - e), TOL, f"{d} {name}: 絵 {box} 決まり {tuple(round(v, 1) for v in ex)}")

    def test_screen_size(self):
        body = self.mod.draw_sheet(collector=False)
        for got, want, tol, key in zip(screen_size(body, 256), self.mod.TARGET_PX, (5, TOL, TOL), ("長さ", "幅", "高さ")):
            self.assertLessEqual(abs(got - want), tol, f"{key}: {got} 目標 {want}")

    def test_sheet_is_what_the_script_draws(self):
        self.assertEqual(self.img.tobytes(), self.mod.draw_sheet().tobytes())

    def test_wire_height_matches_the_catenary(self):
        # WIRE_PX は自前の路面軌道の架線の高さ（infra/tram/dims.json の catenary.wire_z）を 1m = 5.94px で直した値
        with open(os.path.join(os.path.dirname(VEHICLE_DIR), "..", "infra", "tram", "dims.json"), encoding="utf-8") as f:
            wire_z = json.load(f)["catenary.wire_z"]
        self.assertEqual(self.mod.WIRE_PX, round(wire_z * 5.94))

    def test_collector_reaches_the_wire(self):
        # 集電装置の舟は、どの向きでも架線の高さ（タイルの中心の地面から WIRE_PX）より上の端が届く
        # 車体の奥の端の屋根は架線より画面の上に来ることがあるので、絵全体でなく、集電装置が描き足した画素の上の端を見る
        for d in V.DIRECTIONS:
            diff = ImageChops.difference(self.mod.draw_cell(d), self.mod.draw_cell(d, collector=False))
            top = diff.getbbox(alpha_only=False)[1]
            whole, _ = self.mod.boxes(d)
            cx, cy = (whole[0][0] + whole[2][0]) / 2, (whole[0][1] + whole[2][1]) / 2
            wire_y = V.to_screen(cx, cy)[1] - self.mod.WIRE_PX
            self.assertTrue(wire_y - 8 <= top <= wire_y + TOL, f"{d}: 絵の上端 {top} 架線 {wire_y:.1f}")

    def test_no_special_colors_and_binary_alpha(self):
        assert_clean(self, self.img)

    def test_city_tram(self):
        # 世代 2（#679）。表・シート・集電装置・特別な色・連結・引退
        spec = self.mod.SPEC2
        d = os.path.join(TRAM_DIR, spec["dir"])
        with open(os.path.join(d, spec["stem"] + ".yaml"), encoding="utf-8", newline="") as f:
            raw = f.read()
        self.assertEqual(raw, self.mod.yaml_lines(spec))
        table = yaml.safe_load(raw)
        self.assertEqual((table["length"], table["waytype"], table["engine_type"]), (7, "tram_track", "electric"))
        for key in ("prev", "next"):
            self.assertEqual(table["constraint"][key], {0: "none", 1: "pak256_city_tram"})
        img = Image.open(os.path.join(d, spec["stem"] + ".png")).convert("RGBA")
        self.assertEqual(img.tobytes(), self.mod.draw_sheet(spec=spec).tobytes())
        assert_clean(self, img)
        for dr in V.DIRECTIONS:  # 集電装置の舟が架線に届く
            diff = ImageChops.difference(self.mod.draw_cell(dr, spec=spec), self.mod.draw_cell(dr, collector=False, spec=spec))
            top = diff.getbbox(alpha_only=False)[1]
            whole, _ = self.mod.boxes(dr, spec)
            cx, cy = (whole[0][0] + whole[2][0]) / 2, (whole[0][1] + whole[2][1]) / 2
            wire_y = V.to_screen(cx, cy)[1] - self.mod.WIRE_PX
            self.assertTrue(wire_y - 8 <= top <= wire_y + TOL, f"{dr}: 絵の上端 {top} 架線 {wire_y:.1f}")

    def test_tram_every_year(self):
        # 方針 docs/vehicle-eras.md の 2.3 の 1: 1930〜2040 年のどの年にも路面電車が 1 つ以上買える（#679）
        specs = self.mod.SPECS
        for year in range(1930, 2041):
            self.assertTrue([s["name"] for s in specs if s["intro_year"] <= year < s.get("retire_year", 3000)], f"{year} 年に買える路面電車が無い")
        # tram は後継（pak256_city_tram）の登場年 + 5〜10 年に引退する
        self.assertTrue(5 <= self.mod.SPEC["retire_year"] - self.mod.SPEC2["intro_year"] <= 10)

    def test_docs_and_translations(self):
        spec = self.mod.SPEC
        self.assertEqual({s["name"] for s in self.mod.SPECS}, docs_names("路面電車"))
        for s in self.mod.SPECS:
            assert_docs_values(self, s["name"], s, self.mod.length_of(s))
        assert_translated(self, [s["name"] for s in self.mod.SPECS])
        self.assertEqual(standards_rows()["路面電車"], (self.mod.TARGET_PX, self.mod.length_of()))


if __name__ == "__main__":
    unittest.main()
