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
            if spec.get("blender"):  # Blender で描く 2 形（#726）の絵は Blender の絵。箱の絵とは一致しない（tools/test_blender_art.py が見る）
                continue
            self.assertEqual(img.tobytes(), self.mod.draw_sheet(spec).tobytes(), spec["name"])

    def test_larger_than_the_standard_gauge_counterpart(self):
        # 長さは標準軌の対応する車両の 1.25 倍（>1）、高さは標準軌以上。描く幅は、ホームに触れない半幅 1.95m（3.90m）以内
        # （気動車は標準軌が既にこの上限なので、幅では標準軌を超えない）
        std = {s["name"]: s for s in self.rail.VEHICLES}
        pairs = {"pak256_wide_diesel_loco": "pak256_diesel_loco", "pak256_wide_railcar": "pak256_railcar",
                 "pak256_wide_mixed_wagon": "pak256_mixed_wagon",
                 "pak256_wide_diesel_loco_2": "pak256_diesel_loco_2", "pak256_wide_railcar_2": "pak256_railcar_2",
                 "pak256_wide_passenger_coach": "pak256_passenger_coach_2"}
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
        for spec in (loco, car, by_name["pak256_wide_diesel_loco_2"], by_name["pak256_wide_railcar_2"]):  # 動力のある車両だけが先頭になれる（連結の指定が無い）
            self.assertNotIn("constraint_prev", spec)
            self.assertEqual(spec["engine_type"], "diesel")  # 架線の要らない種類（広軌は架線を作らない）
        self.assertNotIn("engine_type", wagon)
        self.assertEqual(wagon["constraint_prev"], [loco["name"], wagon["name"], "pak256_wide_diesel_loco_2"])  # 表の並びの順（機関車・貨車・機関車 2 形）  # 標準軌・狭軌の車両の名前は入らない
        self.assertEqual((loco["freight"], loco["payload"]), ("None", 0))
        self.assertEqual(self.mod.rows_of(wagon), 2)  # 空の絵と積んだ絵

    def test_generation_2_is_the_standard_gauge_pair_scaled_by_the_length_ratio(self):
        # 広軌の 2 形（#726）: 標準軌の 2 形の出力・積載・重さ・費用を長さ比 1.25 で拡げた値（速さ・gear・登場年は同じ）。
        # 気動車 2 形の runningcost だけ、収支のレンジ（docs/records/2026-12-19_wide-gen2.md）で 0.5 倍（手本の 263 × 1.25 × 0.5。標準軌の 2 形の値は #751 で 132）。
        std = {s["name"]: s for s in self.rail.VEHICLES}
        wide = {s["name"]: s for s in self.mod.VEHICLES}
        for new, old in (("pak256_wide_diesel_loco_2", "pak256_diesel_loco_2"), ("pak256_wide_railcar_2", "pak256_railcar_2")):
            w, s = wide[new], std[old]
            self.assertEqual((w["speed"], w["gear"], w["intro_year"]), (s["speed"], s["gear"], s["intro_year"]), new)
            for key in ("payload", "power", "weight", "cost"):
                self.assertEqual(w[key], round(s[key] * 1.25, -3) if key == "cost" else round(s[key] * 1.25), f"{new} {key}")
            self.assertEqual((w["engine_type"], w["freight"], w["sound"], w.get("smoke")), (s["engine_type"], s["freight"], s["sound"], s.get("smoke")), new)
            self.assertNotIn("constraint_prev", w)  # 先頭になれる
            self.assertTrue(w.get("blender"), new)
        self.assertAlmostEqual(wide["pak256_wide_diesel_loco_2"]["runningcost"], std["pak256_diesel_loco_2"]["runningcost"] * 1.25, delta=1)
        self.assertEqual(wide["pak256_wide_railcar_2"]["runningcost"], 165)
        # 色は標準軌の 2 形と同じ朱と淡い灰
        for new, old in (("pak256_wide_diesel_loco_2", "pak256_diesel_loco_2"), ("pak256_wide_railcar_2", "pak256_railcar_2")):
            self.assertEqual((wide[new]["body"], wide[new]["band"]), (std[old]["body"], std[old]["band"]), new)
        # 広軌の客車（#733）: 標準軌の客車 2 形の積載・費用・運行費を長さ比 1.25 で拡げた値（重さは 34 × 1.25 = 42.5 を 43 に切り上げ）。速さ・gear・登場年・色は同じ
        c, o = wide["pak256_wide_passenger_coach"], std["pak256_passenger_coach_2"]
        self.assertEqual((c["payload"], c["power"], c["weight"], c["cost"], c["runningcost"]), (125, 0, 43, 9328000, 90))
        self.assertEqual((c["speed"], c["gear"], c["intro_year"], c["body"], c["band"]), (o["speed"], o["gear"], o["intro_year"], o["body"], o["band"]))
        self.assertEqual((c["payload"], c["runningcost"]), (round(o["payload"] * 1.25), round(o["runningcost"] * 1.25)))
        self.assertEqual(c["constraint_prev"], ["pak256_wide_diesel_loco", "pak256_wide_diesel_loco_2", "pak256_wide_passenger_coach"])  # 気動車・標準軌の車両は入らない
        # 世代 1 は後継の登場年 + 8 で引退（標準軌と同じ）。気動車 2 形の引退年は下
        self.assertEqual(wide["pak256_wide_railcar"]["retire_year"], wide["pak256_wide_railcar_2"]["intro_year"] + 8)
        self.assertEqual(wide["pak256_wide_diesel_loco"]["retire_year"], wide["pak256_wide_diesel_loco_2"]["intro_year"] + 8)
        # （retire_year の年は、引退年の 12 月まで数える L* では含み、買える年の検査では含まない）
        # 気動車 2 形は 1985 年に引退（現役の間の最大 L* 95%。1988 年に 100% 超の前。#733）。機関車 2 形と客車は引退年なし
        self.assertEqual(wide["pak256_wide_railcar_2"]["retire_year"], 1985)
        for name in ("pak256_wide_diesel_loco_2", "pak256_wide_passenger_coach"):
            self.assertNotIn("retire_year", wide[name])
        # 貨車は 2 形の機関車にもつながる
        self.assertEqual(wide["pak256_wide_mixed_wagon"]["constraint_prev"],
                         ["pak256_wide_diesel_loco", "pak256_wide_mixed_wagon", "pak256_wide_diesel_loco_2"])

    def test_a_wide_passenger_car_can_be_bought_in_every_year(self):
        # 1930〜2040 年のどの年にも買える広軌の旅客の自走車（登場 ≦ 年 < 引退。引退年が無ければ 2040 年まで）がある（#726）
        # 自走する旅客車（気動車）か、機関車 + 客車（#733。1985 年に気動車 2 形が引退した後は機関車 2 形 + 客車）で客を運べる
        by = {s["name"]: s for s in self.mod.VEHICLES}
        alive = lambda s, y: s["intro_year"] <= y < s.get("retire_year", 3000)
        cars = [s for s in self.mod.VEHICLES if s["freight"] == "Passagiere" and s["power"] > 0]
        coach = by["pak256_wide_passenger_coach"]
        for year in range(1930, 2041):
            railcar = [s["name"] for s in cars if alive(s, year)]
            hauled = [loco for loco in coach["constraint_prev"] if loco in by and by[loco]["power"] > 0 and alive(by[loco], year)] if alive(coach, year) else []
            self.assertTrue(railcar or hauled, f"{year} 年に買える広軌の旅客車が無い")
        self.assertTrue(all(alive(by["pak256_wide_diesel_loco_2"], y) and alive(coach, y) for y in range(1985, 2041)))  # 1985 年以降は機関車 2 形 + 客車

    def test_values_match_docs_table_and_translations(self):
        for spec in self.mod.VEHICLES:
            assert_docs_values(self, spec["name"], spec, V.length_units(spec["real_length_m"]))
            self.assertEqual(spec["freight"], doc_of(spec["name"])["freight"].strip("`"), spec["name"])
        assert_translated(self, [spec["name"] for spec in self.mod.VEHICLES])


if __name__ == "__main__":
    unittest.main()
