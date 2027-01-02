"""跨座式モノレールの車両の検査（docs/vehicles.md の「モノレールの車両」。#156）。絵は Blender で描くので（#764）、コミットした PNG を決まりと比べる。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
Pillow と PyYAML が要る（tools/requirements.txt）。
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

import yaml
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vehicle_art  # noqa: E402
from vehicle_testlib import (  # noqa: E402
    NIGHT_LIGHTS, PLAYER1, TOL, V, VEHICLE_DIR, assert_clean, assert_docs_values, assert_even_windows, assert_night_lights, assert_translated, docs_names, load_module,
)

MONORAIL_DIR = os.path.join(VEHICLE_DIR, "monorail")
# 端を丸い鼻にした車両（1960 年）と前の上を斜めに倒した車両（1985 年）・丸いガラスの無人運転（2015 年）は、外接枠が決まりの箱より内側になる（#1808）。内側へのずれの上限（px。左・上・右・下）。外へは TOL まで
ROUNDED_PX = {"pak256_monorail_emu_1960": (6, 8, 6, 4), "pak256_monorail_emu_1985": (2, 6, 2, 2),
              "pak256_monorail_emu_2015": (5, 6, 5, 3)}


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

    def passengers(self):
        """旅客の車両だけ（裾・切り欠き・窓の決まりの対象。貨物の車両の形は test_monorail_freight.py が見る）。"""
        got = [e for e in self.each() if e[0]["freight"] == "Passagiere"]
        self.assertTrue(got)
        return got

    def test_tables(self):
        self.assertEqual({s["name"] for s in self.mod.VEHICLES}, docs_names("モノレールの車両"))
        for spec, raw, table, img in self.each():
            self.assertEqual(raw.replace("\r\n", "\n"), self.mod.yaml_lines(spec), spec["name"])
            self.assertEqual(table["waytype"], "monorail_track")
            self.assertEqual(table["freight"], spec["freight"])
            self.assertEqual(table["length"], V.length_units(spec["real_length_m"]))
            self.assertNotEqual(table.get("engine_type"), "electric")  # 電化しなくても走る
            self.assertEqual(list(table["emptyimage"]), list(V.DIRECTIONS))
            rows = len(vehicle_art.freight_rows(spec))
            self.assertEqual("freightimage" in table, rows > 1, spec["name"])
            self.assertEqual(img.size, (V.CELL * len(V.DIRECTIONS), V.CELL * rows))

    def test_freight_constraint(self):
        # 貨車は動力車か貨車の後ろにだけつながる。動力車には指定が無い
        tables = {spec["name"]: table for spec, _, table, _ in self.each()}
        motor = "pak256_monorail_cargo_motor"
        motor2 = "pak256_monorail_cargo_motor_1985"
        wagons = ["pak256_monorail_container_wagon", "pak256_monorail_coal_wagon", "pak256_monorail_oil_wagon"]
        for wagon in wagons:
            self.assertEqual(tables[wagon]["constraint"], {"prev": dict(enumerate([motor, motor2, *wagons]))}, wagon)
        self.assertNotIn("constraint", tables[motor])
        self.assertNotIn("constraint", tables[motor2])

    def test_cells_at_rule_position(self):
        for spec, _, _, img in self.passengers():
            for i, d in enumerate(V.DIRECTIONS):
                whole = V.footprint(d, V.length_units(spec["real_length_m"]), self.mod.WIDTH_M * V.RAIL_WIDTH_SCALE,
                                    V.FRONT_UNITS, centered=True)
                pts = [V.to_screen(x, y, z * V.RAIL_HEIGHT_SCALE) for x, y in whole for z in (0.0, self.mod.HEIGHT_M)]
                ex = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
                self.assertTrue(0 <= ex[0] and ex[2] <= V.CELL and 0 <= ex[1] and ex[3] <= V.CELL, f"{d}: セルに収まらない {ex}")
                box = img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL)).getchannel("A").getbbox()
                self.assertIsNotNone(box, d)
                limits = ROUNDED_PX.get(spec["name"], (TOL,) * 4)
                for g, e, name, inward, limit in zip(box, ex, ("left", "top", "right", "bottom"), (1, 1, -1, -1), limits):
                    msg = f"{spec['name']} {d} {name}: 絵 {box} 決まり {ex}"
                    off = (g - e) * inward   # 正 = 内側
                    self.assertGreaterEqual(off, -TOL, msg)
                    self.assertLessEqual(off, limit, msg)

    def test_beam_notch_is_open(self):
        # 端の面が画面の手前を向く 4 方向では、裾の下の中央（桁の通る所）が透明。その左右の裾は塗ってある
        for spec, _, _, img in self.passengers():
            for d in ("s", "w", "n", "e"):
                i = V.DIRECTIONS.index(d)
                length = V.length_units(spec["real_length_m"])
                whole = V.footprint(d, length, self.mod.WIDTH_M * V.RAIL_WIDTH_SCALE, V.FRONT_UNITS, centered=True)
                # 手前の端の辺（前の辺か後ろの辺で、画面の下にある方）
                a, b = max(((whole[0], whole[1]), (whole[2], whole[3])), key=lambda e: V.to_screen(*e[0])[1] + V.to_screen(*e[1])[1])
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                x, y = V.to_screen(mid[0], mid[1], 0.7 * V.RAIL_HEIGHT_SCALE)
                self.assertEqual(img.getpixel((i * V.CELL + round(x), round(y)))[3], 0, f"{d}: 切り欠きが塞がっている")

    def test_far_skirt_is_not_drawn(self):
        # 桁の向こう側（奥）の裾は描かない（#806）。画面の下にある端の面で、辺の両端の足を見る:
        # 斜め 45° の 4 方向では、画面の上にある端（奥）の足が透明で、下にある端（手前）の足は塗ってある。
        # 端が正面を向く se・nw は左右の足が同じ奥行きで並ぶので、両方塗ってある
        for spec, _, _, img in self.passengers():
            length = V.length_units(spec["real_length_m"])
            for d in ("s", "w", "n", "e", "se", "nw"):
                i = V.DIRECTIONS.index(d)
                whole = V.footprint(d, length, self.mod.WIDTH_M * V.RAIL_WIDTH_SCALE, V.FRONT_UNITS, centered=True)
                a, b = max(((whole[0], whole[1]), (whole[2], whole[3])), key=lambda e: V.to_screen(*e[0])[1] + V.to_screen(*e[1])[1])
                feet = []  # (画面の y, 不透明か)
                for t in (0.08, 0.92):  # 辺の端から 8% の所 = 足の中
                    x, y = V.to_screen(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0.7 * V.RAIL_HEIGHT_SCALE)
                    feet.append((y, img.getpixel((i * V.CELL + round(x), round(y)))[3] > 0))
                far, near = sorted(feet)
                self.assertTrue(near[1], f"{d}: 手前の足が無い")
                if d in ("se", "nw"):
                    self.assertTrue(far[1], f"{d}: 両方の足を残す向きで、片方が消えている")
                else:
                    self.assertFalse(far[1], f"{d}: 奥の足が描かれている")

    def test_table_script_writes_the_table(self):
        with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(io.StringIO()), \
                mock.patch.object(sys, "argv", ["draw", "--out", out, "--only", "pak256_monorail"]):
            self.mod.main()
            with open(os.path.join(out, "monorail.yaml"), encoding="utf-8", newline="") as f:
                self.assertEqual(f.read(), self.mod.yaml_lines(self.mod.VEHICLES[0]))

    def test_covers_the_beam(self):
        # 車体は AMI の桁より広く、床の下面は桁の上面より高い（裾が桁の側面を隠す）
        self.assertGreater(self.mod.WIDTH_M * V.RAIL_WIDTH_SCALE, self.mod.BEAM_WIDTH_M)
        self.assertGreaterEqual(self.mod.FLOOR_M * V.RAIL_HEIGHT_SCALE, self.mod.BEAM_TOP_M)

    def test_floor_matches_station_platform(self):
        stops = load_module("monorail_draw_stops", "station", "monorail_stops", "draw_stops.py")
        self.assertAlmostEqual(stops.PLATFORM_Z, self.mod.FLOOR_M * V.RAIL_HEIGHT_SCALE)

    def test_gap_trims_the_body_ends(self):
        # 連結のすき間（#820）: 車体を前後で GAP_TRIM_M ずつ短く描いたので、真横（sw・ne）の外接枠の幅は決まりより 1px 以上狭い
        for spec, _, _, img in self.passengers():
            for d in ("sw", "ne"):
                i = V.DIRECTIONS.index(d)
                whole = V.footprint(d, V.length_units(spec["real_length_m"]), self.mod.WIDTH_M * V.RAIL_WIDTH_SCALE,
                                    V.FRONT_UNITS, centered=True)
                pts = [V.to_screen(x, y, 0.0) for x, y in whole]
                rule = max(p[0] for p in pts) - min(p[0] for p in pts)
                box = img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL)).getchannel("A").getbbox()
                self.assertGreaterEqual(rule - (box[2] - box[0]), 1, f"{spec['name']} {d}: 絵 {box} 決まりの幅 {rule:.1f}")

    def test_color_band_top_is_window_sill(self):
        # 会社の色1 の面の上は窓の下端と同じ高さ（窓の縁に色が残らない）
        import re
        with open(os.path.join(VEHICLE_DIR, "monorail", "monorail", "blender", "monorail.py"), encoding="utf-8") as f:
            text = f.read()
        band = re.search(r"^BAND = \(FLOOR_M, ([\d.]+)\)", text, re.M).group(1)
        sill = re.search(r"^WIN_Z = \(([\d.]+),", text, re.M).group(1)
        self.assertEqual(band, sill)

    def test_head_lamp_is_kept_out_of_the_color_mask_and_in_front_of_the_band(self):
        # 前照灯の材質は keep_color（縮めるときの多数決に塗り替えられない）。灯りと囲いは、帯の前の面（−0.015）より前へ出す（帯の裏に埋まって消えた。#820）
        import re
        with open(os.path.join(VEHICLE_DIR, "monorail", "monorail", "blender", "monorail.py"), encoding="utf-8") as f:
            text = f.read()
        self.assertRegex(text, r'm\["lamp"\] = keep_color\(')
        for name in ("lh", "hl"):
            m = re.search(rf'xa, xb = xr\(([-\d.]+), ([\d.]+)\)[^\n]*\n\s*box\(f"{name}\{{tag\}}', text)
            self.assertIsNotNone(m, name)
            self.assertGreater(float(m.group(2)) - 0.03, -0.015, f"{name} の前の面は帯（−0.015）より前")

    def test_night_lights(self):
        # 前の端は前照灯だけ、後ろの端は尾灯だけ。側窓も光る。編成の途中に入るので、灯りは低い所（#963）
        for spec, _, _, img in self.passengers():
            assert_night_lights(self, img, V.CELL, self.mod.HEIGHT_M, spec["name"], windows=True, low=True)
            for i, d in enumerate(V.DIRECTIONS):   # どの向きでも窓の形がそろう（#1012）
                assert_even_windows(self, img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL)), f"{spec['name']} {d}")

    def test_no_special_colors_and_binary_alpha(self):
        for spec, _, _, img in self.passengers():
            assert_clean(self, img, spec["name"], PLAYER1 | NIGHT_LIGHTS)   # 窓の下は会社の色1（#820）、夜の窓・前照灯・尾灯（#963）
            for i, d in enumerate(V.DIRECTIONS):   # 8 方向すべてに会社の色の画素がある
                cell = img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL))
                got = sum(1 for p in cell.getdata() if p[3] and (p[0] << 16 | p[1] << 8 | p[2]) in PLAYER1)
                self.assertGreater(got, 30, f"{spec['name']} {d}: 会社の色の画素が少ない（{got}）")

    def test_values_match_docs_table_and_translations(self):
        for spec in self.mod.VEHICLES:
            assert_docs_values(self, spec["name"], spec, V.length_units(spec["real_length_m"]))
        assert_translated(self, [spec["name"] for spec in self.mod.VEHICLES])


if __name__ == "__main__":
    unittest.main()
