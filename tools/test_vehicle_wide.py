"""広軌の車両の検査（docs/vehicles.md の「広軌の車両」。#658）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
Pillow と PyYAML が要る（tools/requirements.txt）。表・絵の位置・特別な色は標準軌の線路の車両と同じ検査（test_vehicle_rail.RailChecks）を使う。
"""
import os
import sys
import unittest

import yaml
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_vehicle_rail import RailChecks  # noqa: E402
from vehicle_testlib import (  # noqa: E402
    V, VEHICLE_DIR, assert_docs_values, assert_translated, docs_names, doc_of, load_module,
)

WIDE_DIR = os.path.join(VEHICLE_DIR, "wide")


class TestWideVehicles(RailChecks):
    """広軌の車両（ディーゼル機関車・気動車・混載貨車）。waytype・長さ・幅の上限・連結・docs の表と訳。"""

    waytype = "maglev_track"

    @classmethod
    def setUpClass(cls):
        cls.mod = load_module("draw_wide", "vehicle", "wide", "draw_wide.py")
        cls.rail = load_module("draw_trains", "vehicle", "rail", "draw_trains.py")

    def each(self):
        for spec in self.mod.VEHICLES:
            d = os.path.join(WIDE_DIR, spec["dir"])
            with open(os.path.join(d, spec["stem"] + ".yaml"), encoding="utf-8", newline="") as f:
                raw = f.read()
            with Image.open(os.path.join(d, spec["stem"] + ".png")) as im:
                img = im.convert("RGBA")
            yield spec, raw, yaml.safe_load(raw), img

    def test_names_match_docs(self):
        self.assertEqual({s["name"] for s in self.mod.VEHICLES}, docs_names("広軌の車両"))

    def test_tables(self):
        known = {s["name"] for s in self.mod.VEHICLES}
        for spec, raw, table, _ in self.each():
            self.assertEqual(raw, self.mod.yaml_lines(spec), spec["name"])  # yaml は道具が書く物と同じ
            self.check_table(spec, table, known)

    def test_sheets(self):
        for spec, _, _, img in self.each():
            self.check_sheet(spec, img)

    def test_sheet_is_what_the_script_draws(self):
        for spec, _, _, img in self.each():
            self.assertEqual(img.tobytes(), self.mod.draw_sheet(spec).tobytes(), spec["name"])

    def test_larger_than_the_standard_gauge_counterpart(self):
        # 長さは標準軌の対応する車両の 1.25 倍（>1）、高さは標準軌以上。描く幅は、ホームに触れない半幅 1.95m（3.90m）以内
        # （気動車は標準軌が既にこの上限なので、幅では標準軌を超えない）
        std = {s["name"]: s for s in self.rail.VEHICLES}
        pairs = {"pak256_wide_diesel_loco": "pak256_diesel_loco", "pak256_wide_railcar": "pak256_railcar",
                 "pak256_wide_mixed_wagon": "pak256_mixed_wagon"}
        for spec in self.mod.VEHICLES:
            other = std[pairs[spec["name"]]]
            ratio = spec["real_length_m"] / other["real_length_m"]
            self.assertTrue(1.2 <= ratio <= 1.3, f"{spec['name']}: 長さの比 {ratio:.2f}")
            width, height, _, _ = self.mod.dims(spec)
            owidth, oheight, _, _ = self.rail.dims(other)
            self.assertGreaterEqual(height, oheight, spec["name"])
            self.assertGreaterEqual(width, owidth * 0.99, spec["name"])
            self.assertLessEqual(width * V.RAIL_WIDTH_SCALE, 2 * self.mod.MAX_HALF_WIDTH_M + 1e-9, f"{spec['name']}: 描く幅がホームに触れる")
            self.assertLessEqual(spec["speed"], 160, spec["name"])  # 広軌の道の上限（infra/wide/pak256_wide_rail）

    def test_coupling_and_engines(self):
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        loco, car, wagon = (by_name[n] for n in ("pak256_wide_diesel_loco", "pak256_wide_railcar", "pak256_wide_mixed_wagon"))
        self.assertEqual(car["runningcost"], 125)  # 手本の 208 の 0.6 倍（収支のレンジ。#722）
        for spec in (loco, car):  # 動力のある車両だけが先頭になれる（連結の指定が無い）
            self.assertNotIn("constraint_prev", spec)
            self.assertEqual(spec["engine_type"], "diesel")  # 架線の要らない種類（広軌は架線を作らない）
        self.assertNotIn("engine_type", wagon)
        self.assertEqual(wagon["constraint_prev"], [loco["name"], wagon["name"]])  # 標準軌・狭軌の車両の名前は入らない
        self.assertEqual((loco["freight"], loco["payload"]), ("None", 0))
        self.assertEqual(self.mod.rows_of(wagon), 2)  # 空の絵と積んだ絵

    def test_values_match_docs_table_and_translations(self):
        for spec in self.mod.VEHICLES:
            assert_docs_values(self, spec["name"], spec, V.length_units(spec["real_length_m"]))
            self.assertEqual(spec["freight"], doc_of(spec["name"])["freight"].strip("`"), spec["name"])
        assert_translated(self, [spec["name"] for spec in self.mod.VEHICLES])


if __name__ == "__main__":
    unittest.main()
