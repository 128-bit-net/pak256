"""路面電車の検査（docs/vehicles.md の「路面電車」。#153）。絵は Blender で描くので（#764）、コミットした PNG を決まりと比べる。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
Pillow と PyYAML が要る（tools/requirements.txt）。
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

import yaml
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vehicle_testlib import (screen_size,  # noqa: E402
    HEAD_LIGHT, NIGHT_LIGHTS, PLAYER1, TAIL_LIGHT, TOL, V, VEHICLE_DIR, assert_clean, assert_docs_values, assert_lamps_by_direction, assert_translated, docs_names, load_module,
    standards_rows,
)

TRAM_DIR = os.path.join(VEHICLE_DIR, "tram")
ROUNDED_NOSE = ("pak256_tram_battery_front", "pak256_tram_battery_rear")
ROUNDED_NOSE_TOL = (3.5, 4.5)  # 左右の辺と、上の辺（px）。下の辺は TOL のまま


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

    def cell(self, img, direction):
        i = V.DIRECTIONS.index(direction)
        return img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL))

    def sheet(self, spec):
        return Image.open(os.path.join(TRAM_DIR, spec["dir"], spec["stem"] + ".png")).convert("RGBA")

    def wire_y(self, direction, spec):
        whole, _ = self.mod.boxes(direction, spec)
        cx, cy = self.collector_at(whole, spec)
        return V.to_screen(cx, cy)[1] - self.mod.WIRE_PX

    def collector_at(self, whole, spec):
        """集電装置が架線に触れる位置（地面の座標）。collector_m の無い車両は車体の真ん中、棒の形の集電装置は前の端から後ろへ collector_m"""
        t = spec["collector_m"] / (self.mod.length_of(spec) * V.M_PER_UNIT) if "collector_m" in spec else 0.5
        front = [(whole[0][k] + whole[1][k]) / 2 for k in (0, 1)]
        back = [(whole[2][k] + whole[3][k]) / 2 for k in (0, 1)]
        return tuple(f + (b - f) * t for f, b in zip(front, back))

    def test_cells_at_rule_position(self):
        # 左右と下は車体と台車の箱、上は屋根か、屋根より高い集電装置の舟（架線の高さ）
        for spec in self.mod.SPECS:
            img = self.sheet(spec)
            self.assertEqual(img.size, (V.CELL * len(V.DIRECTIONS), V.CELL))
            # 丸く大きく傾いた先頭（電池の電車の前と後ろの車体）は、角が四角い箱より内に入る
            side_tol, top_tol = ROUNDED_NOSE_TOL if spec["name"] in ROUNDED_NOSE else (TOL, TOL)
            for d in V.DIRECTIONS:
                whole, bogie = self.mod.boxes(d, spec)
                pts = [V.to_screen(x, y, z * V.RAIL_HEIGHT_SCALE)
                       for x, y in whole for z in (self.mod.floor_of(spec), self.mod.height_of(spec))]
                pts += [V.to_screen(x, y, 0.0) for x, y in bogie]
                ex = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
                box = self.cell(img, d).getchannel("A").getbbox()
                msg = f"{spec['name']} {d}: 絵 {box} 決まり {tuple(round(v, 1) for v in ex)}"
                for i, tol in ((0, side_tol), (2, side_tol), (3, TOL)):
                    self.assertLessEqual(abs(box[i] - ex[i]), tol, msg)
                pantograph = not spec.get("articulated") or spec.get("pantograph")
                # 連接の前後の車体は、屋根の真ん中の冷房の覆いが肩の高さの箱より少し上に出る向きがある（実測で 2.3px）
                top = min(ex[1], self.wire_y(d, spec) - 8) if pantograph else ex[1] - 1
                self.assertTrue(top - top_tol <= box[1] <= ex[1] + top_tol, msg)

    def test_screen_size(self):
        # 長さは横向き（sw）の横、幅は正面向き（se）の横。高さは集電装置の無い端の列の屋根の上から下までで測る
        img = self.sheet(self.mod.SPEC)
        sw, se = self.cell(img, "sw"), self.cell(img, "se")
        left, _, right, bottom = sw.getchannel("A").getbbox()
        width = se.getchannel("A").getbbox()[2] - se.getchannel("A").getbbox()[0]
        roof = sw.crop((left + 8, 0, left + 16, V.CELL)).getchannel("A").getbbox()[1]
        got = (right - left, width, bottom - roof - width / 2)
        for g, want, tol, key in zip(got, self.mod.TARGET_PX, (5, TOL, TOL), ("長さ", "幅", "高さ")):
            self.assertLessEqual(abs(g - want), tol, f"{key}: {g} 目標 {want}")

    def test_articulated_screen_size(self):
        # 低床の路面電車・高床の連結車・電池の電車の大きさは docs/standards.md の行と比べる（測り方は test_screen_size と同じ。#1089）
        rows = standards_rows()
        for name, row in (("pak256_lowfloor_tram_front", "低床の路面電車の前と後ろの車体"),
                          ("pak256_lowfloor_tram_rear", "低床の路面電車の前と後ろの車体"),
                          ("pak256_lowfloor_tram_middle", "低床の路面電車の中の車体（パンタグラフ込み）"),
                          ("pak256_tram_car_1982_front", "高床の連結車の前の車体"),
                          ("pak256_tram_car_1982_rear", "高床の連結車の後ろの車体（パンタグラフ込み）"),
                          ("pak256_tram_battery_front", "電池の路面電車の前と後ろの車体"),
                          ("pak256_tram_battery_rear", "電池の路面電車の前と後ろの車体"),
                          ("pak256_tram_battery_middle", "電池の路面電車の中の車体")):
            spec = next(s for s in self.mod.SPECS if s["name"] == name)
            target, length = rows[row]
            self.assertEqual(length, self.mod.length_of(spec), name)
            got = screen_size(self.sheet(spec), V.CELL)
            for g, want, tol, key in zip(got, target, (5, TOL, TOL), ("長さ", "幅", "高さ")):
                self.assertLessEqual(abs(g - want), tol, f"{name} {key}: {g} 目標 {want}")

    def test_wire_height_matches_the_catenary(self):
        # WIRE_PX は自前の路面軌道の架線の高さ（infra/tram/dims.json の catenary.wire_z）を 1m = 5.94px で直した値
        with open(os.path.join(os.path.dirname(VEHICLE_DIR), "..", "infra", "tram", "dims.json"), encoding="utf-8") as f:
            wire_z = json.load(f)["catenary.wire_z"]
        self.assertEqual(self.mod.WIRE_PX, round(wire_z * 5.94))

    def test_collector_reaches_the_wire(self):
        # 集電装置の舟は、どの向きでも架線の高さ（タイルの中心の地面から WIRE_PX）より上の端が届く。
        # 車体の中心の左右 16px の中で、集電装置の暗い灰の画素の上の端を見る（屋根は明るい灰色）
        for spec in self.mod.SPECS:
            if spec.get("articulated") and not spec.get("pantograph"):
                continue  # 連接の電車は、パンタグラフを持つ車体だけ（電池の電車はどれも持たない）
            img = self.sheet(spec)
            for d in V.DIRECTIONS:
                whole, _ = self.mod.boxes(d, spec)
                x = round(V.to_screen(*self.collector_at(whole, spec))[0])
                dark = 115 if spec["name"] == "pak256_tram_1900" else 90  # 棒の形の集電装置（collector_m）は、黒い道路の上で消えないよう明るい灰
                px = self.cell(img, d).load()
                top = next(j for j in range(V.CELL) for i in range(x - 16, x + 17) if px[i, j][3] and max(px[i, j][:3]) < dark)
                wire_y = self.wire_y(d, spec)
                self.assertTrue(wire_y - 8 <= top <= wire_y + TOL, f"{spec['name']} {d}: 上端 {top} 架線 {wire_y:.1f}")

    def test_gap_trims_the_body_ends(self):
        # 連結のすき間（#820）: 車体を前後で GAP_TRIM_M ずつ短く描いたので、真横（sw・ne）の外接枠の幅は決まり（length × 1.65m）より 1px 以上狭い
        for spec in self.mod.SPECS:
            if spec.get("articulated"):
                continue  # 連接の車体は、幌でつなぐので端まで描く
            img = self.sheet(spec)
            for d in ("sw", "ne"):
                whole, _ = self.mod.boxes(d, spec)
                pts = [V.to_screen(x, y, 0.0) for x, y in whole]
                rule = max(p[0] for p in pts) - min(p[0] for p in pts)
                box = self.cell(img, d).getchannel("A").getbbox()
                self.assertGreaterEqual(rule - (box[2] - box[0]), 1, f"{spec['name']} {d}: 絵 {box} 決まりの幅 {rule:.1f}")

    def test_color_band_top_is_window_sill(self):
        # 会社の色1 の面の上は窓の下端と同じ高さ（窓の縁に色が残らない）。bpy が要るモデルは読み込まず、値を書いた行から読む
        import re
        with open(os.path.join(TRAM_DIR, "tramcar", "blender", "parts_tram.py"), encoding="utf-8") as f:
            text = f.read()
        value = lambda name: re.search(rf"^{name} = \(?([\d.]+)", text, re.M).group(1)
        self.assertEqual(value("T_BAND"), value("T_WIN"))
        self.assertEqual(value("C_BELT"), value("C_WIN"))

    def test_head_lamp_is_kept_out_of_the_color_mask(self):
        # 前照灯の材質は keep_color（会社の色の面の中で、縮めるときの多数決に塗り替えられて欠けない。#820）
        import re
        with open(os.path.join(TRAM_DIR, "tramcar", "blender", "parts_tram.py"), encoding="utf-8") as f:
            text = f.read()
        lamps = re.findall(r'm\["lamp"\] = (\w+)\(', text)
        self.assertEqual(lamps, ["keep_color", "keep_color"])

    def test_night_lights_by_direction(self):
        # 前の端は前照灯だけ、後ろの端は尾灯だけを光らせる。側窓も光る（#963）
        for spec in self.mod.SPECS:
            if spec.get("articulated"):
                continue  # 連結する路面電車は端ごとに違う（test_lowfloor_lamps）
            img = self.sheet(spec)
            for d in V.DIRECTIONS:
                assert_lamps_by_direction(self, self.cell(img, d), d, spec["name"], windows=True, rear_windows=False)

    def test_no_special_colors_and_binary_alpha(self):
        assert_clean(self, self.img, allow=PLAYER1 | NIGHT_LIGHTS)   # 窓の下は会社の色1（#820）、夜の窓・前照灯・尾灯（#963）

    def test_player_color_is_in_all_eight_directions(self):
        # 路面電車・市電の窓の下は会社の色1（段は 1〜6。戸は 2 段下）。8 方向すべてに画素がある（#820）
        for spec in self.mod.SPECS:
            img = self.sheet(spec)
            for i, d in enumerate(V.DIRECTIONS):
                cell = img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL))
                got = sum(1 for p in cell.getdata() if p[3] and (p[0] << 16 | p[1] << 8 | p[2]) in PLAYER1)
                self.assertGreater(got, 30, f"{spec['name']} {d}: 会社の色の画素が少ない（{got}）")

    def test_tram_1900(self):
        # 初期の路面電車（#1407）。表・連結（自分どうしだけ）・docs/standards.md の大きさ
        spec = self.mod.SPEC1900
        d = os.path.join(TRAM_DIR, spec["dir"])
        with open(os.path.join(d, spec["stem"] + ".yaml"), encoding="utf-8", newline="") as f:
            raw = f.read()
        self.assertEqual(raw, self.mod.yaml_lines(spec))
        table = yaml.safe_load(raw)
        self.assertEqual((table["waytype"], table["engine_type"], table["freight"]), ("tram_track", "electric", "Passagiere"))
        for key in ("prev", "next"):
            self.assertEqual(table["constraint"][key], {0: "none", 1: "pak256_tram_1900"})
        target, length = standards_rows()["初期の路面電車（棒の形の集電装置込み）"]
        self.assertEqual(length, self.mod.length_of(spec))
        got = screen_size(self.sheet(spec), V.CELL)
        for g, want, tol, key in zip(got, target, (5, TOL, TOL), ("長さ", "幅", "高さ")):
            self.assertLessEqual(abs(g - want), tol, f"{key}: {g} 目標 {want}")

    def test_city_tram(self):
        # 世代 2（#679）。表・特別な色・連結
        spec = self.mod.SPEC2
        d = os.path.join(TRAM_DIR, spec["dir"])
        with open(os.path.join(d, spec["stem"] + ".yaml"), encoding="utf-8", newline="") as f:
            raw = f.read()
        self.assertEqual(raw, self.mod.yaml_lines(spec))
        table = yaml.safe_load(raw)
        self.assertEqual((table["length"], table["waytype"], table["engine_type"]), (7, "tram_track", "electric"))
        for key in ("prev", "next"):
            self.assertEqual(table["constraint"][key], {0: "none", 1: "pak256_city_tram"})
        assert_clean(self, self.sheet(spec), allow=PLAYER1 | NIGHT_LIGHTS)

    def test_articulated_trams(self):
        # 低床（#1089）・高床（#1807）・電池（#1807）。車体は前から後ろの順にだけつながる
        for sets, engine in ((self.mod.LOWFLOOR, "electric"), (self.mod.HIGHFLOOR, "electric"), (self.mod.BATTERY, "battery")):
            self.check_articulated(sets, engine)

    def check_articulated(self, sets, engine):
        names = [s["name"] for s in sets]
        for spec, prev, after in zip(sets, ("none", *names), (*names[1:], "none")):
            d = os.path.join(TRAM_DIR, spec["dir"])
            with open(os.path.join(d, spec["stem"] + ".yaml"), encoding="utf-8", newline="") as f:
                raw = f.read()
            self.assertEqual(raw, self.mod.yaml_lines(spec))
            table = yaml.safe_load(raw)
            self.assertEqual((table["waytype"], table["engine_type"]), ("tram_track", engine))
            self.assertEqual((table["constraint"]["prev"], table["constraint"]["next"]), ({0: prev}, {0: after}), spec["name"])
            assert_clean(self, self.sheet(spec), allow=PLAYER1 | NIGHT_LIGHTS)

    def test_articulated_lamps(self):
        # 前の車体は前照灯だけ、後ろの車体は尾灯だけ、中の車体は灯り無し（#1089・#1807）
        for spec in [*self.mod.LOWFLOOR, *self.mod.HIGHFLOOR, *self.mod.BATTERY]:
            img = self.sheet(spec)
            for d in V.DIRECTIONS:
                colors = [p[:3] for p in self.cell(img, d).getdata() if p[3]]
                head, tail = colors.count(HEAD_LIGHT), colors.count(TAIL_LIGHT)
                msg = f"{spec['name']} {d}"
                part = spec["name"].rsplit("_", 1)[1]
                self.assertEqual(head > 0 and part != "front", False, f"{msg}: 前照灯")
                self.assertEqual(tail > 0 and part != "rear", False, f"{msg}: 尾灯")
                if part == "front" and d in ("s", "se", "e"):
                    self.assertGreaterEqual(head, 4, f"{msg}: 前照灯")
                if part == "rear" and d in ("w", "n", "nw"):
                    self.assertGreaterEqual(tail, 4, f"{msg}: 尾灯")

    def test_table_script_writes_the_tables(self):
        with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(io.StringIO()), \
                mock.patch.object(sys, "argv", ["draw", "--out", out, "--only", "pak256_city_tram"]):
            self.mod.main()
            self.assertEqual(os.listdir(out), ["city_tram.yaml"])
            with open(os.path.join(out, "city_tram.yaml"), encoding="utf-8", newline="") as f:
                self.assertEqual(f.read(), self.mod.yaml_lines(self.mod.SPEC2))

    def test_docs_and_translations(self):
        spec = self.mod.SPEC
        self.assertEqual({s["name"] for s in self.mod.SPECS}, docs_names("路面電車"))
        for s in self.mod.SPECS:
            assert_docs_values(self, s["name"], s, self.mod.length_of(s))
        assert_translated(self, [s["name"] for s in self.mod.SPECS])
        self.assertEqual(standards_rows()["路面電車"], (self.mod.TARGET_PX, self.mod.length_of()))


if __name__ == "__main__":
    unittest.main()
