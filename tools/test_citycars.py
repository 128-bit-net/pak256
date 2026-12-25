"""街の車（objects/citycar/citycars/。docs/vehicles.md の「街の車」）の検査。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"

- 表（yaml）が draw_citycars.py の出力と同じで、citycar のキーと 8 方向の絵があること（絵は Blender で描くので、CI では描き直さない）。
- 画面の大きさが決めた値（1930 年の 3 台は手本の 2 倍。docs/standards.md の 4 章）で、8 方向が決まりの位置（右側の車線・前の端が基準点）に描かれていること（±3px）。
- makeobj の特別な色が（夜の前照灯・尾灯のほかに）混じらず、透明は α = 0 であること。docs/vehicles.md の表と、訳（ja・en）があること。
Pillow と PyYAML が要る（tools/requirements.txt）。
"""
import importlib.util
import os
import sys
import unittest

import yaml
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import vehicles as V  # noqa: E402
from specialcolors import SPECIAL  # noqa: E402
from vehicle_testlib import NIGHT_LIGHTS, assert_lamps_by_direction  # noqa: E402

CAR_DIR = os.path.join(ROOT, "objects", "citycar", "citycars")
TOL = 2

_spec = importlib.util.spec_from_file_location("draw_citycars", os.path.join(CAR_DIR, "draw_citycars.py"))
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def sheet(spec):
    return Image.open(os.path.join(CAR_DIR, spec["stem"] + ".png")).convert("RGBA")


def bbox(img):
    return img.getchannel("A").point(lambda a: 255 if a else 0).getbbox()


def cell(img, i):
    return img.crop((i * V.CELL, 0, (i + 1) * V.CELL, V.CELL))


class TestCityCars(unittest.TestCase):
    def test_names_are_unique(self):
        self.assertEqual(len(D.CARS), 12)
        self.assertEqual(len({s["name"] for s in D.CARS}), len(D.CARS))

    def test_old_names_are_kept(self):
        # 保存データが名前で引く
        names = {s["name"] for s in D.CARS}
        self.assertLessEqual({"pak256_citycar_small", "pak256_citycar_sedan", "pak256_citycar_large"}, names)

    def test_every_year_has_a_car(self):
        # 本体は年代が有効なとき、intro <= 今 < retire の車だけを出す。空の年があると街の車が出ない
        for year in range(1930, 2100):
            usable = [s for s in D.CARS if s["intro_year"] <= year < (s["retire_year"] or 2999)]
            self.assertGreaterEqual(len(usable), 3, year)

    def test_each_screen_year_has_its_own_era(self):
        # issue #1203 の受け入れ条件: 1930・1970・2000・2020 年は、それぞれの年代の 3 台だけ
        eras = {
            1930: {"small", "sedan", "large"},
            1970: {"compact_1960", "sedan_1960", "wagon_1960"},
            2000: {"hatchback_1990", "sedan_1990", "minivan_1990"},
            2020: {"tall_2015", "suv_2015", "electric_2015"},
        }
        for year, stems in eras.items():
            usable = {s["stem"] for s in D.CARS if s["intro_year"] <= year < (s["retire_year"] or 2999)}
            self.assertEqual(usable, stems, year)

    def test_sheets_are_all_different(self):
        self.assertEqual(len({sheet(s).tobytes() for s in D.CARS}), len(D.CARS))

    def test_tables_are_what_the_script_writes(self):
        for spec in D.CARS:
            text = read(os.path.join(CAR_DIR, spec["stem"] + ".yaml"))
            self.assertEqual(text, D.yaml_lines(spec), spec["name"])
            t = yaml.safe_load(text)
            self.assertEqual(t["obj"], "citycar")
            self.assertEqual(set(t["image"]), set(V.DIRECTIONS))
            self.assertEqual(t.get("retire_year"), spec["retire_year"])

    def test_sheet_has_eight_different_cells(self):
        for spec in D.CARS:
            img = sheet(spec)
            self.assertEqual(img.size, (V.CELL * len(V.DIRECTIONS), V.CELL), spec["name"])
            self.assertEqual(len({cell(img, i).tobytes() for i in range(len(V.DIRECTIONS))}), len(V.DIRECTIONS), spec["name"])

    def test_screen_size(self):
        for spec in D.CARS:
            if "ref_px" in spec:
                for got, ref in zip(spec["target_px"], spec["ref_px"]):
                    self.assertLessEqual(abs(got - ref * 2), 1, spec["name"])
            img = sheet(spec)
            sw = bbox(cell(img, V.DIRECTIONS.index("sw")))
            se = bbox(cell(img, V.DIRECTIONS.index("se")))
            L, W = sw[2] - sw[0], se[2] - se[0]
            H = (sw[3] - sw[1]) - W / 2
            for got, want in zip((L, W, H), spec["target_px"]):
                self.assertLessEqual(abs(got - want), TOL + 1, f"{spec['name']} {(L, W, H)}")

    def test_cells_at_rule_position(self):
        for spec in D.CARS:
            img = sheet(spec)
            _, _, height = D.size_m(spec)
            for i, direction in enumerate(V.DIRECTIONS):
                pts = [V.to_screen(x, y, z) for x, y in D.footprint(spec, direction) for z in (0.0, height)]
                want = (min(p[0] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
                box = bbox(cell(img, i))
                got = (box[0], box[2], box[3])
                inward = (got[0] - want[0], want[1] - got[1], want[2] - got[2])
                # 丸い屋根・泥よけ・後ろの予備の車輪は、決まりの箱の角より内側になる（Blender の絵。最大 2.7px。#939）。はみ出しは ±2px のまま
                for d in inward:
                    self.assertTrue(-TOL <= d <= TOL + 1, f"{spec['name']} {direction}: {got} != {want}")

    def test_no_special_colors_and_binary_alpha(self):
        for spec in D.CARS:
            data = sheet(spec).tobytes()
            for i in range(0, len(data), 4):
                r, g, b, a = data[i:i + 4]
                self.assertIn(a, (0, 255))
                if a:
                    self.assertNotIn(r << 16 | g << 8 | b, SPECIAL - NIGHT_LIGHTS)

    def test_night_lights_by_direction(self):
        # 前照灯は前・尾灯は後ろに見え、窓は光らせない（#963）
        for spec in D.CARS:
            img = sheet(spec)
            for i, d in enumerate(V.DIRECTIONS):
                assert_lamps_by_direction(self, cell(img, i), d, spec["name"])

    def test_values_match_docs_table_and_translations(self):
        doc = read(os.path.join(ROOT, "docs", "vehicles.md"))
        ja = read(os.path.join(ROOT, "text", "ja.tab")).splitlines()
        en = read(os.path.join(ROOT, "text", "en.tab")).splitlines()
        for spec in D.CARS:
            name = spec["name"]
            row = next(ln for ln in doc.splitlines() if ln.startswith(f"| `{name}` |"))
            cols = [c.strip() for c in row.strip("|").split("|")]
            ja_name, en_name = (s.strip() for s in cols[1].split(" / "))
            self.assertEqual(cols[2], f"`{spec['reference']}`" if "reference" in spec else "—")
            self.assertEqual(cols[3:], [str(spec["distributionweight"]), str(spec["speed"]), str(spec["intro_year"]),
                                        str(spec["retire_year"] or "—")])
            self.assertEqual(ja[ja.index(name) + 1], ja_name)
            self.assertEqual(en[en.index(name) + 1], en_name)


if __name__ == "__main__":
    unittest.main()
