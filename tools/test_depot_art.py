"""車庫 9 種の絵（objects/station/depots/blender/ が描いて infra/*/pak256_*_depot/ に置くシート）の検査（#956）。MIT License。

Blender は使わない（Pillow だけ。CI と同じ）。見ること:
- 描くスクリプトの一覧と infra の車庫、シートの形と dat の並び、カーソルの札とカーソルの絵。
- 高さの上限（上を通る高架・橋の床の下面）とタイルの縁から、絵がはみ出さないこと。入口の寸法と上限を、モデルが infra の dims.json の値で持つこと。
- 車両の通る口が手前の絵で塞がれず、道の絵の上に奥の絵が描かれていないこと。
- 会社の色1 と、夜に灯る窓が、4 つの向き・夏と雪のどれでも見えること。昼に真っ白な点・8 段に落としたときの赤紫のまだらが無いこと。
モデルの寸法そのものは check_depots.py（Blender の中で動く）が見る。
"""
import ast
import json
import os
import sys
import unittest

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MODELS = os.path.join(ROOT, "objects", "station", "depots", "blender")
sys.path[:0] = [HERE, os.path.join(HERE, "blender"), MODELS]
import ami_way  # noqa: E402
import render_depots as rd  # noqa: E402
import way_icons  # noqa: E402
from specialcolors import PLAYER1, PLAYER2, SPECIAL, TRANSPARENT  # noqa: E402

CLEAR = (231, 255, 255)
CX, CY = 128, 192                    # モデルのセルの中の、タイルの中心
TILE, PXU, PXZ = 26.4, 128 / 26.4, 64 / 10.78   # タイルの辺（m）・水平 1m の横の px（縦はその半分）・高さ 1m の px
FOLDER = {"rail": "rail", "road": "road", "road_brick": "road", "tram": "tram", "canal": "canal", "monorail": "monorail", "narrow": "narrow", "wide": "wide", "wide_brick": "wide"}
DOOR_KIND = {"narrow": "rail", "wide": "rail", "wide_brick": "rail"}
SAME = {"road_brick": "road"}          # 同じ道の 1900 年の古い姿（#1520）は、道と口の値をもとの種類と同じにする
# 奥の絵の床を描かない、道の中心からの幅（m。画面の奥の側, 手前の側）。道の絵の幅から、道床の裾に重ねる分を引いた値
WAY_HALF = {"rail": (2.5, 2.8), "road": (8.8, 8.8), "road_brick": (8.8, 8.8), "tram": (1.5, 1.6), "canal": (9.9, 9.9), "monorail": (3.2, 1.2), "narrow": (2.5, 2.8), "wide": (2.5, 2.8), "wide_brick": (2.5, 2.8)}
# 入口の壁がタイルの中ほどにある種類の、壁の外の面の位置（中心から入口の側へ m）と、壁の口の半幅。壁から奥では、床は口の幅より外（壁の足元は道の縁に載る）
INNER_WALL = {"road": (6.9, 7.5), "road_brick": (6.9, 7.5), "canal": (3.4, 6.0)}
# 口の面（道の中心から口までの m）と、その面で手前の絵が塞いでよい割合。道路は屋根の柱の内側、運河はクレーンのけたの下を見る
MOUTH = {"rail": 12.7, "road": 13.0, "road_brick": 13.0, "tram": 12.7, "canal": 12.1, "monorail": 12.3, "narrow": 12.5, "wide": 12.6, "wide_brick": 12.7}
# 古い姿だけが壁の外へ出す石の縁（中心からの u の下限・上限、v の下限・上限。m）。道の絵の黒い縁を隠す（#1520）
STRIP = {"road_brick": (-8.8, -7.2, 10.8, 12.8)}
PLACE = (((1, 0), (0, 1)), ((0, 1), (1, 0)), ((1, 0), (0, -1)), ((0, -1), (1, 0)))   # parts_airport.PLACE_OPEN と同じ


def load(name):
    with open(os.path.join(ROOT, "infra", name, "dims.json"), encoding="utf-8") as f:
        return json.load(f)


def deck_bottom():
    """線路と道路の高架の床の下面（地面からの m）の低い方。線路はレールの頭が、道路は路面が 2 段（64px = 10.78m）。"""
    rail, road = load("rail"), load("road")
    return min(10.78 - rail["rail.top"] - rail["elevated.base_h"] - rail["elevated.body_d"],
               10.78 - road["elevated.base_h"] - road["elevated.body_d"])


def constant(tree, name):
    """モジュールの name = … の右辺。a, b = … の組も見る。"""
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                names = [e.id for e in t.elts] if isinstance(t, ast.Tuple) else [getattr(t, "id", None)]
                if name in names:
                    return node.value
    raise AssertionError(f"{name} の代入が無い")


def tree_of(name):
    with open(os.path.join(MODELS, name + ".py"), encoding="utf-8") as f:
        return ast.parse(f.read())


def screen(x, y, z):
    """ゲームの座標（x = 東・y = 南・z = 上。m）の、セルの中の位置（px）。"""
    return CX + (x - y) * PXU, CY + (x + y) * PXU / 2 - z * PXZ


class DepotSheets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.found = ami_way.specs()
        cls.sheets = {}
        for key, name in rd.THINGS.items():
            with Image.open(os.path.join(os.path.dirname(cls.found[name]), name + ".png")) as im:
                cls.sheets[key] = im.convert("RGB")

    def cell(self, key, layer, layout, snow=False):
        """モデルの 256 のセル。"""
        n, (dx, dy) = rd.SHEET_CELL, rd.PUT
        x, y = layout * n + dx, ("bf".index(layer) + (2 if snow else 0)) * n + dy
        return self.sheets[key].crop((x, y, x + 256, y + 256))

    def each(self):
        for key in rd.THINGS:
            for layout in range(4):
                for snow in (False, True):
                    yield key, layout, snow

    def test_every_depot_is_drawn(self):
        depots = {n for n, p in self.found.items() if ami_way.load_spec(p)["kind"] == "depot"}
        self.assertEqual(set(rd.THINGS.values()), depots)

    def test_sheet_layout_matches_the_dat(self):
        n = rd.SHEET_CELL
        for key, name in rd.THINGS.items():
            with self.subTest(key):
                sheet = self.sheets[key]
                self.assertEqual(sheet.size, (n * 5, n * 4))
                dat = way_icons.read_dat(os.path.join(os.path.dirname(self.found[name]), name + ".dat"))
                self.assertEqual((way_icons.cell_of(dat["icon"]), way_icons.cell_of(dat["cursor"])), ((0, 4), (1, 4)))
                for season in (0, 1):
                    for i in range(4):
                        for row, k in enumerate(("backimage", "frontimage")):
                            self.assertEqual(way_icons.cell_of(dat[f"{k}[{i}][0][0][0][0][{season}]"]), (row + 2 * season, i))
                # モデルのセルの外と、使わないセルは空
                rest = sheet.copy()
                for r in range(4):
                    for i in range(4):
                        rest.paste(CLEAR, (i * n + rd.PUT[0], r * n + rd.PUT[1], i * n + rd.PUT[0] + 256, r * n + rd.PUT[1] + 256))
                rest.paste(CLEAR, (4 * n, 0, 5 * n, 2 * n))
                self.assertIsNone(ImageChops.difference(rest, Image.new("RGB", rest.size, CLEAR)).getbbox())

    def test_cursor_is_the_south_picture_with_the_plate(self):
        n = rd.SHEET_CELL
        for key, name in rd.THINGS.items():
            with self.subTest(key):
                dat = way_icons.read_dat(os.path.join(os.path.dirname(self.found[name]), name + ".dat"))
                want = Image.new("RGB", (n, n), CLEAR)
                for k in "bf":
                    rd.paste_over(want, self.cell(key, k, 0), rd.PUT)
                want.paste(rd.plate(name, dat), rd.PLATE_AT)
                got = self.sheets[key].crop((4 * n, n, 5 * n, 2 * n))
                self.assertIsNone(ImageChops.difference(got, want).getbbox())

    def test_top_is_the_bottom_of_the_elevated_deck(self):
        self.assertAlmostEqual(ast.literal_eval(constant(tree_of("parts_depot"), "TOP")), deck_bottom(), places=6)

    def test_models_read_the_door_from_dims(self):
        for key in rd.THINGS:
            with self.subTest(key):
                value = constant(tree_of(key), "DW")
                self.assertIsInstance(value, ast.Call)
                self.assertEqual(value.func.id, "door")
                self.assertEqual([a.value for a in value.args], [FOLDER[key]] + ([DOOR_KIND[key]] if key in DOOR_KIND else []))

    def test_pictures_stay_in_the_tile_and_under_the_deck(self):
        """横はタイルの幅、下はタイルの手前の 2 辺（壁の足元の 2px まで）、上はタイルの奥の 2 辺の、床の下面の高さまで。"""
        top = deck_bottom() * PXZ
        for key, layout, snow in self.each():
            for layer in "bf":
                with self.subTest(f"{key} {layer}{layout} {'雪' if snow else '夏'}"):
                    px, bad = self.cell(key, layer, layout, snow).load(), []
                    for x in range(256):
                        d = abs(x + 0.5 - CX) / 2
                        bad += [(x, y) for y in range(256) if px[x, y] != CLEAR and not CY - 64 + d - top - 1 <= y <= CY + 64 - d + 2]
                    self.assertEqual(bad[:5], [])

    def test_mouth_is_open(self):
        """入口が手前の向き（0・1）で、口の面の、入口の幅と高さの中を、手前の絵が塞がない（枠の縁の 2px は数えない）。"""
        for key in rd.THINGS:
            d = load(FOLDER[key])
            wide, high = (d[f"depot.{DOOR_KIND.get(key, SAME.get(key, key))}.door_{c}"] for c in "wh")
            half = wide / 2
            for layout, snow in ((0, False), (0, True), (1, False), (1, True)):
                with self.subTest(f"{key} {layout} {'雪' if snow else '夏'}"):
                    px, total, shut = self.cell(key, "f", layout, snow).load(), 0, 0
                    (a, b), (c, e) = PLACE[layout]
                    for i in range(int(half * 10) - 4):
                        for k in range(4, int(high * 10) - 5, 2):
                            u, v = i / 5 - half + 0.4, MOUTH[key]
                            x, y = screen(a * u + b * v, c * u + e * v, k / 10)
                            total += 1
                            shut += px[int(x), int(y)] != CLEAR
                    self.assertLessEqual(shut / total, 0.03, f"{shut}/{total}")

    def test_far_side_of_the_mouth_is_not_in_the_front_picture(self):
        """入口が手前の向き（0・1）では、線路より奥の側の戸・壁・枠は、口を出た車両の後ろにある。手前の絵に戻ると車両の上に重なる（#1793）。
        奥の側（線路の中心から戸口の半幅より外。入口が南なら西）の物しか写らない画面の列を見る。"""
        for key in rd.THINGS:
            half = load(FOLDER[key])[f"depot.{DOOR_KIND.get(key, SAME.get(key, key))}.door_w"] / 2
            line = screen(-half, TILE / 2, 0)[0]
            for layout, snow in ((0, False), (0, True), (1, False), (1, True)):
                with self.subTest(f"{key} {layout} {'雪' if snow else '夏'}"):
                    px = self.cell(key, "f", layout, snow).load()
                    columns = range(int(line)) if layout == 0 else range(int(2 * CX - line) + 1, 256)
                    self.assertEqual([(x, y) for x in columns for y in range(256) if px[x, y] != CLEAR][:5], [])

    def test_far_side_of_the_mouth_face_is_clear(self):
        """口の面の、戸口のすぐ外の奥の側（u は -戸口の半幅 の 0.3〜1.2m 外）も、手前の絵に無い。上の検査の列に入らない柱と戸を見る（#1793）。
        道路と運河の車庫は、この面の画面の位置に手前の側の物も写るので見ない。"""
        for key in rd.THINGS:
            if key in INNER_WALL:
                continue
            d = load(FOLDER[key])
            wide, high = (d[f"depot.{DOOR_KIND.get(key, SAME.get(key, key))}.door_{c}"] for c in "wh")
            for layout, snow in ((0, False), (0, True), (1, False), (1, True)):
                with self.subTest(f"{key} {layout} {'雪' if snow else '夏'}"):
                    px, shut = self.cell(key, "f", layout, snow).load(), []
                    (a, b), (c, e) = PLACE[layout]
                    for i in range(3, 13):
                        for k in range(5, int(high * 10) - 9, 2):
                            u, v = -wide / 2 - i / 10, MOUTH[key]
                            x, y = screen(a * u + b * v, c * u + e * v, k / 10)
                            if px[int(x), int(y)] != CLEAR:
                                shut.append((int(x), int(y)))
                    self.assertEqual(shut[:5], [])

    def test_back_picture_leaves_the_way_free(self):
        """奥の絵の床は、道の絵の幅を避けた両脇だけ（手前の絵に隠れない所を見る）。"""
        for key, layout, snow in self.each():
            with self.subTest(f"{key} {layout} {'雪' if snow else '夏'}"):
                back, front = self.cell(key, "b", layout, snow).load(), self.cell(key, "f", layout, snow).load()
                (a, b), (c, e) = PLACE[layout]
                far, near = WAY_HALF[key]
                wall, mouth = INNER_WALL.get(key, (-99, 99))
                bad = set()
                for i in range(-int(far * 5), int(near * 5) + 1):
                    for j in range(-55, 65):
                        u, v = i / 5, j / 5
                        if v < wall + 1.0 and abs(u) > mouth - 0.7:   # 壁の足元（地面の 0.34m 下まで延ばした所）も除く
                            continue
                        u0, u1, v0, v1 = STRIP.get(key, (99, 99, 99, 99))
                        if u0 <= u <= u1 and v0 <= v <= v1:
                            continue
                        x, y = screen(a * u + b * v, c * u + e * v, 0)
                        p = (int(x), int(y))
                        if 0 <= p[1] < 256 and front[p] == CLEAR and back[p] != CLEAR:
                            bad.add(p)
                self.assertEqual(sorted(bad)[:5], [])

    def test_company_colour_is_seen_from_every_side(self):
        """会社の色1 の画素が、どの向き・季節でも 500 以上。"""
        for key, layout, snow in self.each():
            with self.subTest(f"{key} {layout} {'雪' if snow else '夏'}"):
                seen = self.cell(key, "f", layout, snow)
                count = sum(n for n, (r, g, b) in seen.getcolors(1 << 16) if r << 16 | g << 8 | b in PLAYER1)
                self.assertGreaterEqual(count, 500)

    def test_windows_are_lit_at_night(self):
        """夜に灯る窓の色が、どの向き・季節でも手前の絵にある（前の車庫は 1 つの向きで 364 画素。その 3 分の 1 から 1.5 倍）。カーソル・アイコンには無い。"""
        window = 0x57656F
        for key, layout, snow in self.each():
            with self.subTest(f"{key} {layout} {'雪' if snow else '夏'}"):
                count = sum(n for n, (r, g, b) in self.cell(key, "f", layout, snow).getcolors(1 << 16) if r << 16 | g << 8 | b == window)
                self.assertTrue(120 <= count <= 546, count)

    def test_back_picture_is_the_front_where_the_front_hides_it(self):
        """手前の絵が不透明な所の奥の絵は、手前の絵と同じ（#992）。上の高架で手前の絵が切れても、壁の上の黒い線が出ない。"""
        for key, layout, snow in self.each():
            with self.subTest(f"{key} {layout} {'雪' if snow else '夏'}"):
                back, front = (self.cell(key, k, layout, snow) for k in "bf")
                pairs = zip(zip(*[iter(back.tobytes())] * 3), zip(*[iter(front.tobytes())] * 3))
                clear = bytes(rd.CLEAR)
                self.assertEqual(sum(1 for p, q in pairs if bytes(q) != clear and p != q), 0)

    def test_special_colours_of_icon_and_cursor(self):
        """アイコン（上の升）の特別な色は会社の色だけで、色1 がある（#1162）。カーソル（下の升）には無い。"""
        n = rd.SHEET_CELL
        for key in rd.THINGS:
            icon, cursor = ({r << 16 | g << 8 | b for _, (r, g, b) in self.sheets[key].crop((4 * n, y * n, 5 * n, y * n + n)).getcolors(1 << 20)}
                            & (SPECIAL - {TRANSPARENT}) for y in (0, 1))
            with self.subTest(key):
                self.assertTrue(icon & PLAYER1)
                self.assertEqual(icon - PLAYER1 - PLAYER2, set())
                self.assertEqual(cursor, set())

    def test_no_white_dots_by_day_and_no_purple_greys(self):
        for key, layout, snow in self.each():
            for layer in "bf":
                with self.subTest(f"{key} {layer}{layout} {'雪' if snow else '夏'}"):
                    colors = [(n, c) for n, c in self.cell(key, layer, layout, snow).getcolors(1 << 16) if c != CLEAR]
                    self.assertEqual([c for _, c in colors if min(c) >= 252], [])
                    grey = [(n, c) for n, c in colors if max(c) - min(c) <= 16]
                    purple = sum(n for n, (r, g, b) in grey if r >> 3 > g >> 3 and b >> 3 > g >> 3)
                    self.assertLessEqual(purple, 0.01 * max(1, sum(n for n, _ in grey)) + 5)


if __name__ == "__main__":
    unittest.main()
