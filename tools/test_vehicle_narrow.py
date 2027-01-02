"""狭軌の車両の検査（docs/vehicles.md の「狭軌の車両」。#637）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
Pillow と PyYAML が要る（tools/requirements.txt）。表・絵の位置・特別な色は標準軌の線路の車両と同じ検査（test_vehicle_rail.RailChecks）を使う。
"""
import os
import sys
import unittest

import yaml
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_vehicle_rail  # noqa: E402
from test_vehicle_rail import CELL, RailChecks  # noqa: E402
from vehicle_testlib import (  # noqa: E402
    V, VEHICLE_DIR, assert_docs_values, assert_night_lights, assert_translated, docs_names, doc_of, load_module,
)

NARROW_DIR = os.path.join(VEHICLE_DIR, "narrow")


class TestNarrowVehicles(RailChecks):
    """狭軌の車両（小型蒸気機関車・客車・小型ディーゼル機関車と 2 形・気動車と 2 形・混載貨車・石炭の貨車・木材の貨車）。waytype・長さ・幅の上限・連結・docs の表と訳。"""

    waytype = "narrowgauge_track"

    # 荷の行のある車両（石炭・木材の貨車）は、空と荷ごとの絵が違う
    test_loaded_rows_differ_from_empty_and_from_each_other = test_vehicle_rail.TestRailVehicles.test_loaded_rows_differ_from_empty_and_from_each_other

    @classmethod
    def setUpClass(cls):
        cls.mod = load_module("draw_narrow", "vehicle", "narrow", "draw_narrow.py")
        cls.rail = load_module("draw_trains", "vehicle", "rail", "draw_trains.py")

    def each(self):
        for spec in self.mod.VEHICLES:
            d = os.path.join(NARROW_DIR, spec["dir"])
            with open(os.path.join(d, spec["stem"] + ".yaml"), encoding="utf-8", newline="") as f:
                raw = f.read()
            with Image.open(os.path.join(d, spec["stem"] + ".png")) as im:
                img = im.convert("RGBA")
            yield spec, raw, yaml.safe_load(raw), img

    def test_names_match_docs(self):
        self.assertEqual({s["name"] for s in self.mod.VEHICLES}, docs_names("狭軌の車両"))

    def test_tables(self):
        known = {s["name"] for s in self.mod.VEHICLES}
        for spec, raw, table, _ in self.each():
            self.assertEqual(raw, self.mod.yaml_lines(spec), spec["name"])  # yaml は道具が書く物と同じ
            self.check_table(spec, table, known)

    def test_sheets(self):
        for spec, _, _, img in self.each():
            self.check_sheet(spec, img)

    def test_night_lights(self):
        # 前の端は前照灯だけ、後ろの端は尾灯だけ。側窓が光るのは客を乗せる車両だけで、客車に灯りは無い。貨車は光らせない（#963）
        for spec, _, _, img in self.each():
            with self.subTest(spec["name"]):
                self.assertEqual(bool(spec.get("night_lights")), spec["role"] != "wagon")
            if spec.get("night_lights"):   # 無い車両に光る色が混じらないことは test_sheets（assert_clean）が見る
                assert_night_lights(self, img, CELL, spec["height_m"], spec["name"], windows=spec["freight"] == "Passagiere",
                                    lamps=spec["role"] != "coach", low=spec["role"] == "railcar")

    def test_sheet_is_what_the_script_draws(self):
        for spec, _, _, img in self.each():
            if spec.get("blender"):  # 絵は Blender（#760）。箱の絵とは一致しない（tools/test_blender_art.py が見る）
                continue
            self.assertEqual(img.tobytes(), self.mod.draw_sheet(spec).tobytes(), spec["name"])

    def test_smaller_than_the_standard_gauge_counterpart(self):
        # 長さは標準軌の対応する車両の約半分（石炭の貨車だけは別。下）、幅・高さは同じか小さく、描く幅は道床・まくらぎの幅 2.8m に収まる
        std = {s["name"]: s for s in self.rail.VEHICLES}
        pairs = {"pak256_narrow_diesel_loco": "pak256_diesel_loco", "pak256_narrow_railcar": "pak256_railcar",
                 "pak256_narrow_mixed_wagon": "pak256_mixed_wagon", "pak256_narrow_coal_wagon": "pak256_coal_wagon",
                 "pak256_narrow_log_wagon": "pak256_log_wagon",
                 "pak256_narrow_steam_loco": "pak256_steam_loco_1900", "pak256_narrow_passenger_coach": "pak256_passenger_coach",
                 "pak256_narrow_diesel_loco_1970": "pak256_diesel_loco_2", "pak256_narrow_railcar_1980": "pak256_railcar_2"}
        for spec in self.mod.VEHICLES:
            other = std[pairs[spec["name"]]]
            ratio = spec["real_length_m"] / other["real_length_m"]
            # 石炭の貨車は、標準軌の側が短い 2 軸車（8.25m）なので半分にせず、狭軌の混載貨車の長さ（6.6m）にそろえる（#826）
            # 蒸気機関車と客車は、狭軌の組の長さ（6.6m）にそろえる（#1742。標準軌の側が 9.9m の小型機と 20m の客車）
            low, high = {"pak256_narrow_coal_wagon": (0.75, 0.85), "pak256_narrow_steam_loco": (0.6, 0.72),
                         "pak256_narrow_passenger_coach": (0.3, 0.36),
                         "pak256_narrow_railcar_1980": (0.55, 0.62)}.get(spec["name"], (0.45, 0.55))
            self.assertTrue(low <= ratio <= high, f"{spec['name']}: 長さの比 {ratio:.2f}")
            width, height, _, _ = self.mod.dims(spec)
            owidth, oheight, _, _ = self.rail.dims(other)
            self.assertLessEqual(width, owidth, spec["name"])
            self.assertLessEqual(height, oheight, spec["name"])
            self.assertLessEqual(width * V.RAIL_WIDTH_SCALE, 2.8 + 1e-9, f"{spec['name']}: 描く幅がまくらぎの幅を超える")
            self.assertLessEqual(spec["speed"], 60, spec["name"])  # 狭軌の道の上限（infra/narrow/pak256_narrow_rail）

    def test_coupling_and_engines(self):
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        loco, car, wagon = (by_name[n] for n in ("pak256_narrow_diesel_loco", "pak256_narrow_railcar", "pak256_narrow_mixed_wagon"))
        for spec in (loco, car):  # 動力のある車両だけが先頭になれる（連結の指定が無い）
            self.assertNotIn("constraint_prev", spec)
            self.assertEqual(spec["engine_type"], "diesel")  # 架線の要らない種類（狭軌は架線を作らない）
        for name in ("pak256_narrow_diesel_loco_1970", "pak256_narrow_railcar_1980"):
            self.assertNotIn("constraint_prev", by_name[name], name)
            self.assertEqual(by_name[name]["engine_type"], "diesel", name)
        # 客車と貨車は、2 形の機関車の後ろにもつながる（#1804）
        for name in ("pak256_narrow_passenger_coach", "pak256_narrow_mixed_wagon", "pak256_narrow_coal_wagon", "pak256_narrow_log_wagon"):
            self.assertIn("pak256_narrow_diesel_loco_1970", by_name[name]["constraint_prev"], name)
        self.assertNotIn("engine_type", wagon)
        self.assertEqual(by_name["pak256_narrow_steam_loco"]["engine_type"], "steam")
        self.assertEqual((loco["freight"], loco["payload"]), ("None", 0))
        self.assertEqual(self.mod.rows_of(wagon), 3)  # 空の絵と、家具・加工食品の積んだ絵

    def test_coal_and_log_wagons(self):
        # 石炭の貨車と木材の貨車（#826）: 大きさは混載貨車にそろえ、動力は無く、積んだ絵を持つ（石炭は石炭・鉄鉱石・穀物、木材は丸太と板）
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        mixed = by_name["pak256_narrow_mixed_wagon"]
        for name, freight, rows in (("pak256_narrow_coal_wagon", "Kohle", 4), ("pak256_narrow_log_wagon", "Holz", 3)):
            spec = by_name[name]
            self.assertEqual((spec["freight"], self.mod.rows_of(spec), spec["power"]), (freight, rows, 0), name)
            self.assertEqual([spec[k] for k in ("real_length_m", "width_m", "speed")], [mixed[k] for k in ("real_length_m", "width_m", "speed")], name)
            self.assertNotIn("engine_type", spec, name)
            self.assertIn("pak256_narrow_diesel_loco", spec["constraint_prev"], name)
        self.assertEqual(by_name["pak256_narrow_coal_wagon"]["freight_types"], ("Kohle", "Eisenerz", "grain"))
        self.assertEqual(by_name["pak256_narrow_log_wagon"]["freight_types"], ("Holz", "Bretter"))

    def test_values_match_docs_table_and_translations(self):
        for spec in self.mod.VEHICLES:
            assert_docs_values(self, spec["name"], spec, V.length_units(spec["real_length_m"]))
            self.assertEqual(spec["freight"], doc_of(spec["name"])["freight"].strip("`"), spec["name"])
        assert_translated(self, [spec["name"] for spec in self.mod.VEHICLES])


if __name__ == "__main__":
    unittest.main()
