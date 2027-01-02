"""船（旅客船・貨物船・大型の 2 隻・はしけと押し船・海の船）の検査（docs/vehicles.md の「船」。#154・#1277）。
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
    HEAD_LIGHT, NIGHT_LIGHTS, PLAYER1, PLAYER2, TAIL_LIGHT, TOL, V, VEHICLE_DIR, assert_clean, assert_docs_values, assert_even_windows, assert_translated,
    doc_of, docs_names, lit_windows, load_module, player_allow,
)

WATER_DIR = os.path.join(VEHICLE_DIR, "water")


class TestShips(unittest.TestCase):
    """船（旅客船・貨物船。#154、大型フェリー #538）。表・length・セル・水路の中心の位置・基準点・特別な色・docs の表と訳。"""

    @classmethod
    def setUpClass(cls):
        cls.mod = load_module("draw_ships", "vehicle", "water", "draw_ships.py")

    def each(self):
        for spec in self.mod.VEHICLES:
            d = os.path.join(WATER_DIR, spec["dir"])
            with open(os.path.join(d, spec["stem"] + ".yaml"), encoding="utf-8", newline="") as f:
                raw = f.read().replace("\r\n", "\n")
            img = Image.open(os.path.join(d, spec["stem"] + ".png")).convert("RGBA")
            yield spec, raw, yaml.safe_load(raw), img

    @staticmethod
    def length(spec):
        # 中型船（60m 以下）は実物比例、大型船（130m 以上）は 0.47 倍（site/spec/ship.md）
        large = spec["real_length_m"] >= 130
        return V.length_units(spec["real_length_m"] * (0.47 if large else 1))

    @staticmethod
    def cell_and_pad(spec):
        return (768, 256) if spec["real_length_m"] >= 130 else (512, 128)

    def test_anchor_is_midship(self):
        # 基準点は胴の真ん中（大型船は判断 358、中型船は判断 396）。画面の横向き（ne・sw）では、絵の左右の端が基準点から同じだけ離れる。
        # 描くスクリプトの座標を使わず、256 のセルの基準点の x（128）に位置合わせのずれを足して比べる
        ships = list(self.each())
        self.assertTrue(ships)
        for spec, _, _, img in ships:
            if spec["name"] == "pak256_push_tug":
                continue   # 押し船の基準点は胴の真ん中でない（下の test_push_tug_meets_the_barge で、別の決まりどおりかを見る）
            cell, pad = self.cell_and_pad(spec)
            for d in ("ne", "sw"):
                i = V.DIRECTIONS.index(d)
                box = img.crop((i * cell, 0, (i + 1) * cell, cell)).getchannel("A").getbbox()
                self.assertLessEqual(abs((box[0] + box[2]) / 2 - (pad + 128)), TOL, f"{spec['name']} {d}: {box}")

    def test_push_tug_meets_the_barge(self):
        # 本体は、編成の車両を length の分だけ間を空けて並べる。はしけ（length 14・基準点は胴の真ん中）の船尾は基準点の 7 単位後ろで、
        # 次の押し船の基準点は 14 単位後ろに来る。押し船の船首を基準点の 7 単位前に置くと、船首がはしけの船尾にちょうど着く。
        # 押し船は length 9 なので、胴の真ん中が基準点だと 2.5 単位（28px）離れて見える（#1277）
        spec, _, table, img = next(x for x in self.each() if x[0]["name"] == "pak256_push_tug")
        barges = [t["length"] for s, _, t, _ in self.each() if s.get("role") == "barge"]
        self.assertEqual(set(barges), {14})
        cell, pad = self.cell_and_pad(spec)
        front = barges[0] / 2 * V.PX_PER_UNIT_SIDE
        back = (table["length"] - barges[0] / 2) * V.PX_PER_UNIT_SIDE
        for d, sgn in (("ne", 1), ("sw", -1)):
            i = V.DIRECTIONS.index(d)
            box = img.crop((i * cell, 0, (i + 1) * cell, cell)).getchannel("A").getbbox()
            ends = (box[2], box[0]) if sgn > 0 else (box[0], box[2])
            self.assertLessEqual(abs(ends[0] - (pad + 128 + sgn * front)), TOL, f"船首 {d}: {box}")
            self.assertLessEqual(abs(ends[1] - (pad + 128 - sgn * back)), TOL, f"船尾 {d}: {box}")

    def test_convoy_constraints(self):
        # はしけは前に（無し・はしけ）・後ろに（はしけ・押し船）、押し船は前にはしけだけ・後ろは無し。ほかの船は指定を持たない
        tables = {s["name"]: (s.get("role"), t) for s, _, t, _ in self.each()}
        barges = [n for n, (role, _) in tables.items() if role == "barge"]
        self.assertEqual(set(barges), {"pak256_barge_bulk", "pak256_barge_oil", "pak256_barge_log", "pak256_barge_furniture", "pak256_barge_steel"})
        for name, (role, table) in tables.items():
            with self.subTest(name):
                if role is None:
                    self.assertNotIn("constraint", table)
                    continue
                prev, nxt = (list(table["constraint"][k].values()) for k in ("prev", "next"))
                self.assertEqual(prev, ["none", *barges] if role == "barge" else barges)
                self.assertEqual(nxt, [*barges, "pak256_push_tug"] if role == "barge" else ["none"])

    def test_bow_is_ahead_of_anchor(self):
        # 胴の真ん中の検査は前後が逆でも通るので、船首の先が基準点より進む向きの前にあることを別に見る
        for spec in self.mod.VEHICLES:
            for d in V.DIRECTIONS:
                x, y = self.mod.Frame(spec, d).ground(0.0, 0.0)
                hx, hy = V.HEADING[d]
                self.assertGreater(x * hx + y * hy, 0, f"{spec['name']} {d}")

    def test_tables(self):
        self.assertEqual({s["name"] for s in self.mod.VEHICLES}, docs_names("船"))
        for spec, raw, table, img in self.each():
            self.assertEqual(raw, self.mod.yaml_lines(spec), spec["name"])
            self.assertEqual(table["waytype"], "water")
            self.assertEqual(table["length"], self.length(spec))
            cell, pad = self.cell_and_pad(spec)
            self.assertEqual(table["cell_size"], cell)
            rows = self.sheet_rows(spec)
            self.assertEqual(img.size, (cell * len(V.DIRECTIONS), cell * rows))
            for i, d in enumerate(V.DIRECTIONS):
                self.assertEqual(table["emptyimage"][d], f"{spec['stem']}.0.{i},-{pad},-{pad}")

    def test_cells_at_rule_position(self):
        # 船体（水面の高さの輪郭）の外接枠が、水路の中心の決まりの位置と合い、セルに収まる
        for spec, _, _, img in self.each():
            cell, _ = self.cell_and_pad(spec)
            for i, d in enumerate(V.DIRECTIONS):
                fr = self.mod.Frame(spec, d)
                xs = [fr.P(p, z)[0] / self.mod.SS for p in self.mod.hull_of(spec) for z in (0.0, spec["hull_z"])]
                box = img.crop((i * cell, 0, (i + 1) * cell, cell)).getchannel("A").getbbox()
                self.assertIsNotNone(box, d)
                self.assertLessEqual(abs(box[0] - min(xs)), TOL, f"{spec['name']} {d} 左: {box} {min(xs)}")
                self.assertLessEqual(abs(box[2] - max(xs)), TOL, f"{spec['name']} {d} 右: {box} {max(xs)}")
                self.assertTrue(box[0] > 0 and box[1] > 0 and box[2] < cell and box[3] < cell, f"{d}: セルからはみ出す {box}")

    @staticmethod
    def sheet_rows(spec):
        """シートの行の数。空の 1 行と、積んだ絵を貨物ごとに 1 行。"""
        return 1 + (len(spec.get("freight_types") or (1,)) if spec.get("freight_image") else 0)

    def test_laden_row_differs_and_fits_the_hull(self):
        # 積んだ絵（1 行目から。貨物ごと）は、どの向きでも空の絵（0 行目）とも、ほかの貨物の絵とも違い、外接枠は同じ（倉の中に積むので輪郭は変わらない。#765。船体を沈める船も、沈む量は 2px まで。#1277）
        laden = [x for x in self.each() if x[0].get("freight_image")]
        self.assertTrue(laden)
        for spec, _, _, img in laden:
            cell, _ = self.cell_and_pad(spec)
            for i, d in enumerate(V.DIRECTIONS):
                empty, *loads = (img.crop((i * cell, r * cell, (i + 1) * cell, (r + 1) * cell)) for r in range(self.sheet_rows(spec)))
                self.assertEqual(len({im.tobytes() for im in (empty, *loads)}), len(loads) + 1, f"{spec['name']} {d}")
                for full in loads:
                    self.assertIsNotNone(full.getchannel("A").getbbox(), f"{spec['name']} {d}")
                    for a, b in zip(empty.getchannel("A").getbbox(), full.getchannel("A").getbbox()):
                        self.assertLessEqual(abs(a - b), TOL, f"{spec['name']} {d}")

    def test_freight(self):
        for spec, _, table, _ in self.each():
            self.assertEqual(table["freight"], doc_of(spec["name"])["freight"].strip("`"), spec["name"])
            # 積んだ絵（freightimage）は、描くスクリプトの表の freight_image の船だけが持つ
            self.assertEqual("freightimage" in table, bool(spec.get("freight_image")), spec["name"])
            # 描くスクリプトの表と一緒に消しても落ちるように、今の貨物船と旅客の船は決めておく
            if spec["name"] == "pak256_cargo_ship":
                self.assertIn("freightimage", table, spec["name"])
            if spec["name"] in ("pak256_cargo_ship", "pak256_barge_bulk"):
                self.assertEqual(table["freightimagetype"], {0: "Kohle", 1: "Eisenerz", 2: "grain"})   # 鉄鉱石に石炭の黒い山を出さない（#1185）
            if spec["name"] == "pak256_barge_log":
                self.assertEqual(table["freightimagetype"], {0: "Holz", 1: "Bretter"})
            if spec.get("role") == "barge" or spec["name"] in ("pak256_mail_ship", "pak256_freighter"):
                self.assertIn("freightimage", table, spec["name"])
            if table["freight"] == "Passagiere":
                self.assertNotIn("freightimage", table, spec["name"])

    # 向き（V.DIRECTIONS の順）ごとの、灯る窓の数。光らせない窓（操舵室・船橋・舷窓・隠れる窓）が光っても、窓が減っても落ちる
    LIT_WINDOWS = {"pak256_ferry": (11, 11, 8, 3, 11, 11, 8, 3), "pak256_cargo_ship": (3, 6, 3, 0, 6, 3, 3, 3),
                   "pak256_large_ferry": (63, 61, 54, 9, 61, 63, 54, 7), "pak256_liner": (67, 69, 61, 6, 69, 67, 61, 8),
                   "pak256_push_tug": (3, 3, 3, 0, 3, 3, 3, 0), "pak256_tanker": (4, 8, 4, 0, 8, 4, 4, 4),
                   "pak256_mail_ship": (2, 2, 2, 0, 2, 2, 2, 0), "pak256_freighter": (4, 4, 4, 0, 4, 4, 4, 0),
                   "pak256_ship_container": (6, 6, 6, 0, 6, 6, 6, 0), "pak256_ship_catamaran": (9, 13, 9, 0, 13, 9, 9, 4)}

    def test_night_lights(self):
        """夜の灯り（#963）: 前が見える向きは白い灯だけ、後ろが見える向きは赤い灯だけ、真横はどちらも無い。客室の窓は角が欠けない。"""
        for spec, _, _, img in self.each():
            if spec.get("role") == "barge":   # はしけは動力も人の居る所も無く、灯りを持たない
                self.assertNotIn("night_lights", spec, spec["name"])
                self.assertFalse({p[:3] for p in img.getdata() if p[3]} & {HEAD_LIGHT, TAIL_LIGHT}, spec["name"])
                self.assertEqual(lit_windows(img), [], spec["name"])
                continue
            self.assertTrue(spec["night_lights"], spec["name"])
            cell, _ = self.cell_and_pad(spec)
            for row in range(img.height // cell):
                for i, d in enumerate(V.DIRECTIONS):
                    one = img.crop((i * cell, row * cell, (i + 1) * cell, (row + 1) * cell))
                    with self.subTest(spec["name"], row=row, d=d):
                        colors = [p[:3] for p in one.getdata() if p[3]]
                        head, tail = colors.count(HEAD_LIGHT), colors.count(TAIL_LIGHT)
                        self.assertTrue(4 <= head <= 9 if d in ("s", "se", "e") else head == 0, f"前の灯 {head}")
                        self.assertTrue(4 <= tail <= 9 if d in ("w", "n", "nw") else tail == 0, f"船尾の灯 {tail}")
                        self.assertEqual(len(lit_windows(one)), self.LIT_WINDOWS[spec["name"]][i])
                        assert_even_windows(self, one, f"{spec['name']} {d}")

    # 会社の色2 の所が 1 画素も見えない船と向き。押し船は、正面（se）で低い 2 本の煙突が高い操舵室の後ろに隠れる（承認した見本のまま。#1277）
    SUB_HIDDEN = {("pak256_push_tug", "se")}

    def test_no_special_colors_and_binary_alpha(self):
        for spec, _, _, img in self.each():
            assert_clean(self, img, spec["name"], allow=player_allow(spec) | (NIGHT_LIGHTS if spec.get("night_lights") else frozenset()))
            # 会社の色 1（船体）と色 2（煙突）が 8 方向すべてにある（#822）
            cell, _ = self.cell_and_pad(spec)
            for row in range(img.height // cell):
                for i in range(8):
                    cols = {(r << 16 | g << 8 | b) for _, (r, g, b, a) in img.crop((i * cell, row * cell, (i + 1) * cell, (row + 1) * cell)).getcolors(cell * cell) if a}
                    self.assertTrue(cols & PLAYER1, f"{spec['name']} 行{row} 向き{i}: 色1 無し")
                    if (spec["name"], V.DIRECTIONS[i]) in self.SUB_HIDDEN:
                        self.assertFalse(cols & PLAYER2, f"{spec['name']} 向き{i}: 色2 が見えるようになった（SUB_HIDDEN から外す）")
                    elif spec.get("role") != "barge":   # はしけは煙突が無いので色1 だけ
                        self.assertTrue(cols & PLAYER2, f"{spec['name']} 行{row} 向き{i}: 色2 無し")

    def test_values_match_docs_table_and_translations(self):
        for spec in self.mod.VEHICLES:
            assert_docs_values(self, spec["name"], spec, self.length(spec))
        assert_translated(self, [spec["name"] for spec in self.mod.VEHICLES])


if __name__ == "__main__":
    unittest.main()
