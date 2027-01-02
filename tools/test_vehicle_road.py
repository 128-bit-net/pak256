"""道路の車両の検査（docs/vehicles.md の「道路の車両」）。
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
from vehicle_testlib import (NIGHT_LIGHTS,   # noqa: E402
    PLAYER1,
    PLAYER2,
    TOL, V, VALUE_KEYS, VEHICLE_DIR, assert_clean, assert_docs_values, assert_lamps_by_direction,
    HEAD_LIGHT, TAIL_LIGHT, WINDOW_LIGHT,
    assert_translated, doc_of, docs_names, load_module, player_allow, screen_size, standards_rows,
)

ROAD_DIR = os.path.join(VEHICLE_DIR, "road")


def load_draw_vehicles():
    return load_module("draw_vehicles", "vehicle", "road", "draw_vehicles.py")


DRIVERLESS = ("pak256_road_coal_truck_2040", "pak256_road_furniture_truck_2040")  # 無人運転（#1775）
SAME_LOADED = ("pak256_oil_truck", "pak256_road_oil_truck_1995")


class TestBoxTrucks(unittest.TestCase):
    """石炭のトラックと長物用のトラック（積み荷ごとの絵が 2 つ）・混載用のトラック（積んだ絵が 1 つ）（#249）。"""

    # name: (フォルダ, 積み荷ごとの絵の貨物。無ければ None, 分類を決める貨物)
    TRUCKS = {
        "pak256_coal_truck": ("coal_truck", ("Kohle", "Eisenerz", "grain"), "Kohle"),  # 炭鉱が出し、発電所・製鉄所が受ける貨物と、同じ分類の鉄鉱石（#1185）
        "pak256_log_truck": ("log_truck", ("Holz", "Bretter"), "Holz"),
        "pak256_furniture_truck": ("furniture_truck", ("Moebel", "canned_food"), "Moebel"),
        "pak256_coal_truck_2": ("coal_truck_2", ("Kohle", "Eisenerz", "grain"), "Kohle"),
        "pak256_steel_truck": ("steel_truck", None, "Stahl"),  # 分類 0（専用）の貨物なので、積んだ絵は 1 つ（#1185）
        "pak256_log_truck_2": ("log_truck_2", ("Holz", "Bretter"), "Holz"),
        "pak256_furniture_truck_2": ("furniture_truck_2", ("Moebel", "canned_food"), "Moebel"),
        "pak256_coal_truck_3": ("coal_truck_3", ("Kohle", "Eisenerz", "grain"), "Kohle"),  # 3 代目の 3 台（#1775）
        "pak256_log_truck_3": ("log_truck_3", ("Holz", "Bretter"), "Holz"),
        "pak256_furniture_truck_3": ("furniture_truck_3", ("Moebel", "canned_food"), "Moebel"),
        "pak256_road_steel_truck_1995": ("road_steel_truck_1995", None, "Stahl"),  # 鋼材とタンクの 2 代目（#1775）
        "pak256_road_oil_truck_1995": ("road_oil_truck_1995", None, "Oel"),
        "pak256_road_coal_truck_2040": ("road_coal_truck_2040", ("Kohle", "Eisenerz", "grain"), "Kohle"),  # 無人運転の 2 両（#1775）
        "pak256_road_furniture_truck_2040": ("road_furniture_truck_2040", ("Moebel", "canned_food"), "Moebel"),
        "pak256_coal_truck_1930": ("coal_truck_1930", ("Kohle", "Eisenerz", "grain"), "Kohle"),  # ボンネット型の 4 台（#1290）
        "pak256_log_truck_1930": ("log_truck_1930", ("Holz", "Bretter"), "Holz"),
        "pak256_steel_truck_1930": ("steel_truck_1930", None, "Stahl"),
        "pak256_furniture_truck_1930": ("furniture_truck_1930", ("Moebel", "canned_food"), "Moebel"),
        "pak256_mail_truck_1930": ("mail_truck_1930", None, "Post"),
        "pak256_oil_truck": ("oil_truck", None, "Oel"),  # タンクの中は見えないので積んだ絵は空と同じ形（#1087）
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
            if n in NO_CARGO:
                self.assertNotIn("freightimage", t)
            elif types:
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
        # 長物用は木材と板（どちらも分類 6）、混載用は家具と加工食品（分類 1）。本体は分類で積み荷を受けるので、積み荷ごとの絵の貨物も同じ分類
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
                cab_top = kinds.get("roof", cab)[4]  # 鼻のある車は、"cab" が低い鼻で、運転台の高さは "roof"（#1290）
                self.assertAlmostEqual(cab[0], 0.0, msg=n)
                if n in DRIVERLESS:  # 運転台の無い車は、低い前後の端の部品（"cab"・"end"）と、間の荷台。荷と屋根は端より高い（#1775）
                    self.assertAlmostEqual(kinds["end"][1], -length_m, places=6, msg=n)
                    self.assertAlmostEqual(kinds["end"][0], deck[1], places=6, msg=n)
                    cab_top = 3.0
                else:
                    self.assertAlmostEqual(deck[1], -length_m, places=6, msg=n)
                self.assertAlmostEqual(cab[1], deck[0], msg=n)
                for p in parts:
                    if p[6] in self.mod.LOAD_KINDS:
                        self.assertLessEqual(p[0], deck[0] + 1e-9, n)
                        self.assertGreaterEqual(p[1], deck[1] - 1e-9, n)
                        self.assertLessEqual(p[2], deck[2], n)
                        self.assertGreaterEqual(p[3], deck[4] - 1e-9, n)  # 荷台の上に載る
                        self.assertLessEqual(p[4], cab_top, n)  # 運転席より高くしない（見通しと外接枠）

    def test_sheet_size_and_rows(self):
        for spec, _, img, _, types, _ in self.each():
            rows = 1 if spec["name"] in NO_CARGO else 1 + (len(types) if types else 1)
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

    def test_log_truck_stakes_rise_above_the_empty_deck(self):
        # 長物用は荷台の両側に支柱が立つので、空の絵の上端が、支柱の無い混載用より 4px 以上高い（s・e 向き。#844。運転台が同じ会社の色になった後も、空で形で見分ける）
        top = {}
        for spec, _, img, *_ in self.each():
            top[spec["name"]] = {d: img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL)).getchannel("A").getbbox()[1] for i, d in enumerate(V.DIRECTIONS)}
        for d in ("s", "e"):
            self.assertGreaterEqual(top["pak256_furniture_truck"][d] - top["pak256_log_truck"][d], 4, d)
            self.assertGreaterEqual(top["pak256_furniture_truck_1930"][d] - top["pak256_log_truck_1930"][d], 4, d)

    def test_rows_differ(self):
        # どの積んだ絵も空の絵と違い、積み荷ごとの絵どうしも違う（8 方向のうち 6 方向以上）
        for spec, _, img, *_ in self.each():
            def cell(row, i):
                return img.crop((i * V.CELL, row * V.CELL, (i + 1) * V.CELL, (row + 1) * V.CELL)).tobytes()
            rows = len(spec["boxes_rows"])
            if spec["name"] in SAME_LOADED:   # 中の見えない荷台は、積んだ行が空の行の写し
                for i in range(len(V.DIRECTIONS)):
                    self.assertEqual(cell(0, i), cell(1, i), f"{spec['name']} {V.DIRECTIONS[i]}")
                continue
            for a in range(rows):
                for b in range(a + 1, rows):
                    diff = sum(cell(a, i) != cell(b, i) for i in range(len(V.DIRECTIONS)))
                    self.assertGreaterEqual(diff, 6, f"{spec['name']} 行{a}と行{b}")

    def test_no_special_colors_and_binary_alpha(self):
        for spec, _, img, *_ in self.each():
            assert_clean(self, img, spec["name"], player_allow(spec) | NIGHT_LIGHTS)   # 運転台は会社の色1（#821）、夜の前照灯・尾灯（#963）

    def test_player_color_cab_in_every_row_and_direction(self):
        # 運転台は会社の色1。8 方向すべて・全行（空と積んだ絵）にある。荷台と積み荷は塗らない（会社の色2 も出ない）
        for spec, _, img, *_ in self.each():
            self.assertTrue(spec.get("player_body"), spec["name"])
            rows = img.height // V.CELL
            for r in range(rows):
                for i, d in enumerate(V.DIRECTIONS):
                    cell = img.crop((i * V.CELL, r * V.CELL, (i + 1) * V.CELL, (r + 1) * V.CELL))
                    colors = {p[:3] for p in cell.getdata() if p[3]}
                    keys = {c[0] << 16 | c[1] << 8 | c[2] for c in colors}
                    n = sum(1 for p in cell.getdata() if p[3] and (p[0] << 16 | p[1] << 8 | p[2]) in PLAYER1)
                    # 積んだ絵の無い郵便のトラックは nw が 96 なので下限を下げる。実測は 259〜481（運転台だけ。荷台まで塗ると上の割合が大きく増える。実測の割合は 0.14〜0.32）
                    self.assertGreater(n, (80 if spec["name"] in NO_CARGO else 150), f"{spec['name']} 行{r} {d}: 運転台の会社の色1 が少ない")
                    total = sum(1 for p in cell.getdata() if p[3])
                    self.assertLess(n / total, 0.35, f"{spec['name']} 行{r} {d}: 会社の色1 が広すぎる（荷台まで塗っていないか）")
                    self.assertEqual(bool(keys & PLAYER2), spec["name"] in NO_CARGO and spec.get("player_sub", False), f"{spec['name']} 行{r} {d}")


# 積んだ絵の無いトラック（郵便。#1456）。会社の色2（箱の車体）を使う
NO_CARGO = ("pak256_mail_truck_1930",)


class TestHorseCarriages(unittest.TestCase):
    """1900 年の乗合馬車と荷馬車（#1410）。箱の寸法（horse_boxes）は、Blender のモデルが描く形の外接。"""

    # name: (フォルダ, 積み荷ごとの絵の貨物。無ければ None, シートの行数 = 空 + 積んだ絵)
    CARRIAGES = {
        "pak256_horse_omnibus": ("horse_omnibus", None, 1),
        "pak256_horse_wagon": ("horse_wagon", ("Kohle", "Eisenerz", "grain"), 4),
        "pak256_horse_log_wagon": ("horse_log_wagon", ("Holz", "Bretter"), 3),
        "pak256_horse_goods_wagon": ("horse_goods_wagon", ("Moebel", "canned_food"), 3),
        "pak256_horse_steel_wagon": ("horse_steel_wagon", None, 2),
        "pak256_horse_mail": ("horse_mail", None, 1),
    }

    @classmethod
    def setUpClass(cls):
        cls.mod = load_draw_vehicles()

    def each(self):
        for name, (stem, types, _) in self.CARRIAGES.items():
            spec = next(v for v in self.mod.VEHICLES if v["name"] == name)
            d = os.path.join(ROAD_DIR, stem)
            with open(os.path.join(d, stem + ".yaml"), encoding="utf-8", newline="") as f:
                text = f.read()
            yield spec, yaml.safe_load(text), text, Image.open(os.path.join(d, stem + ".png")).convert("RGBA"), stem, types

    def cell(self, img, row, i):
        return img.crop((i * V.CELL, row * V.CELL, (i + 1) * V.CELL, (row + 1) * V.CELL))

    def test_tables_and_sheets(self):
        for spec, t, text, img, stem, types in self.each():
            n = spec["name"]
            self.assertEqual(text, self.mod.yaml_lines(spec), n)
            self.assertEqual(spec["length"], V.length_from_px(spec["target_px"][0]), n)
            for key in VALUE_KEYS:
                self.assertEqual(t[key], spec[key], f"{n} {key}")
            rows = self.CARRIAGES[n][2]
            self.assertEqual(len(spec["boxes_rows"]), rows, n)
            self.assertEqual(img.size, (V.CELL * len(V.DIRECTIONS), V.CELL * rows), n)
            self.assertEqual("freightimage" in t, rows > 1, n)
            if types:
                self.assertEqual(len(types), rows - 1, n)
            if types:
                self.assertEqual(list(t["freightimagetype"].values()), list(types), n)
                for k in range(len(types)):
                    for i, d in enumerate(V.DIRECTIONS):
                        self.assertEqual(t["freightimage"][k][d], f"{stem}.{k + 1}.{i}")

    def test_cells_at_rule_position(self):
        for spec, _, _, img, _, _ in self.each():
            kh = spec["scale"][1]
            for row, parts in enumerate(spec["boxes_rows"]):
                for i, d in enumerate(V.DIRECTIONS):
                    pts = []
                    for part in parts:
                        pts += [V.to_screen(x, y, z * kh) for (x, y) in self.mod.corners(d, part) for z in (part[3], part[4])]
                    ex = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
                    box = self.cell(img, row, i).getchannel("A").getbbox()
                    self.assertIsNotNone(box, (spec["name"], row, d))
                    for g, e, name in zip(box, ex, ("left", "top", "right", "bottom")):
                        self.assertLessEqual(abs(g - e), TOL, f"{spec['name']} 行{row} {d} {name}: 絵 {box} 決まり {tuple(round(v, 1) for v in ex)}")

    def test_colors_and_lamps(self):
        for spec, _, _, img, _, types in self.each():
            n = spec["name"]
            assert_clean(self, img, n, player_allow(spec) | NIGHT_LIGHTS)
            for row in range(len(spec["boxes_rows"])):
                for i, d in enumerate(V.DIRECTIONS):
                    colors = [p[:3] for p in self.cell(img, row, i).getdata() if p[3]]
                    keys = [c[0] << 16 | c[1] << 8 | c[2] for c in colors]
                    # 馬が車体を隠す手前向き（se）の荷馬車は、会社の色がほとんど見えない
                    self.assertGreater(sum(k in PLAYER1 for k in keys), 0, f"{n} {row} {d}: 会社の色1")
                    if d != "se" or not spec.get("player_sub"):   # 郵便馬車の手前向きは荷室の前の壁（木の色）が見える
                        self.assertEqual(bool(set(keys) & PLAYER2), bool(spec.get("player_sub")), f"{n} {row} {d}: 会社の色2")
                    self.assertEqual(colors.count(HEAD_LIGHT), 0, f"{n} {row} {d}: 馬車に前照灯は無い")
                    tail = colors.count(TAIL_LIGHT)
                    if d in ("w", "n", "nw"):
                        self.assertGreaterEqual(tail, 4, f"{n} {row} {d}: 尾灯")
                    if d in ("s", "se", "e"):
                        self.assertEqual(tail, 0, f"{n} {row} {d}: 前の向きに尾灯")
                    lit = sum(1 for k in keys if k in (0x4D4D4D, 0x57656F))
                    if n == "pak256_horse_omnibus" and d not in ("se", "nw"):
                        self.assertGreaterEqual(lit, 40, f"{n} {row} {d}: 客室の窓")   # 側窓（夜に光る）
                    elif n == "pak256_horse_omnibus" and d == "nw":
                        self.assertEqual(lit, 0, f"{n} {row} {d}: 後ろの戸は光らせない")
                    else:
                        self.assertGreaterEqual(lit, 4, f"{n} {row} {d}: ランタン")

    def test_loaded_rows_differ_and_keep_the_lamps(self):
        for spec, _, _, img, _, types in self.each():
            rows = len(spec["boxes_rows"])
            for i, d in enumerate(V.DIRECTIONS):
                lamps = [{(x, y) for y in range(V.CELL) for x in range(V.CELL) if (p := self.cell(img, r, i).getpixel((x, y)))[3] and p[:3] in (TAIL_LIGHT, *WINDOW_LIGHT)}
                         for r in range(rows)]
                for r in range(1, rows):
                    self.assertEqual(lamps[r], lamps[0], f"{spec['name']} {r} {d}")
            for a in range(rows):
                for b in range(a + 1, rows):
                    diff = sum(self.cell(img, a, i).tobytes() != self.cell(img, b, i).tobytes() for i in range(len(V.DIRECTIONS)))
                    self.assertGreaterEqual(diff, 6, f"{spec['name']} 行{a}と行{b}")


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
        self.assertEqual(others, set(TestBoxTrucks.TRUCKS) | set(TestHorseCarriages.CARRIAGES))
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
            for i, d in enumerate(V.DIRECTIONS):
                self.assert_at_rule_position(spec, d, img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL)))

    def assert_at_rule_position(self, spec, d, cell):
        """cell の外接枠が、panel の車両 spec の d 向きの決まりの枠と ±TOL で合う。"""
        kw, kh = spec["scale"]
        whole = V.footprint(d, spec["length"], spec["width_m"] * kw, V.FRONT_UNITS)
        pts = []
        for t0, t1, height, *_ in spec["parts"]:
            for (x, y) in self.mod.part_corners(whole, t0, t1):
                pts += [V.to_screen(x, y, 0.0), V.to_screen(x, y, height * kh)]
        ex = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
        box = cell.getchannel("A").getbbox()
        self.assertIsNotNone(box, d)
        for g, e, name in zip(box, ex, ("left", "top", "right", "bottom")):
            self.assertLessEqual(abs(g - e), TOL, f"{spec['name']} {d} {name}: 絵 {box} 決まり {tuple(round(v, 1) for v in ex)}")

    def test_trial_cells_at_rule_position(self):
        # コミットした絵は Blender の物なので、--marker・--emulate-right で使う試験の絵（draw_cell）の位置はここで見る
        spec = next(v for v in self.mod.VEHICLES if v["name"] == "pak256_bus")
        for d in V.DIRECTIONS:
            self.assert_at_rule_position(spec, d, self.mod.draw_cell(spec, d, False))

    def test_nothing_painted_over_the_skirt(self):
        # 車輪の暗い帯はいちばん下なので、帯より下の画素に車体の赤は出ない。部分の後ろの面を手前向きと誤ると、前の面の上に塗り重なる（#116）
        # コミットした絵は Blender の物（#763。車輪や下回りがあるので、この見方は使わない）。試験の絵（draw_cell）の描く順を見る
        spec = next(v for v in self.mod.VEHICLES if v["name"] == "pak256_mail_truck")
        for d in V.DIRECTIONS:
            self.assertEqual(painted_over(self.mod.draw_cell(spec, d, False)), 0, f"{spec['name']} {d}")

    def test_no_special_colors_and_binary_alpha(self):
        for spec, _, img in self.each():
            allow = player_allow(spec) | (PLAYER1 if spec.get("player_band") else frozenset())   # バスは帯が色1、郵便のトラックは運転台が色1・箱が色2（#821）
            if spec.get("night_lights"):
                allow |= NIGHT_LIGHTS
            assert_clean(self, img, spec["name"], allow)

    def test_night_lights_by_direction(self):
        # どの道路の車両も、前照灯は前・尾灯は後ろに見える。側窓を光らせるのは客席のあるバスだけ（#963）。
        # 馬車は前照灯の無い油のランタンなので、TestHorseCarriages で見る
        for spec in self.mod.VEHICLES:
            if spec["style"] == "horse":
                continue
            img = Image.open(os.path.join(ROAD_DIR, spec["dir"], spec["stem"] + ".png")).convert("RGBA")
            for r in range(img.height // V.CELL):
                for i, d in enumerate(V.DIRECTIONS):
                    cell = img.crop((i * V.CELL, r * V.CELL, (i + 1) * V.CELL, (r + 1) * V.CELL))
                    assert_lamps_by_direction(self, cell, d, f"{spec['name']} {r} 行", windows=spec["freight"] == "Passagiere")

    def test_loaded_rows_keep_the_lamps(self):
        # 積んだ絵（freightimage の行）は空の絵と別の画像なので、荷を積んでも灯りが消えないように、行ごとの灯りの画素が同じことを見る（#963）
        for spec in self.mod.VEHICLES:
            img = Image.open(os.path.join(ROAD_DIR, spec["dir"], spec["stem"] + ".png")).convert("RGBA")
            for i, d in enumerate(V.DIRECTIONS):
                lamps = []
                for r in range(img.height // V.CELL):
                    cell = img.crop((i * V.CELL, r * V.CELL, (i + 1) * V.CELL, (r + 1) * V.CELL))
                    px = cell.load()
                    lamps.append({(x, y, px[x, y][:3]) for y in range(V.CELL) for x in range(V.CELL)
                                  if px[x, y][3] and px[x, y][:3] in (HEAD_LIGHT, TAIL_LIGHT)})
                for r in range(1, len(lamps)):
                    self.assertEqual(lamps[r], lamps[0], f"{spec['name']} {r} 行 {d}")

    def test_bus_retire_year(self):
        # 登場と引退の決まりは test_vehicle_eras.py。ここは値
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        city, bus = by_name["pak256_city_bus"], by_name["pak256_bus"]
        self.assertEqual((bus["retire_year"], city["runningcost"]), (1963, 77))  # 収支の上限（L* 80% 以内）のため。#721
        self.assertEqual((by_name["pak256_bus_1930"]["retire_year"], bus["intro_year"]), (1955, 1947))  # 後継の登場 + 8 年。#1290
        years = [by_name[f"pak256_{n}"]["retire_year"] for n in ("city_bus", "post_truck", "lowfloor_bus")]
        self.assertEqual(years, [2006, 2003, 2038])  # 後継の登場 + 8 年。#1775
        self.assertEqual([by_name[f"pak256_{n}"]["retire_year"] for n in ("steel_truck", "oil_truck")], [2003, 2003])  # 同上
        self.assertEqual([by_name[f"pak256_{n}"]["retire_year"] for n in ("coal_truck_3", "furniture_truck_3")], [2048, 2048])  # 無人運転の 2 両（2040）の 8 年後

    def test_truck_1930_years(self):
        # ボンネット型の 4 台は 1920〜1955 年（#1446）、その後の今の 4 台は 1947 年から（引退 = 後継の登場 + 8 年。#1290）
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        for kind in ("coal", "log", "furniture", "steel"):
            old, now = by_name[f"pak256_{kind}_truck_1930"], by_name[f"pak256_{kind}_truck"]
            self.assertEqual((old["intro_year"], old["retire_year"], now["intro_year"]), (1920, 1955, 1947), kind)

    def test_player_color_band(self):
        # 会社の色の面（バスは窓の下。docs/player-color.md）は、指定した車両の 8 方向の全部で、車体の下寄り（車体全体は塗らない。窓から上は淡い灰。#821）
        specs = [(spec, img) for spec, _, img in self.each() if spec.get("player_band")]
        self.assertEqual([s["name"] for s, _ in specs], ["pak256_bus", "pak256_bus_1930", "pak256_city_bus", "pak256_lowfloor_bus", "pak256_electric_bus"])
        for spec, img in specs:
            for i, d in enumerate(V.DIRECTIONS):
                cell = img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL))
                px = cell.load()
                body = [(x, y) for y in range(V.CELL) for x in range(V.CELL) if px[x, y][3]]
                band = [y for x, y in body if (px[x, y][0] << 16 | px[x, y][1] << 8 | px[x, y][2]) in PLAYER1]
                self.assertTrue(0.05 < len(band) / len(body) < 0.3, f"{spec['name']} {d}: 帯の面積 {len(band)}/{len(body)}")
                self.assertGreater(sum(band) / len(band), sum(y for _, y in body) / len(body), f"{spec['name']} {d}: 帯が下寄りでない")

    def test_player_color_cab_and_box(self):
        # 運転台は会社の色1、郵便の箱の車体は会社の色2（#821）。8 方向すべてに両方の色がある。バスと違い車体全体は塗らない
        specs = [(spec, img) for spec, _, img in self.each() if spec.get("player_sub")]
        self.assertEqual([s["name"] for s, _ in specs], ["pak256_mail_truck", "pak256_post_truck", "pak256_post_truck_2"])
        for spec, img in specs:
            for i, d in enumerate(V.DIRECTIONS):
                cell = img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL))
                colors = [p[:3] for p in cell.getdata() if p[3]]
                one = sum(1 for c in colors if (c[0] << 16 | c[1] << 8 | c[2]) in PLAYER1)
                two = sum(1 for c in colors if (c[0] << 16 | c[1] << 8 | c[2]) in PLAYER2)
                # 色1 の実測は mail が 245〜521、post が 140〜230。post の nw（i=7）だけは運転台が箱に隠れて帯の端 15 画素ほど（この向きでは会社の色1 はほぼ見えず、箱の色2 が主役）
                floor = 10 if (spec["name"] in ("pak256_post_truck", "pak256_post_truck_2") and d == V.DIRECTIONS[7]) else (200 if spec["name"] == "pak256_mail_truck" else 100)
                self.assertGreater(one, floor, f"{spec['name']} {d}: 会社の色1（運転台・帯）が無い")
                self.assertGreater(two, 100, f"{spec['name']} {d}: 会社の色2（箱の車体）が無い")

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
