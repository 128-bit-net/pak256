"""線路の車両の検査（気動車・付随車・機関車・郵便車・貨車。docs/vehicles.md の「線路の車両」。#46・#259・#250）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
Pillow と PyYAML が要る（tools/requirements.txt）。

期待値は、描くスクリプトの車両の辞書（`VEHICLES`）の項目（積む物・動力・音・煙・連結・積んだ絵の有無・docs/standards.md の行）から出す。
名前・長さ・積む物を検査に決め打ちしない。郵便・貨物の車両は、辞書に 1 件足せば同じ検査に載る。
辞書で検査が書けることは、作り物の辞書（郵便車・貨車・機関車。表には載せない）で確かめる（TestRailChecksOnSyntheticSpecs）。
"""
import copy
import json
import os
import sys
import unittest

import yaml
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vehicle_testlib import (  # noqa: E402
    TOL, V, VEHICLE_DIR, assert_clean, assert_docs_values, assert_translated, doc_of, docs_names, load_module,
    screen_size, standards_rows,
)

RAIL_DIR = os.path.join(VEHICLE_DIR, "rail")
CELL = 512


class RailChecks(unittest.TestCase):
    """辞書 1 件ぶんの検査（表と絵）。本物の表と、作り物の辞書の両方に使う。"""

    mod = None
    waytype = "track"  # 狭軌の車両の検査（test_vehicle_narrow.py）は narrowgauge_track に替える

    def check_table(self, spec, table, known):
        """dat の表が、辞書から出した期待値と合う。known は連結の指定に書いてよい名前の集合。"""
        name = spec["name"]
        self.assertEqual(table["name"], name)
        self.assertEqual(table["waytype"], self.waytype, name)
        self.assertEqual(table["cell_size"], CELL, name)
        self.assertEqual(table["length"], V.length_units(spec["real_length_m"]), name)
        self.assertEqual(table["freight"], spec["freight"], name)
        self.assertEqual(table["payload"], spec["payload"], name)
        # 動力・音・煙は、辞書に書いた車両だけが表に持つ（動力のある車両だけが engine_type を持つ）
        for key in ("engine_type", "sound", "smoke"):
            self.assertEqual(key in table, key in spec, f"{name} {key}")
            if key in spec:
                self.assertEqual(table[key], spec[key], f"{name} {key}")
        self.assertEqual(table["power"] > 0, "engine_type" in spec, name)
        self.assertEqual(table["power"], spec["power"], name)
        # 連結: 先頭にならない車両だけが constraint[prev] を持ち、書いた名前は並べた順で、知っている車両だけ
        self.assertEqual("constraint" in table, "constraint_prev" in spec, name)
        if "constraint_prev" in spec:
            self.assertEqual(table["constraint"], {"prev": dict(enumerate(spec["constraint_prev"]))}, name)
            for prev in spec["constraint_prev"]:
                self.assertIn(prev, known, f"{name} の連結の指定: {prev}")
        # 向きごとの絵と、積んだ絵（freight_image の車両だけ。シートの 2 行目）
        self.assertEqual(list(table["emptyimage"]), list(V.DIRECTIONS), name)
        for i, d in enumerate(V.DIRECTIONS):
            self.assertEqual(table["emptyimage"][d], f"{spec['stem']}.0.{i},-128,-128", name)
        self.assertEqual("freightimage" in table, bool(spec.get("freight_image")), name)
        types = spec.get("freight_types")
        self.assertEqual("freightimagetype" in table, bool(types), name)
        if types:  # 積み荷ごとの絵: freightimage[番号][向き]（番号 n の絵はシートの n + 1 行目）と freightimagetype[番号]
            self.assertTrue(spec.get("freight_image"), name)
            self.assertEqual(list(table["freightimage"]), list(range(len(types))), name)
            self.assertEqual(table["freightimagetype"], dict(enumerate(types)), name)
            for n in range(len(types)):
                self.assertEqual(list(table["freightimage"][n]), list(V.DIRECTIONS), name)
                for i, d in enumerate(V.DIRECTIONS):
                    self.assertEqual(table["freightimage"][n][d], f"{spec['stem']}.{n + 1}.{i},-128,-128", name)
        elif spec.get("freight_image"):
            self.assertEqual(list(table["freightimage"]), list(V.DIRECTIONS), name)
            for i, d in enumerate(V.DIRECTIONS):
                self.assertEqual(table["freightimage"][d], f"{spec['stem']}.1.{i},-128,-128", name)

    def check_sheet(self, spec, img):
        """シートの行数（空の絵 + 積んだ絵）・特別な色・半透明・どの絵も空でない・線路の中心の位置。"""
        name = spec["name"]
        rows = self.mod.rows_of(spec)
        if spec.get("freight_types"):  # 空の絵 + 積み荷ごとの絵
            self.assertEqual(rows, 1 + len(spec["freight_types"]), name)
        self.assertEqual(img.size, (CELL * len(V.DIRECTIONS), CELL * rows), name)
        assert_clean(self, img, name)
        length = V.length_units(spec["real_length_m"])
        for row in range(rows):
            for i, d in enumerate(V.DIRECTIONS):
                box = img.crop((i * CELL, row * CELL, (i + 1) * CELL, (row + 1) * CELL)).getchannel("A").getbbox()
                self.assertIsNotNone(box, f"{name} 行 {row} {d}: 絵が空")
                self.assertTrue(box[0] > 0 and box[1] > 0 and box[2] < CELL and box[3] < CELL, f"{name} {d}: セルからはみ出す {box}")
                if row:  # 積んだ絵の形（荷の高さなど）は車体を足す PR が決める。ここでは空でないことだけ
                    continue
                kw, kh = V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE
                width_m, height_m, floor_m, bogie_width_m = self.mod.dims(spec)  # 車体の大きさは辞書の項目（無ければ気動車の値）
                whole = V.footprint(d, length, width_m * kw, V.FRONT_UNITS, centered=True)
                bogie = V.footprint(d, length - 3, bogie_width_m * kw, V.FRONT_UNITS - 1.5, centered=True)
                pts = []
                # 車体（床 〜 屋根）と、その下の台車（地面 〜 床。車体より狭い）
                groups = [(whole, (floor_m, height_m)), (bogie, (0.0,))]
                if spec.get("style") in ("steam", "electric"):  # 屋根が全長に続かない（煙突・パンタグラフなど）ので、箱の部品の外接で出す
                    groups = [(self.mod.box_corners(whole, *p[:4]), (p[4], p[5])) for p in spec["boxes_rows"][0]]
                    groups.append((bogie, (0.0,)))
                    # 部品の外接が、辞書の高さ（煙突の上）と幅（台枠の全幅）と合うこと（部品だけで外接を出すと辞書の値が検査から外れるため）
                    self.assertEqual(max(p[5] for p in spec["boxes_rows"][0]), height_m, name)
                    self.assertEqual((min(p[2] for p in spec["boxes_rows"][0]), max(p[3] for p in spec["boxes_rows"][0])), (0.0, 1.0), name)
                for corners, zs in groups:
                    for (x, y) in corners:
                        for z in zs:
                            sx, sy = V.to_screen(x, y, z * kh)
                            pts.append((sx + self.mod.PAD, sy + self.mod.PAD + V.RAIL_WHEEL_DROP_PX))
                ex = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
                for g, e, side in zip(box, ex, ("left", "top", "right", "bottom")):
                    self.assertLessEqual(abs(g - e), TOL, f"{name} {d} {side}: 絵 {box} 決まり {tuple(round(v, 1) for v in ex)}")


class TestRailVehicles(RailChecks):
    """線路の車両（気動車・付随車。#46）。表・512 のセル・線路の中心に描く位置・特別な色・docs の表。"""

    @classmethod
    def setUpClass(cls):
        cls.mod = load_module("draw_trains", "vehicle", "rail", "draw_trains.py")

    def each(self):
        for spec in self.mod.VEHICLES:
            d = os.path.join(RAIL_DIR, spec["dir"])
            with open(os.path.join(d, spec["stem"] + ".yaml"), encoding="utf-8", newline="") as f:
                raw = f.read()
            with Image.open(os.path.join(d, spec["stem"] + ".png")) as im:
                img = im.convert("RGBA")
            yield spec, raw, yaml.safe_load(raw), img

    def test_centered_footprint_has_no_lane_offset(self):
        # 線路の車両は車線のずれを付けない（本体は左側通行のずれを道路の車両にしか足さない）
        for d in V.DIRECTIONS:
            pts = V.footprint(d, 12, 2.8, 0, centered=True)
            mx = sum(p[0] for p in pts) / 4
            my = sum(p[1] for p in pts) / 4
            hx, hy = V.HEADING[d]
            # 中心は基準点から後ろへ length / 2 の所（横のずれが無い）
            self.assertAlmostEqual(mx, -hx * 6 / V.UNITS_PER_TILE, 6, d)
            self.assertAlmostEqual(my, -hy * 6 / V.UNITS_PER_TILE, 6, d)

    def test_names_match_docs(self):
        self.assertEqual({s["name"] for s in self.mod.VEHICLES}, docs_names("線路の車両"))

    def test_tables(self):
        known = {s["name"] for s in self.mod.VEHICLES}
        for spec, raw, table, _ in self.each():
            self.assertEqual(raw, self.mod.yaml_lines(spec), spec["name"])  # yaml は道具が書く物と同じ
            self.check_table(spec, table, known)

    def test_current_vehicles_keep_engine_sound_smoke_and_coupling(self):
        # 辞書と一緒に消しても落ちるように、今の 2 両は決めておく（船の検査と同じ。docs/vehicles.md の「線路の車両」）
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        railcar, trailer = by_name["pak256_railcar"], by_name["pak256_railcar_trailer"]
        self.assertEqual(railcar["runningcost"], 100)  # 手本の 166 の 0.6 倍（収支のレンジ。#722）
        for key, value in (("engine_type", "diesel"), ("sound", "pak256_railcar.wav"), ("smoke", "pak256_smoke_diesel")):
            self.assertEqual(railcar.get(key), value, key)
            self.assertNotIn(key, trailer, key)
        self.assertNotIn("constraint_prev", railcar)
        # 付随車は、気動車・付随車・機関車・郵便車の後ろにつながる（機関車でけん引する旅客の編成。#250。先頭にはならない）
        self.assertEqual(trailer.get("constraint_prev"),
                         ["pak256_railcar", "pak256_railcar_trailer", "pak256_diesel_loco", "pak256_mail_van", "pak256_diesel_loco_2",
                          "pak256_railcar_2", "pak256_railcar_trailer_2"])
        for spec in (railcar, trailer):
            self.assertNotIn("freight_image", spec)  # 旅客車は空の絵だけ
        # 音と煙の名前が、置き場に実在する
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.assertTrue(os.path.isfile(os.path.join(root, "sound", railcar["sound"])))
        with open(os.path.join(root, "objects", "smoke", "smoke.dat"), encoding="utf-8") as f:
            self.assertIn(f"name={railcar['smoke']}", f.read().replace(" ", ""))

    def test_loco_mail_van_and_wagons(self):
        # 機関車・郵便車・貨車（#250）。機関車だけが動力・音・煙を持って先頭になり、郵便車・貨車は機関車（などの後ろ）にしかつながらない。
        # docs/vehicles.md の「線路の車両」の「連結」と同じ
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        loco = by_name["pak256_diesel_loco"]
        self.assertEqual((loco["freight"], loco["payload"], loco["engine_type"], loco["smoke"]), ("None", 0, "diesel", "pak256_smoke_diesel"))
        self.assertNotIn("constraint_prev", loco)  # 先頭になれる
        self.assertNotIn("freight_image", loco)
        wagons = ("pak256_coal_wagon", "pak256_log_wagon", "pak256_mixed_wagon")
        pulled = ("pak256_diesel_loco", "pak256_mail_van") + wagons + ("pak256_steam_loco", "pak256_electric_loco", "pak256_diesel_loco_2", "pak256_electric_loco_2")  # 蒸気・電気・世代 2 のディーゼル・世代 2 の電気機関車は表の終わり（#668・#669・#698・#734）
        mail = by_name["pak256_mail_van"]
        self.assertEqual(mail["freight"], "Post")
        self.assertEqual(mail["constraint_prev"], ["pak256_diesel_loco", "pak256_railcar", "pak256_railcar_trailer", "pak256_mail_van",
                                                   "pak256_steam_loco", "pak256_passenger_coach", "pak256_passenger_coach_2", "pak256_electric_loco", "pak256_diesel_loco_2",
                                                   "pak256_railcar_2", "pak256_railcar_trailer_2", "pak256_electric_loco_2"])
        self.assertNotIn("freight_image", mail)  # 郵便は荷を絵で見せない（箱のまま）
        for name, freight in zip(wagons, ("Kohle", "Holz", "Moebel")):
            spec = by_name[name]
            self.assertEqual(spec["freight"], freight, name)
            self.assertEqual(spec["constraint_prev"], list(pulled), name)  # 気動車・付随車の後ろにはつながない
        for name in wagons + ("pak256_mail_van",):
            for key in ("engine_type", "sound", "smoke"):
                self.assertNotIn(key, by_name[name], f"{name} {key}")
            self.assertEqual(by_name[name]["power"], 0, name)
        # 貨車は空の絵と、積んだ絵を持つ。長物用は積み荷ごと（Holz と Bretter）、ほかは 1 つ
        self.assertEqual({n: self.mod.rows_of(by_name[n]) for n in wagons},
                         {"pak256_coal_wagon": 2, "pak256_log_wagon": 3, "pak256_mixed_wagon": 2})
        self.assertEqual(by_name["pak256_log_wagon"]["freight_types"], ("Holz", "Bretter"))

    def test_railcar_gen2(self):
        # 気動車の世代 2（#713）: 手本は Evil_P-100（56 人・100km/h・400kW）とその客車（102 人・100km/h）。先頭になれる・音と煙は世代 1 と同じ。
        # 今の気動車・付随車（世代 1）は後継の登場年 + 5〜10 年で引退する。速さは道の制限（pak256_rail の topspeed）を超えない
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        for old_name, new_name in (("pak256_railcar", "pak256_railcar_2"), ("pak256_railcar_trailer", "pak256_railcar_trailer_2")):
            old, new = by_name[old_name], by_name[new_name]
            self.assertTrue(new.get("blender"), new_name)  # 絵は Blender
            self.assertEqual((old["real_length_m"], old["standards"], new["freight"]), (new["real_length_m"], new["standards"], "Passagiere"), new_name)
            self.assertEqual(new["intro_year"], 1953, new_name)
            self.assertEqual(new["retire_year"], 1985, new_name)  # 広軌の気動車 2 形と同じ年（#751。収支の上限）。後は電車と機関車 + 客車
            self.assertTrue(5 <= old["retire_year"] - new["intro_year"] <= 10, old_name)
            for key in ("sound", "smoke", "engine_type"):
                self.assertEqual(new.get(key), old.get(key), f"{new_name} {key}")
        car, trailer = by_name["pak256_railcar_2"], by_name["pak256_railcar_trailer_2"]
        self.assertEqual((car["payload"], car["speed"], car["power"], car["gear"], car["weight"], car["cost"], car["runningcost"]),
                         (56, 100, 400, 116, 40, 11498000, 132))  # 運行費は手本の 263 の半分（#751）
        self.assertEqual((trailer["payload"], trailer["speed"], trailer["power"], trailer["weight"], trailer["cost"], trailer["runningcost"]),
                         (102, 100, 0, 25, 3760000, 51))
        self.assertNotIn("constraint_prev", car)  # 先頭になれる
        self.assertEqual(trailer["constraint_prev"], ["pak256_railcar", "pak256_railcar_trailer", "pak256_railcar_2", "pak256_railcar_trailer_2",
                                                      "pak256_diesel_loco", "pak256_mail_van", "pak256_diesel_loco_2"])
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "infra", "rail", "pak256_rail", "way.json"), encoding="utf-8") as f:
            topspeed = json.load(f)["dat"]["topspeed"]
        self.assertLessEqual(car["speed"], topspeed)
        self.assertLessEqual(trailer["speed"], topspeed)

    def test_a_passenger_railcar_and_a_passenger_trailer_can_be_bought_in_every_year(self):
        # 1930〜2040 年のどの年にも、買える旅客を運ぶ動力のある列車（気動車・電車・機関車 + 客車。docs/vehicle-eras.md の 2.3 の 1）と、
        # 旅客の付随車・客車がある（登場 ≦ 年 < 引退。引退年が無ければ引退しない）。気動車は 1985 年に無くなる（#751）
        specs = [s for s in self.mod.VEHICLES if s["freight"] == "Passagiere" and s["payload"] > 0]
        cars = [s for s in specs if s["power"] > 0]
        trailers = [s for s in specs if s["power"] == 0]
        self.assertEqual({s["name"] for s in cars}, {"pak256_railcar", "pak256_railcar_2", "pak256_emu", "pak256_emu_2"})  # 電車（#714。2 形は #735）も自走の旅客車
        def on_sale(group, year):
            return [s for s in group if s["intro_year"] <= year < s.get("retire_year", 3000)]

        for year in range(1930, 2041):
            self.assertTrue(on_sale(trailers, year), f"{year} 年に買える旅客の付随車・客車が無い")
            locos = {s["name"] for s in on_sale([s for s in self.mod.VEHICLES if s.get("engine_type") and s["payload"] == 0], year)}
            hauled = [c for c in on_sale(trailers, year) if locos & set(c.get("constraint_prev", ()))]
            self.assertTrue(on_sale(cars, year) or hauled, f"{year} 年に買える旅客の動力のある列車が無い")

    def test_steam_loco_and_passenger_coach(self):
        # 蒸気機関車（#668）: 動力は steam・煙と音を持つ・先頭になれる・炭水車を含む 1 両。客車: 旅客を積み、機関車（蒸気・ディーゼル）・郵便車・客車の後ろにつながる
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        steam = by_name["pak256_steam_loco"]
        self.assertEqual((steam["freight"], steam["payload"], steam["engine_type"], steam["smoke"]),
                         ("None", 0, "steam", "pak256_smoke_steam"))
        self.assertNotIn("constraint_prev", steam)
        self.assertEqual(steam["intro_year"], 1930)
        self.assertEqual(steam["retire_year"], 1968)  # 後継はディーゼル機関車 2 形・電気機関車 2 形（#751。収支の上限）
        coach = by_name["pak256_passenger_coach"]
        self.assertEqual((coach["freight"], coach["power"]), ("Passagiere", 0))
        self.assertEqual(coach["constraint_prev"],
                         ["pak256_steam_loco", "pak256_passenger_coach", "pak256_passenger_coach_2", "pak256_diesel_loco", "pak256_mail_van", "pak256_electric_loco", "pak256_diesel_loco_2", "pak256_electric_loco_2"])
        for key in ("engine_type", "sound", "smoke"):
            self.assertNotIn(key, coach, key)
        # 蒸気の煙が置き場に実在する
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "objects", "smoke", "smoke.dat"), encoding="utf-8") as f:
            self.assertIn(f"name={steam['smoke']}", f.read().replace(" ", ""))

    def test_electric_loco(self):
        # 電気機関車（#669）: 動力は electric（架線の下だけで走る）・音を持つが煙は無い・先頭になれる・引退年なし
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        loco = by_name["pak256_electric_loco"]
        self.assertEqual((loco["freight"], loco["payload"], loco["engine_type"], loco["sound"]),
                         ("None", 0, "electric", "pak256_railcar.wav"))
        self.assertNotIn("smoke", loco)
        self.assertNotIn("constraint_prev", loco)
        self.assertEqual(loco["retire_year"], 1964)  # 後継（electric_loco_2）の登場年 1956 + 8（#734。収支の上限）
        self.assertEqual(loco["intro_year"], 1930)
        self.assertEqual(loco["style"], "electric")
        self.assertIn("pak256_electric_loco", by_name["pak256_coal_wagon"]["constraint_prev"])

    def test_diesel_loco_gen2(self):
        # ディーゼル機関車の世代 2（#698）: 手本は Renfe_Series_316（120km/h・1195kW）。先頭になれる・煙と音は世代 1 と同じ・引退年なし。
        # 今の機関車（世代 1）は後継の登場年 + 5〜10 年で引退する。速さは道の制限（pak256_rail の topspeed）を超えない
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        old, new = by_name["pak256_diesel_loco"], by_name["pak256_diesel_loco_2"]
        self.assertEqual((new["freight"], new["payload"], new["engine_type"], new["sound"], new["smoke"]),
                         ("None", 0, "diesel", old["sound"], old["smoke"]))
        self.assertNotIn("constraint_prev", new)
        self.assertNotIn("retire_year", new)
        self.assertEqual((new["speed"], new["power"], new["gear"], new["weight"], new["intro_year"]), (120, 1195, 100, 101, 1960))
        self.assertTrue(5 <= old["retire_year"] - new["intro_year"] <= 10)
        self.assertEqual((old["real_length_m"], old["standards"]), (new["real_length_m"], new["standards"]))  # 大きさは世代 1 と同じ
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "infra", "rail", "pak256_rail", "way.json"), encoding="utf-8") as f:
            topspeed = json.load(f)["dat"]["topspeed"]
        self.assertLessEqual(new["speed"], topspeed)
        # 連結: 世代 2 の機関車も、世代 1 と同じ車両を引く
        for name, spec in by_name.items():
            if "pak256_diesel_loco" in spec.get("constraint_prev", ()):
                self.assertIn("pak256_diesel_loco_2", spec["constraint_prev"], name)

    def test_passenger_coach_gen2(self):
        # 旅客車の世代 2 ① 客車（#699）: 手本は pak128 の Passagierwagen（1951〜。100 人・140km/h）。値は手本のまま。
        # 今の客車は後継の登場年 + 5〜10 年に引退する。速さは道の制限（pak256_rail の topspeed）を超えない
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        old, new = by_name["pak256_passenger_coach"], by_name["pak256_passenger_coach_2"]
        self.assertEqual((new["freight"], new["power"], new["payload"], new["speed"], new["gear"], new["weight"]),
                         ("Passagiere", 0, 100, 140, 100, 34))
        self.assertEqual((new["cost"], new["runningcost"], new["intro_year"]), (7462000, 72, 1951))
        for key in ("engine_type", "sound", "smoke", "retire_year"):
            self.assertNotIn(key, new, key)
        self.assertEqual(old["retire_year"], 1961)
        self.assertTrue(5 <= old["retire_year"] - new["intro_year"] <= 10)
        self.assertEqual((old["real_length_m"], old["standards"]), (new["real_length_m"], new["standards"]))  # 大きさは今の客車と同じ
        self.assertEqual(new["constraint_prev"], old["constraint_prev"])  # 同じ車両の後ろにつながる（今の客車の後ろにも新しい客車が付く）
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "infra", "rail", "pak256_rail", "way.json"), encoding="utf-8") as f:
            topspeed = json.load(f)["dat"]["topspeed"]
        self.assertLessEqual(new["speed"], topspeed)
        # 連結: 客車を前に付けてよい車両には、新しい客車も付けてよい
        for name, spec in by_name.items():
            if "pak256_passenger_coach" in spec.get("constraint_prev", ()):
                self.assertIn("pak256_passenger_coach_2", spec["constraint_prev"], name)

    def test_emu(self):
        # 旅客車の世代 2 ③ 電車（#714）: 電動車 + 付随車。手本は pak128 の SMC_XT-300（動力車）・SMC_XT-301（付随車）。値は手本のまま、登場年だけ 1950。
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        motor, trailer = by_name["pak256_emu"], by_name["pak256_emu_trailer"]
        self.assertEqual((motor["freight"], motor["engine_type"], motor["payload"], motor["power"], motor["speed"], motor["gear"], motor["weight"]),
                         ("Passagiere", "electric", 64, 550, 100, 110, 39))
        self.assertEqual((motor["cost"], motor["runningcost"], motor["intro_year"]), (14531000, 252, 1950))
        self.assertEqual((trailer["freight"], trailer["payload"], trailer["power"], trailer["speed"], trailer["gear"], trailer["weight"]),
                         ("Passagiere", 82, 0, 100, 100, 23))
        self.assertEqual((trailer["cost"], trailer["runningcost"], trailer["intro_year"]), (2924000, 39, 1950))
        self.assertEqual(motor["speed"], trailer["speed"])  # 動力車と付随車の速さがそろう（編成は一番遅い車両以下で決まる）
        for spec in (motor, trailer):
            self.assertEqual(spec["retire_year"], 1979)  # 後継（emu_2）の登場年 1971 + 8（#735。収支の上限）
            self.assertNotIn("smoke", spec)  # 電気は煙が出ない
        self.assertNotIn("constraint_prev", motor)  # 先頭にも末尾にもなれる
        self.assertEqual(trailer["constraint_prev"], ["pak256_emu", "pak256_emu_trailer", "pak256_emu_2", "pak256_emu_trailer_2"])  # 電車（今のも 2 形も）とだけつながる（機関車や客車と混ぜない）
        # 電動車の外接の高さ = 今の電気機関車のパンタグラフの先（集電舟の上）と同じ
        self.assertEqual(motor["height_m"], by_name["pak256_electric_loco"]["height_m"])
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "infra", "rail", "pak256_rail", "way.json"), encoding="utf-8") as f:
            topspeed = json.load(f)["dat"]["topspeed"]
        self.assertLessEqual(motor["speed"], topspeed)
        # ほかの車両の前に電車を付けられない（ほかの車両の連結の指定に電車が入っていない。貨車は電動車に引かせない）
        for name, spec in by_name.items():
            if name not in ("pak256_emu", "pak256_emu_trailer", "pak256_emu_2", "pak256_emu_trailer_2"):
                for emu in ("pak256_emu", "pak256_emu_trailer", "pak256_emu_2", "pak256_emu_trailer_2"):
                    self.assertNotIn(emu, spec.get("constraint_prev", ()), name)

    def test_emu_gen2(self):
        # 電車の世代 2（#735）: 電動車 + 付随車。手本は pak128 の SMC_XT-500_Hot_Duck（動力車）・SMC_XT-501_(car)（付随車）。値は手本のまま（登場年は手本と同じ 1971）。
        # 今の電車は後継の登場年 + 5〜10 年に引退する。外接の枠は今の電車と同じ
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        old_m, old_t = by_name["pak256_emu"], by_name["pak256_emu_trailer"]
        motor, trailer = by_name["pak256_emu_2"], by_name["pak256_emu_trailer_2"]
        for spec in (motor, trailer):
            self.assertTrue(spec.get("blender"))  # 絵は Blender
            self.assertNotIn("retire_year", spec)
            self.assertNotIn("smoke", spec)
        self.assertEqual((motor["freight"], motor["engine_type"], motor["payload"], motor["power"], motor["speed"], motor["gear"], motor["weight"]),
                         ("Passagiere", "electric", 87, 620, 130, 110, 41))
        self.assertEqual((motor["cost"], motor["runningcost"], motor["intro_year"]), (17865000, 247, 1971))
        self.assertEqual((trailer["freight"], trailer["payload"], trailer["power"], trailer["speed"], trailer["gear"], trailer["weight"]),
                         ("Passagiere", 112, 0, 130, 100, 25))
        self.assertEqual((trailer["cost"], trailer["runningcost"], trailer["intro_year"]), (4382000, 45, 1971))
        self.assertNotIn("constraint_prev", motor)  # 先頭にも末尾にもなれる
        self.assertTrue(motor.get("train_set"))  # 貨車を引かない
        for old, new in ((old_m, motor), (old_t, trailer)):
            self.assertTrue(5 <= old["retire_year"] - new["intro_year"] <= 10)
        for key in ("real_length_m", "standards", "width_m", "height_m", "floor_m", "bogie_width_m", "boxes_rows"):
            self.assertEqual(motor[key], old_m[key], key)
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "infra", "rail", "pak256_rail", "way.json"), encoding="utf-8") as f:
            topspeed = json.load(f)["dat"]["topspeed"]
        self.assertLessEqual(motor["speed"], topspeed)

    def test_an_emu_can_be_bought_in_every_year_from_its_start(self):
        # 電車は 1950 年から 2040 年のどの年にも、買える電動車と付随車がある（登場 ≦ 年 < 引退。引退年が無ければ引退しない）
        emus = [s for s in self.mod.VEHICLES if s["name"].startswith("pak256_emu")]
        motors = [s for s in emus if s["power"] > 0]
        trailers = [s for s in emus if s["power"] == 0]
        self.assertEqual(len(motors), 2)
        self.assertEqual(len(trailers), 2)
        for year in range(1950, 2041):
            for kind, group in (("電動車", motors), ("付随車", trailers)):
                self.assertTrue([s["name"] for s in group if s["intro_year"] <= year < s.get("retire_year", 3000)], f"{year} 年に買える電車の{kind}が無い")

    def test_electric_loco_gen2(self):
        # 電気機関車の世代 2（#734）: 手本は Renfe_276_(French)（1956・120km/h・2208kW・length 8）。値は手本のまま。先頭になれる・音は世代 1 と同じ・煙なし・引退年なし。
        # 今の電気機関車は後継の登場年 + 5〜10 年に引退する。速さは道の制限（pak256_rail の topspeed）を超えず、外接の枠は今の電気機関車と同じ
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        old, new = by_name["pak256_electric_loco"], by_name["pak256_electric_loco_2"]
        self.assertTrue(new.get("blender"))  # 絵は Blender
        self.assertEqual((new["freight"], new["payload"], new["engine_type"], new["sound"], new["style"]),
                         ("None", 0, "electric", "pak256_railcar.wav", "electric"))
        self.assertEqual((new["power"], new["speed"], new["gear"], new["weight"], new["cost"], new["runningcost"], new["intro_year"]),
                         (2208, 120, 100, 120, 57442000, 236, 1956))
        self.assertNotIn("smoke", new)
        self.assertNotIn("constraint_prev", new)  # 先頭になれる
        self.assertNotIn("retire_year", new)
        self.assertTrue(5 <= old["retire_year"] - new["intro_year"] <= 10)
        for key in ("real_length_m", "standards", "width_m", "height_m", "floor_m", "bogie_width_m", "boxes_rows"):
            self.assertEqual(new[key], old[key], key)
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "infra", "rail", "pak256_rail", "way.json"), encoding="utf-8") as f:
            topspeed = json.load(f)["dat"]["topspeed"]
        self.assertLessEqual(new["speed"], topspeed)
        for name in ("pak256_coal_wagon", "pak256_log_wagon", "pak256_mixed_wagon", "pak256_mail_van", "pak256_passenger_coach", "pak256_passenger_coach_2"):
            self.assertIn("pak256_electric_loco_2", by_name[name]["constraint_prev"], name)

    def test_an_electric_loco_can_be_bought_in_every_year(self):
        # 1930〜2040 年のどの年にも、買える電気の機関車（先頭になれる電気の動力車で、旅客を運ばない）がある（登場 ≦ 年 < 引退。引退年が無ければ引退しない）
        locos = [s for s in self.mod.VEHICLES if s.get("engine_type") == "electric" and s["payload"] == 0 and "constraint_prev" not in s]
        self.assertEqual({s["name"] for s in locos}, {"pak256_electric_loco", "pak256_electric_loco_2"})
        for year in range(1930, 2041):
            self.assertTrue([s["name"] for s in locos if s["intro_year"] <= year < s.get("retire_year", 3000)], f"{year} 年に買える電気の機関車が無い")

    def test_a_passenger_coach_can_be_bought_in_every_year(self):
        # 1930〜2040 年のどの年にも、買える客車（動力の無い旅客車で、機関車がけん引する物）がある
        coaches = [s for s in self.mod.VEHICLES if s["freight"] == "Passagiere" and s["power"] == 0 and "constraint_prev" in s
                   and "pak256_steam_loco" in s["constraint_prev"]]
        self.assertEqual({s["name"] for s in coaches}, {"pak256_passenger_coach", "pak256_passenger_coach_2"})
        for year in range(1930, 2041):
            self.assertTrue([s["name"] for s in coaches if s["intro_year"] <= year < s.get("retire_year", 3000)], f"{year} 年に買える客車が無い")

    def test_a_diesel_loco_can_be_bought_in_every_year(self):
        # 1930〜2040 年のどの年にも、買えるディーゼル機関車がある（登場 ≦ 年 < 引退。引退年が無ければ引退しない）
        locos = [s for s in self.mod.VEHICLES if s.get("engine_type") == "diesel" and s["power"] > 0 and s["payload"] == 0 and s["freight"] == "None"]
        self.assertEqual({s["name"] for s in locos}, {"pak256_diesel_loco", "pak256_diesel_loco_2"})
        for year in range(1930, 2041):
            self.assertTrue([s["name"] for s in locos if s["intro_year"] <= year < s.get("retire_year", 3000)], f"{year} 年に買えるディーゼル機関車が無い")

    def test_loaded_rows_differ_from_empty_and_from_each_other(self):
        # 積んだ絵が空の絵と同じ（荷が描かれていない）でも、検査が通ってしまわないように
        for spec, _, _, img in self.each():
            rows = self.mod.rows_of(spec)
            if rows == 1:
                continue
            cells = [[img.crop((i * CELL, r * CELL, (i + 1) * CELL, (r + 1) * CELL)).tobytes() for i in range(8)] for r in range(rows)]
            for a in range(rows):
                for b in range(a + 1, rows):
                    for i, d in enumerate(V.DIRECTIONS):
                        self.assertNotEqual(cells[a][i], cells[b][i], f"{spec['name']} 行 {a} と {b} の {d}")

    def test_freight_matches_docs(self):
        # 積む物は docs/vehicles.md の表の freight と同じ（表と辞書とドキュメントの 3 つが同じ）
        for spec in self.mod.VEHICLES:
            self.assertEqual(spec["freight"], doc_of(spec["name"])["freight"].strip("`"), spec["name"])

    def test_sheets(self):
        for spec, _, _, img in self.each():
            self.check_sheet(spec, img)

    def test_screen_size_is_twice_the_reference(self):
        # pak128.Japan の手本の 2 倍（長さは実物の換算のままで ±5px、幅・高さは ±2px）
        # 目標 px と length は docs/standards.md の 4 章「大きさ」の表の、辞書の standards の行から引く
        for spec, _, table, img in self.each():
            want_px, want_length = standards_rows()[spec["standards"]]
            self.assertEqual(table["length"], want_length, spec["name"])
            for got, want, tol, key in zip(screen_size(img, CELL), want_px, (5, TOL, TOL), ("長さ", "幅", "高さ")):
                self.assertLessEqual(abs(got - want), tol, f"{spec['name']} {key}: {got} 目標 {want}")

    def test_values_match_docs_table_and_translations(self):
        for spec in self.mod.VEHICLES:
            assert_docs_values(self, spec["name"], spec, V.length_units(spec["real_length_m"]))
        assert_translated(self, [spec["name"] for spec in self.mod.VEHICLES])


class TestRailChecksOnSyntheticSpecs(RailChecks):
    """郵便・貨物が辞書で書けること。作り物の辞書（表には載せない）で、書いた表・絵が検査を通り、壊すと検査が落ちる。"""

    @classmethod
    def setUpClass(cls):
        cls.mod = load_module("draw_trains", "vehicle", "rail", "draw_trains.py")
        real = {s["name"]: s for s in cls.mod.VEHICLES}
        loco = copy.deepcopy(real["pak256_railcar"])
        loco.update(name="pak256_test_loco", dir="test_loco", stem="test_loco", freight="None", payload=0, power=1800)
        mail = copy.deepcopy(real["pak256_railcar_trailer"])
        mail.update(name="pak256_test_mail", dir="test_mail", stem="test_mail", freight="Post", payload=24, freight_image=True,
                    constraint_prev=["pak256_test_loco", "pak256_test_mail", "pak256_test_coal"])
        coal = copy.deepcopy(real["pak256_railcar_trailer"])
        coal.update(name="pak256_test_coal", dir="test_coal", stem="test_coal", freight="Kohle", payload=60, freight_image=True,
                    constraint_prev=["pak256_test_loco", "pak256_test_coal"])
        cls.specs = {s["name"]: s for s in (loco, mail, coal)}
        cls.known = set(real) | set(cls.specs)
        cls.tables = {n: yaml.safe_load(cls.mod.yaml_lines(s)) for n, s in cls.specs.items()}
        cls.sheets = {n: cls.mod.draw_sheet(s) for n, s in cls.specs.items()}

    def test_made_up_wagon_joins_every_wagon(self):
        # 貨車を足すと、ほかの貨車の連結の一覧にも自分の行だけで入る（役割から出す）
        vehicles = copy.deepcopy(self.mod.VEHICLES)
        vehicles.append({"name": "pak256_test_wagon", "style": "wagon"})
        self.mod.couple_wagons(vehicles)
        wagons = [s for s in vehicles if s.get("style") == "wagon"]
        self.assertGreater(len(wagons), 1)
        for spec in wagons:
            self.assertIn("pak256_test_wagon", spec["constraint_prev"], spec["name"])
            self.assertNotIn("pak256_railcar", spec["constraint_prev"], spec["name"])

    def test_synthetic_vehicles_pass(self):
        for name, spec in self.specs.items():
            self.check_table(spec, self.tables[name], self.known)
            self.check_sheet(spec, self.sheets[name])

    def test_synthetic_tables_follow_the_dict(self):
        loco, mail, coal = (self.tables[n] for n in ("pak256_test_loco", "pak256_test_mail", "pak256_test_coal"))
        self.assertEqual((mail["freight"], coal["freight"], loco["freight"]), ("Post", "Kohle", "None"))
        self.assertEqual(mail["constraint"]["prev"], {0: "pak256_test_loco", 1: "pak256_test_mail", 2: "pak256_test_coal"})
        self.assertNotIn("constraint", loco)
        self.assertIn("sound", loco)
        for t in (mail, coal):
            self.assertNotIn("engine_type", t)
            self.assertNotIn("sound", t)
            self.assertNotIn("smoke", t)
            self.assertIn("freightimage", t)
        self.assertNotIn("freightimage", loco)
        self.assertEqual(self.sheets["pak256_test_mail"].size, (CELL * 8, CELL * 2))
        self.assertEqual(self.sheets["pak256_test_loco"].size, (CELL * 8, CELL))

    def broken(self, name, edit):
        table = copy.deepcopy(self.tables[name])
        edit(table)
        with self.assertRaises(AssertionError):
            self.check_table(self.specs[name], table, self.known)

    def test_wrong_freight_fails(self):
        self.broken("pak256_test_mail", lambda t: t.update(freight="Passagiere"))
        self.broken("pak256_test_coal", lambda t: t.update(freight="Post"))

    def test_wrong_constraint_fails(self):
        self.broken("pak256_test_mail", lambda t: t.pop("constraint"))
        self.broken("pak256_test_mail", lambda t: t["constraint"]["prev"].pop(2))
        self.broken("pak256_test_loco", lambda t: t.update(constraint={"prev": {0: "pak256_railcar"}}))
        with self.assertRaises(AssertionError):  # 知らない車両への連結
            self.check_table(self.specs["pak256_test_mail"], self.tables["pak256_test_mail"], self.known - {"pak256_test_coal"})

    def test_wrong_engine_sound_smoke_fails(self):
        self.broken("pak256_test_loco", lambda t: t.pop("sound"))
        self.broken("pak256_test_loco", lambda t: t.pop("smoke"))
        self.broken("pak256_test_loco", lambda t: t.pop("engine_type"))
        self.broken("pak256_test_loco", lambda t: t.update(power=0))
        self.broken("pak256_test_mail", lambda t: t.update(engine_type="diesel"))
        self.broken("pak256_test_mail", lambda t: t.update(sound="pak256_railcar.wav"))

    def test_missing_or_extra_freightimage_fails(self):
        self.broken("pak256_test_mail", lambda t: t.pop("freightimage"))
        self.broken("pak256_test_mail", lambda t: t["freightimage"].pop("sw"))
        self.broken("pak256_test_mail", lambda t: t["freightimage"].update(sw="test_mail.0.0,-128,-128"))
        self.broken("pak256_test_loco", lambda t: t.update(freightimage=copy.deepcopy(self.tables["pak256_test_mail"]["freightimage"])))

    def test_broken_sheet_fails(self):
        mail = self.specs["pak256_test_mail"]
        sheet = self.sheets["pak256_test_mail"]
        one_row = sheet.crop((0, 0, sheet.width, CELL))  # 積んだ絵の行が抜けた
        blank = sheet.copy()  # 積んだ絵の行が空
        blank.paste((0, 0, 0, 0), (0, CELL, sheet.width, 2 * CELL))
        hole = sheet.copy()  # 1 方向の積んだ絵だけ空
        hole.paste((0, 0, 0, 0), (3 * CELL, CELL, 4 * CELL, 2 * CELL))
        special = sheet.copy()  # 特別な色
        special.putpixel(next((x, y) for y in range(CELL) for x in range(CELL) if sheet.getpixel((x, y))[3]), (0x24, 0x4B, 0x67, 255))
        for bad in (one_row, blank, hole, special):
            with self.assertRaises(AssertionError):
                self.check_sheet(mail, bad)
        with self.assertRaises(AssertionError):  # 積んだ絵の無い車両に 2 行目がある
            self.check_sheet(self.specs["pak256_test_loco"], sheet)


if __name__ == "__main__":
    unittest.main()
