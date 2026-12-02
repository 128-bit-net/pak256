"""道路の車両の検査（docs/vehicles.md の「道路の車両」）。
- 見本のバス（objects/vehicle/road/sample_bus/）の表の length が決まりどおりで、絵の 8 方向が決まりの位置に描かれていること
  （車体の外接枠が、決まりから計算した枠と ±2px で合う）。特別な色が混じらないこと。
- 石炭のトラックの表（length・貨物・freightimage）と、空・積んだ 2 行の絵が決まりの位置に描かれていること。
- 長物用・混載用のトラック（TestBoxTrucks）の表（積み荷ごとの絵の貨物と分類）・各行の絵の位置・積み荷が荷台に収まること。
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
    TOL, V, VALUE_KEYS, VEHICLE_DIR, assert_binary_alpha, assert_clean, assert_docs_values,
    assert_no_special_colors, assert_translated, doc_of, docs_names, load_module, screen_size, standards_rows,
)

ROAD_DIR = os.path.join(VEHICLE_DIR, "road")
BUS_DIR = os.path.join(ROAD_DIR, "sample_bus")
TRUCK_DIR = os.path.join(ROAD_DIR, "coal_truck")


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


class TestCoalTruck(unittest.TestCase):
    NAME = "pak256_coal_truck"

    @classmethod
    def setUpClass(cls):
        cls.truck = load_draw_vehicles()
        cls.spec = next(v for v in cls.truck.VEHICLES if v["name"] == cls.NAME)
        with open(os.path.join(TRUCK_DIR, "coal_truck.yaml"), encoding="utf-8") as f:
            cls.table = yaml.safe_load(f)
        cls.img = Image.open(os.path.join(TRUCK_DIR, "coal_truck.png")).convert("RGBA")

    def test_table(self):
        t = self.table
        self.assertEqual(t["length"], self.spec["length"])
        self.assertEqual(t["length"], V.length_from_px(self.spec["target_px"][0]))
        self.assertEqual(t["name"], self.spec["name"])
        self.assertEqual(t["waytype"], "road")
        self.assertEqual(t["freight"], "Kohle")  # 炭鉱が出し、発電所が受ける貨物（objects/goods）
        self.assertEqual(list(t["emptyimage"]), list(V.DIRECTIONS))
        self.assertEqual(list(t["freightimage"]), list(V.DIRECTIONS))
        for i, d in enumerate(V.DIRECTIONS):  # 0 行 = 空、1 行 = 積んだ。列は向きの順
            self.assertEqual(t["emptyimage"][d], f"coal_truck.0.{i}")
            self.assertEqual(t["freightimage"][d], f"coal_truck.1.{i}")

    def test_yaml_is_what_the_script_writes(self):
        # 表は draw_vehicles.py が書き出す物。スクリプトだけ直して流し直さないと落ちる
        with open(os.path.join(TRUCK_DIR, "coal_truck.yaml"), encoding="utf-8", newline="") as f:
            self.assertEqual(f.read(), self.truck.yaml_lines(self.spec))

    def test_values_match_docs_table(self):
        # docs/vehicles.md の「道路の車両」の表の値と、表（yaml）の値が同じ
        doc = doc_of(self.spec["name"])
        for k in VALUE_KEYS:
            self.assertEqual(str(self.table[k]), doc[k], k)
        self.assertEqual(doc["name"].strip("`"), self.table["name"])

    def test_body_length_matches_length(self):
        # 絵の車体の長さは length × 1.65m（運転席と荷台で全長）。前の端は基準点（0）
        length_m = self.table["length"] * V.M_PER_UNIT
        self.assertAlmostEqual(self.truck.CAB[0], 0.0)
        self.assertAlmostEqual(self.truck.BED[1], -length_m, places=6)
        self.assertAlmostEqual(self.truck.CAB[1], self.truck.BED[0])  # 運転席と荷台の間にすき間も重なりも無い

    def test_sheet_size(self):
        self.assertEqual(self.img.size, (V.CELL * len(V.DIRECTIONS), V.CELL * 2))

    def test_cells_at_rule_position(self):
        for row, parts in enumerate((self.truck.PARTS_EMPTY, self.truck.PARTS_LOADED)):
            for i, d in enumerate(V.DIRECTIONS):
                pts = []
                for part in parts:
                    z0, z1 = part[3] * self.spec["scale"][1], part[4] * self.spec["scale"][1]
                    pts += [V.to_screen(x, y, z) for (x, y) in self.truck.corners(d, part) for z in (z0, z1)]
                ex = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
                cell = self.img.crop((i * V.CELL, row * V.CELL, (i + 1) * V.CELL, (row + 1) * V.CELL))
                box = cell.getchannel("A").getbbox()
                self.assertIsNotNone(box, (row, d))
                for g, e, name in zip(box, ex, ("left", "top", "right", "bottom")):
                    self.assertLessEqual(abs(g - e), TOL, f"行{row} {d} {name}: 絵 {box} 決まり {tuple(round(v, 1) for v in ex)}")

    def test_loaded_differs_from_empty(self):
        # 積んだ絵は空の絵と違う（石炭の山が見える向きがある）
        diff = 0
        for i in range(len(V.DIRECTIONS)):
            a = self.img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL)).tobytes()
            b = self.img.crop((i * V.CELL, V.CELL, (i + 1) * V.CELL, 2 * V.CELL)).tobytes()
            diff += a != b
        self.assertGreaterEqual(diff, 6)

    def test_no_special_colors(self):
        assert_no_special_colors(self, self.img)

    def test_alpha_is_binary(self):
        assert_binary_alpha(self, self.img)


class TestBoxTrucks(unittest.TestCase):
    """長物用のトラック（積み荷ごとの絵が 2 つ）と混載用のトラック（積んだ絵が 1 つ）（#249）。"""

    # name: (フォルダ, 積み荷ごとの絵の貨物。無ければ None, 分類を決める貨物)
    TRUCKS = {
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
                cab, deck = kinds["cab"], kinds["deck"]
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
        # panel でない形は、この検査の絵の位置・色を通らないので、専用の検査（TestCoalTruck・TestBoxTrucks）が要る
        others = {s["name"] for s in self.mod.VEHICLES if s["style"] != "panel"}
        self.assertEqual(others, {TestCoalTruck.NAME} | set(TestBoxTrucks.TRUCKS))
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
            assert_clean(self, img, spec["name"])

    def test_values_match_docs_table(self):
        # docs/vehicles.md の「道路の車両」の表の値と、VEHICLES の値が同じ
        for spec in self.mod.VEHICLES:
            assert_docs_values(self, spec["name"], spec, spec["length"])
            self.assertEqual(doc_of(spec["name"])["freight"].strip("`"), spec["freight"], spec["name"])

    def test_standards_table_matches_specs(self):
        # docs/standards.md の 4 章「大きさ」の表の目標 px と length が、描くスクリプトの値と同じ
        rows = standards_rows()
        labels = {"pak256_bus": "バス", "pak256_mail_truck": "郵便のトラック", "pak256_coal_truck": "石炭のトラック",
                  "pak256_log_truck": "長物用のトラック", "pak256_furniture_truck": "混載用のトラック"}
        for spec in self.mod.VEHICLES:
            row = labels[spec["name"]]
            self.assertEqual(rows[row], (spec["target_px"], spec["length"]), row)

    def test_sample_bus_has_the_bus_size(self):
        # 見本のバスは pak256_bus と同じ大きさ
        sample = load_draw_bus()
        bus = next(v for v in self.mod.VEHICLES if v["name"] == "pak256_bus")
        self.assertEqual((sample.LENGTH, sample.SCALE), (bus["length"], bus["scale"]))
        self.assertEqual((sample.WIDTH_M, sample.HEIGHT_M), (bus["width_m"], bus["parts"][0][2]))

    def test_screen_size_is_twice_the_reference(self):
        # 画面の大きさが、pak128 の手本の 2 倍の目標に合う（長さは length の丸めで ±6px、幅・高さは ±2px）
        for spec in self.mod.VEHICLES:
            img = Image.open(os.path.join(ROAD_DIR, spec["dir"], spec["stem"] + ".png")).convert("RGBA")
            for got, want, tol, key in zip(screen_size(img, V.CELL), spec["target_px"], (6, TOL, TOL), ("長さ", "幅", "高さ")):
                self.assertLessEqual(abs(got - want), tol, f"{spec['name']} {key}: {got} 目標 {want}")

    def test_translations(self):
        assert_translated(self, [spec["name"] for spec in self.mod.VEHICLES])


if __name__ == "__main__":
    unittest.main()
