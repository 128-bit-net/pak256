"""飛行機と空港の表・絵・ツールバーの検査（docs/airport.md・#155）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import importlib.util
import os
import re
import sys
import unittest

import yaml
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OBJ = os.path.join(ROOT, "objects")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vehicles as V  # noqa: E402
from specialcolors import SPECIAL  # noqa: E402


def load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(OBJ, *path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


airport = load("draw_airport", "airport", "draw_airport.py")
aircraft = load("draw_aircraft", "vehicle", "air", "draw_aircraft.py")
sign = load("draw_airport_sign", "airport", "draw_airport_sign.py")


def read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


def table(folder, key):
    return yaml.safe_load(read(OBJ, "airport", folder, key + ".yaml"))


def pixels_are_binary_and_not_special(case, img):
    """絵の色の種類ごとに、α が 0 か 255 で、見える画素が特別な色でないことを見る（画素を 1 つずつ見るのと同じ）。"""
    for _, (r, g, b, a) in img.getcolors(1 << 16) or img.getcolors(img.width * img.height):
        case.assertIn(a, (0, 255))
        if a:
            case.assertNotIn(r << 16 | g << 8 | b, SPECIAL)


def doc_rows():
    """docs/airport.md の表の行を {name: 欄の並び} にする。"""
    out = {}
    for line in read(ROOT, "docs", "airport.md").splitlines():
        m = re.match(r"\|\s*`(pak256_\w+)`\s*\|", line)
        if m:
            out[m.group(1)] = [c.strip() for c in line.strip("|").split("|")]
    return out


class AirportTest(unittest.TestCase):
    def test_yaml_is_what_the_script_writes(self):
        for key in airport.WAYS:
            self.assertEqual(read(OBJ, "airport", key, key + ".yaml"), airport.way_table(key), key)
        for key in airport.BUILDINGS:
            self.assertEqual(read(OBJ, "airport", key, key + ".yaml"), airport.building_table(key), key)

    def test_ways(self):
        for key, styp in (("runway", 1), ("taxiway", 0)):
            t = table(key, key)
            self.assertEqual((t["obj"], t["waytype"], t["system_type"]), ("way", "air", styp))
            self.assertEqual(list(t["image"]), airport.RIBI)
            self.assertTrue(set(("icon", "cursor")) <= set(t))

    def way_cell(self, key, ribi):
        with Image.open(os.path.join(OBJ, "airport", key, key + ".png")) as im:
            x, y = (ribi % 4) * 256, (ribi // 4) * 256
            return im.convert("RGB").crop((x, y, x + 256, y + 256))

    def test_way_art_is_what_the_script_draws(self):
        """コミットした道の絵（向き 16 通り）が、今のスクリプトの絵と画素まで同じ。"""
        for key in airport.WAYS:
            for ribi in range(16):
                want = airport.ground_cell(lambda u, v: airport.way_colour(key, ribi, u, v))
                self.assertEqual(self.way_cell(key, ribi).tobytes(), want.tobytes(), (key, ribi))

    def test_way_art_stays_in_the_tile(self):
        """道の絵は地面の菱形の中の画素だけ（隣の升へはみ出さない・重ならない）。"""
        for key in airport.WAYS:
            for ribi in range(16):
                px = self.way_cell(key, ribi).load()
                for y in range(256):
                    for x in range(256):
                        if px[x, y] == airport.CLEAR:
                            continue
                        a, b = (x + 0.5 - 128) / 128, (y + 0.5 - 128) / 64
                        self.assertTrue(0 <= (b + a) / 2 < 1 and 0 <= (b - a) / 2 < 1, (key, ribi, x, y))

    def test_way_reaches_connected_sides_only(self):
        """絵は、つながる辺（番号の北 1・東 2・南 4・西 8）まで届く。滑走路の端だけは、反対の辺の手前まで延びる。"""
        edges = {1: (0.5, 0.01), 2: (0.99, 0.5), 4: (0.5, 0.99), 8: (0.01, 0.5)}  # 辺の中ほどの (u, v)
        for key in airport.WAYS:
            for ribi in range(16):
                px = self.way_cell(key, ribi).load()
                for bit, (u, v) in edges.items():
                    painted = px[round(128 + (u - v) * 128), round(128 + (u + v) * 64)] != airport.CLEAR
                    self.assertEqual(painted, bool(ribi & bit), (key, ribi, bit))

    def test_stop_line_is_at_the_far_end(self):
        """駅の絵の向き 0〜3（南・東・北・西につながる）で、停止線はつながる辺から STOP_AT[向き] の所にある。

        北・西へ向かう機体（南・東につながる駅）は升の真ん中、南・東へ向かう機体は出口の辺（本体の止まる所。#560）。"""
        self.assertEqual(airport.STOP_AT, {"s": 0.50, "e": 0.50, "n": 0.97, "w": 0.97})
        with Image.open(os.path.join(OBJ, "airport", "air_stop", "air_stop.png")) as im:
            px = im.convert("RGB").load()
        for layout, side in enumerate(airport.SIDES):
            found = []
            for across in (0.38, 0.62):
                u, v = airport.from_open(side, airport.STOP_AT[side], across)
                found.append(px[layout * 256 + round(128 + (u - v) * 128), round(128 + (u + v) * 64)])
            self.assertIn(airport.YELLOW, found, side)  # 片側はターミナルに隠れてもよい

    def test_buildings(self):
        for key, kind in (("air_stop", "stop"), ("air_depot", "depot")):
            t = table(key, key)
            self.assertEqual((t["obj"], t["type"], t["waytype"], str(t["dims"])), ("building", kind, "air", "1,1,4"))
            self.assertEqual(list(t["backimage"]), [0, 1, 2, 3])
            # 格納庫は、4 つの向きとも建物を飛行機の上の絵に描く（#529）
            self.assertEqual(list(t.get("frontimage", {})), [0, 1, 2, 3] if kind == "depot" else [])
            with Image.open(os.path.join(OBJ, "airport", key, key + ".png")) as im:
                self.assertEqual(im.size, (256 * 4, 256 * 3))

    def test_art_is_what_the_script_draws_for_buildings(self):
        """駅と格納庫の PNG が、今のスクリプトの絵と画素まで同じ（格納庫の絵は停止線の位置を変えても変えない。#560）。"""
        for key in airport.BUILDINGS:
            with Image.open(os.path.join(OBJ, "airport", key, key + ".png")) as im:
                self.assertEqual(im.convert("RGB").tobytes(), airport.building_sheet(key).convert("RGB").tobytes(), key)

    def test_hangar_building_is_in_front(self):
        """格納庫の後ろの絵は地面だけで、建物は前の絵（#529）。"""
        for layout in range(4):
            back, front = airport.hangar_cells(layout)
            px = back.load()
            for y in range(256):
                for x in range(256):
                    if px[x, y] == airport.CLEAR:
                        continue
                    a, b = (x + 0.5 - 128) / 128, (y + 0.5 - 128) / 64
                    self.assertTrue(-0.02 <= (b + a) / 2 <= 1.02 and -0.02 <= (b - a) / 2 <= 1.02, (layout, x, y))
            self.assertGreater(sum(n for n, c in front.getcolors(1 << 24) if c != airport.CLEAR), 256 * 32, layout)

    def test_listed_in_docs(self):
        rows = doc_rows()
        for key, o in airport.WAYS.items():
            cells = rows[o["name"]]
            want = [str(o["dat"][k]) for k in ("cost", "maintenance", "topspeed", "max_weight", "intro_year")]
            self.assertEqual(cells[4:9], want, key)
        for o in airport.BUILDINGS.values():
            self.assertIn(o["name"], rows)


class AirlinerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = aircraft.SPEC
        cls.table = yaml.safe_load(read(OBJ, "vehicle", "air", "airliner", "airliner.yaml"))
        cls.img = Image.open(os.path.join(OBJ, "vehicle", "air", "airliner", "airliner.png")).convert("RGBA")

    def test_table(self):
        self.assertEqual(read(OBJ, "vehicle", "air", "airliner", "airliner.yaml"), aircraft.yaml_text())
        self.assertEqual((self.table["waytype"], self.table["cell_size"]), ("air", 512))
        self.assertEqual(list(self.table["emptyimage"]), list(V.DIRECTIONS))
        # 飛行機は実物比例（standards.md「船・飛行機」）: length = 実物の長さ ÷ 1.65
        self.assertEqual(self.table["length"], V.length_units(self.spec["real_length_m"]))
        self.assertEqual((self.spec["real_length_m"], self.spec["real_span_m"], self.table["length"]), (18.9, 29.25, 11))

    def test_listed_in_docs(self):
        cells = doc_rows()[self.spec["name"]]
        keys = ("payload", "speed", "power", "gear", "weight", "cost", "runningcost", "intro_year", "length")
        self.assertEqual(cells[2:11], [str(self.table[k]) for k in keys])

    def test_art_is_what_the_script_draws(self):
        self.assertEqual(self.img.tobytes(), aircraft.draw_sheet().tobytes())

    def test_screen_size(self):
        """横向き（sw）の胴の長さと、正面向き（se）の翼の幅が、実物の大きさ（length × 1.65m と翼の幅）の ±8% に入る。"""
        def width(direction):
            i = V.DIRECTIONS.index(direction)
            box = self.img.crop((i * 512, 0, (i + 1) * 512, 512)).getbbox()
            return box[2] - box[0]

        px_per_m = V.PX_PER_UNIT_SIDE / V.M_PER_UNIT  # 画面で横向きの 1m
        length = aircraft.length_of(self.spec) * V.M_PER_UNIT * px_per_m
        span = self.spec["real_span_m"] * px_per_m
        self.assertAlmostEqual(width("sw"), length, delta=length * 0.08)
        self.assertAlmostEqual(width("se"), span, delta=span * 0.08)

    def test_reference_is_mid_fuselage(self):
        """基準点（セルの x 256）が、横向き（sw・ne）で胴の前後の真ん中に来る（#560。se・nw は画面の x が前後で動かないので、この見方では測れない）。"""
        for direction in ("sw", "ne"):
            i = V.DIRECTIONS.index(direction)
            box = self.img.crop((i * 512, 0, (i + 1) * 512, 512)).getbbox()
            self.assertAlmostEqual((box[0] + box[2]) / 2, 256, delta=12, msg=direction)

    def test_no_special_colors_and_binary_alpha(self):
        pixels_are_binary_and_not_special(self, self.img)


class LargeAirlinerTest(unittest.TestCase):
    """大型旅客機（#525）。胴の真ん中が基準点で、1024 のセル。"""

    @classmethod
    def setUpClass(cls):
        cls.spec = aircraft.LARGE
        cls.text = read(OBJ, "vehicle", "air", "airliner_large", "airliner_large.yaml")
        cls.table = yaml.safe_load(cls.text)
        cls.img = Image.open(os.path.join(OBJ, "vehicle", "air", "airliner_large", "airliner_large.png")).convert("RGBA")

    def test_table(self):
        self.assertEqual(self.text, aircraft.yaml_text(self.spec))
        self.assertEqual((self.table["name"], self.table["waytype"], self.table["cell_size"]), ("pak256_airliner_large", "air", 1024))
        self.assertEqual(list(self.table["emptyimage"]), list(V.DIRECTIONS))
        self.assertTrue(all(v.endswith(",-384,-384") for v in self.table["emptyimage"].values()))
        self.assertEqual((self.spec["real_length_m"], self.spec["real_span_m"], aircraft.length_of(self.spec)), (73.9, 64.8, 45))
        self.assertEqual(self.table["length"], aircraft.STOP_LENGTH_MAX)  # 表の length は 1 升で頭打ち（#697）

    def test_art_is_what_the_script_draws(self):
        self.assertEqual(self.img.tobytes(), aircraft.draw_sheet(self.spec).tobytes())

    def test_listed_in_docs(self):
        cells = doc_rows()[self.spec["name"]]
        keys = ("payload", "speed", "power", "gear", "weight", "cost", "runningcost", "intro_year", "length")
        self.assertEqual(cells[2:11], [str(self.table[k]) for k in keys])

    def cell(self, direction):
        i = V.DIRECTIONS.index(direction)
        return self.img.crop((i * 1024, 0, (i + 1) * 1024, 1024))

    def test_screen_size(self):
        """横向き（sw）の胴の長さと、正面向き（se）の翼の幅が、実物の大きさの ±8% に入る。"""
        px_per_m = V.PX_PER_UNIT_SIDE / V.M_PER_UNIT
        length = aircraft.length_of(self.spec) * V.M_PER_UNIT * px_per_m
        span = self.spec["real_span_m"] * px_per_m
        for direction, want in (("sw", length), ("ne", length), ("se", span), ("nw", span)):
            box = self.cell(direction).getbbox()
            self.assertAlmostEqual(box[2] - box[0], want, delta=want * 0.08, msg=direction)

    def test_reference_is_mid_fuselage(self):
        """基準点（セルの x 512）が、横向きでは胴の前後の真ん中、正面向きでは左右の真ん中に来る（判断 342）。"""
        for direction in ("sw", "ne", "se", "nw"):
            box = self.cell(direction).getbbox()
            self.assertAlmostEqual((box[0] + box[2]) / 2, 512, delta=12, msg=direction)

    def test_no_special_colors_and_binary_alpha(self):
        pixels_are_binary_and_not_special(self, self.img)


class JetAirlinerTest(unittest.TestCase):
    """中型ジェット旅客機（#678）。707-120 級。胴の真ん中が基準点で、512 のセル。"""

    @classmethod
    def setUpClass(cls):
        cls.spec = aircraft.JET
        cls.text = read(OBJ, "vehicle", "air", "airliner_jet", "airliner_jet.yaml")
        cls.table = yaml.safe_load(cls.text)
        cls.img = Image.open(os.path.join(OBJ, "vehicle", "air", "airliner_jet", "airliner_jet.png")).convert("RGBA")

    def test_table(self):
        self.assertEqual(self.text, aircraft.yaml_text(self.spec))
        self.assertEqual((self.table["name"], self.table["waytype"], self.table["cell_size"]), ("pak256_airliner_jet", "air", 512))
        self.assertEqual(list(self.table["emptyimage"]), list(V.DIRECTIONS))
        self.assertTrue(all(v.endswith(",-128,-128") for v in self.table["emptyimage"].values()))
        self.assertEqual((self.spec["real_length_m"], self.spec["real_span_m"], aircraft.length_of(self.spec)), (44.07, 39.9, 27))
        self.assertEqual(self.table["length"], aircraft.STOP_LENGTH_MAX)  # 表の length は 1 升で頭打ち（#697）
        self.assertEqual(self.table["retire_year"], 1967)  # #732（後継は 1966 年の 727-100）

    def test_values_are_the_reference_except_speed(self):
        """値は pak128 の Boeing 707-120 の機能上の数値。速さだけ 972 → 880km/h（今の大型旅客機 905km/h より遅く。判断 516）。`runningcost` も 1945 → 1250（#731）。"""
        want = dict(payload=179, speed=880, power=10500, gear=70, weight=56, cost=122154700, runningcost=1250, intro_year=1958)
        self.assertEqual({k: self.table[k] for k in want}, want)
        self.assertLess(self.table["speed"], aircraft.LARGE["speed"])

    def test_art_is_what_the_script_draws(self):
        self.assertEqual(self.img.tobytes(), aircraft.draw_sheet(self.spec).tobytes())

    def test_listed_in_docs(self):
        cells = doc_rows()[self.spec["name"]]
        keys = ("payload", "speed", "power", "gear", "weight", "cost", "runningcost", "intro_year", "length")
        self.assertEqual(cells[2:11], [str(self.table[k]) for k in keys])

    def cell(self, direction):
        i = V.DIRECTIONS.index(direction)
        return self.img.crop((i * 512, 0, (i + 1) * 512, 512))

    def test_screen_size(self):
        """横向き（sw・ne）の胴の長さと、正面向き（se・nw）の翼の幅が、実物の大きさの ±8% に入る。"""
        px_per_m = V.PX_PER_UNIT_SIDE / V.M_PER_UNIT
        length = aircraft.length_of(self.spec) * V.M_PER_UNIT * px_per_m
        span = self.spec["real_span_m"] * px_per_m
        for direction, want in (("sw", length), ("ne", length), ("se", span), ("nw", span)):
            box = self.cell(direction).getbbox()
            self.assertAlmostEqual(box[2] - box[0], want, delta=want * 0.08, msg=direction)

    def test_inside_the_cell(self):
        """どの向きも、絵がセルの端から 8px 以上離れる。"""
        for direction in V.DIRECTIONS:
            box = self.cell(direction).getbbox()
            self.assertTrue(box[0] >= 8 and box[1] >= 8 and box[2] <= 504 and box[3] <= 504, f"{direction}: {box}")

    def test_reference_is_mid_fuselage(self):
        """基準点（セルの x 256）が、横向きでは胴の前後の真ん中、正面向きでは左右の真ん中に来る（判断 342）。"""
        for direction in ("sw", "ne", "se", "nw"):
            box = self.cell(direction).getbbox()
            self.assertAlmostEqual((box[0] + box[2]) / 2, 256, delta=12, msg=direction)

    def test_fin_is_inconspicuous_seen_from_ahead(self):
        """正面・真後ろ（se・nw）では、大型機と同じく垂直尾翼が目立たない（胴の上に赤い棒として立たない。ユーザーの指示）。
        大型機の se・nw は尾翼の色（TAIL）の画素が 0。中型ジェットの赤い画素は 40 個以下で、どの行も幅 2px 以下。
        直す前の厚みを足した尾翼は、この数え方で se 767・nw 694 個、幅 16px だった。"""
        tail = aircraft.JET_TAIL
        for direction in ("se", "nw"):
            px = self.cell(direction).load()
            rows = {}
            for y in range(512):
                for x in range(512):
                    if px[x, y][3] and sum(abs(a - b) for a, b in zip(px[x, y][:3], tail)) < 90:
                        rows[y] = rows.get(y, 0) + 1
            self.assertLessEqual(sum(rows.values()), 40, direction)
            self.assertLessEqual(max(rows.values(), default=0), 2, direction)

    def test_no_special_colors_and_binary_alpha(self):
        pixels_are_binary_and_not_special(self, self.img)


class PropAirlinerTest(unittest.TestCase):
    """プロペラの旅客機の世代 2（#697）。DC-6 級の四発。胴の真ん中が基準点で、512 のセル。"""

    @classmethod
    def setUpClass(cls):
        cls.spec = aircraft.PROP
        cls.text = read(OBJ, "vehicle", "air", "airliner_prop", "airliner_prop.yaml")
        cls.table = yaml.safe_load(cls.text)
        cls.img = Image.open(os.path.join(OBJ, "vehicle", "air", "airliner_prop", "airliner_prop.png")).convert("RGBA")

    def test_table(self):
        self.assertEqual(self.text, aircraft.yaml_text(self.spec))
        self.assertEqual((self.table["name"], self.table["waytype"], self.table["cell_size"]), ("pak256_airliner_prop", "air", 512))
        self.assertEqual(list(self.table["emptyimage"]), list(V.DIRECTIONS))
        self.assertTrue(all(v.endswith(",-128,-128") for v in self.table["emptyimage"].values()))
        self.assertEqual((self.spec["real_length_m"], self.spec["real_span_m"], aircraft.length_of(self.spec)), (32.18, 35.81, 20))
        self.assertEqual(self.table["length"], aircraft.STOP_LENGTH_MAX)  # 表の length は 1 升で頭打ち（#697）
        self.assertEqual(self.table["retire_year"], 1953)  # #732（#697 では 1965）

    def test_values_are_the_reference(self):
        """値は pak128 の Douglas DC-6 の機能上の数値のまま（速さも変えない）。`runningcost` だけ 700 → 560（#731）。小型（211）と中型ジェット（880）の間。"""
        want = dict(payload=102, speed=507, power=6800, gear=65, weight=25, cost=18562300, runningcost=560, intro_year=1947)
        self.assertEqual({k: self.table[k] for k in want}, want)
        self.assertTrue(aircraft.SPEC["speed"] < self.table["speed"] < aircraft.JET["speed"])

    def test_art_is_what_the_script_draws(self):
        self.assertEqual(self.img.tobytes(), aircraft.draw_sheet(self.spec).tobytes())

    def test_listed_in_docs(self):
        cells = doc_rows()[self.spec["name"]]
        keys = ("payload", "speed", "power", "gear", "weight", "cost", "runningcost", "intro_year", "length")
        self.assertEqual(cells[2:11], [str(self.table[k]) for k in keys])

    def cell(self, direction):
        i = V.DIRECTIONS.index(direction)
        return self.img.crop((i * 512, 0, (i + 1) * 512, 512))

    def test_screen_size(self):
        """横向き（sw・ne）の胴の長さと、正面向き（se・nw）の翼の幅が、実物の大きさの ±8% に入る。"""
        px_per_m = V.PX_PER_UNIT_SIDE / V.M_PER_UNIT
        length = aircraft.length_of(self.spec) * V.M_PER_UNIT * px_per_m
        span = self.spec["real_span_m"] * px_per_m
        for direction, want in (("sw", length), ("ne", length), ("se", span), ("nw", span)):
            box = self.cell(direction).getbbox()
            self.assertAlmostEqual(box[2] - box[0], want, delta=want * 0.08, msg=direction)

    def test_inside_the_cell(self):
        """どの向きも、絵がセルの端から 8px 以上離れる。"""
        for direction in V.DIRECTIONS:
            box = self.cell(direction).getbbox()
            self.assertTrue(box[0] >= 8 and box[1] >= 8 and box[2] <= 504 and box[3] <= 504, f"{direction}: {box}")

    def test_reference_is_mid_fuselage(self):
        """基準点（セルの x 256）が、横向きでは胴の前後の真ん中、正面向きでは左右の真ん中に来る（判断 342）。"""
        for direction in ("sw", "ne", "se", "nw"):
            box = self.cell(direction).getbbox()
            self.assertAlmostEqual((box[0] + box[2]) / 2, 256, delta=12, msg=direction)

    def test_fin_is_inconspicuous_seen_from_ahead(self):
        """正面・真後ろ（se・nw）では、大型機と同じく垂直尾翼が目立たない（胴の上に緑の棒として立たない。ユーザーの指示）。
        大型機の se・nw は尾翼の色（TAIL）の画素が 0。プロペラ機の尾翼の緑（本色と、尾翼の厚みを足すと塗られる陰の面 0.78 倍）の画素は
        40 個以下で、どの行も幅 2px 以下（中型ジェットと同じ決まり。#678）。操縦席の窓の色を拾わないよう、色の差は 30 未満で数える。
        尾翼を厚くした絵は、この数え方で se 104・nw 80 個、幅 4px になり落ちる。"""
        tails = (aircraft.PROP_TAIL, aircraft.shade(aircraft.PROP_TAIL, 0.78))
        for direction in ("se", "nw"):
            px = self.cell(direction).load()
            rows = {}
            for y in range(512):
                for x in range(512):
                    if px[x, y][3] and any(sum(abs(a - b) for a, b in zip(px[x, y][:3], t)) < 30 for t in tails):
                        rows[y] = rows.get(y, 0) + 1
            self.assertLessEqual(sum(rows.values()), 40, direction)
            self.assertLessEqual(max(rows.values(), default=0), 2, direction)

    def test_no_special_colors_and_binary_alpha(self):
        pixels_are_binary_and_not_special(self, self.img)


class AddedAirlinerTest(unittest.TestCase):
    """世代を足した機（#732）: A300・A350・MD-90・Comet・727・DC-10・DC-3・Constellation。表・絵・docs の表・大きさの一致を、機ごとに調べる。
    値は pak128 の同じ機の機能上の数値（runningcost は登場年の L*（90 升）80% に下げた物がある。docs/airport.md）。"""

    PLANES = {
        "pak256_airliner_a300": dict(payload=266, speed=913, power=13500, gear=75, weight=90, cost=115664600, runningcost=1060, intro_year=1975, retire_year=2004),
        "pak256_airliner_a350": dict(payload=420, speed=903, power=24650, gear=80, weight=118, cost=126493200, runningcost=1060, intro_year=2018),
        "pak256_airliner_dc3": dict(payload=32, speed=274, power=1790, gear=55, weight=9, cost=3359493, runningcost=122, intro_year=1935, retire_year=1942),
        "pak256_airliner_constellation": dict(payload=62, speed=547, power=9700, gear=60, weight=36, cost=27784230, runningcost=454, intro_year=1942, retire_year=1948),
        "pak256_airliner_comet": dict(payload=56, speed=810, power=7200, gear=70, weight=34, cost=63855460, runningcost=421, intro_year=1952, retire_year=1960),
        "pak256_airliner_727": dict(payload=149, speed=861, power=8000, gear=75, weight=44, cost=76034130, runningcost=833, intro_year=1966, retire_year=1971),
        "pak256_airliner_dc10": dict(payload=250, speed=908, power=20500, gear=80, weight=109, cost=146814200, runningcost=1168, intro_year=1971, retire_year=1976),
        "pak256_airliner_md90": dict(payload=172, speed=811, power=8235, gear=80, weight=35, cost=38632150, runningcost=439, intro_year=1993, retire_year=2021),
    }

    @classmethod
    def setUpClass(cls):
        cls.specs = {s["name"]: s for s in aircraft.PRODUCTION if s["name"] in cls.PLANES}

    loaded = None

    def each(self):
        """(name, spec, 表の本文, 表, 絵)。絵と表は検査の間で使い回す（どの検査も読むだけ）。"""
        if AddedAirlinerTest.loaded is None:
            out = []
            for name, spec in self.specs.items():
                d = spec["dir"]
                text = read(OBJ, "vehicle", "air", d, spec["stem"] + ".yaml")
                img = Image.open(os.path.join(OBJ, "vehicle", "air", d, spec["stem"] + ".png")).convert("RGBA")
                out.append((name, spec, text, yaml.safe_load(text), img))
            AddedAirlinerTest.loaded = out
        return AddedAirlinerTest.loaded

    def test_all_specs_are_produced(self):
        self.assertEqual(set(self.specs), set(self.PLANES))

    def test_table_and_values(self):
        for name, spec, text, table, img in self.each():
            self.assertEqual(text, aircraft.yaml_text(spec))
            cell = spec["cell"]
            self.assertEqual((table["name"], table["waytype"], table["cell_size"]), (name, "air", cell))
            self.assertEqual(list(table["emptyimage"]), list(V.DIRECTIONS))
            off = (cell - 512) // -2 - 128  # 512 は -128、1024 は -384（基準点を胴の真ん中に）
            self.assertTrue(all(v.endswith(f",{off},{off}") for v in table["emptyimage"].values()), name)
            self.assertEqual(table["length"], aircraft.table_length(spec))
            self.assertLessEqual(table["length"], aircraft.STOP_LENGTH_MAX)
            want = self.PLANES[name]
            self.assertEqual({k: table[k] for k in want}, want)
            if "retire_year" not in want:
                self.assertNotIn("retire_year", table)

    def test_art_is_what_the_script_draws(self):
        for name, spec, text, table, img in self.each():
            self.assertEqual(img.tobytes(), aircraft.draw_sheet(spec).tobytes())

    def test_listed_in_docs(self):
        keys = ("payload", "speed", "power", "gear", "weight", "cost", "runningcost", "intro_year", "length")
        for name, spec, text, table, img in self.each():
            self.assertEqual(doc_rows()[name][2:11], [str(table[k]) for k in keys])

    def test_screen_size(self):
        """横向き（sw・ne）の胴の長さと、正面向き（se・nw）の翼の幅が、実物の大きさの ±8% に入る。"""
        px_per_m = V.PX_PER_UNIT_SIDE / V.M_PER_UNIT
        for name, spec, text, table, img in self.each():
            cell = spec["cell"]
            length = aircraft.length_of(spec) * V.M_PER_UNIT * px_per_m
            span = spec["real_span_m"] * px_per_m
            for direction, want in (("sw", length), ("ne", length), ("se", span), ("nw", span)):
                i = V.DIRECTIONS.index(direction)
                box = img.crop((i * cell, 0, (i + 1) * cell, cell)).getbbox()
                self.assertAlmostEqual(box[2] - box[0], want, delta=want * 0.08, msg=f"{name} {direction}")

    def test_inside_the_cell_and_reference_is_mid_fuselage(self):
        for name, spec, text, table, img in self.each():
            cell = spec["cell"]
            for direction in V.DIRECTIONS:
                i = V.DIRECTIONS.index(direction)
                box = img.crop((i * cell, 0, (i + 1) * cell, cell)).getbbox()
                self.assertTrue(box[0] >= 8 and box[1] >= 8 and box[2] <= cell - 8 and box[3] <= cell - 8, f"{name} {direction}: {box}")
                if direction in ("sw", "ne", "se", "nw"):
                    self.assertAlmostEqual((box[0] + box[2]) / 2, cell / 2, delta=12, msg=f"{name} {direction}")

    def test_tail_colour_is_not_shared(self):
        """尾翼の色は機ごとに違う（今の機: 小型・大型の青・中型ジェットの赤・プロペラの緑。足した機はそれと重ならない）。"""
        colours = {}
        for s in aircraft.PRODUCTION:
            g = s.get("gen", {})
            c = s.get("tail", g.get("tail"))
            if s is aircraft.JET:
                c = aircraft.JET_TAIL
            elif s is aircraft.PROP:
                c = aircraft.PROP_TAIL
            elif c is None:
                c = aircraft.TAIL
            colours[s["name"]] = c
        names = list(colours)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if {a, b} == {"pak256_airliner", "pak256_airliner_large"}:  # 小型・大型の青は #560 から同じ色
                    continue
                self.assertGreater(sum(abs(x - y) for x, y in zip(colours[a], colours[b])), 60, f"{a} と {b}")

    def test_no_special_colors_and_binary_alpha(self):
        for name, spec, text, table, img in self.each():
            for _, (r, g, b, a) in img.getcolors(1 << 16) or img.getcolors(img.width * img.height):
                self.assertIn(a, (0, 255))
                self.assertNotIn(r << 16 | g << 8 | b, SPECIAL, name)


class StopLengthTest(unittest.TestCase):
    """飛行機の表の length は 16（1 升）以下（#697）。本体は停留所の長さに収まる車両だけを積み、飛行機の停留所は 1 升なので、
    16 を超えると旅客を 1 人も積めない（中型プロペラ・中型ジェット・大型旅客機で、小型旅客機と同じ空港・同じ予定表では積まなかった）。"""

    def test_table_length_fits_one_tile(self):
        for d in ("airliner", "airliner_prop", "airliner_jet", "airliner_large", "airliner_a300", "airliner_a350", "airliner_md90", "airliner_comet", "airliner_727", "airliner_dc10", "airliner_dc3", "airliner_constellation"):
            table = yaml.safe_load(read(OBJ, "vehicle", "air", d, d + ".yaml"))
            self.assertLessEqual(table["length"], aircraft.STOP_LENGTH_MAX, d)

    def test_art_length_is_not_capped(self):
        """絵の胴は実物の長さのまま（length_of）。上限は表の length だけ。"""
        for spec, want in ((aircraft.SPEC, 11), (aircraft.PROP, 20), (aircraft.JET, 27), (aircraft.LARGE, 45)):
            self.assertEqual(aircraft.length_of(spec), want, spec["name"])
            self.assertEqual(aircraft.table_length(spec), min(want, 16), spec["name"])


class PassengerAirplaneEveryYearTest(unittest.TestCase):
    """方針 docs/vehicle-eras.md の 2.3: 1930〜2040 年のどの年にも旅客の飛行機が 1 つ以上買える（#678・#697）。"""

    @classmethod
    def setUpClass(cls):
        cls.planes = {d: yaml.safe_load(read(OBJ, "vehicle", "air", d, d + ".yaml"))
                      for d in ("airliner", "airliner_prop", "airliner_jet", "airliner_large", "airliner_a300", "airliner_a350", "airliner_md90", "airliner_comet", "airliner_727", "airliner_dc10", "airliner_dc3", "airliner_constellation")}

    def test_passenger_airplane_every_year(self):
        for year in range(1930, 2041):
            self.assertTrue(
                [p["name"] for p in self.planes.values() if p["intro_year"] <= year < p.get("retire_year", 3000)],
                f"{year} 年に買える旅客の飛行機が無い")

    NARROW = ("airliner", "airliner_dc3", "airliner_constellation", "airliner_prop", "airliner_comet", "airliner_jet", "airliner_727", "airliner_md90")
    WIDE = ("airliner_dc10", "airliner_a300", "airliner_large", "airliner_a350")

    def alive(self, name, year):
        p = self.planes[name]
        return p["intro_year"] <= year < p.get("retire_year", 3000)

    def test_at_most_two_generations_at_a_time(self):
        """決まり 3: 同じ年に 1 つの役に 3 世代以上を重ねない。狭胴機の線と広胴機の線を別の役として数える（docs/vehicle-eras.md の 2.3。#732）。"""
        for year in range(1930, 2041):
            for line in (self.NARROW, self.WIDE):
                self.assertLessEqual(len([d for d in line if self.alive(d, year)]), 2, year)

    def test_every_plane_is_in_a_line(self):
        self.assertEqual(sorted(self.NARROW + self.WIDE), sorted(self.planes))

    def test_retire_years(self):
        """引退年は L*（90 升）が 100% を超え始める年（docs/airport.md。#732）。引退する機には、その年かその前に登場する後継がある。
        引退年が無いのは最後の世代（A350）だけ。今の 4 機の引退年は小型 1936・プロペラ 1953・ジェット 1967・大型 2021。"""
        want = dict(airliner=1936, airliner_dc3=1942, airliner_constellation=1948, airliner_prop=1953, airliner_comet=1960,
                    airliner_jet=1967, airliner_727=1971, airliner_dc10=1976, airliner_a300=2004, airliner_md90=2021, airliner_large=2021)
        for d, year in want.items():
            self.assertEqual(self.planes[d]["retire_year"], year, d)
        self.assertEqual([d for d, p in self.planes.items() if "retire_year" not in p], ["airliner_a350"])
        for d, year in want.items():  # 引退する年にも買える飛行機がある（後継が先に登場している）
            self.assertTrue([e for e in self.planes if e != d and self.alive(e, year)], f"{d} の引退年 {year} に他の機が無い")


class OnewaySignTest(unittest.TestCase):
    """誘導路の一方通行の標識（#563）。"""

    def test_table_and_art_are_what_the_script_writes(self):
        self.assertEqual(read(OBJ, "airport", sign.NAME, sign.NAME + ".yaml"), sign.table())
        with Image.open(os.path.join(OBJ, "airport", sign.NAME, sign.NAME + ".png")) as im:
            self.assertEqual(im.convert("RGB").tobytes(), sign.sheet().tobytes())

    def test_cells(self):
        """dat が引くセルと、そのセルの絵（列 i は標識の向き n・s・w・e。矢印は反対を指す）。"""
        t = table(sign.NAME, sign.NAME)
        self.assertEqual(t["image"], {i: f"oneway_sign.0.{i}" for i in range(4)})
        self.assertEqual((t["icon"], t["cursor"]), ("> oneway_sign.1.0", "oneway_sign.1.1"))
        with Image.open(os.path.join(OBJ, "airport", sign.NAME, sign.NAME + ".png")) as im:
            for i, point in enumerate(("s", "n", "e", "w")):
                cell = im.convert("RGB").crop((i * 256, 0, (i + 1) * 256, 256))
                self.assertEqual(cell.tobytes(), sign.arrow_cell(point).tobytes(), i)
            # カーソルは、矢印（s）を 28px 下へ動かした物（本体の 16px 下げと合わせて 44px。#610）
            expected = Image.new("RGB", (256, 256), sign.air.CLEAR)
            expected.paste(sign.arrow_cell("s").crop((0, 0, 256, 256 - 28)), (0, 28))
            self.assertEqual(im.convert("RGB").crop((256, 256, 512, 512)).tobytes(), expected.tobytes())

    def test_table(self):
        t = table(sign.NAME, sign.NAME)
        self.assertEqual((t["obj"], t["waytype"], t["single_way"], t["no_foreground"]), ("roadsign", "air", 1, 1))
        cells = doc_rows()[t["name"]]
        self.assertEqual((cells[4], cells[5], cells[8]), (str(t["cost"]), str(t["maintenance"]), str(t["intro_year"])))

    def test_arrow_points_to_the_passable_direction(self):
        """image[i] は標識の向き n・s・w・e。通れるのは反対の向きなので、矢印の先（頭の根元の幅の広い所）はそちら。"""
        for i, point in enumerate(("s", "n", "e", "w")):
            off = sign.OFFSETS[0]
            a, c = sign.LENGTH / 2 - sign.HEAD_L + 0.001, off + sign.HEAD_W / 2 - 0.005
            u, v = {"s": (0.5 + c, 0.5 + a), "n": (0.5 + c, 0.5 - a), "e": (0.5 + a, 0.5 + c), "w": (0.5 - a, 0.5 + c)}[point]
            self.assertEqual(sign.colour_at(sign.POINTS[i], u, v), sign.COLOUR, point)
            self.assertEqual(sign.POINTS[i], point)


class ToolbarTest(unittest.TestCase):
    def test_air_toolbar(self):
        menu = read(ROOT, "config", "menuconf.tab")
        # 段の番号は、ほかの乗り物の段が入るとずれるので、AIRTOOLS の行から読む
        m = re.search(r"toolbar\[0\]\[\d+\]=toolbar\[(\d+)\],52,,AIRTOOLS,airtools\.txt", menu)
        self.assertTrue(m, "AIRTOOLS の入口が無い")
        lines = re.findall(r"(?m)^toolbar\[%s\]\[\d+\]=(\S+)" % m.group(1), menu)
        self.assertEqual(lines, ["ways(16,0)", "ways(16,1)", "signs(16)", "general_tool[17],53,,16", "buildings(33,16)",
                                 "buildings(34,16)", "buildings(35,16)"])


if __name__ == "__main__":
    unittest.main()
