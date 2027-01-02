"""モノレールの貨物の列車（動力車・コンテナの貨車・ホッパー車・タンク車）と地上の貨物の駅の絵の検査（#1114）。MIT License。
    python -X utf8 -m unittest discover -s tools -p "test_monorail_freight.py"
コミットした PNG と寸法の表（objects/station/monorail_stops/layout.py）を見る。Blender の中でモデルの形を見るのは blender/check_monorail_freight.py。
表（.yaml）の検査は、車両が test_vehicle_monorail.py、駅が test_stations.py。
"""
import json
import os
import sys
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialcolors import PLAYER1, PLAYER2, SPECIAL  # noqa: E402
from vehicle_testlib import HEAD_LIGHT, NIGHT_LIGHTS, ROOT, TAIL_LIGHT, V, assert_clean, assert_night_lights, load_module  # noqa: E402

CAR = os.path.join(ROOT, "objects", "vehicle", "monorail")
STOPS = os.path.join(ROOT, "objects", "station", "monorail_stops")
KEY = "monorail_freight_station"
CELL = 256
SNOW_ROW = 3
CLEAR = (231, 255, 255)
WINDOW, WORK, LAMP = 0x57656F, 0x4D4D4D, 0xC9C9C9      # 夜の窓・作業灯・街灯と名板の文字（tools/lights.py）
HALF_W = 1.5 * V.RAIL_WIDTH_SCALE                      # 描いた車体の半幅 2.1m
PX_Z = V.PX_PER_M_Z
MOTORS = ("cargo_motor", "cargo_motor_1985")
CAR_ROWS = {"cargo_motor": ("motor",), "cargo_motor_1985": ("motor",), "container_wagon": ("empty", "Moebel"),
            "hopper_wagon": ("empty", "Kohle", "Eisenerz", "grain"), "tank_wagon": ("tank",)}
WAGONS = tuple(s for s in CAR_ROWS if s not in MOTORS)
LENGTH = {s: 6 if s in MOTORS else 9 for s in CAR_ROWS}
CAR_TOP = {"motor": 5.98, "empty": 3.1, "Moebel": 5.99, "Kohle": 5.3, "Eisenerz": 5.3, "grain": 5.3, "tank": 5.4}   # 行ごとの上端（描いた m）
TOP_OF = {("hopper_wagon", "empty"): 5.3}             # ホッパーの壁は、空でもコンテナの貨車の床より高い


def dims():
    return load_module("monorail_station_layout_for_freight", "station", "monorail_stops", "layout.py")


def codes(rgb):
    a = np.asarray(rgb).astype(int)
    return a[..., 0] << 16 | a[..., 1] << 8 | a[..., 2]


class CargoCarTest(unittest.TestCase):
    def cells(self):
        """(物, 行の名前, 向き, セルの絵)"""
        for stem, rows in CAR_ROWS.items():
            with Image.open(os.path.join(CAR, stem, f"{stem}.png")) as im:
                self.assertEqual((im.mode, im.size), ("RGBA", (CELL * 8, CELL * len(rows))), stem)
                for r, row in enumerate(rows):
                    for i, d in enumerate(V.DIRECTIONS):
                        yield stem, row, d, im.crop((i * CELL, r * CELL, (i + 1) * CELL, (r + 1) * CELL))

    def test_hopper_loads(self):
        """積んだホッパーは空と違う絵で、鉄鉱石の行は石炭の行より赤い。"""
        rows = {(row, d): np.asarray(cell).astype(int) for stem, row, d, cell in self.cells() if stem == "hopper_wagon"}
        for d in V.DIRECTIONS:
            with self.subTest(d=d):
                empty, coal, ore, grain = (rows[r, d] for r in CAR_ROWS["hopper_wagon"])
                self.assertGreater(int((np.abs(empty - coal).sum(-1) > 40).sum()), 400, "石炭の山が無い")
                diff = np.abs(coal - ore).sum(-1) > 40
                self.assertGreater(int(diff.sum()), 700, "鉄鉱石の行が石炭の行と同じ")
                red = lambda a: float((a[..., 0] - a[..., 2])[diff].mean())
                self.assertGreater(red(ore) - red(coal), 40, "鉄鉱石の行が赤くない")
                heap = np.abs(coal - grain).sum(-1) > 40
                self.assertGreater(int(heap.sum()), 700, "穀物の行が石炭の行と同じ")
                self.assertGreater(float((grain - coal)[heap][:, :3].mean()), 40, "穀物の行が明るくない")

    def test_tank_barrel(self):
        """タンク車には胴がある（上端が、空のコンテナの貨車の床より 1m 以上高い）。"""
        for stem, row, d, cell in self.cells():
            if stem == "tank_wagon":
                with self.subTest(d=d):
                    whole = V.footprint(d, LENGTH[stem], 2 * HALF_W, V.FRONT_UNITS, centered=True)
                    limit = min(V.to_screen(x, y, CAR_TOP["empty"] + 1.0)[1] for x, y in whole)
                    self.assertLessEqual(cell.getchannel("A").getbbox()[1], limit, "胴が無い")

    def test_clean_and_player_color(self):
        for stem, row, d, cell in self.cells():
            with self.subTest(stem=stem, row=row, d=d):
                assert_clean(self, cell, f"{stem} {row} {d}", PLAYER1 | (NIGHT_LIGHTS if stem in MOTORS else frozenset()))
                on = np.asarray(cell)[..., 3] > 0
                self.assertGreater(int(np.isin(codes(cell.convert("RGB"))[on], list(PLAYER1)).sum()), 30, "会社の色の画素が少ない")

    def test_length_and_position(self):
        """足元の枠は、旅客の車両と同じ決まり（length × 1.65m・描いた幅 4.2m・線路の中心）の位置。枠より外へ 2px 以上出ない。
        横の枠は、連結のすき間（前後 1px ずつ）と、奥の側の裾を描かない分だけ狭い。"""
        for stem, row, d, cell in self.cells():
            with self.subTest(stem=stem, row=row, d=d):
                whole = V.footprint(d, LENGTH[stem], 2 * HALF_W, V.FRONT_UNITS, centered=True)
                pts = [V.to_screen(x, y, z) for x, y in whole for z in (0.0, TOP_OF.get((stem, row), CAR_TOP[row]))]
                l, t, r, b = cell.getchannel("A").getbbox()
                x0, x1, y0, y1 = min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)
                self.assertTrue(-1.5 <= l - x0 <= 4 and -1.5 <= x1 - r <= 4, f"横 {l}〜{r} 決まり {x0:.1f}〜{x1:.1f}")
                self.assertGreaterEqual(t, y0 - 1.5, "上へ出る")
                self.assertLessEqual(b, y1 + 1.5, "地面より下へ出る")
                if d in ("sw", "ne"):
                    self.assertGreaterEqual((x1 - x0) - (r - l), 1, "連結のすき間が無い")

    def test_beam_notch_is_open_and_far_bogie_is_not_drawn(self):
        """端の面の下は、桁の通る所が透明。奥の側（桁の向こう）の台車の覆いは描かない（#806）。
        台車の中心の高さ 0.9m の点で見る: 斜めの向きは手前の側だけ、端が正面を向く se・nw は両側が塗ってある。"""
        for stem, row, d, cell in self.cells():
            if d in ("sw", "ne"):          # 真横は、奥の側が手前の側の真後ろに隠れる
                continue
            with self.subTest(stem=stem, row=row, d=d):
                a = np.asarray(cell)[..., 3]
                whole = V.footprint(d, LENGTH[stem], 2 * HALF_W, V.FRONT_UNITS, centered=True)
                ends = ((whole[0], whole[1]), (whole[2], whole[3]))
                (p, q) = max(ends, key=lambda e: V.to_screen(*e[0])[1] + V.to_screen(*e[1])[1])    # 手前の端の辺

                def at(t, z):
                    x, y = V.to_screen(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z)
                    return int(a[round(y), round(x)])
                self.assertEqual(at(0.5, 0.8), 0, "桁の通る所が塞がっている")
                if d in ("se", "nw"):
                    self.assertTrue(at(0.10, 0.9) and at(0.90, 0.9), "両側の台車が要る")
                else:
                    far = 0.08 if V.to_screen(*p)[1] < V.to_screen(*q)[1] else 0.92
                    self.assertEqual(at(far, 0.8), 0, "奥の側の台車が描かれている")

    def test_lights(self):
        """動力車は前の端の前照灯と後ろの端の尾灯だけ（低い所）。貨車には灯りを置かない。"""
        for motor in MOTORS:
            with Image.open(os.path.join(CAR, motor, motor + ".png")) as im:
                assert_night_lights(self, im, CELL, 5.0, motor, windows=False, low=True)
        for stem, row, d, cell in self.cells():
            if stem in WAGONS:
                got = {c[:3] for _, c in cell.getcolors(1 << 16) if c[3]}
                self.assertFalse(got & {HEAD_LIGHT, TAIL_LIGHT}, f"{row} {d}")

    def test_loaded_is_the_empty_car_plus_a_container(self):
        cells = {(row, d): cell for stem, row, d, cell in self.cells() if stem == "container_wagon"}
        for d in V.DIRECTIONS:
            empty, full = (cells[row, d].getchannel("A").getbbox() for row in ("empty", "Moebel"))
            self.assertEqual(empty[3], full[3], f"{d}: 足元がずれる")
            self.assertGreaterEqual(empty[1] - full[1], 8, f"{d}: 積んだ絵が高くない")


class FreightStationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = dims()
        with Image.open(os.path.join(STOPS, f"{KEY}.png")) as im:
            cls.sheet = im.convert("RGB")
        a = np.asarray(cls.sheet)
        cls.on = (a != CLEAR).any(-1)
        cls.code = codes(cls.sheet)

    def cell(self, arr, row, col):
        return arr[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL]

    def each(self):
        """(行の始め = 夏・雪, 列, 側, 軸, クレーン)"""
        for top in (0, SNOW_ROW):
            for col, (side, axis, crane) in enumerate(self.D.FREIGHT_COLUMNS):
                yield top, col, side, axis, crane

    def screen(self, axis, a, c, z):
        """桁に沿う a・直交する c（画面の手前が正）・高さ z（m）→ セルの中の画素。"""
        x, y = (c, a) if axis == "NS" else (a, c)
        return 128 + (x - y) * 128 / self.D.TILE, 192 + (x + y) * 64 / self.D.TILE - z * PX_Z

    def test_dims(self):
        """上端と、列車の通る所の決まり（site/spec/canal-monorail-depot.md。#1114）。"""
        D = self.D
        with open(os.path.join(ROOT, "infra", "monorail", "dims.json"), encoding="utf-8") as f:
            infra = json.load(f)
        self.assertEqual((D.BEAM_W, D.BEAM_TOP), (infra["monorail.beam_w"], infra["monorail.beam_top"]))
        self.assertAlmostEqual(D.CAR_HALF, HALF_W)
        self.assertAlmostEqual(D.CAR_TOP, 5.0 * V.RAIL_HEIGHT_SCALE)
        self.assertGreaterEqual(D.GIRDER_Z[0] - D.CAR_TOP, 1.0)              # 積んだ列車の上端と主げたの下面
        self.assertLess(D.GIRDER_Z[1], D.DECK_UNDER)
        self.assertGreater(abs(D.CRANE_LEG_C[0]) - D.CRANE_LEG_HALF, D.CAR_HALF)
        self.assertLess(D.CRANE_LEG_C[1] + D.CRANE_LEG_HALF, D.T)
        self.assertGreater(D.YARD_C[0], D.CAR_HALF)

    def test_sheet(self):
        self.assertEqual(self.sheet.size, (CELL * 8, CELL * 5))
        self.assertEqual(sorted(self.D.FREIGHT_COLUMNS), sorted({(s, x, c) for s in ("near", "far") for x in ("NS", "EW") for c in (True, False)}))
        for top, col, side, axis, crane in self.each():
            self.assertTrue(self.cell(self.on, top, col).any(), f"{top} 行 {col} 列の後ろの絵が空")
            self.assertEqual(self.cell(self.on, top + 1, col).any(), crane or side == "near", f"{top + 1} 行 {col} 列の前の絵")
        icon = self.sheet.crop((0, 512, 256, 768))
        self.assertTrue(all(icon.getpixel((x, y)) != CLEAR for x in range(192) for y in range(24, 168)))
        self.assertFalse(self.cell(self.on, 2, 0)[192:].any() or self.cell(self.on, 2, 0)[:, 192:].any())
        self.assertFalse(self.on[512:768, 256:].any())
        special = set(self.cell(self.code, 2, 0)[self.cell(self.on, 2, 0)].tolist()) & SPECIAL
        self.assertTrue(special & PLAYER1 and special & PLAYER2, "道具の絵に会社の色が無い（#1162）")
        self.assertEqual(special - PLAYER1 - PLAYER2, set(), "道具の絵に会社の色でない特別な色")

    def test_lower_than_the_deck(self):
        """どの画素も、升の中の高さ 9.18m までの点に当たる（それより上へ出ない）。"""
        for top, col, *_ in self.each():
            for row in (top, top + 1):
                ys, xs = np.nonzero(self.cell(self.on, row, col))
                if len(ys):
                    limit = 128 + np.abs(xs + 0.5 - 128) / 2 - self.D.DECK_UNDER * PX_Z
                    self.assertGreaterEqual(float((ys + 1 - limit).min()), 0.0, f"{row} 行 {col} 列")

    def test_front_keeps_the_train_open(self):
        """前の絵の脚は、列車の通る所に入らない。入ると、桁の中心の線を下から覆うので、
        置き場が奥の向き（前の絵は脚と主げただけ）で、桁の上面の中心から列車の床（2.4m）までの画素が、脚の幅の外で空いていることを見る。"""
        D = self.D
        for top, col, side, axis, crane in self.each():
            if side == "near" or not crane:
                continue
            on = self.cell(self.on, top + 1, col)
            legs = D.CRANE_LEG_C[0] * -1                                         # 画面の手前の脚の c
            for a in np.arange(-13.0, 13.0, 0.4):
                for z in (1.9, 2.4):
                    x, y = self.screen(axis, a, 0.0, z)
                    near = a + legs                                             # この画素に重なる、脚の面の上の a
                    if D.CRANE_A - 5.6 < near < D.CRANE_A + 5.6:                # 脚の枠の幅（沿う向き）
                        continue
                    self.assertFalse(on[int(y), int(x)], f"{top + 1} 行 {col} 列: a={a:.1f} z={z}")

    def test_back_does_not_cover_the_beam(self):
        """後ろの絵は桁の後に描かれる。桁の上面と手前の面に当たる画素は空。"""
        half, top_z = self.D.BEAM_W / 2, self.D.BEAM_TOP
        for top, col, side, axis, crane in self.each():
            on = self.cell(self.on, top, col)
            hit = [(round(float(a), 1), c, z) for a in np.arange(-10.0, 12.5, 0.3)
                   for c, z in ((-half + 0.3, top_z), (0.0, top_z), (half, top_z), (half, 1.2), (half, 0.5))
                   for x, y in (self.screen(axis, a, c, z),) if on[int(y), int(x)]]
            self.assertEqual(hit, [], f"{top} 行 {col} 列")

    def test_tiles_join(self):
        """クレーンのある升と無い升は、置き場の舗装・荷の車の帯・レールが同じ位置で升の端まで続く。
        升の南・北の端（東・西）の近くの地面の画素が、同じ側・同じ軸の 2 つの升で同じ物の色。クレーンの影の分の明るさの違い（1.5 倍まで）は許し、明るさをそろえた色で比べる。"""
        rgb = np.asarray(self.sheet).astype(int)
        cols = {key: i for i, key in enumerate(self.D.FREIGHT_COLUMNS)}
        D = self.D
        for side in ("near", "far"):
            k = 1 if side == "near" else -1
            for axis in ("NS", "EW"):
                one, two = cols[side, axis, True], cols[side, axis, False]
                for c in (3.35, 3.75, 4.6, 5.6, 6.6, 7.1, 12.10):                # 縁・白線・車の帯・白線・レール
                    x, y = (int(v) for v in self.screen(axis, 12.9, k * c, 0.2 if c == D.CRANE_LEG_C[1] else 0.03))
                    p, q = (self.cell(rgb, 0, i)[y, x] for i in (one, two))
                    self.assertTrue(tuple(p) != CLEAR and tuple(q) != CLEAR, f"{side} {axis} c={c}: 舗装が端まで無い")
                    ratio = p.sum() / q.sum()
                    self.assertTrue(1 / 1.5 < ratio < 1.5, f"{side} {axis} c={c}: {p} と {q}")
                    self.assertLessEqual(float(np.abs(p / ratio - q).max()), 12, f"{side} {axis} c={c}: {p} と {q}")

    def test_colors_and_night_lights(self):
        """会社の色1・色2 と、夜の灯り。クレーンの升は運転室の窓と作業灯、置き場だけの升は小屋の窓と街灯・名板の文字。"""
        for top, col, side, axis, crane in self.each():
            both = np.concatenate([self.cell(self.code, r, col)[self.cell(self.on, r, col)] for r in (top, top + 1)])
            n = {c: int((both == c).sum()) for c in (WINDOW, WORK, LAMP)}
            msg = f"{top} 行 {col} 列 {({f'{c:06X}': v for c, v in n.items()})}"
            self.assertGreater(int(np.isin(both, list(PLAYER1)).sum()), 100, msg)
            self.assertGreater(int(np.isin(both, list(PLAYER2)).sum()), 5, msg)
            self.assertGreaterEqual(n[WINDOW] + (0 if crane else n[WORK]), 15, msg)
            self.assertGreaterEqual(n[WORK] if crane else n[LAMP], 4, msg)
            odd = {f"{v:06X}" for v in np.unique(both) if int(v) in SPECIAL - PLAYER1 - PLAYER2 - {WINDOW, WORK, LAMP}}
            self.assertFalse(odd, msg)


if __name__ == "__main__":
    unittest.main()
