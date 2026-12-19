"""道路の車両の検査（docs/vehicles.md の「道路の車両」）。
- 見本のバス（objects/vehicle/road/sample_bus/）の表の length が決まりどおりで、絵の 8 方向が決まりの位置に描かれていること
  （車体の外接枠が、決まりから計算した枠と ±2px で合う）。特別な色が混じらないこと。
- 石炭・長物用・混載用のトラック（TestBoxTrucks）の表（積み荷ごとの絵の貨物と分類）・各行の絵の位置・積み荷が荷台に収まること。
- バス・郵便のトラックの表の length・貨物・絵の位置（部分ごとの高さを含む）・特別な色・訳・docs の表。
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
    PLAYER1,
    TOL, V, VALUE_KEYS, VEHICLE_DIR, assert_binary_alpha, assert_clean, assert_docs_values,
    assert_no_special_colors, assert_translated, doc_of, docs_names, load_module, screen_size, standards_rows,
)

ROAD_DIR = os.path.join(VEHICLE_DIR, "road")
BUS_DIR = os.path.join(ROAD_DIR, "sample_bus")


def load_draw_bus():
    return load_module("draw_bus", "vehicle", "road", "sample_bus", "draw_bus.py")


def load_draw_vehicles():
    return load_module("draw_vehicles", "vehicle", "road", "draw_vehicles.py")


class TestSampleBus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bus = load_draw_bus()
        with open(os.path.join(BUS_DIR, "sample_bus.yaml"), encoding="utf-8") as f:
            cls.table = yaml.safe_load(f)
        cls.img = Image.open(os.path.join(BUS_DIR, "sample_bus.png")).convert("RGBA")

    def test_table(self):
        self.assertEqual(self.table["length"], self.bus.LENGTH)
        self.assertEqual(self.table["name"], self.bus.NAME)
        self.assertEqual(list(self.table["emptyimage"]), list(V.DIRECTIONS))

    def test_sheet_size(self):
        self.assertEqual(self.img.size, (V.CELL * len(V.DIRECTIONS), V.CELL))

    def test_cells_at_rule_position(self):
        for i, d in enumerate(V.DIRECTIONS):
            corners = V.footprint(d, self.bus.LENGTH, self.bus.WIDTH_M * self.bus.SCALE[0], V.FRONT_UNITS)
            pts = [V.to_screen(x, y, z) for (x, y) in corners for z in (0.0, self.bus.HEIGHT_M * self.bus.SCALE[1])]
            ex = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
            cell = self.img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL))
            box = cell.getchannel("A").getbbox()
            self.assertIsNotNone(box, d)
            got = (box[0], box[1], box[2], box[3])
            for g, e, name in zip(got, ex, ("left", "top", "right", "bottom")):
                self.assertLessEqual(abs(g - e), TOL, f"{d} {name}: 絵 {got} 決まり {tuple(round(v, 1) for v in ex)}")

    def test_no_special_colors(self):
        assert_no_special_colors(self, self.img)

    def test_alpha_is_binary(self):
        assert_binary_alpha(self, self.img)


class TestBoxTrucks(unittest.TestCase):
    """石炭のトラックと長物用のトラック（積み荷ごとの絵が 2 つ）・混載用のトラック（積んだ絵が 1 つ）（#249）。"""

    # name: (フォルダ, 積み荷ごとの絵の貨物。無ければ None, 分類を決める貨物)
    TRUCKS = {
        "pak256_coal_truck": ("coal_truck", None, "Kohle"),  # 炭鉱が出し、発電所が受ける貨物（objects/goods）
        "pak256_log_truck": ("log_truck", ("Holz", "Bretter"), "Holz"),
        "pak256_furniture_truck": ("furniture_truck", None, "Moebel"),
    }

    @classmethod
    def setUpClass(cls):
        cls.mod = load_draw_vehicles()

    def each(self):
        for name, (stem, types, freight) in self.TRUCKS.items():
            spec = next(v for v in self.mod.VEHICLES if v["name"] == name)
            d = os.path.join(ROAD_DIR, stem)
            with open(os.path.join(d, stem + ".yaml"), encoding="utf-8") as f:
                table = yaml.safe_load(f)
            img = Image.open(os.path.join(d, stem + ".png")).convert("RGBA")
            yield spec, table, img, stem, types, freight

    def test_tables(self):
        for spec, t, _, stem, types, freight in self.each():
            n = spec["name"]
            self.assertEqual(t["length"], spec["length"], n)
            self.assertEqual(t["length"], V.length_from_px(spec["target_px"][0]), n)
            self.assertEqual(t["name"], n)
            self.assertEqual(t["waytype"], "road")
            self.assertEqual(t["freight"], freight, n)
            self.assertEqual(list(t["emptyimage"]), list(V.DIRECTIONS))
            for i, d in enumerate(V.DIRECTIONS):
                self.assertEqual(t["emptyimage"][d], f"{stem}.0.{i}")
            if types:
                # 積み荷ごとの絵: freightimage[番号][向き] と freightimagetype[番号]（番号は 1 行目から）
                self.assertEqual(list(t["freightimagetype"].values()), list(types), n)
                self.assertEqual(len(t["freightimage"]), len(types), n)
                for k in range(len(types)):
                    self.assertEqual(list(t["freightimage"][k]), list(V.DIRECTIONS))
                    for i, d in enumerate(V.DIRECTIONS):
                        self.assertEqual(t["freightimage"][k][d], f"{stem}.{k + 1}.{i}")
            else:
                self.assertNotIn("freightimagetype", t)
                for i, d in enumerate(V.DIRECTIONS):
                    self.assertEqual(t["freightimage"][d], f"{stem}.1.{i}")
            for key in VALUE_KEYS:
                self.assertEqual(t[key], spec[key], f"{n} {key}")

    def test_goods_categories(self):
        # 長物用は木材と板（どちらも分類 6）、混載用は家具（分類 1）。本体は分類で積み荷を受けるので、積み荷ごとの絵の貨物も同じ分類
        with open(os.path.join(os.path.dirname(ROAD_DIR), "..", "goods", "goods.yaml"), encoding="utf-8") as f:
            catg = {g["name"]: g["catg"] for g in yaml.safe_load(f)}
        for spec, t, _, _, types, freight in self.each():
            for goods in types or ():
                self.assertEqual(catg[goods], catg[freight], f"{spec['name']} {goods}")

    def test_yaml_is_what_the_script_writes(self):
        for spec, _, _, stem, _, _ in self.each():
            with open(os.path.join(ROAD_DIR, stem, stem + ".yaml"), encoding="utf-8", newline="") as f:
                self.assertEqual(f.read(), self.mod.yaml_lines(spec), spec["name"])

    def test_values_match_docs_table(self):
        for spec, t, _, _, _, _ in self.each():
            doc = doc_of(spec["name"])
            for k in VALUE_KEYS:
                self.assertEqual(str(t[k]), doc[k], f"{spec['name']} {k}")
            self.assertEqual(doc["name"].strip("`"), t["name"])
            self.assertEqual(doc["freight"].strip("`"), t["freight"])
            self.assertEqual(int(doc["length"]), t["length"])

    def test_body_and_loads_fit(self):
        # 車体の長さは length × 1.65m。前の端は基準点（0）で、運転席と荷台の間にすき間も重なりも無い。積み荷は荷台の中に収まる
        for spec, t, *_ in self.each():
            n = spec["name"]
            length_m = t["length"] * V.M_PER_UNIT
            for parts in spec["boxes_rows"]:
                kinds = {p[6]: p for p in parts if p[6] not in self.mod.LOAD_KINDS}
                cab = kinds["cab"]
                deck = next(p for k, p in kinds.items() if k in self.mod.BED_KINDS)  # 石炭は "bed"、平らな荷台は "deck"
                self.assertAlmostEqual(cab[0], 0.0, msg=n)
                self.assertAlmostEqual(deck[1], -length_m, places=6, msg=n)
                self.assertAlmostEqual(cab[1], deck[0], msg=n)
                for p in parts:
                    if p[6] in self.mod.LOAD_KINDS:
                        self.assertLessEqual(p[0], deck[0] + 1e-9, n)
                        self.assertGreaterEqual(p[1], deck[1] - 1e-9, n)
                        self.assertLessEqual(p[2], deck[2], n)
                        self.assertGreaterEqual(p[3], deck[4] - 1e-9, n)  # 荷台の上に載る
                        self.assertLessEqual(p[4], cab[4], n)  # 運転席より高くしない（見通しと外接枠）

    def test_sheet_size_and_rows(self):
        for spec, _, img, _, types, _ in self.each():
            rows = 1 + (len(types) if types else 1)
            self.assertEqual(len(spec["boxes_rows"]), rows, spec["name"])
            self.assertEqual(img.size, (V.CELL * len(V.DIRECTIONS), V.CELL * rows), spec["name"])

    def test_cells_at_rule_position(self):
        for spec, _, img, *_ in self.each():
            kh = spec["scale"][1]
            for row, parts in enumerate(spec["boxes_rows"]):
                for i, d in enumerate(V.DIRECTIONS):
                    pts = []
                    for part in parts:
                        pts += [V.to_screen(x, y, z * kh) for (x, y) in self.mod.corners(d, part) for z in (part[3], part[4])]
                    ex = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
                    box = img.crop((i * V.CELL, row * V.CELL, (i + 1) * V.CELL, (row + 1) * V.CELL)).getchannel("A").getbbox()
                    self.assertIsNotNone(box, (spec["name"], row, d))
                    for g, e, name in zip(box, ex, ("left", "top", "right", "bottom")):
                        self.assertLessEqual(abs(g - e), TOL, f"{spec['name']} 行{row} {d} {name}: 絵 {box} 決まり {tuple(round(v, 1) for v in ex)}")

    def test_rows_differ(self):
        # どの積んだ絵も空の絵と違い、積み荷ごとの絵どうしも違う（8 方向のうち 6 方向以上）
        for spec, _, img, *_ in self.each():
            def cell(row, i):
                return img.crop((i * V.CELL, row * V.CELL, (i + 1) * V.CELL, (row + 1) * V.CELL)).tobytes()
            rows = len(spec["boxes_rows"])
            for a in range(rows):
                for b in range(a + 1, rows):
                    diff = sum(cell(a, i) != cell(b, i) for i in range(len(V.DIRECTIONS)))
                    self.assertGreaterEqual(diff, 6, f"{spec['name']} 行{a}と行{b}")

    def test_no_special_colors_and_binary_alpha(self):
        for spec, _, img, *_ in self.each():
            assert_clean(self, img, spec["name"])


def painted_over(cell):
    """車輪の暗い帯より下にある車体の赤の画素の数。"""
    px = cell.load()
    bad = 0
    for x in range(cell.width):
        dark = False
        for y in range(cell.height):
            r, g, b, a = px[x, y]
            if not a:
                continue
            if max(r, g, b) < 48:
                dark = True
            elif dark and r > 100 and g < 80:
                bad += 1
    return bad


class TestRoadVehicles(unittest.TestCase):
    """バス・郵便のトラック（#41）。表の length・貨物・絵の位置（部分ごとの高さを含む）・特別な色。"""

    @classmethod
    def setUpClass(cls):
        cls.mod = load_draw_vehicles()

    def each(self):
        for spec in self.mod.VEHICLES:
            if spec["style"] != "panel":
                continue
            d = os.path.join(ROAD_DIR, spec["dir"])
            with open(os.path.join(d, spec["stem"] + ".yaml"), encoding="utf-8") as f:
                table = yaml.safe_load(f)
            img = Image.open(os.path.join(d, spec["stem"] + ".png")).convert("RGBA")
            yield spec, table, img

    def test_tables(self):
        names = set()
        for spec, table, _ in self.each():
            names.add(table["name"])
            self.assertEqual(table["length"], spec["length"], spec["name"])
            self.assertEqual(spec["length"], V.length_from_px(spec["target_px"][0]), spec["name"])
            self.assertEqual(table["name"], spec["name"])
            self.assertEqual(table["freight"], spec["freight"])
            self.assertEqual(table["waytype"], "road")
            self.assertEqual(list(table["emptyimage"]), list(V.DIRECTIONS))
            for key in VALUE_KEYS:
                self.assertEqual(table[key], spec[key], f"{spec['name']} {key}")
        # panel でない形は、この検査の絵の位置・色を通らないので、専用の検査（TestBoxTrucks）が要る
        others = {s["name"] for s in self.mod.VEHICLES if s["style"] != "panel"}
        self.assertEqual(others, set(TestBoxTrucks.TRUCKS))
        self.assertEqual(names | others, docs_names("道路の車両"))

    def test_all_vehicles_are_in_one_table(self):
        # 道路の車両は 1 つの表・1 本の道具（#59）。表の name の行と VEHICLES が同じで、yaml は道具が書く物と同じ
        self.assertEqual({s["name"] for s in self.mod.VEHICLES}, docs_names("道路の車両"))
        for spec in self.mod.VEHICLES:
            with open(os.path.join(ROAD_DIR, spec["dir"], spec["stem"] + ".yaml"), encoding="utf-8", newline="") as f:
                self.assertEqual(f.read(), self.mod.yaml_lines(spec), spec["name"])

    def test_cells_at_rule_position(self):
        for spec, table, img in self.each():
            self.assertEqual(img.size, (V.CELL * len(V.DIRECTIONS), V.CELL))
            kw, kh = spec["scale"]
            for i, d in enumerate(V.DIRECTIONS):
                whole = V.footprint(d, spec["length"], spec["width_m"] * kw, V.FRONT_UNITS)
                pts = []
                for t0, t1, height, *_ in spec["parts"]:
                    for (x, y) in self.mod.part_corners(whole, t0, t1):
                        pts += [V.to_screen(x, y, 0.0), V.to_screen(x, y, height * kh)]
                ex = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
                box = img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL)).getchannel("A").getbbox()
                self.assertIsNotNone(box, d)
                for g, e, name in zip(box, ex, ("left", "top", "right", "bottom")):
                    self.assertLessEqual(abs(g - e), TOL, f"{spec['name']} {d} {name}: 絵 {box} 決まり {tuple(round(v, 1) for v in ex)}")

    def test_nothing_painted_over_the_skirt(self):
        # 車輪の暗い帯はいちばん下なので、帯より下の画素に車体の赤は出ない。部分の後ろの面を手前向きと誤ると、前の面の上に塗り重なる（#116）
        for spec, _, img in self.each():
            if spec["name"] != "pak256_mail_truck":
                continue
            for i, d in enumerate(V.DIRECTIONS):
                committed = img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL))
                # コミット済みの絵と、今の描く道具の絵の両方を見る（道具だけ戻して流し直していないときも落ちる）
                for source, cell in (("png", committed), ("draw_cell", self.mod.draw_cell(spec, d, False))):
                    self.assertEqual(painted_over(cell), 0, f"{spec['name']} {d} {source}")

    def test_no_special_colors_and_binary_alpha(self):
        for spec, _, img in self.each():
            assert_clean(self, img, spec["name"], PLAYER1 if spec.get("player_band") else ())

    def test_passenger_bus_every_year(self):
        # 方針 docs/vehicle-eras.md の 2.3 の 1: 1930〜2040 年のどの年にも旅客のバスが 1 つ以上買える（#676）
        buses = [s for s in self.mod.VEHICLES if s["freight"] == "Passagiere"]
        for year in range(1930, 2041):
            self.assertTrue(
                [s["name"] for s in buses if s["intro_year"] <= year < s.get("retire_year", 3000)], f"{year} 年に買えるバスが無い")
        # bus は後継（pak256_city_bus）の登場年 + 5〜10 年に引退する
        city = next(s for s in buses if s["name"] == "pak256_city_bus")
        bus = next(s for s in buses if s["name"] == "pak256_bus")
        self.assertTrue(5 <= bus["retire_year"] - city["intro_year"] <= 10)
        self.assertEqual((bus["retire_year"], city["runningcost"]), (1963, 77))  # 収支の上限（L* 80% 以内）のため。#721

    def test_post_truck_every_year(self):
        # 方針 docs/vehicle-eras.md の 2.3 の 1: 1930〜2040 年のどの年にも郵便のトラックが 1 つ以上買える（#677）
        trucks = [s for s in self.mod.VEHICLES if s["freight"] == "Post"]
        for year in range(1930, 2041):
            self.assertTrue(
                [s["name"] for s in trucks if s["intro_year"] <= year < s.get("retire_year", 3000)], f"{year} 年に買える郵便のトラックが無い")
        # mail_truck は後継（pak256_post_truck）の登場年 + 5〜10 年に引退する
        post = next(s for s in trucks if s["name"] == "pak256_post_truck")
        old = next(s for s in trucks if s["name"] == "pak256_mail_truck")
        self.assertTrue(5 <= old["retire_year"] - post["intro_year"] <= 10)

    def test_player_color_band(self):
        # 会社の色の帯（docs/player-color.md）は、指定した車両の 8 方向の全部で、車体の下寄りの細い帯（車体全体は塗らない）
        specs = [(spec, img) for spec, _, img in self.each() if spec.get("player_band")]
        self.assertEqual([s["name"] for s, _ in specs], ["pak256_bus", "pak256_city_bus"])
        for spec, img in specs:
            for i, d in enumerate(V.DIRECTIONS):
                cell = img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL))
                px = cell.load()
                body = [(x, y) for y in range(V.CELL) for x in range(V.CELL) if px[x, y][3]]
                band = [y for x, y in body if (px[x, y][0] << 16 | px[x, y][1] << 8 | px[x, y][2]) in PLAYER1]
                self.assertTrue(0.03 < len(band) / len(body) < 0.2, f"{spec['name']} {d}: 帯の面積 {len(band)}/{len(body)}")
                self.assertGreater(sum(band) / len(band), sum(y for _, y in body) / len(body), f"{spec['name']} {d}: 帯が下寄りでない")

    def test_values_match_docs_table(self):
        # docs/vehicles.md の「道路の車両」の表の値と、VEHICLES の値が同じ
        for spec in self.mod.VEHICLES:
            assert_docs_values(self, spec["name"], spec, spec["length"])
            self.assertEqual(doc_of(spec["name"])["freight"].strip("`"), spec["freight"], spec["name"])

    def test_standards_table_matches_specs(self):
        # docs/standards.md の 4 章「大きさ」の表の目標 px と length が、描くスクリプトの値と同じ
        rows = standards_rows()
        for spec in self.mod.VEHICLES:  # 行は辞書の standards で引く（線路の車両と同じ）
            row = spec["standards"]
            self.assertEqual(rows[row], (spec["target_px"], spec["length"]), row)

    def test_sample_bus_has_the_bus_size(self):
        # 見本のバスは pak256_bus と同じ大きさ
        sample = load_draw_bus()
        bus = next(v for v in self.mod.VEHICLES if v["name"] == "pak256_bus")
        self.assertEqual((sample.LENGTH, sample.SCALE), (bus["length"], bus["scale"]))
        self.assertEqual((sample.WIDTH_M, sample.HEIGHT_M), (bus["width_m"], bus["parts"][0][2]))

    def test_screen_size_is_twice_the_reference(self):
        # 画面の大きさが、pak128 の手本の 2 倍の目標に合う（長さは length の丸めで ±6px、高さは ±2px）。幅は目標と同じ（2px の食い違いを見逃さない。#518）
        for spec in self.mod.VEHICLES:
            img = Image.open(os.path.join(ROAD_DIR, spec["dir"], spec["stem"] + ".png")).convert("RGBA")
            for got, want, tol, key in zip(screen_size(img, V.CELL), spec["target_px"], (6, 0, TOL), ("長さ", "幅", "高さ")):
                self.assertLessEqual(abs(got - want), tol, f"{spec['name']} {key}: {got} 目標 {want}")

    def test_translations(self):
        assert_translated(self, [spec["name"] for spec in self.mod.VEHICLES])


if __name__ == "__main__":
    unittest.main()
