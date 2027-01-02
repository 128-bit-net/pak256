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
import test_vehicle_rail  # noqa: E402
from test_vehicle_rail import CELL, RailChecks  # noqa: E402
from vehicle_testlib import (  # noqa: E402
    V, VEHICLE_DIR, assert_docs_values, assert_night_lights, assert_translated, docs_names, doc_of, load_module,
)

WIDE_DIR = os.path.join(VEHICLE_DIR, "wide")


# 標準軌に対応する車両が無い物（#1771 の 1980 年より後の 5 両）
MODERN = ("pak256_wide_hopper_wagon", "pak256_wide_double_stack_wagon", "pak256_wide_diesel_loco_1995", "pak256_wide_double_deck_coach", "pak256_wide_hydrogen_loco")

class TestWideVehicles(RailChecks):
    """広軌の車両（ディーゼル機関車・気動車・貨車）。waytype・長さ・幅の上限・連結・docs の表と訳。"""

    waytype = "maglev_track"

    # 混載貨車の荷の行は、空と荷ごとの絵が違う（#1607）
    test_loaded_rows_differ_from_empty_and_from_each_other = test_vehicle_rail.TestRailVehicles.test_loaded_rows_differ_from_empty_and_from_each_other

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
            if spec.get("blender"):  # Blender で描く物の絵は Blender の絵。箱の絵とは一致しない（tools/test_blender_art.py が見る）
                continue
            self.assertEqual(img.tobytes(), self.mod.draw_sheet(spec).tobytes(), spec["name"])

    def test_larger_than_the_standard_gauge_counterpart(self):
        # 長さは標準軌の対応する車両の 1.25 倍（>1）、高さは標準軌以上。描く幅は、ホームに触れない半幅 1.95m（3.90m）以内
        # （気動車は標準軌が既にこの上限なので、幅では標準軌を超えない）
        std = {s["name"]: s for s in self.rail.VEHICLES}
        pairs = {"pak256_wide_diesel_loco": "pak256_diesel_loco", "pak256_wide_railcar": "pak256_railcar",
                 "pak256_wide_mixed_wagon": "pak256_mixed_wagon",
                 "pak256_wide_coal_wagon": "pak256_coal_wagon", "pak256_wide_log_wagon": "pak256_log_wagon",
                 "pak256_wide_oil_wagon": "pak256_oil_wagon", "pak256_wide_steel_wagon": "pak256_steel_wagon",
                 "pak256_wide_diesel_loco_2": "pak256_diesel_loco_2", "pak256_wide_railcar_2": "pak256_railcar_2",
                 "pak256_wide_passenger_coach": "pak256_passenger_coach_2",
                 "pak256_wide_steam_loco_1900": "pak256_steam_loco_1900", "pak256_wide_wooden_coach": "pak256_passenger_coach"}
        # 1980 年より後の 5 両（#1771）は、標準軌に対応する車両が無いので比べない（下の test_modern_vehicles が見る）
        for spec in (s for s in self.mod.VEHICLES if s["name"] not in MODERN):
            other = std[pairs[spec["name"]]]
            ratio = spec["real_length_m"] / other["real_length_m"]
            self.assertTrue(1.2 <= ratio <= 1.3, f"{spec['name']}: 長さの比 {ratio:.2f}")
            width, height, _, _ = self.mod.dims(spec)
            owidth, oheight, _, _ = self.rail.dims(other)
            self.assertGreaterEqual(height, oheight, spec["name"])
            self.assertGreaterEqual(width, owidth * 0.99, spec["name"])
            self.assertLessEqual(width * V.RAIL_WIDTH_SCALE, 2 * self.mod.MAX_HALF_WIDTH_M + 1e-9, f"{spec['name']}: 描く幅がホームに触れる")
            self.assertLessEqual(spec["speed"], 120, spec["name"])  # 広軌の道の上限（infra/wide/pak256_wide_rail。#811 で 160 から下げた）

    def test_modern_vehicles(self):
        # 1980 年より後の 5 両（#1771）: 描く幅はホームに触れない上限以内、高さは架線のトロリ線（レールから描いて 6.0m）以下、速さは道の上限以下
        for spec in (s for s in self.mod.VEHICLES if s["name"] in MODERN):
            width, height, _, _ = self.mod.dims(spec)
            self.assertLessEqual(width * V.RAIL_WIDTH_SCALE, 2 * self.mod.MAX_HALF_WIDTH_M + 1e-9, spec["name"])
            self.assertLessEqual(spec["height_m"] * V.RAIL_HEIGHT_SCALE, 6.0 + 1e-9, f"{spec['name']}: 架線を突き抜ける")
            self.assertLessEqual(spec["speed"], 120, spec["name"])
        # 引退する前の世代の荷は、後継が全部運べる（荷の種類は同じ組）
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        for old, new in (("coal_wagon", "hopper_wagon"), ("mixed_wagon", "double_stack_wagon")):
            o, n = by_name[f"pak256_wide_{old}"], by_name[f"pak256_wide_{new}"]
            self.assertEqual((o["freight"], o["freight_types"]), (n["freight"], n["freight_types"]), new)

    def test_coupling_and_engines(self):
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        loco, car, wagon = (by_name[n] for n in ("pak256_wide_diesel_loco", "pak256_wide_railcar", "pak256_wide_mixed_wagon"))
        self.assertEqual(car["runningcost"], 125)  # 手本の 208 の 0.6 倍（収支のレンジ。#722）
        for spec in (loco, car, by_name["pak256_wide_diesel_loco_2"], by_name["pak256_wide_railcar_2"]):  # 動力のある車両だけが先頭になれる（連結の指定が無い）
            self.assertNotIn("constraint_prev", spec)
            self.assertEqual(spec["engine_type"], "diesel")  # 架線の要らない種類（広軌は架線を作らない）
        self.assertNotIn("engine_type", wagon)
        self.assertEqual((loco["freight"], loco["payload"]), ("None", 0))
        self.assertEqual(self.mod.rows_of(wagon), 3)  # 空の絵と、家具・加工食品の積んだ絵

    def test_generation_2_is_the_standard_gauge_pair_scaled_by_the_length_ratio(self):
        # 広軌の 2 形（#726）: 標準軌の 2 形の出力・積載・重さ・費用を長さ比 1.25 で拡げた値（速さ・gear・登場年は同じ）。
        # 気動車 2 形の runningcost だけ、収支のレンジ（docs/records/2026-12-19_wide-gen2.md）で 0.5 倍（手本の 263 × 1.25 × 0.5。標準軌の 2 形の値は #751 で 132）。
        std = {s["name"]: s for s in self.rail.VEHICLES}
        wide = {s["name"]: s for s in self.mod.VEHICLES}
        for new, old in (("pak256_wide_diesel_loco_2", "pak256_diesel_loco_2"), ("pak256_wide_railcar_2", "pak256_railcar_2")):
            w, s = wide[new], std[old]
            self.assertEqual((w["speed"], w["gear"], w["intro_year"]), (s["speed"], s["gear"], s["intro_year"]), new)
            for key in ("payload", "power", "weight", "cost"):
                # 定員と購入費は、#811 で標準軌の長さ比 1.25 の拡大にさらに 1.2 倍・1.44 倍（定員 +20%、定員あたり +20%）を掛けた
                carries = s["payload"] > 0  # 機関車の値は変えていない
                want = {"cost": round(round(s[key] * 1.25, -3) * (1.44 if carries else 1)), "payload": round(round(s[key] * 1.25) * 1.2)}.get(key, round(s[key] * 1.25))
                self.assertEqual(w[key], want, f"{new} {key}")
            self.assertEqual((w["engine_type"], w["freight"], w["sound"], w.get("smoke")), (s["engine_type"], s["freight"], s["sound"], s.get("smoke")), new)
            self.assertNotIn("constraint_prev", w)  # 先頭になれる
            self.assertTrue(w.get("blender"), new)
        self.assertAlmostEqual(wide["pak256_wide_diesel_loco_2"]["runningcost"], std["pak256_diesel_loco_2"]["runningcost"] * 1.25, delta=1)
        self.assertEqual(wide["pak256_wide_railcar_2"]["runningcost"], 165)
        # 1900 年の貨車 4 両（#1771）: 標準軌の同じ荷の貨車の長さ比 1.25（定員 ×1.2・購入費 ×1.44。速さ・gear・登場年は同じ）
        for name in ("coal", "log", "oil", "steel"):
            w, o = wide[f"pak256_wide_{name}_wagon"], std[f"pak256_{name}_wagon"]
            self.assertEqual((w["speed"], w["gear"], w["intro_year"]), (o["speed"], o["gear"], o["intro_year"]), name)
            self.assertEqual(w["payload"], round(round(o["payload"] * 1.25) * 1.2), name)
            self.assertAlmostEqual(w["weight"], o["weight"] * 1.25, delta=1, msg=name)
            self.assertEqual(w["cost"], round(o["cost"] * 1.25 * 1.44), name)
            self.assertAlmostEqual(w["runningcost"], o["runningcost"] * 1.25, delta=1, msg=name)
        # 引退年は後継の登場年 + 8（石炭は大型ホッパ 1980。木材・原油・鋼材は後継が無い）
        self.assertEqual(wide["pak256_wide_coal_wagon"]["retire_year"], wide["pak256_wide_hopper_wagon"]["intro_year"] + 8)
        for name in ("log", "oil", "steel"):
            self.assertNotIn("retire_year", wide[f"pak256_wide_{name}_wagon"])
        # 色は標準軌の 2 形と同じ朱と淡い灰
        for new, old in (("pak256_wide_diesel_loco_2", "pak256_diesel_loco_2"), ("pak256_wide_railcar_2", "pak256_railcar_2")):
            self.assertEqual((wide[new]["body"], wide[new]["band"]), (std[old]["body"], std[old]["band"]), new)
        # 広軌の客車（#733）: 標準軌の客車 2 形の積載・費用・運行費を長さ比 1.25 で拡げた値（重さは 34 × 1.25 = 42.5 を 43 に切り上げ）。速さ・gear・登場年・色は同じ
        c, o = wide["pak256_wide_passenger_coach"], std["pak256_passenger_coach_2"]
        self.assertEqual((c["payload"], c["power"], c["weight"], c["cost"], c["runningcost"]), (150, 0, 43, 13432320, 90))  # #811: 定員 1.2 倍・購入費 1.44 倍
        self.assertEqual((c["speed"], c["gear"], c["intro_year"], c["body"], c["band"]), (min(o["speed"], 120), o["gear"], o["intro_year"], o["body"], o["band"]))  # 広軌の最高速は 120km/h（#811）
        self.assertEqual((c["payload"], c["runningcost"]), (round(round(o["payload"] * 1.25) * 1.2), round(o["runningcost"] * 1.25)))  # 定員は #811 でさらに 1.2 倍
        # 世代 1 は後継の登場年 + 8 で引退（標準軌と同じ）。気動車 2 形の引退年は下
        self.assertEqual(wide["pak256_wide_railcar"]["retire_year"], wide["pak256_wide_railcar_2"]["intro_year"] + 8)
        self.assertEqual(wide["pak256_wide_diesel_loco"]["retire_year"], wide["pak256_wide_diesel_loco_2"]["intro_year"] + 8)
        # （retire_year の年は、引退年の 12 月まで数える L* では含み、買える年の検査では含まない）
        # 気動車 2 形は 1985 年に引退（現役の間の最大 L* 95%。1988 年に 100% 超の前。#733）
        self.assertEqual(wide["pak256_wide_railcar_2"]["retire_year"], 1985)
        # 機関車 2 形・客車・混載貨車は、後継（#1771）の登場年 + 8 で引退
        for old, new in (("diesel_loco_2", "diesel_loco_1995"), ("passenger_coach", "double_deck_coach"), ("mixed_wagon", "double_stack_wagon"), ("diesel_loco_1995", "hydrogen_loco")):
            self.assertEqual(wide[f"pak256_wide_{old}"]["retire_year"], wide[f"pak256_wide_{new}"]["intro_year"] + 8, old)
    def test_values_match_docs_table_and_translations(self):
        for spec in self.mod.VEHICLES:
            assert_docs_values(self, spec["name"], spec, V.length_units(spec["real_length_m"]))
            self.assertEqual(spec["freight"], doc_of(spec["name"])["freight"].strip("`"), spec["name"])
        assert_translated(self, [spec["name"] for spec in self.mod.VEHICLES])


if __name__ == "__main__":
    unittest.main()
