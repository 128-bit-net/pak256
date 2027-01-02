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
from specialcolors import SPECIAL_COLORS  # noqa: E402
from vehicle_testlib import (NIGHT_LIGHTS,   # noqa: E402
    PLAYER1, PLAYER2, TOL, V, VEHICLE_DIR, assert_clean, assert_docs_values, assert_square_windows, assert_translated, doc_of, docs_names, lit_windows, load_module, player_allow,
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
            want = {"prev": dict(enumerate(spec["constraint_prev"]))}
            if "constraint_next" in spec:  # 後ろを指定するのは、高速の電車のような並びの決まった編成だけ
                want["next"] = dict(enumerate(spec["constraint_next"]))
            self.assertEqual(table["constraint"], want, name)
            for other in [*spec["constraint_prev"], *spec.get("constraint_next", [])]:
                self.assertIn(other, {*known, "none"}, f"{name} の連結の指定: {other}")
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
        assert_clean(self, img, name, player_allow(spec) | (NIGHT_LIGHTS if spec.get("night_lights") else frozenset()))
        length = V.length_units(spec["real_length_m"])
        # 連結のすき間（#814）: 車体を前後で gap_trim_m 短く描く。その車両は、車体の端の面の引っ込み body_inset_m も外接の決まりに入れる（単位）
        trim = (spec.get("gap_trim_m", 0.0) + spec.get("body_inset_m", 0.0)) / V.M_PER_UNIT if spec.get("gap_trim_m") else 0.0
        for row in range(rows):
            for i, d in enumerate(V.DIRECTIONS):
                box = img.crop((i * CELL, row * CELL, (i + 1) * CELL, (row + 1) * CELL)).getchannel("A").getbbox()
                self.assertIsNotNone(box, f"{name} 行 {row} {d}: 絵が空")
                self.assertTrue(box[0] > 0 and box[1] > 0 and box[2] < CELL and box[3] < CELL, f"{name} {d}: セルからはみ出す {box}")
                if row:  # 積んだ絵の形（荷の高さなど）は車体を足す PR が決める。ここでは空でないことだけ
                    continue
                kw, kh = V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE
                width_m, height_m, floor_m, bogie_width_m = self.mod.dims(spec)  # 車体の大きさは辞書の項目（無ければ気動車の値）
                floor_m = spec.get("end_floor_m", floor_m)  # 台車の間だけ床が低い車両（二階建て）の、端の床
                height_m = spec.get("empty_height_m", height_m)  # 荷を積んで初めて height_m に届く車両（二段積み）の、空の絵の高さ
                whole = V.footprint(d, length - 2 * trim, width_m * kw, V.FRONT_UNITS - trim, centered=True)
                bogie = V.footprint(d, length - 3, bogie_width_m * kw, V.FRONT_UNITS - 1.5, centered=True)
                pts = []
                # 車体（床 〜 屋根）と、その下の台車（地面 〜 床。車体より狭い）
                groups = [(whole, (floor_m, height_m)), (bogie, (0.0,))]
                # 連結器の頭は車体を短くしても車両の端（length の長さ）に残る。幅・高さは辞書の coupler_width_m・coupler_z（無ければ電車の値）
                coupler = (V.footprint(d, length, spec.get("coupler_width_m", self.mod.COUPLER_WIDTH_M) * kw, V.FRONT_UNITS, centered=True),
                           spec.get("coupler_z", self.mod.COUPLER_Z))
                if spec.get("nose_end"):  # 鼻のある端には連結器の頭が無い（鼻の箱が端を決める。#1089）
                    half = (0.5, 1.0) if spec["nose_end"] == "front" else (0.0, 0.5)
                    coupler = (self.mod.box_corners(coupler[0], *half, 0.0, 1.0), coupler[1])
                if trim:
                    groups.append(coupler)
                if spec.get("style") in ("steam", "electric", "tank"):  # 屋根が全長に続かない（煙突・パンタグラフなど）ので、箱の部品の外接で出す
                    groups = [(self.mod.box_corners(whole, *p[:4]), (p[4], p[5])) for p in spec["boxes_rows"][0]]
                    groups.append((bogie, (0.0,)))
                    if trim:
                        groups.append(coupler)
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
        for spec in (railcar, trailer):
            self.assertNotIn("freight_image", spec)  # 旅客車は空の絵だけ
        # 音と煙の名前が、置き場に実在する
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.assertTrue(os.path.isfile(os.path.join(root, "sound", railcar["sound"])))
        with open(os.path.join(root, "objects", "smoke", "smoke.dat"), encoding="utf-8") as f:
            self.assertIn(f"name={railcar['smoke']}", f.read().replace(" ", ""))

    def test_coupling_follows_the_rules(self):
        # 連結の決まり（docs/vehicles.md の「線路の車両」の「連結」）を、標準軌・狭軌・広軌の全部の組で確かめる。車両を足しても書き足さない
        leads = ("loco", "railcar", "emu")  # 先頭になれる役（連結の指定が無い）

        def may_follow(front, back):
            loco, role = front["role"] == "loco", front["role"]
            return {
                "railcar_trailer": role in ("railcar", "railcar_trailer", "mailvan") or (loco and front["engine_type"] == "diesel"),
                "coach": loco or role in ("coach", "mailvan"),
                "mailvan": loco or role in ("railcar", "railcar_trailer", "coach", "mailvan"),
                "wagon": loco or role in ("mailvan", "wagon"),
                "emu_trailer": role in ("emu", "emu_trailer"),
            }[back["role"]]

        narrow = load_module("draw_narrow_coupling", "vehicle", "narrow", "draw_narrow.py")
        wide = load_module("draw_wide_coupling", "vehicle", "wide", "draw_wide.py")
        for specs in (self.mod.VEHICLES, narrow.VEHICLES, wide.VEHICLES):
            for back in specs:
                if back["role"].startswith(("express_", "super_")):
                    continue  # 高速の電車は並びが決まっている（test_express_emu_formation）
                if back["role"] in leads:
                    self.assertNotIn("constraint_prev", back, back["name"])
                    continue
                want = [front["name"] for front in specs if not front["role"].startswith(("express_", "super_")) and may_follow(front, back)]
                self.assertEqual(back.get("constraint_prev"), want, back["name"])  # 並びは表の順

    def test_express_emu_formation(self):
        # 高速の電車（#1089）: 先頭車 → 中間車（1 両以上）→ 後ろの先頭車の順にだけつながる。動力は両端の先頭車
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        lead, middle, tail = (by_name[f"pak256_express_emu_{p}"] for p in ("lead", "middle", "tail"))
        self.assertEqual((lead["constraint_prev"], lead["constraint_next"]), (["none"], [middle["name"]]))
        self.assertEqual((middle["constraint_prev"], tail["constraint_prev"]), ([lead["name"], middle["name"]], [middle["name"]]))
        self.assertEqual((middle["constraint_next"], tail["constraint_next"]), ([middle["name"], tail["name"]], ["none"]))
        self.assertEqual((middle["power"], lead["power"] > 0, tail["power"] > 0), (0, True, True))

    def test_super_express_emu_formation(self):
        # 超高速の電車（#1522）: 並びは高速の電車と同じ。中間車も動力を持つ
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        lead, middle, tail = (by_name[f"pak256_super_express_emu_{p}"] for p in ("lead", "middle", "tail"))
        self.assertEqual((lead["constraint_prev"], lead["constraint_next"]), (["none"], [middle["name"]]))
        self.assertEqual((middle["constraint_prev"], tail["constraint_prev"]), ([lead["name"], middle["name"]], [middle["name"]]))
        self.assertEqual((middle["constraint_next"], tail["constraint_next"]), ([middle["name"], tail["name"]], ["none"]))
        self.assertEqual((middle["power"] > 0, lead["power"] > 0, tail["power"] > 0), (True, True, True))

    def test_loco_mail_van_and_wagons(self):
        # 機関車・郵便車・貨車（#250）。機関車だけが動力・音・煙を持って先頭になり、郵便車・貨車は機関車（などの後ろ）にしかつながらない。
        # docs/vehicles.md の「線路の車両」の「連結」と同じ
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        loco = by_name["pak256_diesel_loco"]
        self.assertEqual((loco["freight"], loco["payload"], loco["engine_type"], loco["smoke"]), ("None", 0, "diesel", "pak256_smoke_diesel"))
        self.assertNotIn("constraint_prev", loco)  # 先頭になれる
        self.assertNotIn("freight_image", loco)
        wagons = ("pak256_coal_wagon", "pak256_log_wagon", "pak256_mixed_wagon", "pak256_steel_wagon")
        mail = by_name["pak256_mail_van"]
        self.assertEqual(mail["freight"], "Post")
        self.assertNotIn("freight_image", mail)  # 郵便は荷を絵で見せない（箱のまま）
        for name, freight in zip(wagons, ("Kohle", "Holz", "Moebel", "Stahl")):
            spec = by_name[name]
            self.assertEqual(spec["freight"], freight, name)
        for name in wagons + ("pak256_mail_van",):
            for key in ("engine_type", "sound", "smoke"):
                self.assertNotIn(key, by_name[name], f"{name} {key}")
            self.assertEqual(by_name[name]["power"], 0, name)
        # 貨車は空の絵と、積んだ絵を持つ。石炭用と長物用は積み荷ごと（Kohle・Eisenerz・grain、Holz と Bretter）、混載用は家具と加工食品、鋼材は 1 つ
        self.assertEqual({n: self.mod.rows_of(by_name[n]) for n in wagons},
                         {"pak256_coal_wagon": 4, "pak256_log_wagon": 3, "pak256_mixed_wagon": 3, "pak256_steel_wagon": 2})
        self.assertEqual(by_name["pak256_coal_wagon"]["freight_types"], ("Kohle", "Eisenerz", "grain"))
        self.assertEqual(by_name["pak256_mixed_wagon"]["freight_types"], ("Moebel", "canned_food"))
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
            for key in ("sound", "smoke", "engine_type"):
                self.assertEqual(new.get(key), old.get(key), f"{new_name} {key}")
        car, trailer = by_name["pak256_railcar_2"], by_name["pak256_railcar_trailer_2"]
        self.assertEqual((car["payload"], car["speed"], car["power"], car["gear"], car["weight"], car["cost"], car["runningcost"]),
                         (56, 100, 400, 116, 40, 11498000, 132))  # 運行費は手本の 263 の半分（#751）
        self.assertEqual((trailer["payload"], trailer["speed"], trailer["power"], trailer["weight"], trailer["cost"], trailer["runningcost"]),
                         (102, 100, 0, 25, 3760000, 51))
        self.assertNotIn("constraint_prev", car)  # 先頭になれる
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "infra", "rail", "pak256_rail", "way.json"), encoding="utf-8") as f:
            topspeed = json.load(f)["dat"]["topspeed"]
        self.assertLessEqual(car["speed"], topspeed)
        self.assertLessEqual(trailer["speed"], topspeed)

    def test_steam_loco_and_passenger_coach(self):
        # 蒸気機関車（#668）: 動力は steam・煙と音を持つ・先頭になれる・炭水車を含む 1 両。客車: 旅客を積む（連結は test_coupling_follows_the_rules）
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        steam = by_name["pak256_steam_loco"]
        self.assertEqual((steam["freight"], steam["payload"], steam["engine_type"], steam["smoke"]),
                         ("None", 0, "steam", "pak256_smoke_steam"))
        self.assertNotIn("constraint_prev", steam)
        self.assertEqual(steam["intro_year"], 1930)
        self.assertEqual(steam["retire_year"], 1968)  # 後継はディーゼル機関車 2 形・電気機関車 2 形（#751。収支の上限）
        coach = by_name["pak256_passenger_coach"]
        self.assertEqual((coach["freight"], coach["power"]), ("Passagiere", 0))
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

    def test_diesel_loco_gen2(self):
        # ディーゼル機関車の世代 2（#698）: 手本は Renfe_Series_316（120km/h・1195kW）。先頭になれる・煙と音は世代 1 と同じ。引退は 3 形の後。
        # 今の機関車（世代 1）は後継の登場年 + 5〜10 年で引退する。速さは道の制限（pak256_rail の topspeed）を超えない
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        old, new = by_name["pak256_diesel_loco"], by_name["pak256_diesel_loco_2"]
        self.assertEqual((new["freight"], new["payload"], new["engine_type"], new["sound"], new["smoke"]),
                         ("None", 0, "diesel", old["sound"], old["smoke"]))
        self.assertNotIn("constraint_prev", new)
        self.assertEqual(new["retire_year"], 2003)  # 後継（ディーゼル機関車 3 形）の登場年 1995 + 8（#1791）
        self.assertEqual((new["speed"], new["power"], new["gear"], new["weight"], new["intro_year"]), (120, 1195, 100, 101, 1960))
        self.assertEqual((old["real_length_m"], old["standards"]), (new["real_length_m"], new["standards"]))  # 大きさは世代 1 と同じ
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "infra", "rail", "pak256_rail", "way.json"), encoding="utf-8") as f:
            topspeed = json.load(f)["dat"]["topspeed"]
        self.assertLessEqual(new["speed"], topspeed)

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
        self.assertEqual((old["real_length_m"], old["standards"]), (new["real_length_m"], new["standards"]))  # 大きさは今の客車と同じ
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "infra", "rail", "pak256_rail", "way.json"), encoding="utf-8") as f:
            topspeed = json.load(f)["dat"]["topspeed"]
        self.assertLessEqual(new["speed"], topspeed)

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
        # 電動車の外接の高さ = 今の電気機関車のパンタグラフの先（集電舟の上）と同じ
        self.assertEqual(motor["height_m"], by_name["pak256_electric_loco"]["height_m"])
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "infra", "rail", "pak256_rail", "way.json"), encoding="utf-8") as f:
            topspeed = json.load(f)["dat"]["topspeed"]
        self.assertLessEqual(motor["speed"], topspeed)

    def test_rail_gen3(self):
        # 標準軌の 3 形（#1791）: 値は見本で決めた物（pak128 の 1Benst162t・3Bens186t〔速さ 225 → 160〕・SMC_XT-1000/1001〔速さ 180 → 140〕）。引退年は、水素の機関車が後継のディーゼル 3 形だけ（2035 + 8）
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        keys = ("payload", "power", "speed", "gear", "weight", "cost", "runningcost", "intro_year")
        expected = {
            "pak256_rail_diesel_loco_1995": (0, 1970, 150, 95, 98, 22177000, 98, 1995),
            "pak256_rail_electric_loco_2000": (0, 4680, 160, 95, 117, 43903000, 118, 2000),
            "pak256_rail_emu_2005": (88, 1280, 140, 110, 42, 19067000, 188, 2005),
            "pak256_rail_emu_trailer_2005": (122, 0, 140, 100, 23, 5057000, 37, 2005),
        }
        for name, values in expected.items():
            spec = by_name[name]
            self.assertEqual(tuple(spec.get(k, 100 if k == "gear" else 0) for k in keys), values, name)
            self.assertEqual(spec.get("retire_year"), 2043 if name == "pak256_rail_diesel_loco_1995" else None, name)
        self.assertEqual(by_name["pak256_rail_emu_2005"]["speed"], by_name["pak256_rail_emu_trailer_2005"]["speed"])

    def test_rail_hydrogen_loco(self):
        # 水素の機関車（#1791）: ディーゼル 3 形から、広軌の 3 形 → 水素と同じ比（出力 ×1.067・購入費 ×1.21・運行費 ×0.94）。煙は無い
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        spec = by_name["pak256_rail_hydrogen_loco"]
        keys = ("payload", "power", "speed", "gear", "weight", "cost", "runningcost", "intro_year")
        self.assertEqual(tuple(spec[k] for k in keys), (0, 2100, 150, 95, 98, 26846000, 92, 2035))
        self.assertEqual(spec["engine_type"], "diesel")
        self.assertNotIn("smoke", spec)
        self.assertNotIn("retire_year", spec)

    def test_rail_wagons_1980(self):
        # 1980 年より後の貨車（#1791）: 値は見本で決めた物（pak128 の RVg_1983_box_car・RVg_Bulk_Waggon_04・fluid_06_VTG_Tank_Wagon のまま）。
        # 引退する前の世代の荷を全部運ぶ
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        keys = ("payload", "speed", "weight", "cost", "runningcost", "intro_year")
        expected = {
            "pak256_rail_container_wagon": ("pak256_mixed_wagon", 1993, (26, 145, 16, 1505000, 14, 1985)),
            "pak256_rail_hopper_wagon": ("pak256_coal_wagon", 1988, (30, 110, 19, 897000, 11, 1980)),
            "pak256_rail_oil_wagon_1980": ("pak256_oil_wagon", 1988, (28, 100, 17, 774000, 10, 1980)),
        }
        for name, (old_name, retire, values) in expected.items():
            new, old = by_name[name], by_name[old_name]
            self.assertEqual(tuple(new[k] for k in keys), values, name)
            self.assertNotIn("retire_year", new, name)
            self.assertEqual(old["retire_year"], retire, old_name)
            self.assertEqual((new["freight"], new.get("freight_types")), (old["freight"], old.get("freight_types")), name)

    def test_emu_gen2(self):
        # 電車の世代 2（#735）: 電動車 + 付随車。手本は pak128 の SMC_XT-500_Hot_Duck（動力車）・SMC_XT-501_(car)（付随車）。値は手本のまま（登場年は手本と同じ 1971）。
        # 今の電車は後継の登場年 + 5〜10 年に引退する。外接の枠は今の電車と同じ
        by_name = {s["name"]: s for s in self.mod.VEHICLES}
        old_m, old_t = by_name["pak256_emu"], by_name["pak256_emu_trailer"]
        motor, trailer = by_name["pak256_emu_2"], by_name["pak256_emu_trailer_2"]
        for spec in (motor, trailer):
            self.assertTrue(spec.get("blender"))  # 絵は Blender
            self.assertEqual(spec["retire_year"], 2013)  # 後継（電車 3 形）の登場年 2005 + 8（#1791）
            self.assertNotIn("smoke", spec)
        self.assertEqual((motor["freight"], motor["engine_type"], motor["payload"], motor["power"], motor["speed"], motor["gear"], motor["weight"]),
                         ("Passagiere", "electric", 87, 620, 130, 110, 41))
        self.assertEqual((motor["cost"], motor["runningcost"], motor["intro_year"]), (17865000, 247, 1971))
        self.assertEqual((trailer["freight"], trailer["payload"], trailer["power"], trailer["speed"], trailer["gear"], trailer["weight"]),
                         ("Passagiere", 112, 0, 130, 100, 25))
        self.assertEqual((trailer["cost"], trailer["runningcost"], trailer["intro_year"]), (4382000, 45, 1971))
        self.assertNotIn("constraint_prev", motor)  # 先頭にも末尾にもなれる
        self.assertEqual((motor["role"], trailer["role"]), ("emu", "emu_trailer"))
        for key in ("real_length_m", "standards", "width_m", "height_m", "floor_m", "bogie_width_m", "boxes_rows"):
            self.assertEqual(motor[key], old_m[key], key)
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "infra", "rail", "pak256_rail", "way.json"), encoding="utf-8") as f:
            topspeed = json.load(f)["dat"]["topspeed"]
        self.assertLessEqual(motor["speed"], topspeed)

    def test_electric_loco_gen2(self):
        # 電気機関車の世代 2（#734）: 手本は Renfe_276_(French)（1956・120km/h・2208kW・length 8）。値は手本のまま。先頭になれる・音は世代 1 と同じ・煙なし。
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
        self.assertEqual(new["retire_year"], 2008)  # 後継（電気機関車 3 形）の登場年 2000 + 8（#1791）
        for key in ("real_length_m", "standards", "width_m", "height_m", "floor_m", "bogie_width_m", "boxes_rows"):
            self.assertEqual(new[key], old[key], key)
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "infra", "rail", "pak256_rail", "way.json"), encoding="utf-8") as f:
            topspeed = json.load(f)["dat"]["topspeed"]
        self.assertLessEqual(new["speed"], topspeed)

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

    def test_side_windows_are_square(self):
        # 真横から見た光る窓は、角の欠けない長方形（#963）。客を運ぶ車両は必ず窓が光る
        for spec, _, _, img in self.each():
            for d in ("sw", "ne"):
                i = V.DIRECTIONS.index(d)
                cell = img.crop((i * CELL, 0, (i + 1) * CELL, CELL))
                with self.subTest(spec["name"], d=d):
                    if spec["freight"] == "Passagiere":
                        self.assertTrue(lit_windows(cell))
                    assert_square_windows(self, cell, f"{spec['name']} {d}")

    def test_head_lamps_face_forward_and_tail_lamps_back(self):
        # 本体は編成の中の位置で絵を変えないので、進む向きで前の端は前照灯だけ、後ろの端は尾灯だけを光らせる（#963）。
        # 前が見える向き（s・se・e）は前照灯だけ、後ろが見える向き（w・n・nw）は尾灯だけ。客車・付随車は灯りを持たない
        lamp, tail = (0xC9, 0xC9, 0xC9), (0xFF, 0x21, 0x1D)
        seen = 0
        for spec, _, _, img in self.each():
            if not spec.get("night_lights"):
                continue
            seen += 1
            bare = spec["role"] in ("coach", "emu_trailer", "railcar_trailer", "express_middle", "super_middle")
            # 高速の電車（#1089）は運転台が前の端か後ろの端の 1 つだけ: 先頭車は前照灯だけ、後ろの先頭車は尾灯だけ
            front, back = (lamp, ("s", "se", "e")), (tail, ("w", "n", "nw"))
            one_end = {"express_lead": front, "super_lead": front, "express_tail": back, "super_tail": back}.get(spec["role"])
            for i, d in enumerate(V.DIRECTIONS):
                cell = img.crop((i * CELL, 0, (i + 1) * CELL, CELL))
                colors = {p[:3] for p in cell.getdata() if p[3]}
                with self.subTest(spec["name"], d=d):
                    if bare:
                        self.assertNotIn(lamp, colors)
                        self.assertNotIn(tail, colors)
                    elif one_end:
                        color, seen_in = one_end
                        self.assertNotIn({lamp: tail, tail: lamp}[color], colors)
                        if d in seen_in:
                            self.assertIn(color, colors)
                    elif d in ("s", "se", "e"):
                        self.assertIn(lamp, colors)
                        self.assertNotIn(tail, colors)
                    elif d in ("w", "n", "nw"):
                        self.assertIn(tail, colors)
                        self.assertNotIn(lamp, colors)
                    else:
                        self.assertNotIn(tail, colors)
        self.assertGreater(seen, 0)

    def test_player_body_is_in_all_eight_directions(self):
        # 車体を会社の色にした車両（#814・#815）: 8 方向すべてに会社の色1 の画素がある。面の段は 1〜6（戸は車体の 2 段下、前 5・側 4・後ろ 3・上 6）。
        # 会社の色の無い車両は assert_clean（check_sheet）が会社の色を許さない
        steps = {c: i for i, c in enumerate(SPECIAL_COLORS[:8])}  # 色1 の 8 段（暗い方から）
        steps2 = {c: i for i, c in enumerate(SPECIAL_COLORS[8:16])}  # 色2（補助色）の 8 段（暗い方から）
        # 広軌・狭軌の車両も同じ検査（同じ RailChecks の each を、広軌・狭軌の表で回す）
        every = list(self.each())
        for gauge, script in (("wide", "draw_wide.py"), ("narrow", "draw_narrow.py")):
            mod = load_module(f"{script[:-3]}_player", "vehicle", gauge, script)
            for spec in mod.VEHICLES:
                with Image.open(os.path.join(VEHICLE_DIR, gauge, spec["dir"], spec["stem"] + ".png")) as im:
                    every.append((spec, None, None, im.convert("RGBA")))
        specs = [(spec, img) for spec, _, _, img in every if spec.get("player_body")]
        names = {"pak256_emu", "pak256_emu_trailer", "pak256_emu_2", "pak256_emu_trailer_2",   # 電車 4 形（#814）
                 "pak256_railcar", "pak256_railcar_trailer", "pak256_passenger_coach", "pak256_wide_railcar", "pak256_narrow_railcar", "pak256_narrow_railcar_1980",  # 旅客車の世代 1（#815）と狭軌の気動車 2 形（#1804）
                 "pak256_railcar_2", "pak256_railcar_trailer_2", "pak256_passenger_coach_2",  # 旅客車の世代 2（標準軌。#816）
                 "pak256_diesel_loco", "pak256_diesel_loco_2", "pak256_wide_diesel_loco", "pak256_wide_diesel_loco_2", "pak256_narrow_diesel_loco", "pak256_narrow_diesel_loco_1970",  # ディーゼル機関車（#818・#1804）
                 "pak256_wide_railcar_2", "pak256_wide_passenger_coach",  # 旅客車の世代 2（広軌。#816）
                 "pak256_electric_loco", "pak256_electric_loco_2",  # 電気機関車 2 形（#817）
                 "pak256_rail_diesel_loco_1995", "pak256_rail_electric_loco_2000", "pak256_rail_emu_2005", "pak256_rail_emu_trailer_2005",  # 標準軌の 3 形（#1791）
                 "pak256_rail_hydrogen_loco",  # 標準軌の水素の機関車（#1791）
                 "pak256_steam_loco", "pak256_steam_loco_1900",  # 蒸気機関車（#817・#1407）
                 "pak256_narrow_steam_loco", "pak256_narrow_passenger_coach",  # 狭軌の 1900 年の車両（#1742）
                 "pak256_wide_steam_loco_1900", "pak256_wide_wooden_coach",  # 広軌の 1900 年の車両（#1771）
                 "pak256_wide_coal_wagon", "pak256_wide_log_wagon", "pak256_wide_oil_wagon", "pak256_wide_steel_wagon",  # 広軌の 1900 年の貨車（#1771）
                 "pak256_wide_hopper_wagon", "pak256_wide_double_stack_wagon", "pak256_wide_diesel_loco_1995", "pak256_wide_double_deck_coach", "pak256_wide_hydrogen_loco",  # 広軌の 1980 年より後の車両（#1771）
                 "pak256_mail_van",  # 郵便車（裾の帯が色1、車体が色2。#819）
                 "pak256_coal_wagon", "pak256_log_wagon", "pak256_mixed_wagon", "pak256_wide_mixed_wagon", "pak256_narrow_mixed_wagon",  # 貨車 5 形（側面が色1。#819）
                 "pak256_narrow_coal_wagon", "pak256_narrow_log_wagon",  # 狭軌の石炭と木材の貨車（#826）
                 "pak256_express_emu_lead", "pak256_express_emu_middle", "pak256_express_emu_tail",  # 高速の電車（#1089）
                 "pak256_super_express_emu_lead", "pak256_super_express_emu_middle", "pak256_super_express_emu_tail",  # 超高速の電車（#1522）
                 "pak256_oil_wagon",  # 石油のタンク車（胴の帯が色1。#1087）
                 "pak256_steel_wagon",  # 鋼材の貨車（側ばりと両端の板が色1。#1185）
                 "pak256_rail_container_wagon", "pak256_rail_hopper_wagon", "pak256_rail_oil_wagon_1980"}  # 1980 年より後の貨車（#1791）
        self.assertEqual({s["name"] for s, _ in specs}, names)
        # すき間を入れた（外接の決まりを短くした）車両も、今は上の names の物だけ（足すときは、ここと docs/player-color.md を直す）
        self.assertEqual({s["name"] for s, _, _, _ in every if s.get("gap_trim_m")}, names)
        for spec, img in specs:
            for i, d in enumerate(V.DIRECTIONS):
                cell = img.crop((i * CELL, 0, (i + 1) * CELL, CELL))
                if spec.get("freight_image"):   # 積んだ絵（積み荷が側面の会社の色を隠さない。貨車。#819）も、空の絵の半分は会社の色1 がある
                    loaded = img.crop((i * CELL, CELL, (i + 1) * CELL, 2 * CELL))
                    n_all = sum(1 for p in cell.getdata() if p[3] and (p[0] << 16 | p[1] << 8 | p[2]) in PLAYER1)
                    n_load = sum(1 for p in loaded.getdata() if p[3] and (p[0] << 16 | p[1] << 8 | p[2]) in PLAYER1)
                    self.assertGreater(n_load, n_all * 0.5, f"{spec['name']} {d}: 積んだ絵の会社の色1 が少ない（{n_load} / 空 {n_all}）")
                px = [p for p in cell.getdata() if p[3]]
                got = [steps[v] for p in px if (v := p[0] << 16 | p[1] << 8 | p[2]) in PLAYER1]
                # 端から見る se・nw は前面だけ（2 形は黒い顔で約 50）。色2 も使う車両（郵便車）の色1 は裾の細い帯だけで、端から見ると約 26。蒸気機関車は前と後ろの面に会社の色を塗らない（側面だけ。#817）ので、se・nw は 0 でよい（辞書の player_min_px に向きごとの下限を書く。-1 は「0 でもよい」）
                floor = spec.get("player_min_px", 20 if spec.get("player_sub") else 30)
                floor = floor.get(d, 30) if isinstance(floor, dict) else floor
                self.assertGreater(len(got), floor, f"{spec['name']} {d}: 会社の色の画素が少ない（{len(got)} / {len(px)}）")
                self.assertTrue(set(got) <= set(range(1, 7)), f"{spec['name']} {d}: 段が 1〜6 の外: {sorted(set(got))}")
                if spec.get("player_sub"):   # 補助色（色2。#819）を使う車両は、8 方向すべてに色2 の画素がある。段は同じ 1〜6
                    sub = [steps2[v] for p in px if (v := p[0] << 16 | p[1] << 8 | p[2]) in PLAYER2]
                    self.assertGreater(len(sub), 30, f"{spec['name']} {d}: 会社の色2 の画素が少ない（{len(sub)} / {len(px)}）")
                    self.assertLess(len(got), len(sub), f"{spec['name']} {d}: 色1（帯）が色2（車体）より多い。役割が逆ではないか（{len(got)} / {len(sub)}）")
                    self.assertTrue(set(sub) <= set(range(1, 7)), f"{spec['name']} {d}: 色2 の段が 1〜6 の外: {sorted(set(sub))}")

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
        for s in (loco, mail, coal):  # 作り物は箱の絵（Pillow）なので、会社の色・すき間の項目（#815 で手本の車両に付けた）を外す
            for key in ("player_body", "gap_trim_m", "body_inset_m", "coupler_width_m", "coupler_z"):
                s.pop(key, None)
        cls.specs = {s["name"]: s for s in (loco, mail, coal)}
        cls.known = set(real) | set(cls.specs)
        cls.tables = {n: yaml.safe_load(cls.mod.yaml_lines(s)) for n, s in cls.specs.items()}
        cls.sheets = {n: cls.mod.draw_sheet(s) for n, s in cls.specs.items()}

    def test_made_up_vehicles_join_by_role(self):
        # 車両を足すと、ほかの車両の連結の一覧にも自分の辞書の role だけで入る
        vehicles = copy.deepcopy(self.mod.VEHICLES)
        vehicles.append({"name": "pak256_test_wagon", "role": "wagon"})
        vehicles.append({"name": "pak256_test_steam", "role": "loco", "engine_type": "steam"})
        self.mod.couple(vehicles)
        by_name = {s["name"]: s for s in vehicles}
        for name, spec in by_name.items():
            prev = spec.get("constraint_prev", ())
            self.assertEqual("pak256_test_wagon" in prev, spec["role"] == "wagon", name)
            self.assertEqual("pak256_test_steam" in prev, spec["role"] in ("coach", "mailvan", "wagon"), name)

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
